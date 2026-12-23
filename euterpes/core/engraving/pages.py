"""Breaking a laid-out score into pages: whole lines of music, as many as fit on each."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from euterpes.core.engraving.layout import Layout, System


def page_breaks(
    layout: Layout, page_height: float, first_offset: float = 0.0, below: float = 0.0
) -> list[list[System]]:
    r"""The systems of each page, for pages ``page_height`` staff spaces tall.

    A system never splits; a page holds at least one. The first page starts at the top of the
    layout, where the header stands and from which the first system's Y-offset is measured;
    later pages start where their first system puts them, its Y-offset above its ink or just
    above it, and one the score asks to begin a page (``\pageBreak``) begins one. One that the
    score keeps on its page (``\autoBreaksOff``) may reach into the margin ``below``.
    """
    pages: list[list[System]] = [[]]
    top = first_offset
    for system in layout.systems:
        if pages[-1] and _begins_page(system, top, page_height, below):
            pages.append([])
            top = system.page_top()
        pages[-1].append(system)
    return pages


def _begins_page(system: System, top: float, room: float, below: float) -> bool:
    """Whether a line begins a page: it is asked to, or does not fit on the one before."""
    return system.new_page or system.bottom - top > room + (below if system.stays else 0.0)


SCORE_GAP = 4.0
"""The room between one score of a book and the next on a page, in staff spaces."""

PLACED_PADDING = 1.0
"""The least room above the words of a score whose first line has a Y-offset, in staff spaces."""


@dataclass(frozen=True, slots=True)
class Placed:
    """Part of one score of a book on one page.

    Attributes:
        score: Which score, counted from 0.
        systems: Its lines of music on the page, where the page stands them: a score begun
            under another has its lines moved from where its layout stands them, so that its
            first line keeps its Y-offset while its words follow the score before.
        header: Whether its header (title, piece) is printed here: on the page it begins.
        top: The layout y that stands at the top of the page's music area.
        leaf: Which of the layout's pages of words alone this is, or None for music.
    """

    score: int
    systems: tuple[System, ...]
    header: bool
    top: float
    leaf: int | None = None


def book_pages(
    layouts: Sequence[Layout],
    page_height: float,
    gap: float = SCORE_GAP,
    scales: Sequence[float] = (),
    below: float = 0.0,
) -> list[list[Placed]]:
    r"""The scores of a book on pages ``page_height`` staff spaces tall, one after another.

    A score begins on the page the one before it ends on, below it, when its header and
    first line fit there, and on a new page when not or when it asks (``\pageBreak`` before it
    or at its start, which marks its first line). Lines never split, and a page holds at
    least one. One that its score keeps on its page (``\autoBreaksOff``) may reach into the
    margin ``below``.

    A first line with a Y-offset stands at it, below the top of the page, as LilyPond stands
    it, whatever else the page holds: the words before it keep their place under the score
    before, and the lines are moved from where their layout stands them to its offset.
    """
    pages: list[list[Placed]] = [[]]
    used = 0.0  # how far down the page the music goes
    for index, layout in enumerate(layouts):
        if not layout.systems:
            continue
        if layout.leaves:  # each on a page of its own, and the music starts a fresh one
            pages[-1:] = [pages[-1]] if pages[-1] else []
            pages += [[Placed(index, (), False, 0.0, leaf)] for leaf in range(len(layout.leaves))]
            pages.append([])
            used = 0.0
        # A score set smaller (\magnifyStaff) counts in its own staff spaces.
        scale = scales[index] if scales else 1.0
        room = page_height / scale
        first = layout.systems[0]
        offset = first.y_offset
        top = 0.0  # the layout y at the top of the page: the words begin there
        shift = 0.0  # how far the lines move from where the layout stands them
        if pages[-1]:
            # The words begin below what the page holds: the gap below the score before, or
            # just below it when the first line is placed, which goes back to its offset.
            below = used / scale + (PLACED_PADDING if offset is not None else gap)
            top = -below
            if offset is not None:
                shift = -below
            if first.new_page or first.bottom + shift - top > room:
                pages.append([])
                top, shift = 0.0, 0.0
        systems: list[System] = []
        header = True
        for drawn in layout.systems:
            system = drawn.moved(0.0, shift) if shift else drawn
            if systems and _begins_page(system, top, room, below / scale):
                pages[-1].append(Placed(index, tuple(systems), header, top))
                pages.append([])
                systems, header, top = [], False, system.page_top()
            systems.append(system)
        pages[-1].append(Placed(index, tuple(systems), header, top))
        used = (systems[-1].bottom - top) * scale
    return [page for page in pages if page]


def page_top(systems: list[System], number: int) -> float:
    """The layout y a page starts at.

    0 for the first; for the others, where their first line puts it (:meth:`System.page_top`).
    """
    return 0.0 if number == 0 or not systems else systems[0].page_top()
