"""Breaking a laid-out score into pages: whole lines of music, as many as fit on each."""

from __future__ import annotations

from dataclasses import replace

from euterpes.core.engraving.layout import Layout, System


def page_breaks(
    layout: Layout, page_height: float, first_offset: float = 0.0
) -> list[list[System]]:
    r"""The systems of each page, for pages ``page_height`` staff spaces tall.

    A system never splits; a page holds at least one. The first page starts at the top of the
    layout, below the header; later pages start just above their first system, and one the
    score asks to begin a page (``\pageBreak``) begins one.
    """
    pages: list[list[System]] = [[]]
    top = first_offset
    for system in layout.systems:
        if pages[-1] and (system.new_page or system.bottom - top > page_height):
            pages.append([])
            top = system.top - 1.0
        if len(pages) > 1 and system.later_page_items is not None:
            system = replace(system, items=system.later_page_items)
        pages[-1].append(system)
    return pages


def page_top(systems: list[System], number: int) -> float:
    """The layout y a page starts at: 0 for the first, just above its first line for the others."""
    return 0.0 if number == 0 or not systems else systems[0].top - 1.0
