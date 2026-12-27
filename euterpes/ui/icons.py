"""Icons: the Windows icon fonts for common actions, drawn paths for musical ones.

Segoe Fluent Icons (Windows 11) or Segoe MDL2 Assets (Windows 10) give the common actions the
look of Windows itself at any size, as in ZettelApp. Where those fonts are missing (Linux), the
matching Fluent UI System Icons, bundled by ``tools/fetch_icons.py``, draw the same actions. A
metronome, a tuning fork and piano keys have no glyph in either, so they are drawn here as paths
in the same light stroke. Every icon follows the colour of the current theme.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import cache

from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QFontMetrics,
    QFontMetricsF,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtSvg import QSvgRenderer

from euterpes.paths import resource_path
from euterpes.ui import theme

GLYPHS = {
    "new": 0xE710,
    "open": 0xE838,
    "save": 0xE74E,
    "import": 0xE8B5,
    "record": 0xE7C8,
    "export": 0xEDE1,
    "undo": 0xE7A7,
    "redo": 0xE7A6,
    "zoom_in": 0xE8A3,
    "zoom_out": 0xE71F,
    "play": 0xE768,
    "pause": 0xE769,
    "stop": 0xE71A,
    "settings": 0xE713,
    "heart": 0xEB51,
    "write": 0xE70F,
    "pencil": 0xE70F,
    "help": 0xE897,
    "mic": 0xE720,
    "speaker": 0xE767,
    "speaker_off": 0xE74F,
    "loop": 0xE8EE,
    "refresh": 0xE72C,
    "clear": 0xE894,
    "warning": 0xE7BA,
    "panel": 0xE8A0,
    "library": 0xE8B7,
    "back": 0xE72B,
    "forward": 0xE72A,
    "cut": 0xE8C6,
    "copy": 0xE8C8,
    "paste": 0xE77F,
    "delete": 0xE74D,
}

FLUENT = {
    "hand": "hand",
    "new": "add_20_regular",
    "open": "folder_open_20_regular",
    "save": "save_20_regular",
    "import": "arrow_import_20_regular",
    "record": "record_20_regular",
    "export": "arrow_export_ltr_20_regular",
    "undo": "arrow_undo_20_regular",
    "redo": "arrow_redo_20_regular",
    "zoom_in": "zoom_in_20_regular",
    "zoom_out": "zoom_out_20_regular",
    "play": "play_20_regular",
    "pause": "pause_20_regular",
    "stop": "stop_20_regular",
    "settings": "settings_20_regular",
    "heart": "heart_20_regular",
    "write": "edit_20_regular",
    "pencil": "edit_20_regular",
    "help": "question_20_regular",
    "mic": "mic_20_regular",
    "speaker": "speaker_2_20_regular",
    "speaker_off": "speaker_mute_20_regular",
    "loop": "arrow_repeat_all_20_regular",
    "refresh": "arrow_clockwise_20_regular",
    "clear": "dismiss_20_regular",
    "warning": "warning_20_regular",
    "panel": "panel_left_20_regular",
    "library": "folder_20_regular",
    "back": "arrow_left_20_regular",
    "forward": "arrow_right_20_regular",
    "cut": "cut_20_regular",
    "copy": "copy_20_regular",
    "paste": "clipboard_paste_20_regular",
    "delete": "delete_20_regular",
}
"""The Fluent UI System Icon for each glyph, used where the Segoe icon fonts are missing."""

SMALL = 18
"""Below this size, the 16 px Fluent design is drawn: its 1 px strokes stay sharp."""


@cache
def _icon_family() -> str | None:
    families = set(QFontDatabase.families())
    for name in ("Segoe Fluent Icons", "Segoe MDL2 Assets"):
        if name in families:
            return name
    return None


def font_family() -> str | None:
    """Windows' icon font (Segoe Fluent Icons or Segoe MDL2 Assets), or None where it is missing."""
    return _icon_family()


def _pen(colour: QColor, size: int) -> QPen:
    pen = QPen(colour, max(1.0, size / 13), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def _metronome(painter: QPainter, size: int) -> None:
    """The bottom bar's metronome, at rest, drawn by the same code the bar draws."""
    from euterpes.ui.pendulum import draw_icon

    draw_icon(painter, size)


def _fork(painter: QPainter, size: int) -> None:
    s = size / 20
    prongs = QPainterPath(QPointF(6.5 * s, 2.5 * s))
    prongs.lineTo(QPointF(6.5 * s, 9.5 * s))
    prongs.cubicTo(QPointF(6.5 * s, 13 * s), QPointF(13.5 * s, 13 * s), QPointF(13.5 * s, 9.5 * s))
    prongs.lineTo(QPointF(13.5 * s, 2.5 * s))
    painter.drawPath(prongs)
    painter.drawLine(QPointF(10 * s, 12.2 * s), QPointF(10 * s, 18 * s))


def _piano(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawRoundedRect(QRectF(2.5 * s, 4 * s, 15 * s, 12.5 * s), 1.5 * s, 1.5 * s)
    for x in (6.25, 10, 13.75):
        painter.drawLine(QPointF(x * s, 10.5 * s), QPointF(x * s, 16.5 * s))
    painter.save()
    painter.setBrush(painter.pen().color())
    for x in (6.25, 13.75):
        painter.drawRect(QRectF((x - 1.1) * s, 4 * s, 2.2 * s, 6.5 * s))
    painter.restore()


def _composition(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawLine(QPointF(12.5 * s, 3 * s), QPointF(12.5 * s, 14.8 * s))
    painter.drawLine(QPointF(12.5 * s, 3 * s), QPointF(16.5 * s, 4.5 * s))
    painter.drawLine(QPointF(12.5 * s, 7 * s), QPointF(16.5 * s, 8.5 * s))
    painter.save()
    painter.setBrush(painter.pen().color())
    painter.drawEllipse(QPointF(9.5 * s, 15.5 * s), 3.2 * s, 2.4 * s)
    painter.restore()


def _pages(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawRect(QRectF(6.5 * s, 2.5 * s, 10 * s, 13 * s))
    painter.drawPolyline(
        [
            QPointF(13.5 * s, 15.5 * s),
            QPointF(13.5 * s, 17.5 * s),
            QPointF(3.5 * s, 17.5 * s),
            QPointF(3.5 * s, 4.5 * s),
            QPointF(6.5 * s, 4.5 * s),
        ]
    )
    for y in (6.0, 8.5, 11.0):
        painter.drawLine(QPointF(8.5 * s, y * s), QPointF(14.5 * s, y * s))


def _two_pages(painter: QPainter, size: int) -> None:
    s = size / 20
    for left in (2.5, 10.5):
        painter.drawRect(QRectF(left * s, 3.5 * s, 7 * s, 13 * s))
        for y in (6.5, 9.0, 11.5):
            painter.drawLine(QPointF((left + 1.8) * s, y * s), QPointF((left + 5.2) * s, y * s))


def _landscape(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawRect(QRectF(2.5 * s, 4.5 * s, 15 * s, 11 * s))
    for y in (7.5, 10.0, 12.5):
        painter.drawLine(QPointF(5.0 * s, y * s), QPointF(15.0 * s, y * s))


def _scroll(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawRect(QRectF(4.5 * s, 2.5 * s, 9 * s, 15 * s))
    for y in (5.5, 8.0, 10.5):
        painter.drawLine(QPointF(6.5 * s, y * s), QPointF(11.5 * s, y * s))
    painter.drawLine(QPointF(16.5 * s, 6 * s), QPointF(16.5 * s, 16 * s))
    painter.drawPolyline(
        [QPointF(14.8 * s, 14.2 * s), QPointF(16.5 * s, 16 * s), QPointF(18.2 * s, 14.2 * s)]
    )


def _follow(painter: QPainter, size: int) -> None:
    s = size / 20
    for y in (6.0, 9.0, 12.0):
        painter.drawLine(QPointF(2.5 * s, y * s), QPointF(17.5 * s, y * s))
    painter.drawLine(QPointF(7 * s, 3 * s), QPointF(7 * s, 15 * s))
    painter.drawLine(QPointF(17.5 * s, 17 * s), QPointF(10 * s, 17 * s))
    painter.drawPolyline(
        [QPointF(11.8 * s, 15.3 * s), QPointF(10 * s, 17 * s), QPointF(11.8 * s, 18.7 * s)]
    )


def _select(painter: QPainter, size: int) -> None:
    s = size / 20
    arrow = QPainterPath(QPointF(5 * s, 2.5 * s))
    for x, y in ((5, 16), (8.5, 12.8), (11, 17.5), (13, 16.6), (10.6, 12), (15, 12)):
        arrow.lineTo(QPointF(x * s, y * s))
    arrow.closeSubpath()
    painter.drawPath(arrow)


def _transpose(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawLine(QPointF(7 * s, 3 * s), QPointF(7 * s, 16 * s))
    painter.drawPolyline([QPointF(4 * s, 6 * s), QPointF(7 * s, 3 * s), QPointF(10 * s, 6 * s)])
    painter.drawLine(QPointF(13 * s, 4 * s), QPointF(13 * s, 17 * s))
    painter.drawPolyline(
        [QPointF(10 * s, 14 * s), QPointF(13 * s, 17 * s), QPointF(16 * s, 14 * s)]
    )


def _duplicate(painter: QPainter, size: int) -> None:
    """Two sheets with a plus on the second: once more, where Copy only keeps."""
    s = size / 20
    painter.drawPolyline(
        [
            QPointF(4.5 * s, 13.5 * s),
            QPointF(2.5 * s, 13.5 * s),
            QPointF(2.5 * s, 2.5 * s),
            QPointF(13.5 * s, 2.5 * s),
            QPointF(13.5 * s, 4.5 * s),
        ]
    )
    painter.drawRoundedRect(QRectF(6.5 * s, 6.5 * s, 11 * s, 11 * s), 1.5 * s, 1.5 * s)
    painter.drawLine(QPointF(12 * s, 9.2 * s), QPointF(12 * s, 14.8 * s))
    painter.drawLine(QPointF(9.2 * s, 12 * s), QPointF(14.8 * s, 12 * s))


def _lyrics(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawLine(QPointF(11 * s, 2.5 * s), QPointF(11 * s, 10 * s))
    painter.save()
    painter.setBrush(painter.pen().color())
    painter.drawEllipse(QPointF(8.8 * s, 10.5 * s), 2.3 * s, 1.7 * s)
    painter.restore()
    for x in (3.5, 9.0, 13.5):
        painter.drawLine(QPointF(x * s, 16.5 * s), QPointF((x + 3) * s, 16.5 * s))


def _chord(painter: QPainter, size: int) -> None:
    """The Chord tool: 'Am7' icon."""
    font = QFont()
    font.setFamilies(
        [
            "Bahnschrift Condensed",
            "Arial Narrow",
            "Roboto Condensed",
            "Liberation Sans Narrow",
            "DejaVu Sans Condensed",
            "Calibri",
        ]
    )
    font.setStretch(QFont.Stretch.Condensed)
    font.setPixelSize(max(11, round(size * 0.65)))
    font.setBold(True)
    painter.setFont(font)
    painter.setPen(painter.pen().color())
    wide = QFontMetrics(font).horizontalAdvance("Am7")
    if wide > size:  # narrowed to the box, not cut at its edges
        painter.translate(size / 2, 0)
        painter.scale(size / wide, 1)
        painter.translate(-size / 2, 0)
    painter.drawText(
        QRect(-size, 0, size * 3, size),
        Qt.AlignmentFlag.AlignCenter,
        "Am7",
    )


def _text_cursor(painter: QPainter, size: int) -> None:
    s = size / 20
    painter.drawLine(QPointF(10 * s, 2.5 * s), QPointF(10 * s, 17.5 * s))
    for y in (2.5, 17.5):
        painter.drawLine(QPointF(6.5 * s, y * s), QPointF(13.5 * s, y * s))


def _ink_text(painter: QPainter, size: int) -> None:
    """A wavy stroke of the pen, and the letter T it becomes."""
    s = size / 20
    wave = QPainterPath(QPointF(1.5 * s, 14 * s))
    wave.cubicTo(QPointF(3 * s, 4 * s), QPointF(6 * s, 6 * s), QPointF(5 * s, 11 * s))
    wave.cubicTo(QPointF(4 * s, 16 * s), QPointF(8 * s, 17 * s), QPointF(9 * s, 10 * s))
    painter.drawPath(wave)
    painter.drawLine(QPointF(11 * s, 5 * s), QPointF(18.5 * s, 5 * s))
    painter.drawLine(QPointF(14.75 * s, 5 * s), QPointF(14.75 * s, 16 * s))


def _latex(painter: QPainter, size: int) -> None:
    font = QFont("Times New Roman")
    font.setPixelSize(16)
    font.setBold(True)
    small = QFont(font)
    small.setPixelSize(11)
    path = QPainterPath()
    x = 0.0
    for letter, face, shift in (
        ("L", font, 0),
        ("A", small, -4),
        ("T", font, 0),
        ("E", font, 3),
        ("X", font, 0),
    ):
        path.addText(QPointF(x, 16 + shift), face, letter)
        x += QFontMetricsF(face).horizontalAdvance(letter) + 1
    rect = path.boundingRect()
    device = painter.device()
    width = device.width() / device.devicePixelRatio() if device is not None else float(size)
    painter.translate(width / 2, size / 2)
    painter.scale(width * 0.92 / rect.width(), size * 0.65 / rect.height())
    painter.translate(-rect.center())
    painter.setBrush(painter.pen().color())
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawPath(path)


def _eye(painter: QPainter, size: int) -> None:
    """The View tool: an eye, for looking at the score without changing it (ADR 9 §1)."""
    s = size / 20
    pupil = QPainterPath(QPointF(2 * s, 10 * s))
    pupil.cubicTo(QPointF(5.5 * s, 4.5 * s), QPointF(14.5 * s, 4.5 * s), QPointF(18 * s, 10 * s))
    pupil.cubicTo(QPointF(14.5 * s, 15.5 * s), QPointF(5.5 * s, 15.5 * s), QPointF(2 * s, 10 * s))
    painter.drawPath(pupil)
    painter.save()
    painter.setBrush(painter.pen().color())
    painter.drawEllipse(QPointF(10 * s, 10 * s), 2.2 * s, 2.2 * s)
    painter.restore()


def _bar_lines(painter: QPainter, size: int, staves: int) -> None:
    """The Bar tools: bracket, barlines, clef and measure, for one staff or a system."""
    dev = painter.device()
    w = dev.width() / dev.devicePixelRatio() if dev is not None else float(size)
    sx = w / 20.0
    sy = size / 20.0
    colour = painter.pen().color()
    mids = [10.0] if staves == 1 else [4.5, 15.5]
    gap = 4.8 if staves == 1 else 3.0

    staff_pen = QPen(colour, 1.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap)
    clef_pen = QPen(colour, max(1.1, size / 20), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    bar_pen = QPen(colour, max(1.5, size / 14), Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap)

    bracket_x = round(1.0 * sx) + 0.5
    hook_x = round(2.6 * sx) + 0.5
    left_bar = round(4.2 * sx) + 0.5
    right_bar = round(19.0 * sx) + 0.5

    spans: list[tuple[float, float]] = []
    for mid in mids:
        top_y = round((mid - gap) * sy) + 0.5
        mid_y = round(mid * sy) + 0.5
        bot_y = round((mid + gap) * sy) + 0.5
        spans.append((top_y, bot_y))

        painter.setPen(staff_pen)
        for y in (top_y, mid_y, bot_y):
            painter.drawLine(QPointF(left_bar, y), QPointF(right_bar, y))

        painter.setPen(clef_pen)
        _clef(painter, size, 8.2 * sx, mid * sy, gap / 2.3)

        painter.setPen(bar_pen)
        painter.drawLine(QPointF(left_bar, top_y), QPointF(left_bar, bot_y))
        painter.drawLine(QPointF(right_bar, top_y), QPointF(right_bar, bot_y))

    sys_top, sys_bot = spans[0][0], spans[-1][1]
    painter.setPen(bar_pen)
    painter.drawLine(QPointF(bracket_x, sys_top), QPointF(bracket_x, sys_bot))
    painter.drawLine(QPointF(bracket_x, sys_top), QPointF(hook_x, sys_top))
    painter.drawLine(QPointF(bracket_x, sys_bot), QPointF(hook_x, sys_bot))


def _clef(painter: QPainter, size: int, cx: float, cy: float, spread: float) -> None:
    """A simplified treble clef with a vertical stem, centred at pixel ``(cx, cy)``."""
    s = (size / 20) * spread
    path = QPainterPath(QPointF(cx + 0.3 * s, cy - 3.3 * s))
    path.cubicTo(
        QPointF(cx + 1.8 * s, cy - 2.1 * s),
        QPointF(cx - 1.1 * s, cy - 0.6 * s),
        QPointF(cx - 1.1 * s, cy + 0.8 * s),
    )
    path.cubicTo(
        QPointF(cx - 1.1 * s, cy + 2.0 * s),
        QPointF(cx + 1.3 * s, cy + 2.0 * s),
        QPointF(cx + 1.3 * s, cy + 0.8 * s),
    )
    path.cubicTo(
        QPointF(cx + 1.3 * s, cy - 0.2 * s),
        QPointF(cx - 0.2 * s, cy - 0.2 * s),
        QPointF(cx - 0.1 * s, cy + 0.9 * s),
    )
    painter.drawPath(path)
    painter.drawLine(QPointF(cx + 0.3 * s, cy - 3.3 * s), QPointF(cx + 0.3 * s, cy + 3.3 * s))


FILE_FIRST = {"hand"}
"""Icons whose bundled SVG wins over a drawn one: the hand is the user's own artwork."""

DRAWN: dict[str, Callable[[QPainter, int], None]] = {
    "lyrics": _lyrics,
    "chord": _chord,
    "text_cursor": _text_cursor,
    "ink_text": _ink_text,
    "latex": _latex,
    "pages": _pages,
    "two_pages": _two_pages,
    "landscape": _landscape,
    "scroll": _scroll,
    "follow": _follow,
    "select": _select,
    "transpose": _transpose,
    "duplicate": _duplicate,
    "metronome": _metronome,
    "fork": _fork,
    "piano": _piano,
    "composition": _composition,
    "eye": _eye,
    "bar one": lambda painter, size: _bar_lines(painter, size, 1),
    "bar all": lambda painter, size: _bar_lines(painter, size, 2),
}
"""Icons drawn as paths, by name, in a 20 by 20 box scaled to the size asked for."""

SLASHED = {"mic_off": "mic"}
"""Icons made of another icon with a slash across it."""


def clear_cache() -> None:
    """Forget drawn icons, after the theme changes."""
    _pixmap.cache_clear()


@cache
def _pixmap(name: str, colour: str, size: int, ratio: float, width: int | None = None) -> QPixmap:
    w = width or size
    pixmap = QPixmap(QSize(round(w * ratio), round(size * ratio)))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    _draw(painter, SLASHED.get(name, name), QColor(colour), size)
    if name in SLASHED:
        painter.setPen(_pen(QColor(colour), size))
        painter.drawLine(QPointF(size * 0.18, size * 0.16), QPointF(size * 0.82, size * 0.84))
    painter.end()
    return pixmap


def _draw(painter: QPainter, name: str, colour: QColor, size: int) -> None:
    if name in FILE_FIRST and _fluent_file(name, size) is not None:
        _draw_fluent(painter, name, colour, size)
        return
    if name in DRAWN:
        painter.setPen(_pen(colour, size))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        DRAWN[name](painter, size)
        return
    family = _icon_family()
    if family is None:
        _draw_fluent(painter, name, colour, size)
        return
    if name not in GLYPHS:
        return
    font = QFont(family)
    font.setPixelSize(round(size * 0.8))
    painter.setFont(font)
    painter.setPen(colour)
    painter.drawText(QRect(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, chr(GLYPHS[name]))


@cache
def _fluent_file(name: str, size: int) -> str | None:
    """The bundled SVG for an icon at a size: its 16 px design when small and there is one."""
    if name not in FLUENT:
        return None
    stems = [FLUENT[name]]
    if size < SMALL:
        stems.insert(0, FLUENT[name].replace("_20_", "_16_", 1))
    for stem in stems:
        path = resource_path("icons", "fluent", f"{stem}.svg")
        if path.is_file():
            return str(path)
    return None


@cache
def _renderer(file: str) -> QSvgRenderer:
    """What draws one icon file, kept: reading the SVG takes longer than drawing it."""
    return QSvgRenderer(file)


def _draw_fluent(painter: QPainter, name: str, colour: QColor, size: int) -> None:
    file = _fluent_file(name, size)
    if file is None:
        return
    shape = QPixmap(painter.device().size())
    shape.setDevicePixelRatio(painter.device().devicePixelRatio())
    shape.fill(Qt.GlobalColor.transparent)
    inner = QPainter(shape)
    inner.setRenderHint(QPainter.RenderHint.Antialiasing)
    _renderer(file).render(inner, QRectF(0, 0, size, size))
    inner.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    inner.fillRect(QRectF(0, 0, size, size), colour)  # tint the shape, keep its edges
    inner.end()
    painter.drawPixmap(0, 0, shape)


def available(name: str) -> bool:
    """Whether the icon can be shown here: drawn icons always, others from a font or a file."""
    base = SLASHED.get(name, name)
    if base in DRAWN:
        return True
    if _icon_family() is not None:
        return base in GLYPHS
    return _fluent_file(base, 20) is not None


def icon(name: str, colour: str | None = None, size: int = 20, width: int | None = None) -> QIcon:
    """An icon by name, in a colour or the theme's text colour, sharp at every screen scale."""
    current = theme.current()
    result = QIcon()
    for ratio in (1.0, 1.25, 1.5, 2.0):
        result.addPixmap(
            _pixmap(name, colour or current.text, size, ratio, width), QIcon.Mode.Normal
        )
        result.addPixmap(_pixmap(name, current.text_muted, size, ratio, width), QIcon.Mode.Disabled)
    return result
