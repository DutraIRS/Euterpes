"""Writing the score as PDF, SVG, PNG or JPEG files, engraved by the program itself.

Files are always black on white, whatever the theme. PDF pages are sheets of the chosen
paper — one of the usual sizes or one of the user's own, as :mod:`euterpes.ui.papers`
keeps them, A4 until one is chosen — with the title on the first; lines of music never
split across pages, and later pages carry their number. SVG, PNG and JPEG hold the whole
score as one tall picture.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import pairwise
from math import inf, log2
from pathlib import Path

from PySide6.QtCore import QMarginsF, QRect, QRectF, QSize
from PySide6.QtGui import QImage, QPageLayout, QPainter, QPdfWriter
from PySide6.QtSvg import QSvgGenerator

from euterpes import APP_NAME
from euterpes.core.annotations import Annotation, height_on_page
from euterpes.core.engraving import Layout, LayoutOptions, Spacing, layout_score
from euterpes.core.engraving.layout import System
from euterpes.core.engraving.pages import Placed, book_pages
from euterpes.core.model import MarkupBox, Score
from euterpes.core.page_scale import Margins, PageLayoutError, fit_page_layout, staff_space_mm
from euterpes.ui import annotation_painter, page_dress
from euterpes.ui.papers import FIT, Paper, by_key, custom_paper
from euterpes.ui.papers import STAFF_SPACE_MM as STAFF_SPACE_MM
from euterpes.ui.score_painter import (
    PRINT,
    ScorePainter,
    page_breaks,
    picture_ratio,
    text_width,
)

PDF_DPI = 1200
"""How finely a page is drawn. Letters are set in whole dots: at 300 a line of small print came out
some millimetres too narrow or too wide."""
MARGIN_MM = 20.0
"""The blank rim of a printed page, unless another is chosen."""
LINE_SPACE = 6.0
"""The free room between two lines of music, in staff spaces, unless another is chosen."""
STAFF_SPACE = 7.0
"""The free room between two staves of a line, in staff spaces, unless another is chosen."""
PICTURE_WIDTH = 120.0
"""The width of a line of music in SVG and PNG pictures, in staff spaces."""

SVG_ZOOM = 10.0
"""Units per staff space in an SVG picture."""


@dataclass(frozen=True, slots=True)
class Look:
    """How the music is spaced on a page or in a picture.

    Attributes:
        line_space: The free room between two lines of music, in staff spaces.
        staff_space: The free room between two staves of a line, in staff spaces.
        title_gaps: The room under the title and above the composer, in staff spaces.
        seconds_at: Seconds at each written position, to space the notes by time (the cursor
            then moves at one speed); None to space them as an engraver does.
        page_scale: Physical staff size as a percentage of the adaptive default.
        repeat_instrument_names: Repeat a staff's full name on later lines where the file
            gives it no short name.
    """

    line_space: float = LINE_SPACE
    staff_space: float = STAFF_SPACE
    title_gaps: tuple[float, float] = (1.2, 0.6)
    seconds_at: Callable[[Fraction], float] | None = None
    page_scale: int = 100
    repeat_instrument_names: bool = False


USUAL = Look()
"""The spacing used unless another is chosen."""


def _layout(score: Score, width: float, look: Look, space_mm: float | None = None) -> Layout:
    spacing = Spacing.ENGRAVED if look.seconds_at is None else Spacing.CONSTANT_SPEED
    options = LayoutOptions(
        width=width,
        spacing=spacing,
        system_distance=look.line_space,
        staff_distance=look.staff_space,
        repeat_instrument_names=look.repeat_instrument_names,
        space_mm=space_mm,
        title_gap=look.title_gaps[0],
        subtitle_gap=look.title_gaps[1],
        picture_ratio=picture_ratio,
        text_width=text_width,
    )
    return layout_score(score, options, look.seconds_at)


def _margins(margin_mm: float | None, score: Score) -> Margins:
    """The margin chosen on every side; when none is, the file's own, else the usual."""
    return Margins.of(score, MARGIN_MM) if margin_mm is None else Margins.even(margin_mm)


def _of_page(margins: Margins, number: int) -> QMarginsF:
    """The margins of the page printed with ``number``, as Qt takes them."""
    left, right = margins.sides(number)
    return QMarginsF(left, margins.top, right, margins.bottom)


def _page_layout(
    score: Score, paper: Paper, margins: Margins | float, look: Look, existing: Layout | None
) -> tuple[float, Layout]:
    if not isinstance(margins, Margins):
        margins = Margins.even(margins)
    width_mm, height_mm = paper.size_mm()
    across = width_mm - margins.left - margins.right

    def layout_at(scale: float) -> Layout:
        if existing is not None:
            return existing
        return _layout(score, max(across / scale, 20.0), look, scale)

    space_mm = staff_space_mm(score, look.page_scale)
    return fit_page_layout(space_mm, height_mm, margins.upright, layout_at)


def _sheet(paper: str | Paper | None, score: Score) -> Paper:
    """The paper chosen; when none is, the one the file asks for, else A4."""
    chosen = by_key(paper) if isinstance(paper, str) else paper
    if chosen is None and score.paper_mm is not None:
        chosen = custom_paper(*score.paper_mm)
    if chosen is None or chosen is FIT:
        chosen = by_key("A4")
    assert chosen is not None
    return chosen


def _set_up(
    score: Score,
    paper: str | Paper | None,
    margin_mm: float | None,
    look: Look,
    layout: Layout | None = None,
) -> tuple[Paper, Margins, float, Layout]:
    """The sheet, margins, staff space (mm) and layout a PDF of ``score`` is printed with.

    Raises:
        OSError: If the music cannot be fitted to the sheet.
    """
    chosen = _sheet(paper, score)
    margins = _margins(margin_mm, score)
    try:
        space_mm, layout = _page_layout(score, chosen, margins, look, layout)
    except PageLayoutError as error:
        raise OSError(str(error)) from error
    return chosen, margins, space_mm, layout


def export_pdf(
    path: Path,
    score: Score,
    music_font: str,
    paper: str | Paper | None = None,
    margin_mm: float | None = None,
    look: Look = USUAL,
    annotations: tuple[Annotation, ...] = (),
    layout: Layout | None = None,
    annotation_right: float | None = None,
) -> int:
    r"""Write the score as a PDF of the given paper, A4 until one is chosen.

    A paper may be named — one of the keys :mod:`euterpes.ui.papers` knows — or given as a
    :class:`~euterpes.ui.papers.Paper` itself; ``fit`` prints A4, and ``None`` the sheet the
    file asks for (``\paper``) or A4. The margin, in millimetres, and the spacing of ``look``
    are those the page view shows; ``None`` for the file's own margins, else 20 mm. Returns
    the number of pages.

    Raises:
        OSError: If the file cannot be written.
    """
    supplied_layout = layout is not None
    magnified_alone = score.page_staff_size not in (None, score.staff_size)
    if magnified_alone and not supplied_layout and not annotations:  # words keep the page's size
        return export_book_pdf(path, [score], music_font, paper, margin_mm, look)
    chosen, margins, space_mm, layout = _set_up(score, paper, margin_mm, look, layout)
    writer = _writer(path, chosen, score.title)
    paper_width, paper_height_mm = chosen.size_mm()
    area = _area(chosen, _of_page(margins, 1))
    zoom = space_mm / 25.4 * PDF_DPI
    width = (paper_width - margins.left - margins.right) / space_mm
    right = annotation_right if annotation_right is not None else layout.width
    extent = _extent(layout, annotations, right)
    page_layout = (
        abs(layout.options_width - width) < 0.02
        and extent.left() >= 0
        and extent.right() <= layout.width + 0.02
    )
    if (supplied_layout or annotations) and not page_layout:
        zoom = min(zoom, area.width() / extent.width())
    page_height = (paper_height_mm - margins.top - margins.bottom) / space_mm
    if zoom < space_mm / 25.4 * PDF_DPI:
        page_height = area.height() / zoom
    sheets = _sheets(layout, page_height, min(0.0, extent.top()), margins.bottom / space_mm)
    dress = page_dress.current(score)
    painter = QPainter()
    if not painter.begin(writer):
        raise OSError(f"cannot write {path}")
    music = ScorePainter(music_font)
    left = (layout.width - width) / 2 if page_layout else extent.left()
    for index, sheet in enumerate(sheets):
        if index:
            writer.newPage()
        painter.save()
        corner = _area(chosen, _of_page(margins, dress.number_of(index))).topLeft()
        painter.translate(corner.x() - left * zoom, corner.y() - sheet.top * zoom)
        music.paint(painter, sheet.layout, zoom, PRINT, sheet.systems, header=sheet.header)
        for item in _marks_of_page(annotations, layout, *sheet.marks):
            annotation_painter.paint(painter, item, zoom, PRINT.ink, right=right)
        painter.restore()
        if not sheet.bare:
            _dress(painter, chosen, margins, dress, index, len(sheets))
    painter.end()
    return len(sheets)


@dataclass(frozen=True, slots=True)
class _Sheet:
    """One page of a score's PDF.

    Attributes:
        layout: What is painted: for words alone, the layout with them as its header.
        systems: Its lines of music.
        header: Whether the layout's header is painted.
        top: The layout y at the top of the page's music area.
        marks: From which layout y to which the annotations are its own.
        bare: Whether it carries no page number, header or footer.
    """

    layout: Layout
    systems: Sequence[System]
    header: bool
    top: float
    marks: tuple[float, float]
    bare: bool = False


def _sheets(
    layout: Layout, page_height: float, first_top: float, below: float = 0.0
) -> list[_Sheet]:
    """The pages of a score: those of words alone before the music, then its lines."""
    nowhere = (inf, inf)
    words = [
        _Sheet(replace(layout, header=leaf.items), (), True, 0.0, nowhere, leaf.bare)
        for leaf in layout.leaves
    ]
    if words and not layout.systems and not layout.header:  # a file of words, and all are set
        return words
    pages = page_breaks(layout, page_height, below=below)
    tops = [first_top, *(systems[0].page_top() for systems in pages[1:])]
    bounds = pairwise([-inf, *tops[1:], inf])
    return words + [
        _Sheet(layout, systems, number == 0, top, marks)
        for number, (systems, top, marks) in enumerate(zip(pages, tops, bounds, strict=True))
    ]


def _writer(path: Path, paper: Paper, title: str) -> QPdfWriter:
    """A PDF writer of the paper's sheets, drawn on edge to edge.

    The margins are kept by hand, as a two-sided book's differ from page to page.
    """
    writer = QPdfWriter(str(path))
    writer.setResolution(PDF_DPI)
    writer.setPageSize(paper.page_size())
    writer.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter)
    writer.setTitle(title or path.stem)
    writer.setCreator(APP_NAME)
    return writer


def _area(paper: Paper, margins: QMarginsF) -> QRectF:
    """The music's part of a sheet, in PDF pixels from its top left corner."""
    width, height = paper.size_mm()
    pixels = PDF_DPI / 25.4
    return QRectF(
        margins.left() * pixels,
        margins.top() * pixels,
        (width - margins.left() - margins.right()) * pixels,
        (height - margins.top() - margins.bottom()) * pixels,
    )


def _dress(
    painter: QPainter,
    paper: Paper,
    margins: Margins,
    dress: page_dress.PageDress,
    index: int,
    count: int,
    part_first: bool | None = None,
) -> None:
    """The page number, header and footer of a page, in its margins."""
    width, height = paper.size_mm()
    pixels = PDF_DPI / 25.4
    sheet = QRectF(0, 0, width * pixels, height * pixels)
    area = _area(paper, _of_page(margins, dress.number_of(index)))
    rim = max(margins.top, margins.bottom, margins.left, margins.right) * pixels
    page_dress.paint(
        painter, sheet, rim, dress, index, count, PDF_DPI / 72, PRINT.ink, area, part_first
    )


def _unscaled_words(score: Score, scale: float) -> Score:
    """The score with its page's words kept at the page's size, whatever its staves are."""
    if scale == 1.0:
        return score
    steps = -6.0 * log2(scale)
    words = tuple(
        replace(
            item,
            size=item.size + steps,
            indent=item.indent / scale,
            spread=item.spread / scale,
            box=item.box and _scaled_box(item.box, 1 / scale),
        )
        for item in score.paragraphs
    )
    return replace(score, paragraphs=words)


def _scaled_box(box: MarkupBox, by: float) -> MarkupBox:
    """A box with its lengths, counted in staff spaces, ``by`` times as long."""
    children = tuple(_scaled_box(child, by) for child in box.children)
    return replace(box, amount=box.amount * by, across=box.across * by, children=children)


def export_book_pdf(
    path: Path,
    scores: Sequence[Score],
    music_font: str,
    paper: str | Paper | None = None,
    margin_mm: float | None = None,
    look: Look = USUAL,
) -> int:
    r"""Write the scores of a file that holds several as one PDF, one after another.

    As LilyPond prints a file of several ``\score`` blocks: the book's title over the first,
    each score's piece over it, the words between them where they stand, a score begun on
    the page the one before ends on when there is room. All are set at the first score's
    staff size. Returns the number of pages.

    Raises:
        OSError: If the file cannot be written.
    """
    # The page's staff space is the largest score's: smaller ones (\magnifyStaff) are scaled down.
    size = max(score.page_staff_size or score.staff_size or 20.0 for score in scores)
    page = replace(scores[0], staff_size=size)
    chosen, margins, space_mm, first = _set_up(page, paper, margin_mm, look)
    scales = [(score.staff_size or 20.0) / size for score in scores]
    layouts = [
        first
        if index == 0 and scale == 1.0
        # a score's own staff space: lengths the file gives in mm stay as long on the page
        else _layout(
            _unscaled_words(score, scale), first.options_width / scale, look, space_mm * scale
        )
        for index, (score, scale) in enumerate(zip(scores, scales, strict=True))
    ]
    writer = _writer(path, chosen, scores[0].title)
    paper_width, paper_height_mm = chosen.size_mm()
    zoom = space_mm / 25.4 * PDF_DPI
    width = (paper_width - margins.left - margins.right) / space_mm
    height = (paper_height_mm - margins.top - margins.bottom) / space_mm
    pages = book_pages(layouts, height, scales=scales, below=margins.bottom / space_mm)
    dress = page_dress.current(scores[0])
    painter = QPainter()
    if not painter.begin(writer):
        raise OSError(f"cannot write {path}")
    music = ScorePainter(music_font)
    for number, placed in enumerate(pages, start=1):
        if number > 1:
            writer.newPage()
        corner = _area(chosen, _of_page(margins, dress.number_of(number - 1))).topLeft()
        for part in placed:
            layout, scale = layouts[part.score], scales[part.score]
            own_zoom = zoom * scale
            header = part.header
            if part.leaf is not None:  # a page of words: painted as a header with no music
                layout = replace(layout, header=layout.leaves[part.leaf].items)
                header = True
            painter.save()
            painter.translate(
                corner.x() - (layout.width - width / scale) / 2 * own_zoom,
                corner.y() - part.top * own_zoom,
            )
            music.paint(painter, layout, own_zoom, PRINT, part.systems, header=header)
            painter.restore()
        if (
            placed
            and placed[0].leaf is not None
            and layouts[placed[0].score].leaves[placed[0].leaf].bare
        ):
            continue
        own, part_first = _part_dress(scores, placed, dress)
        _dress(painter, chosen, margins, own, number - 1, len(pages), part_first)
    painter.end()
    return len(pages)


def _part_dress(
    scores: Sequence[Score], placed: Sequence[Placed], dress: page_dress.PageDress
) -> tuple[page_dress.PageDress, bool | None]:
    r"""The dress of a book page, and whether it opens a ``\bookpart``.

    A page takes the header and footer lines of the score it begins with, so those of a part's
    own ``\paper`` show on its pages; the numbering stays the book's. A page opens a part when the
    first score of a part (after the first) starts on it.
    """
    if not placed:
        return dress, None
    s = placed[0].score
    if scores[s].part == 0:
        return dress, None
    its = page_dress.current(scores[s])
    own = replace(dress, lines=its.lines, head=its.head)
    first = placed[0].header and (s == 0 or scores[s].part != scores[s - 1].part)
    return own, first


def _marks_of_page(
    annotations: tuple[Annotation, ...], layout: Layout, top: float, bottom: float
) -> list[Annotation]:
    """The marks of the page whose music runs from ``top`` to ``bottom``."""
    return [
        item for item in annotations if item.points and top <= height_on_page(item, layout) < bottom
    ]


def _extent(layout: Layout, annotations: tuple[Annotation, ...], right: float) -> QRectF:
    extent = QRectF(0, 0, layout.width, layout.height)
    for item in annotations:
        if item.points:
            rect = annotation_painter.bounds(item, 20.0, right)
            extent = extent.united(
                QRectF(rect.x() / 20, rect.y() / 20, rect.width() / 20, rect.height() / 20)
            )
    return extent


def export_svg(
    path: Path,
    score: Score,
    music_font: str,
    look: Look = USUAL,
    annotations: tuple[Annotation, ...] = (),
    layout: Layout | None = None,
    annotation_right: float | None = None,
) -> None:
    """Write the whole score as one SVG picture.

    Raises:
        OSError: If the file cannot be written.
    """
    layout = layout or _layout(score, PICTURE_WIDTH, look)
    right = annotation_right if annotation_right is not None else layout.width
    extent = _extent(layout, annotations, right)
    size = QSize(round(extent.width() * SVG_ZOOM), round(extent.height() * SVG_ZOOM))
    generator = QSvgGenerator()
    generator.setFileName(str(path))
    generator.setSize(size)
    generator.setViewBox(QRect(0, 0, size.width(), size.height()))
    generator.setTitle(score.title or path.stem)
    generator.setDescription(f"Engraved by {APP_NAME}")
    painter = QPainter()
    if not painter.begin(generator):
        raise OSError(f"cannot write {path}")
    painter.fillRect(QRectF(0, 0, size.width(), size.height()), PRINT.paper)
    painter.translate(-extent.left() * SVG_ZOOM, -extent.top() * SVG_ZOOM)
    ScorePainter(music_font, as_paths=True).paint(painter, layout, SVG_ZOOM, PRINT)
    for item in annotations:
        annotation_painter.paint(painter, item, SVG_ZOOM, PRINT.ink, right=right)
    painter.end()


@dataclass(frozen=True, slots=True)
class PictureKind:
    """A kind of picture file, as Qt names it, and how faithfully it is kept (-1: its own)."""

    name: str
    quality: int = -1


PNG = PictureKind("PNG")
JPEG_QUALITY = 92
"""How faithfully a JPEG keeps the picture, out of 100: high, as notation has sharp edges."""
JPEG = PictureKind("JPG", JPEG_QUALITY)


def export_png(
    path: Path,
    score: Score,
    music_font: str,
    zoom: float = 20.0,
    look: Look = USUAL,
    kind: PictureKind = PNG,
    annotations: tuple[Annotation, ...] = (),
    layout: Layout | None = None,
    annotation_right: float | None = None,
) -> QSize:
    """Write the whole score as one PNG picture, ``zoom`` pixels per staff space.

    ``kind`` chooses another kind of picture.

    Raises:
        OSError: If the file cannot be written.
    """
    layout = layout or _layout(score, PICTURE_WIDTH, look)
    right = annotation_right if annotation_right is not None else layout.width
    extent = _extent(layout, annotations, right)
    image = QImage(
        max(round(extent.width() * zoom), 1),
        max(round(extent.height() * zoom), 1),
        QImage.Format.Format_RGB32,
    )
    image.fill(PRINT.paper)
    painter = QPainter(image)
    painter.translate(-extent.left() * zoom, -extent.top() * zoom)
    ScorePainter(music_font).paint(painter, layout, zoom, PRINT)
    for item in annotations:
        annotation_painter.paint(painter, item, zoom, PRINT.ink, right=right)
    painter.end()
    if not image.save(str(path), kind.name, kind.quality):
        raise OSError(f"cannot write {path}")
    return image.size()


def export_jpg(
    path: Path,
    score: Score,
    music_font: str,
    zoom: float = 20.0,
    annotations: tuple[Annotation, ...] = (),
    layout: Layout | None = None,
    annotation_right: float | None = None,
) -> QSize:
    """Write the whole score as one JPEG picture, ``zoom`` pixels per staff space.

    Raises:
        OSError: If the file cannot be written.
    """
    return export_png(
        path,
        score,
        music_font,
        zoom,
        kind=JPEG,
        annotations=annotations,
        layout=layout,
        annotation_right=annotation_right,
    )


__all__ = ["Look", "export_jpg", "export_pdf", "export_png", "export_svg"]
