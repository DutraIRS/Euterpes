"""Writing the score as PDF, SVG, PNG or JPEG files, engraved by the program itself.

Files are always black on white, whatever the theme. PDF pages are sheets of the chosen
paper — one of the usual sizes or one of the user's own, as :mod:`euterpes.ui.papers`
keeps them, A4 until one is chosen — with the title on the first; lines of music never
split across pages, and later pages carry their number. SVG, PNG and JPEG hold the whole
score as one tall picture.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from PySide6.QtCore import QMarginsF, QRect, QRectF, QSize
from PySide6.QtGui import QImage, QPageLayout, QPainter, QPdfWriter
from PySide6.QtSvg import QSvgGenerator

from euterpes import APP_NAME
from euterpes.core.annotations import Annotation, height_on_page
from euterpes.core.engraving import Layout, LayoutOptions, Spacing, layout_score
from euterpes.core.engraving.pages import book_pages
from euterpes.core.model import Score
from euterpes.core.page_scale import PageLayoutError, fit_page_layout, staff_space_mm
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

PDF_DPI = 300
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
    """

    line_space: float = LINE_SPACE
    staff_space: float = STAFF_SPACE
    title_gaps: tuple[float, float] = (1.2, 0.6)
    seconds_at: Callable[[Fraction], float] | None = None
    page_scale: int = 100
    abbreviate_instrument_names: bool = False


USUAL = Look()
"""The spacing used unless another is chosen."""


def _layout(score: Score, width: float, look: Look) -> Layout:
    spacing = Spacing.ENGRAVED if look.seconds_at is None else Spacing.CONSTANT_SPEED
    options = LayoutOptions(
        width=width,
        spacing=spacing,
        system_distance=look.line_space,
        staff_distance=look.staff_space,
        abbreviate_instrument_names=look.abbreviate_instrument_names,
        title_gap=look.title_gaps[0],
        subtitle_gap=look.title_gaps[1],
        picture_ratio=picture_ratio,
        text_width=text_width,
    )
    return layout_score(score, options, look.seconds_at)


def _page_layout(
    score: Score, paper: Paper, margin_mm: float, look: Look, existing: Layout | None
) -> tuple[float, Layout]:
    width_mm, height_mm = paper.size_mm()

    def layout_at(scale: float) -> Layout:
        if existing is not None:
            return existing
        return _layout(score, max((width_mm - 2 * margin_mm) / scale, 20.0), look)

    return fit_page_layout(staff_space_mm(score, look.page_scale), height_mm, margin_mm, layout_at)


def _sheet(paper: str | Paper | None, score: Score) -> Paper:
    """The paper chosen; when none is, the one the file asks for, else A4."""
    chosen = by_key(paper) if isinstance(paper, str) else paper
    if chosen is None and score.paper_mm is not None:
        chosen = custom_paper(*score.paper_mm)
    if chosen is None or chosen is FIT:
        chosen = by_key("A4")
    assert chosen is not None
    return chosen


def export_pdf(
    path: Path,
    score: Score,
    music_font: str,
    paper: str | Paper | None = None,
    margin_mm: float = MARGIN_MM,
    look: Look = USUAL,
    annotations: tuple[Annotation, ...] = (),
    layout: Layout | None = None,
    annotation_right: float | None = None,
) -> int:
    r"""Write the score as a PDF of the given paper, A4 until one is chosen.

    A paper may be named — one of the keys :mod:`euterpes.ui.papers` knows — or given as a
    :class:`~euterpes.ui.papers.Paper` itself; ``fit`` prints A4, and ``None`` the sheet the
    file asks for (``\paper``) or A4. The margin, in millimetres, and the spacing of ``look``
    are those the page view shows. Returns the number of pages.

    Raises:
        OSError: If the file cannot be written.
    """
    chosen = _sheet(paper, score)
    supplied_layout = layout is not None
    try:
        space_mm, layout = _page_layout(score, chosen, margin_mm, look, layout)
    except PageLayoutError as error:
        raise OSError(str(error)) from error
    writer = QPdfWriter(str(path))
    writer.setResolution(PDF_DPI)
    writer.setPageSize(chosen.page_size())
    writer.setPageMargins(QMarginsF(*[margin_mm] * 4), QPageLayout.Unit.Millimeter)
    writer.setTitle(score.title or path.stem)
    writer.setCreator(APP_NAME)
    area = writer.pageLayout().paintRectPixels(PDF_DPI)
    paper_width, paper_height_mm = chosen.size_mm()
    zoom = space_mm / 25.4 * PDF_DPI
    width = (paper_width - 2 * margin_mm) / space_mm
    right = annotation_right if annotation_right is not None else layout.width
    extent = _extent(layout, annotations, right)
    page_layout = (
        abs(layout.options_width - width) < 0.02
        and extent.left() >= 0
        and extent.right() <= layout.width + 0.02
    )
    if (supplied_layout or annotations) and not page_layout:
        zoom = min(zoom, area.width() / extent.width())
    page_height = (paper_height_mm - 2 * margin_mm) / space_mm
    if zoom < space_mm / 25.4 * PDF_DPI:
        page_height = area.height() / zoom
    pages = page_breaks(layout, page_height)
    dress = page_dress.current(score)
    painter = QPainter()
    if not painter.begin(writer):
        raise OSError(f"cannot write {path}")
    music = ScorePainter(music_font)
    for number, systems in enumerate(pages, start=1):
        if number > 1:
            writer.newPage()
        top = min(0.0, extent.top()) if number == 1 else systems[0].page_top()
        painter.save()
        left = (layout.width - width) / 2 if page_layout else extent.left()
        painter.translate(-left * zoom, -top * zoom)
        music.paint(painter, layout, zoom, PRINT, systems, header=number == 1)
        next_top = pages[number][0].page_top() if number < len(pages) else float("inf")
        first = float("-inf") if number == 1 else top
        for item in _marks_of_page(annotations, layout, first, next_top):
            annotation_painter.paint(painter, item, zoom, PRINT.ink, right=right)
        painter.restore()
        # The page number, header and footer stand in the margins, outside the music's area.
        rim = margin_mm / 25.4 * PDF_DPI
        sheet = QRectF(-rim, -rim, area.width() + 2 * rim, area.height() + 2 * rim)
        page_dress.paint(
            painter, sheet, rim, dress, number - 1, len(pages), PDF_DPI / 72, PRINT.ink
        )
    painter.end()
    return len(pages)


def export_book_pdf(
    path: Path,
    scores: Sequence[Score],
    music_font: str,
    paper: str | Paper | None = None,
    margin_mm: float = MARGIN_MM,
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
    chosen = _sheet(paper, scores[0])
    try:
        space_mm, first = _page_layout(scores[0], chosen, margin_mm, look, None)
    except PageLayoutError as error:
        raise OSError(str(error)) from error
    layouts = [first, *(_layout(score, first.options_width, look) for score in scores[1:])]
    writer = QPdfWriter(str(path))
    writer.setResolution(PDF_DPI)
    writer.setPageSize(chosen.page_size())
    writer.setPageMargins(QMarginsF(*[margin_mm] * 4), QPageLayout.Unit.Millimeter)
    writer.setTitle(scores[0].title or path.stem)
    writer.setCreator(APP_NAME)
    area = writer.pageLayout().paintRectPixels(PDF_DPI)
    paper_width, paper_height_mm = chosen.size_mm()
    zoom = space_mm / 25.4 * PDF_DPI
    width = (paper_width - 2 * margin_mm) / space_mm
    pages = book_pages(layouts, (paper_height_mm - 2 * margin_mm) / space_mm)
    dress = page_dress.current(scores[0])
    painter = QPainter()
    if not painter.begin(writer):
        raise OSError(f"cannot write {path}")
    music = ScorePainter(music_font)
    for number, placed in enumerate(pages, start=1):
        if number > 1:
            writer.newPage()
        for part in placed:
            layout = layouts[part.score]
            painter.save()
            painter.translate(-(layout.width - width) / 2 * zoom, -part.top * zoom)
            music.paint(painter, layout, zoom, PRINT, part.systems, header=part.header)
            painter.restore()
        rim = margin_mm / 25.4 * PDF_DPI
        sheet = QRectF(-rim, -rim, area.width() + 2 * rim, area.height() + 2 * rim)
        page_dress.paint(
            painter, sheet, rim, dress, number - 1, len(pages), PDF_DPI / 72, PRINT.ink
        )
    painter.end()
    return len(pages)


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
