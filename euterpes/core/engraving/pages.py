"""Breaking a laid-out score into pages: whole lines of music, as many as fit on each."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from euterpes.core.engraving.layout import Layout, System


def page_breaks(
    layout: Layout, page_height: float, first_offset: float = 0.0
) -> list[list[System]]:
    r"""The systems of each page, for pages ``page_height`` staff spaces tall.

    A system never splits; a page holds at least one. The first page starts at the top of the
    layout, below the header; later pages start where their first system puts them, its
    Y-offset or just above it, and one the score asks to begin a page (``\pageBreak``) begins
    one.
    """
    pages: list[list[System]] = [[]]
    top = first_offset
    for system in layout.systems:
        if pages[-1] and (system.new_page or system.bottom - top > page_height):
            pages.append([])
            top = system.page_top()
        if len(pages) > 1 and system.later_page_items is not None:
            system = replace(system, items=system.later_page_items)
        pages[-1].append(system)
    return pages


SCORE_GAP = 4.0
"""The room between one score of a book and the next on a page, in staff spaces."""

PLACED_PADDING = 1.0
"""The least room above the words of a score whose first line has a Y-offset, in staff spaces."""


@dataclass(frozen=True, slots=True)
class Placed:
    """Part of one score of a book on one page.

    Attributes:
        score: Which score, counted from 0.
        systems: Its lines of music on the page.
        header: Whether its header (title, piece) is printed here: on the page it begins.
        top: The layout y that stands at the top of the page's music area.
    """

    score: int
    systems: tuple[System, ...]
    header: bool
    top: float


def book_pages(
    layouts: Sequence[Layout], page_height: float, gap: float = SCORE_GAP
) -> list[list[Placed]]:
    r"""The scores of a book on pages ``page_height`` staff spaces tall, one after another.

    A score begins on the page the one before it ends on, below it, when its header and
    first line fit there, and on a new page when not or when it asks (``\pageBreak`` before it
    or at its start, which marks its first line). Lines
    never split, and a page holds at least one.
    """
    pages: list[list[Placed]] = [[]]
    used = 0.0  # how far down the page the music goes
    for index, layout in enumerate(layouts):
        if not layout.systems:
            continue
        first = layout.systems[0]
        placed = first.page_top() if first.y_offset is not None else None
        top = 0.0 if placed is None else placed  # the layout y at the top of the page
        if pages[-1]:
            # Where its Y-offset puts it, as long as its words (the layout's 0) begin below
            # what the page holds: lower if not; else the gap below the score before.
            below = used + PLACED_PADDING
            used += gap
            top = -used if placed is None else min(placed, -below)
            if first.new_page or first.bottom - top > page_height:
                pages.append([])
                top = 0.0 if placed is None else placed
        systems: list[System] = []
        header = True
        for system in layout.systems:
            if systems and (system.new_page or system.bottom - top > page_height):
                pages[-1].append(Placed(index, tuple(systems), header, top))
                pages.append([])
                systems, header, top = [], False, system.page_top()
            if not header and system.later_page_items is not None:
                system = replace(system, items=system.later_page_items)
            systems.append(system)
        pages[-1].append(Placed(index, tuple(systems), header, top))
        used = systems[-1].bottom - top
    return [page for page in pages if page]


def page_top(systems: list[System], number: int) -> float:
    """The layout y a page starts at.

    0 for the first; for the others, where their first line puts it (:meth:`System.page_top`).
    """
    return 0.0 if number == 0 or not systems else systems[0].page_top()
