"""What a sheet carries besides the music: its page number, a running header and a footer.

The same words are drawn on the screen's sheets and on the pages of a PDF, in their margins.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter

from euterpes import settings
from euterpes.core.engraving.margin_lines import ROW, set_lines, with_number
from euterpes.core.model import FooterLine, Score
from euterpes.ui.score_painter import PRINT, TEXT_FAMILY, ScorePainter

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
_MIDDLE = Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextDontClip
"""How a band places words: it must not cut them, as a printer's line can be taller."""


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
        head: The file's own header (``oddHeaderMarkup``), set in place of ``header``.
    """

    where: str
    start: int
    on_first: bool
    header: str
    footer: str
    title: str
    composer: str
    lines: tuple[FooterLine, ...] = ()
    head: tuple[FooterLine, ...] = ()
    staff_points: float = 20.0
    """The staff size the file's own footer is measured by, in points."""
    laid_out: bool = False
    """Whether the file places its own lines of music: its header and footer then stand at
    its paper margins, as LilyPond sets them."""
    drop: float = 0.0
    """How far the header lowers the page number, in the file's staff spaces."""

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

    def footer_lines(
        self, index: int, part_first: bool | None = None, last: bool = False
    ) -> list[FooterLine]:
        r"""The lines of the file's own footer a page prints.

        ``part_first`` says whether the page begins a ``\bookpart``; None for the first page
        only, as in a file of no parts. ``last`` says whether it is the last page.
        """
        return self._shown(self.lines, index, part_first, last)

    def head_lines(
        self, index: int, part_first: bool | None = None, last: bool = False
    ) -> list[FooterLine]:
        """The lines of the file's own header a page prints; see :meth:`footer_lines`."""
        return self._shown(self.head, index, part_first, last)

    @staticmethod
    def _shown(
        lines: Sequence[FooterLine], index: int, part_first: bool | None, last: bool
    ) -> list[FooterLine]:
        part_first = index == 0 if part_first is None else part_first

        def shown(line: FooterLine) -> bool:
            if (line.first_only and index > 0) or (line.last_only and not last):
                return False
            if line.part_first:  # ``\on-first-page-of-part``, or ``\unless`` of it
                return part_first is not line.later_only
            return index > 0 or not line.later_only

        return [line for line in lines if shown(line)]

    def texts(
        self, index: int, count: int, part_first: bool | None = None
    ) -> list[tuple[str, str, str]]:
        """What a page carries: (edge, side, words).

        The edge is ``top`` or ``bottom``, or ``head`` and ``footer`` for the lines of the
        file's own header and footer, set one under another.
        """
        found: list[tuple[str, str, str]] = []
        last = index == count - 1
        if self.head:
            found += [
                ("head", line.side, line.text) for line in self.head_lines(index, part_first, last)
            ]
        elif self.header and index > 0:
            found.append(("top", "left", self._words(self.header, index, count)))
        if self.lines:
            found += [
                ("footer", line.side, line.text)
                for line in self.footer_lines(index, part_first, last)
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
        head=score.head,
        staff_points=score.page_staff_size or score.staff_size or 20.0,
        laid_out=score.places_lines,
        drop=score.page_number_drop,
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
    laid_out = dress.laid_out and area is not None
    last = index == count - 1
    own = {
        "top": dress.head_lines(index, part_first, last),
        "bottom": dress.footer_lines(index, part_first, last),
    }
    drop = 0.0
    for edge, side, words in items:
        if edge in ("head", "footer"):
            continue
        if words.isdigit() and (own[edge] or laid_out):  # the page's number, level with its words
            drop = dress.drop if edge == "top" and not own[edge] else 0.0
            own[edge] = with_number(own[edge], words, side)
            continue
        band = (
            QRectF(inner.left(), sheet.top(), inner.width(), above)
            if edge == "top"
            else QRectF(inner.left(), sheet.bottom() - below, inner.width(), below)
        )
        painter.drawText(band, _ALIGN[side] | _MIDDLE, words)
    space = dress.staff_points / 4 * scale  # a staff space, in pixels
    heights = {
        "top": sheet.top() + (above if laid_out else above / 2) + drop * space,
        "bottom": sheet.bottom() - (below if laid_out else ROW / 2 * space),
    }
    for edge, lines in own.items():
        _set(painter, lines, inner, edge, heights[edge], space, ink)
    painter.restore()


def _set(
    painter: QPainter,
    lines: Sequence[FooterLine],
    inner: QRectF,
    edge: str,
    height: float,
    space: float,
    ink: QColor,
) -> None:
    """Draw a header that hangs from a height, or a footer that stands on one, as LilyPond does."""
    if not lines:
        return
    found = set_lines(lines, 0.0, inner.width() / space)
    first = found.rise if edge == "top" else -found.foot - lines[0].raised
    words = ScorePainter("")
    painter.translate(inner.left(), height + first * space)
    for text in found.texts:
        words.primitive(painter, text, space, replace(PRINT, ink=ink))
    painter.translate(-inner.left(), -height - first * space)
