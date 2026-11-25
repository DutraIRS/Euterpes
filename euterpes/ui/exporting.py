"""Writing the score as PDF, SVG, PNG or JPEG files, engraved by the program itself.

Files are always black on white, whatever the theme. PDF pages are sheets of the chosen
paper — one of the usual sizes or one of the user's own, as :mod:`euterpes.ui.papers`
keeps them, A4 until one is chosen — with the title on the first; lines of music never
split across pages, and later pages carry their number. SVG, PNG and JPEG hold the whole
score as one tall picture.
"""

from __future__ import annotations

from collections.abc import Callable
from fractions import Fraction
from pathlib import Path

from PySide6.QtCore import QMarginsF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QFont, QImage, QPageLayout, QPainter, QPdfWriter
from PySide6.QtSvg import QSvgGenerator

from euterpes import APP_NAME
from euterpes.core.engraving import Layout, LayoutOptions, Spacing, layout_score
from euterpes.core.model import Score
from euterpes.ui.papers import FIT, STAFF_SPACE_MM, Paper, by_key
from euterpes.ui.score_painter import (
    PRINT,
    TEXT_FAMILY,
    ScorePainter,
    page_breaks,
    picture_ratio,
    text_width,
)

PDF_DPI = 300
MARGIN_MM = 20.0
"""The blank rim of a printed page, unless another is chosen."""
LINE_SPACE = 8.0
"""The free room between two lines of music, in staff spaces, unless another is chosen."""
STAFF_SPACE = 7.0
"""The free room between two staves of a line, in staff spaces, unless another is chosen."""
PICTURE_WIDTH = 120.0
"""The width of a line of music in SVG and PNG pictures, in staff spaces."""

SVG_ZOOM = 10.0
"""Units per staff space in an SVG picture."""


def _layout(
    score: Score,
    width: float,
    constant_speed: bool,
    seconds_at: Callable[[Fraction], float] | None,
    line_space: float = LINE_SPACE,
    staff_space: float = STAFF_SPACE,
    title_gaps: tuple[float, float] = (1.2, 0.6),
) -> Layout:
    spacing = Spacing.CONSTANT_SPEED if constant_speed else Spacing.ENGRAVED
    options = LayoutOptions(
        width=width,
        spacing=spacing,
        system_distance=line_space,
        staff_distance=staff_space,
        title_gap=title_gaps[0],
        subtitle_gap=title_gaps[1],
        picture_ratio=picture_ratio,
        text_width=text_width,
    )
    return layout_score(score, options, seconds_at)


def export_pdf(
    path: Path,
    score: Score,
    music_font: str,
    constant_speed: bool = False,
    seconds_at: Callable[[Fraction], float] | None = None,
    paper: str | Paper | None = None,
    margin_mm: float = MARGIN_MM,
    line_space: float = LINE_SPACE,
    staff_space: float = STAFF_SPACE,
    title_gaps: tuple[float, float] = (1.2, 0.6),
) -> int:
    """Write the score as a PDF of the given paper, A4 until one is chosen.

    A paper may be named — one of the keys :mod:`euterpes.ui.papers` knows — or given as a
    :class:`~euterpes.ui.papers.Paper` itself; ``fit`` and ``None`` print A4. The margin, in
    millimetres, and the room between lines and between staves, in staff spaces, are those
    the page view shows. Returns the number of pages.

    Raises:
        OSError: If the file cannot be written.
    """
    chosen = by_key(paper) if isinstance(paper, str) else paper
    if chosen is None or chosen is FIT:
        chosen = by_key("A4")
    writer = QPdfWriter(str(path))
    writer.setResolution(PDF_DPI)
    writer.setPageSize(chosen.page_size())
    writer.setPageMargins(QMarginsF(*[margin_mm] * 4), QPageLayout.Unit.Millimeter)
    writer.setTitle(score.title or path.stem)
    writer.setCreator(APP_NAME)
    area = writer.pageLayout().paintRectPixels(PDF_DPI)
    zoom = STAFF_SPACE_MM / 25.4 * PDF_DPI
    width = area.width() / zoom - 6.0
    layout = _layout(score, width, constant_speed, seconds_at, line_space, staff_space, title_gaps)
    zoom = min(zoom, area.width() / layout.width)
    page_height = area.height() / zoom - 4.0
    pages = page_breaks(layout, page_height)
    painter = QPainter()
    if not painter.begin(writer):
        raise OSError(f"cannot write {path}")
    music = ScorePainter(music_font)
    for number, systems in enumerate(pages, start=1):
        if number > 1:
            writer.newPage()
        top = 0.0 if number == 1 else systems[0].top - 1.0
        painter.save()
        painter.translate(0, -top * zoom)
        music.paint(painter, layout, zoom, PRINT, systems, header=number == 1)
        painter.restore()
        if number > 1:
            _page_number(painter, number, area.width(), area.height())
    painter.end()
    return len(pages)


def _page_number(painter: QPainter, number: int, width: float, height: float) -> None:
    font = QFont(TEXT_FAMILY)
    font.setPixelSize(round(PDF_DPI * 9 / 72))
    painter.setFont(font)
    painter.setPen(PRINT.ink)
    painter.drawText(
        QRectF(0, height - font.pixelSize() * 1.5, width, font.pixelSize() * 1.5),
        Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
        str(number),
    )


def export_svg(
    path: Path,
    score: Score,
    music_font: str,
    constant_speed: bool = False,
    seconds_at: Callable[[Fraction], float] | None = None,
) -> None:
    """Write the whole score as one SVG picture.

    Raises:
        OSError: If the file cannot be written.
    """
    layout = _layout(score, PICTURE_WIDTH, constant_speed, seconds_at)
    size = QSize(round(layout.width * SVG_ZOOM), round(layout.height * SVG_ZOOM))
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
    ScorePainter(music_font).paint(painter, layout, SVG_ZOOM, PRINT)
    painter.end()


def export_png(
    path: Path,
    score: Score,
    music_font: str,
    zoom: float = 20.0,
    constant_speed: bool = False,
    seconds_at: Callable[[Fraction], float] | None = None,
    picture_format: str = "PNG",
    quality: int = -1,
) -> QSize:
    """Write the whole score as one PNG picture, ``zoom`` pixels per staff space.

    ``picture_format`` and ``quality`` choose another kind of picture, as Qt names them.

    Raises:
        OSError: If the file cannot be written.
    """
    layout = _layout(score, PICTURE_WIDTH, constant_speed, seconds_at)
    image = QImage(
        max(round(layout.width * zoom), 1),
        max(round(layout.height * zoom), 1),
        QImage.Format.Format_RGB32,
    )
    image.fill(PRINT.paper)
    painter = QPainter(image)
    ScorePainter(music_font).paint(painter, layout, zoom, PRINT)
    painter.end()
    if not image.save(str(path), picture_format, quality):
        raise OSError(f"cannot write {path}")
    return image.size()


JPEG_QUALITY = 92
"""How faithfully a JPEG keeps the picture, out of 100: high, as notation has sharp edges."""


def export_jpg(path: Path, score: Score, music_font: str, zoom: float = 20.0) -> QSize:
    """Write the whole score as one JPEG picture, ``zoom`` pixels per staff space.

    Raises:
        OSError: If the file cannot be written.
    """
    return export_png(path, score, music_font, zoom, picture_format="JPG", quality=JPEG_QUALITY)


__all__ = ["export_jpg", "export_pdf", "export_png", "export_svg"]
