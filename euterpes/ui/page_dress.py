"""What a sheet carries besides the music: its page number, a running header and a footer.

The same words are drawn on the screen's sheets and on the pages of a PDF, in their margins.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter

from euterpes import settings
from euterpes.core.engraving.primitives import magnified
from euterpes.core.lilypond.markup_reader import TEXT_POINTS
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
_MIDDLE_LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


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
    staff_points: float = 20.0
    """The staff size the file's own footer is measured by, in points."""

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

    def footer_lines(self, index: int, part_first: bool | None = None) -> list[FooterLine]:
        r"""The lines of the file's own footer a page prints.

        ``part_first`` says whether the page begins a ``\bookpart``; None for the first page
        only, as in a file of no parts.
        """
        part_first = index == 0 if part_first is None else part_first
        return [
            line
            for line in self.lines
            if (index == 0 or not line.first_only) and (part_first or not line.part_first)
        ]

    def texts(
        self, index: int, count: int, part_first: bool | None = None
    ) -> list[tuple[str, str, str]]:
        """What a page carries: (edge, side, words).

        The edge is ``top`` or ``bottom``, or ``footer`` for the lines of the file's own
        footer, set one under another.
        """
        found: list[tuple[str, str, str]] = []
        if self.header and index > 0:
            found.append(("top", "left", self._words(self.header, index, count)))
        if self.lines:
            found += [
                ("footer", line.side, line.text) for line in self.footer_lines(index, part_first)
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
        staff_points=score.staff_size or 20.0,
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
    part_first: bool | None = None,
) -> None:
    """Draw a page's words in the margins of ``sheet``, ``margin`` pixels deep.

    ``scale`` is the pixels in a printed point: 1 for a page at 72 dpi. ``area``, the
    music's part of the sheet, gives margins of their own depth on each side instead.
    """
    items = dress.texts(index, count, part_first)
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
    _footer(painter, dress.footer_lines(index, part_first), dress, inner, sheet.bottom(), scale)
    for edge, side, words in items:
        if edge == "footer":
            continue
        band = (
            QRectF(inner.left(), sheet.top(), inner.width(), above)
            if edge == "top"
            else QRectF(inner.left(), sheet.bottom() - below, inner.width(), below)
        )
        painter.drawText(band, _ALIGN[side] | Qt.AlignmentFlag.AlignVCenter, words)
    painter.restore()


def _footer(
    painter: QPainter,
    lines: list[FooterLine],
    dress: PageDress,
    inner: QRectF,
    bottom: float,
    scale: float,
) -> None:
    """The file's own footer lines, one under another, the last a half line above ``bottom``.

    Each is set at LilyPond's text size for the file's staff, a step at a time smaller or
    larger as it asks, indented and spread to its width as it asks, in its staff spaces.
    """
    if not lines:
        return
    space = dress.staff_points / 4 * scale  # a staff space, in pixels
    fonts = []
    for line in lines:
        font = QFont(TEXT_FAMILY)
        # LilyPond's text size is that of a 20-point staff, and grows with the staff.
        points = TEXT_POINTS * dress.staff_points / 20 * magnified(line.size)
        font.setPixelSize(max(round(points * scale), 6))
        fonts.append(font)
    rows = [QFontMetricsF(font).lineSpacing() for font in fonts]
    y = bottom - sum(rows) - rows[-1] / 2
    for line, font, row in zip(lines, fonts, rows, strict=True):
        painter.setFont(font)
        left = inner.left() + line.indent * space
        if line.spread > 0 and len(words := line.text.split()) > 1:
            metrics = QFontMetricsF(font)
            widths = [metrics.horizontalAdvance(word) for word in words]
            gap = (line.spread * space - sum(widths)) / (len(words) - 1)
            gap = max(gap, metrics.horizontalAdvance(" "))
            x = left
            for word, width in zip(words, widths, strict=True):
                painter.drawText(QRectF(x, y, width + 1, row), _MIDDLE_LEFT, word)
                x += width + gap
        else:
            box = QRectF(left, y, inner.right() - left, row)
            painter.drawText(box, _ALIGN[line.side] | Qt.AlignmentFlag.AlignVCenter, line.text)
        y += row
