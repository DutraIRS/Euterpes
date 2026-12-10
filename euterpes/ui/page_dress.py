"""What a sheet carries besides the music: its page number, a running header and a footer.

The same words are drawn on the screen's sheets and on the pages of a PDF, in their margins.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter

from euterpes import settings
from euterpes.core.model import FooterLine, Score

TEXT_FAMILY = "Georgia"
POINTS = 9
"""The size of the words, in points of a printed page."""

OFF = "off"
POSITIONS = ("off", "top-right", "top-center", "bottom-center", "bottom-right")
"""Where the page number stands: the corners and middles of a sheet's margins."""

_ALIGN = {
    "left": Qt.AlignmentFlag.AlignLeft,
    "center": Qt.AlignmentFlag.AlignHCenter,
    "right": Qt.AlignmentFlag.AlignRight,
}


@dataclass(frozen=True, slots=True)
class PageDress:
    """The choices for page numbers, the header and the footer, with the score's own words.

    Attributes:
        where: One of :data:`POSITIONS`.
        start: The number of the first page.
        on_first: Whether the first page is numbered too (it has the title).
        header: The running header, from the second page on; ``{title}``, ``{composer}``,
            ``{page}`` and ``{pages}`` stand for the score's words and the page.
        footer: The footer of every page, with the same words.
        title: The score's title.
        composer: The score's composer.
        lines: The file's own footer (``oddFooterMarkup``), line by line, set in place of
            ``footer``.
    """

    where: str
    start: int
    on_first: bool
    header: str
    footer: str
    title: str
    composer: str
    lines: tuple[FooterLine, ...] = ()

    def number_of(self, index: int) -> int:
        """The number printed on a page, from its index (0 for the first)."""
        return self.start + index

    def _words(self, text: str, index: int, count: int) -> str:
        return (
            text.replace("{title}", self.title)
            .replace("{composer}", self.composer)
            .replace("{pages}", str(count))
            .replace("{page}", str(self.number_of(index)))
        )

    def texts(self, index: int, count: int) -> list[tuple[str, str, str]]:
        """What a page carries: (edge, side, words).

        The edge is ``top`` or ``bottom``, or ``footer`` for the lines of the file's own
        footer, set one under another.
        """
        found: list[tuple[str, str, str]] = []
        if self.header and index > 0:
            found.append(("top", "left", self._words(self.header, index, count)))
        if self.lines:
            found += [
                ("footer", line.side, line.text)
                for line in self.lines
                if index == 0 or not line.first_only
            ]
        elif self.footer:
            found.append(("bottom", "left", self._words(self.footer, index, count)))
        if self.where != OFF and (index > 0 or self.on_first):
            edge, _, side = self.where.partition("-")
            if side == "outer":  # right on odd pages, left on even ones, as a book is bound
                side = "right" if self.number_of(index) % 2 else "left"
            found.append((edge, side, str(self.number_of(index))))
        return found


def current(score: Score) -> PageDress:
    r"""The dress the settings ask for, with the title and composer of a score.

    A file that numbers its pages itself (``first-page-number``, ``print-first-page-number``
    in ``\paper``), as an edition's pages are numbered, is numbered so.
    """
    start = score.first_page
    on_first = score.first_page_numbered
    where = score.page_number_place
    return PageDress(
        where=str(settings.get(settings.PAGE_NUMBERS)) if where is None else where,
        start=int(settings.get(settings.PAGE_NUMBER_START)) if start is None else start,
        on_first=bool(settings.get(settings.PAGE_NUMBER_ON_FIRST))
        if on_first is None
        else on_first,
        header=str(settings.get(settings.PAGE_HEADER)),
        footer=str(settings.get(settings.PAGE_FOOTER)),
        title=score.title,
        composer=score.header_field("composer"),
        lines=score.footer,
    )


def paint(
    painter: QPainter,
    sheet: QRectF,
    margin: float,
    dress: PageDress,
    index: int,
    count: int,
    scale: float,
    ink: QColor,
    area: QRectF | None = None,
) -> None:
    """Draw a page's words in the margins of ``sheet``, ``margin`` pixels deep.

    ``scale`` is the pixels in a printed point: 1 for a page at 72 dpi. ``area``, the
    music's part of the sheet, gives margins of their own depth on each side instead.
    """
    items = dress.texts(index, count)
    if not items or margin <= 0:
        return
    painter.save()
    font = QFont(TEXT_FAMILY)
    font.setPixelSize(max(round(POINTS * scale), 6))
    painter.setFont(font)
    painter.setPen(ink)
    inner = sheet.adjusted(margin, 0, -margin, 0)
    above = below = margin
    if area is not None:
        inner = QRectF(area.left(), sheet.top(), area.width(), sheet.height())
        above, below = area.top() - sheet.top(), sheet.bottom() - area.bottom()
    row = painter.fontMetrics().lineSpacing()
    # The file's own footer lines, one under another, the last a half line above the edge.
    y = sheet.bottom() - row * (sum(1 for item in items if item[0] == "footer") + 0.5)
    for edge, side, words in items:
        if edge == "footer":
            line = QRectF(inner.left(), y, inner.width(), row)
            painter.drawText(line, _ALIGN[side] | Qt.AlignmentFlag.AlignVCenter, words)
            y += row
            continue
        band = (
            QRectF(inner.left(), sheet.top(), inner.width(), above)
            if edge == "top"
            else QRectF(inner.left(), sheet.bottom() - below, inner.width(), below)
        )
        painter.drawText(band, _ALIGN[side] | Qt.AlignmentFlag.AlignVCenter, words)
    painter.restore()
