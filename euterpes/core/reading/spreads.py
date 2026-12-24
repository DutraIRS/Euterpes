"""Sheets with two pages side by side, as a booklet or a sheet printed "two up" shows them.

Each half is a page of its own: its music is read to its end before that of the other.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from euterpes.core.reading.page import Box, Page
from euterpes.core.reading.staves import find_staves, find_systems

_LEVEL = 0.1
"""How near the heights of two staves in one row are, in staff spaces."""


def one_by_one(sheets: Sequence[Page]) -> Sequence[Page]:
    """The pages of some sheets, one after another; the sheets themselves when each is a page.

    When one sheet shows two pages, so do the others of its size with nothing at the middle: the
    last may have an empty half.
    """
    halves = [_halves(sheet) for sheet in sheets]
    spread = {
        (round(sheet.width), round(sheet.height))
        for sheet, half in zip(sheets, halves, strict=True)
        if half and _are_pages(*half)
    }
    if not spread:
        return sheets
    pages: list[Page] = []
    for sheet, half in zip(sheets, halves, strict=True):
        pages += half if (round(sheet.width), round(sheet.height)) in spread and half else [sheet]
    return [replace(page, number=number) for number, page in enumerate(pages)]


def _halves(sheet: Page) -> tuple[Page, Page] | None:
    """The two halves of a sheet wider than it is high, None when something stands on both."""
    middle = sheet.width / 2
    inks = (each.box for kind in (sheet.strokes, sheet.words, sheet.glyphs) for each in kind)
    if sheet.width <= sheet.height or any(ink.left < middle < ink.right for ink in inks):
        return None
    return _part(sheet, 0.0, middle), _part(sheet, middle, middle)


def _part(sheet: Page, left: float, width: float) -> Page:
    """The upright strip of a sheet that begins at ``left``, as a page."""

    def is_on(box: Box) -> bool:
        return left <= box.middle_x < left + width

    def moved(box: Box) -> Box:
        return Box(box.left - left, box.top, box.right - left, box.bottom)

    return replace(
        sheet,
        width=width,
        glyphs=tuple(
            replace(g, box=moved(g.box), x=g.x - left) for g in sheet.glyphs if is_on(g.box)
        ),
        words=tuple(replace(w, box=moved(w.box)) for w in sheet.words if is_on(w.box)),
        strokes=tuple(
            replace(s, points=tuple((x - left, y) for x, y in s.points))
            for s in sheet.strokes
            if is_on(s.box)
        ),
    )


def _are_pages(left: Page, right: Page) -> bool:
    """Whether the halves of a sheet are two pages: lines of music stand side by side on them.

    No line of a page begins after its middle, so music on the right half alone tells it too.
    Short exercises, each with its final bar, may be set two in a row: they are of one page.
    """
    here, beside = find_staves(left), find_staves(right)
    if not here or not beside:
        return bool(beside)
    level = all(
        any(abs(one.top - other.top) <= _LEVEL * one.space for one in here) for other in beside
    )
    if level and all(
        system.boundaries and system.boundaries[-1].thick
        for half in (left, right)
        for system in find_systems(half)
    ):
        return False
    return here[0].top < beside[-1].bottom and beside[0].top < here[-1].bottom
