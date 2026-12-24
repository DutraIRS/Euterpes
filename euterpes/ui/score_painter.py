"""Painting a laid-out score with QPainter: on screen, and into PDF, SVG and PNG files.

The engraver works in staff spaces; the painter scales them by a zoom (device pixels per staff
space). Glyphs come from the Bravura music font, drawn large and scaled down so they keep their
shape at any size.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QTextCharFormat,
    QTextLayout,
)

from euterpes.core.engraving import (
    Anchor,
    Curve,
    Glyph,
    Layout,
    Line,
    Picture,
    Polygon,
    Primitive,
    System,
    Text,
    codepoint,
    metrics,
)
from euterpes.core.engraving.pages import page_breaks as page_breaks  # the views import it here
from euterpes.core.engraving.primitives import (
    CURVE_ENDS,
    RAISED_LIFT,
    UNDERLINE,
    MixedText,
    TextStyle,
    raised,
    underlined_runs,
)
from euterpes.paths import resource_path

image_folders: list[Path] = []
"""Where pictures named in a score are looked for first: the open score's folder. The bundled
scores' folder is looked in after these."""

PICTURES_KEPT = 8
"""How many pictures named in scores are kept in memory, the latest drawn."""

PICTURE_DPI = 300
"""How finely a picture named in a score is drawn on a page at the most."""

FONT_PIXELS = 100
"""The size the music font is drawn at before scaling."""

EM = 4.0
"""A SMuFL font's em is four staff spaces."""

TEXT_FAMILY = "Georgia"


@dataclass(frozen=True)
class Colours:
    """What a score is painted with.

    Attributes:
        paper: The background.
        ink: Notes, staves and text.
        events: Colours for some events by id, over the ink: a selection, practice marks.
        scales: How much bigger to draw the note heads of some events, by id: the pulse of the
            current note.
    """

    paper: QColor
    ink: QColor
    events: Mapping[int, QColor]
    scales: Mapping[int, float] = field(default_factory=dict)
    notes: Mapping[tuple[int, int], QColor] = field(default_factory=dict)
    """Colours of single notes, by (event id, note of the chord): their heads and accidentals,
    under the colours of ``events`` (a selection or a practice mark wins)."""
    note_events: Mapping[int, QColor] = field(default_factory=dict)
    """Colour of an event's shared parts (stem, flag, dots, its stretch of a beam), when every
    note of it takes the same colour."""
    shakes: Mapping[int, Shake] = field(default_factory=dict)
    """Events whose whole note is drawn grown and shaken, by id."""


@dataclass(frozen=True, slots=True)
class Shake:
    """A whole note grown about a point and pushed sideways, in staff spaces."""

    x: float
    y: float
    scale: float
    dx: float


def grown(glyph: Glyph, factor: float) -> Glyph:
    """A note head made bigger about its own centre, so it swells in place."""
    width = metrics.box(glyph.name).width * glyph.scale
    return replace(glyph, x=glyph.x - width * (factor - 1) / 2, scale=glyph.scale * factor)


PRINT = Colours(QColor("#ffffff"), QColor("#000000"), {})
"""Black on white, for files and paper."""


def _ink(item: Primitive, colours: Colours) -> QColor:
    r"""The colour one primitive is painted in: a mark's, a reading aid's, or the ink.

    Words the score colours (``\with-color``) keep their colour unless their note is marked;
    black stays the ink, so it reads on a dark theme too.
    """
    if isinstance(item, Text) and item.colour and item.event_id not in colours.events:
        asked = QColor(item.colour)
        if asked.isValid() and asked.name() != "#000000":
            return asked
    if item.event_id is None:
        return colours.ink
    colour = colours.events.get(item.event_id, colours.ink)
    if not colours.notes or item.event_id in colours.events:
        return colour
    if (
        isinstance(item, Glyph)
        and item.note is not None
        and item.name.startswith(("notehead", "accidental"))
    ):
        return colours.notes.get((item.event_id, item.note), colour)
    if item.event_id in colours.note_events and _note_part(item):
        return colours.note_events[item.event_id]
    return colour


def _shake_of(item: Primitive, colours: Colours) -> Shake | None:
    """How a primitive is shaken: only the note's own head, signs, stem, flag, dots and beam."""
    if item.event_id is None:
        return None
    shake = colours.shakes.get(item.event_id)
    if shake is None:
        return None
    head = isinstance(item, Glyph) and item.name.startswith(("notehead", "accidental"))
    return shake if head or _note_part(item) else None


def _note_part(item: Primitive) -> bool:
    """Whether a primitive is a part one event keeps to itself: stem, flag, dots or beam segment.

    Beams are drawn as a segment for each note, meeting halfway to the next, so a coloured note
    beside a plain one paints only its own stretch of the beam.
    """
    if isinstance(item, Glyph):
        return item.name.startswith("flag") or item.name == "augmentationDot"
    if isinstance(item, Polygon):
        return True
    return (
        isinstance(item, Line)
        and item.x1 == item.x2
        and item.width == metrics.default("stemThickness")
    )


ACROSS_MARGIN = 6.0
"""Staff spaces beyond what shows that are painted too: a shaken or grown note reaches outside its
box, and a font draws a little outside the sizes it gives."""

_COLUMN = 24.0
"""The width of the slices a long line's primitives are sorted into, in staff spaces."""


def _extent(item: Primitive) -> tuple[float, float] | None:
    """The leftmost and rightmost x a primitive may paint at, generously; None if not known."""
    if isinstance(item, Glyph):
        box = metrics.box(item.name)
        return item.x + box.left * item.scale, item.x + box.right * item.scale
    if isinstance(item, Line):
        return min(item.x1, item.x2) - item.width, max(item.x1, item.x2) + item.width
    if isinstance(item, Polygon):
        across = [x for x, _y in item.points]
        return min(across), max(across)
    if isinstance(item, Curve):
        across = [item.start[0], item.control1[0], item.control2[0], item.end[0]]
        return min(across) - item.thickness, max(across) + item.thickness
    if isinstance(item, Text):
        # Wider than any font sets it, whichever end or middle of the words ``x`` is.
        reach = max(len(item.text) * max(item.size, 1.0) * 1.2, item.justify)
        return item.x - reach, item.x + reach
    return None  # a picture is as wide as its file makes it


class _Across:
    """A line's primitives by where they stand, to paint only a part of a long one, in order."""

    def __init__(self, items: Sequence[Primitive]) -> None:
        self._items = items
        self._extents = _extents(items)
        self._always: list[int] = []
        """What is long, or of a width not known: looked at whatever part is asked for."""
        self._slices: dict[int, list[int]] = {}
        for index, extent in enumerate(self._extents):
            if extent is None or extent[1] - extent[0] > 3 * _COLUMN:
                self._always.append(index)
                continue
            for at in range(int(extent[0] // _COLUMN), int(extent[1] // _COLUMN) + 1):
                self._slices.setdefault(at, []).append(index)

    def between(self, left: float, right: float) -> Iterator[Primitive]:
        """What may paint between two x, in the order it is painted."""
        found = set(self._always)
        for at in range(int(left // _COLUMN), int(right // _COLUMN) + 1):
            found.update(self._slices.get(at, ()))
        for index in sorted(found):
            extent = self._extents[index]
            if extent is None or (extent[1] >= left and extent[0] <= right):
                yield self._items[index]


class ScorePainter:
    """Paints the primitives of a layout."""

    def __init__(self, music_font: str, as_paths: bool = False) -> None:
        self._font = QFont(music_font)
        self._font.setPixelSize(FONT_PIXELS)
        self._as_paths = as_paths
        """Draw words and glyphs as filled outlines, so an SVG keeps them without the fonts."""
        self._scaled: dict[tuple[int, int], QImage] = {}
        """Pictures resized to the pixels they cover, for one zoom and screen scale only."""
        self._scaled_at = (0.0, 0.0)
        self._sorted_for: Layout | None = None
        self._sorted: dict[int, _Across] = {}
        """The lines of one layout sorted by place, as they are first painted in part."""

    def paint(
        self,
        painter: QPainter,
        layout: Layout,
        zoom: float,
        colours: Colours,
        systems: Iterable[System] | None = None,
        header: bool = True,
        across: tuple[float, float] | None = None,
    ) -> None:
        """Paint the header and the systems of a layout; all systems unless some are given.

        With ``across``, the leftmost and rightmost x that show, in staff spaces, what stands
        wholly outside them is left out.
        """
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        if header:
            for item in layout.header:
                self.primitive(painter, item, zoom, colours)
        for system in layout.systems if systems is None else systems:
            items = system.items if across is None else self._between(layout, system, across)
            for item in _whole_beams(items, colours):
                self.primitive(painter, item, zoom, colours)

    def _between(
        self, layout: Layout, system: System, across: tuple[float, float]
    ) -> Iterator[Primitive]:
        if self._sorted_for is not layout:  # the layout holds its lines, so their ids stay theirs
            self._sorted_for = layout
            self._sorted = {}
        found = self._sorted.get(id(system))
        if found is None:
            found = self._sorted[id(system)] = _Across(system.items)
        return found.between(across[0] - ACROSS_MARGIN, across[1] + ACROSS_MARGIN)

    def primitive(self, painter: QPainter, item: Primitive, zoom: float, colours: Colours) -> None:
        """Paint one primitive."""
        shake = _shake_of(item, colours)
        if shake is None:
            self._shape(painter, item, zoom, colours)
            return
        painter.save()
        painter.translate((shake.x + shake.dx) * zoom, shake.y * zoom)
        painter.scale(shake.scale, shake.scale)
        painter.translate(-shake.x * zoom, -shake.y * zoom)
        self._shape(painter, item, zoom, colours)
        painter.restore()

    def _shape(self, painter: QPainter, item: Primitive, zoom: float, colours: Colours) -> None:
        colour = _ink(item, colours)
        if isinstance(item, Glyph):
            grow = colours.scales.get(item.event_id, 1.0) if item.event_id is not None else 1.0
            if grow != 1.0 and item.name.startswith("notehead"):
                item = grown(item, grow)
            self._glyph(painter, item, zoom, colour)
        elif isinstance(item, Line):
            pen = QPen(colour, item.width * zoom)
            pen.setCapStyle(Qt.PenCapStyle.FlatCap)
            painter.setPen(pen)
            painter.drawLine(
                QPointF(item.x1 * zoom, item.y1 * zoom), QPointF(item.x2 * zoom, item.y2 * zoom)
            )
        elif isinstance(item, Polygon):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(colour))
            painter.drawPolygon(QPolygonF([QPointF(x * zoom, y * zoom) for x, y in item.points]))
        elif isinstance(item, Curve):
            self._curve(painter, item, zoom, colour)
        elif isinstance(item, Text):
            self._text(painter, item, zoom, colour)
        elif isinstance(item, Picture):
            self._picture(painter, item, zoom)

    def _spread(self, painter: QPainter, text: Text, zoom: float) -> None:
        """Set a justified line: its words spread so that it fills its width exactly."""
        metrics = _measure(painter)
        words = text.text.split()
        widths = [metrics.horizontalAdvance(underlined_runs(word)[0]) for word in words]
        room = text.justify * zoom - sum(widths)
        gap = max(room / (len(words) - 1), metrics.horizontalAdvance(" "))
        x = text.x * zoom
        for word, width in zip(words, widths, strict=True):
            self._word(painter, QPointF(x, text.y * zoom), word)
            x += width + gap

    def _picture(self, painter: QPainter, picture: Picture, zoom: float) -> None:
        """Draw a picture at its height, as wide as its proportions make it; nothing if missing."""
        image = _image(picture.path)
        if image is None:
            return
        height = picture.height * zoom
        width = height * image.width() / image.height()
        left = picture.x * zoom - (
            width
            if picture.anchor is Anchor.RIGHT
            else 0.0
            if picture.anchor is Anchor.LEFT
            else width / 2
        )
        area = QRectF(left, picture.y * zoom, width, height)
        # Scaled once to the pixels it covers: line art drawn far smaller in one step aliases.
        scale = painter.transform().m22() * painter.device().devicePixelRatioF()
        finer = max(1.0, painter.device().logicalDpiY() / PICTURE_DPI)  # than a picture need be
        pixels = max(1, round(height * abs(scale) / finer))
        # Or every zoom passed through would be kept, and the pictures of every score opened.
        if self._scaled_at != (zoom, scale) or len(self._scaled) >= PICTURES_KEPT:
            self._scaled.clear()
            self._scaled_at = (zoom, scale)
        key = (image.cacheKey(), pixels)  # not the name: two folders may each have one so named
        if key not in self._scaled:
            self._scaled[key] = image.scaledToHeight(
                pixels, Qt.TransformationMode.SmoothTransformation
            )
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(area, self._scaled[key])
        painter.restore()

    def _glyph(self, painter: QPainter, glyph: Glyph, zoom: float, colour: QColor) -> None:
        painter.save()
        painter.setPen(colour)
        painter.setFont(self._font)
        painter.translate(glyph.x * zoom, glyph.y * zoom)
        scale = zoom * EM * glyph.scale / FONT_PIXELS
        painter.scale(scale, scale)
        if self._as_paths:
            painter.setBrush(colour)
            painter.drawPath(_text_outline(self._font, chr(codepoint(glyph.name))))
        else:
            painter.drawText(QPointF(0.0, 0.0), chr(codepoint(glyph.name)))
        painter.restore()

    def _curve(self, painter: QPainter, curve: Curve, zoom: float, colour: QColor) -> None:
        def point(xy: tuple[float, float], lift: float = 0.0) -> QPointF:
            return QPointF(xy[0] * zoom, (xy[1] + lift) * zoom)

        swell = curve.swell
        path = QPainterPath(point(curve.start))
        path.cubicTo(point(curve.control1, swell), point(curve.control2, swell), point(curve.end))
        path.cubicTo(
            point(curve.control2, -swell), point(curve.control1, -swell), point(curve.start)
        )
        path.closeSubpath()
        pen = QPen(colour, CURVE_ENDS * zoom)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(QBrush(colour))
        painter.drawPath(path)

    def _pieces(self, painter: QPainter, text: MixedText, zoom: float) -> None:
        """Set words whose parts have each their own size and style, one after another."""
        parts: list[tuple[QFont, str, float]] = []
        x = 0.0
        for piece in text.pieces:
            font = _text_font(painter, piece.size * zoom, piece.style)
            measure = QFontMetricsF(font, painter.device())
            x += piece.gap * zoom
            for number, word in enumerate(piece.text.split() if piece.apart else [piece.text]):
                x += piece.apart * zoom if number else 0.0
                parts.append((font, word, x))
                x += measure.horizontalAdvance(word)
        before = {Anchor.LEFT: 0.0, Anchor.CENTRE: 0.5, Anchor.RIGHT: 1.0}[text.anchor]
        for font, word, at in parts:
            painter.setFont(font)
            self._word(painter, QPointF(text.x * zoom + at - before * x, text.y * zoom), word)

    def _text(self, painter: QPainter, text: Text, zoom: float, colour: QColor) -> None:
        font = _text_font(painter, text.size * zoom, text.style)
        font.setUnderline(bool(text.url))  # a link reads as one
        painter.setFont(font)
        painter.setPen(colour)
        if isinstance(text, MixedText):
            self._pieces(painter, text, zoom)
            return
        if text.justify > 0 and " " in text.text.strip():
            self._spread(painter, text, zoom)
            return
        width = _measure(painter).horizontalAdvance(underlined_runs(text.text)[0])
        x = text.x * zoom
        if text.anchor is Anchor.CENTRE:
            x -= width / 2
        elif text.anchor is Anchor.RIGHT:
            x -= width
        if text.url:
            _draw_link(painter, text, QPointF(x, text.y * zoom))
            return
        if text.angle:  # turned about the middle of its letters; the page's y goes down
            middle = QPointF(x + width / 2, text.y * zoom - _measure(painter).capHeight() / 2)
            painter.save()
            painter.translate(middle)
            painter.rotate(-text.angle)
            painter.translate(-middle)
            self._word(painter, QPointF(x, text.y * zoom), text.text)
            painter.restore()
            return
        self._word(painter, QPointF(x, text.y * zoom), text.text)

    def _word(self, painter: QPainter, at: QPointF, word: str) -> None:
        r"""Write one word at its baseline, as text or as filled outlines for an SVG.

        Letters marked with a combining low line (``\underline``) are underlined with a drawn
        rule under them alone: the mark itself, after a raised letter from another font, stood
        apart as a wide glyph of its own.
        """
        if UNDERLINE in word:
            plain, runs = underlined_runs(word)
            metrics = _measure(painter)
            y = at.y() + metrics.underlinePos()
            for start, end in runs:
                left = at.x() + metrics.horizontalAdvance(plain[:start])
                right = at.x() + metrics.horizontalAdvance(plain[:end])
                lift = metrics.xHeight() * RAISED_LIFT if raised(plain[start:end]) else 0.0
                pen = QPen(painter.pen().color(), max(metrics.lineWidth(), 1.0))
                painter.save()
                painter.setPen(pen)
                painter.drawLine(QPointF(left, y - lift), QPointF(right, y - lift))
                painter.restore()
            word = plain
        if not self._as_paths:
            painter.drawText(at, word)
            return
        painter.setBrush(painter.pen().color())
        painter.drawPath(_text_outline(painter.font(), word, at))


def _whole_beams(items: Iterable[Primitive], colours: Colours) -> Iterator[Primitive]:
    """The things to paint, the stretches of a beam that take one colour as one shape.

    A beam comes in a stretch for each of its notes, which can so be coloured with it. Painted
    each for itself they show their seams.
    """
    beam: Polygon | None = None
    for item in items:
        if beam is not None:
            if isinstance(item, Polygon) and _goes_on(beam, item, colours):
                (a, _b, _c, d), (_a, b, c, _d) = beam.points, item.points
                beam = replace(beam, points=(a, b, c, d))
                continue
            yield beam
            beam = None
        if isinstance(item, Polygon) and len(item.points) == 4:
            beam = item
        else:
            yield item
    if beam is not None:
        yield beam


def _goes_on(beam: Polygon, item: Polygon, colours: Colours) -> bool:
    """Whether a stretch of a beam goes on with the one before it, in the same colour."""
    return (
        _meets(beam, item)
        and _ink(beam, colours) == _ink(item, colours)
        and _shake_of(beam, colours) is None is _shake_of(item, colours)
    )


def _meets(before: Primitive, item: Primitive) -> bool:
    """Whether a stretch of a beam begins where the one before it ends."""
    return (
        isinstance(before, Polygon)
        and isinstance(item, Polygon)
        and len(before.points) == len(item.points) == 4
        and before.points[1:3] == (item.points[0], item.points[3])
    )


def _extents(items: Sequence[Primitive]) -> list[tuple[float, float] | None]:
    """From where to where each thing goes; for a stretch of a beam, the whole beam it is of."""
    found = [_extent(item) for item in items]
    start = 0
    for index in range(1, len(items) + 1):
        if index < len(items) and _meets(items[index - 1], items[index]):
            continue
        if index - start > 1:
            ends = [extent for extent in found[start:index] if extent is not None]
            whole = min(end[0] for end in ends), max(end[1] for end in ends)
            found[start:index] = [whole] * (index - start)
        start = index
    return found


def _text_font(painter: QPainter, pixels: float, style: TextStyle) -> QFont:
    """The font for words so high on what is painted, never too small to read.

    Its size is set in points, since one in pixels is a whole number of them: on a PDF's page that
    would draw a line of small print some millimetres too narrow.
    """
    font = QFont(TEXT_FAMILY)
    font.setPointSizeF(max(pixels, 6) * 72 / painter.device().logicalDpiY())
    font.setBold(style.bold)
    font.setItalic(style.italic)
    return font


def _measure(painter: QPainter) -> QFontMetricsF:
    """How wide and high the painter's letters are on what it paints, to the part of a pixel."""
    return QFontMetricsF(painter.font(), painter.device())


def _text_outline(font: QFont, word: str, at: QPointF | None = None) -> QPainterPath:
    """A word's letters as filled outlines, so a picture keeps them without the fonts."""
    path = QPainterPath()
    path.addText(at or QPointF(0.0, 0.0), font, word)
    return path


def _draw_link(painter: QPainter, text: Text, baseline: QPointF) -> None:
    """Draw a link's words with its address on them, so a PDF keeps a link one can click."""
    link = QTextCharFormat()
    link.setAnchor(True)
    link.setAnchorHref(text.url)
    link.setForeground(painter.pen().color())
    layout = QTextLayout(text.text, painter.font())
    words = QTextLayout.FormatRange()
    words.start, words.length, words.format = 0, len(text.text), link
    layout.setFormats([words])
    layout.beginLayout()
    line = layout.createLine()
    layout.endLayout()
    layout.draw(painter, QPointF(baseline.x(), baseline.y() - line.ascent()))


_MEASURED_PIXELS = (10, 16, 28, 100)
"""The pixel sizes words are measured at: hinting makes small text wider than its scaled-down large
form, and a score is drawn at any zoom, so the widest of them is taken."""


@lru_cache(maxsize=4096)
def text_width(text: str, size: float) -> float:
    """How wide words of a size (staff spaces) are in the score's text font, in staff spaces.

    The widest over several pixel sizes, so a name set to fit its column is not cut off at a zoom
    where the font's hinting makes it wider.
    """
    widest = 0.0
    for pixels in _MEASURED_PIXELS:
        font = QFont(TEXT_FAMILY)
        font.setPixelSize(pixels)
        widest = max(widest, QFontMetricsF(font).horizontalAdvance(text) / pixels)
    return widest * size


def picture_ratio(written: str) -> float:
    """How wide a picture a score names is per unit of its height; 0.75 if it cannot be read."""
    image = _image(written)
    return image.width() / image.height() if image is not None and image.height() else 0.75


def _image(written: str) -> QImage | None:
    """The image a score names, found as written, beside the score or among bundled scores."""
    candidates = [Path(written)] if Path(written).is_absolute() else []
    opening = resource_path("library_seed", "seikilos-epitaph")  # the opening score's picture
    candidates += [folder / written for folder in [*image_folders, opening]]
    found = next((path for path in candidates if path.is_file()), None)
    if found is None:
        return None
    try:
        state = found.stat()
    except OSError:  # gone since
        return None
    return _read_image(found, state.st_mtime_ns, state.st_size)


@lru_cache(maxsize=PICTURES_KEPT)
def _read_image(path: Path, _changed: int, _size: int) -> QImage | None:
    """The image in a file, read again when its time or size is another; None if it has none."""
    image = QImage(str(path))
    return None if image.isNull() else image
