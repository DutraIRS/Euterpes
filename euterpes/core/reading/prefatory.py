"""What an edition prints before its music begins: incipits and the ranges of the voices.

An edition of old music may show, before the first system, how each part begins in its source: a
short staff with the old clef and a note or two, the incipit. And before the clef of each voice
it may show the lowest and the highest note the voice sings, two heads and a line between them.
Neither is played, so both are taken off the page before its music is read.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from euterpes.core.reading import names
from euterpes.core.reading.page import Box, Page
from euterpes.core.reading.staves import Staff, System, find_systems

_LEVEL = 0.2
"""How far up or down two staves on one level stand from each other at most, in points."""
_OPENING = 8.0
"""How far from the start of its staff an opening clef stands at most, in staff spaces."""
_OVER = 4.0
"""How far over or under its staff what belongs to an incipit stands, in staff spaces."""


def without_prefaces(page: Page) -> Page:
    """The page without its incipits and its voices' ranges."""
    systems = find_systems(page)
    away = [_around(staff) for staff in _incipits(page, systems)]
    away += [box for system in systems for staff in system.staves for box in _ranges(page, staff)]
    if not away:
        return page
    return replace(
        page,
        glyphs=tuple(glyph for glyph in page.glyphs if not _in_one(glyph.box, away)),
        strokes=tuple(stroke for stroke in page.strokes if not _in_one(stroke.box, away)),
    )


def _incipits(page: Page, systems: Sequence[System]) -> list[Staff]:
    """The staves that stand before another on its level and are not music to be played.

    Their clef is one of the old signs, or they stand each alone before staves that are joined.
    """
    found = []
    for system in systems:
        for staff in system.staves:
            after = [
                other
                for other in systems
                for beside in other.staves
                if abs(beside.top - staff.top) <= _LEVEL and beside.left >= staff.right
            ]
            alone = len(system.staves) == 1 and any(len(other.staves) > 1 for other in after)
            if after and (alone or _old_clef(page, staff)):
                found.append(staff)
    return found


def _old_clef(page: Page, staff: Staff) -> bool:
    around = _around(staff)
    return any(
        names.is_old_clef(glyph.name) and _inside(glyph.box, around) for glyph in page.glyphs
    )


def _ranges(page: Page, staff: Staff) -> list[Box]:
    """The space before a staff's opening clef, where note heads stand in it."""
    around = _around(staff)
    mine = [glyph for glyph in page.glyphs if _inside(glyph.box, around)]
    clefs = [glyph.box.left for glyph in mine if names.clef(glyph.name) is not None]
    if not clefs or min(clefs) > staff.left + _OPENING * staff.space:
        return []
    first = min(clefs)
    heads = [glyph for glyph in mine if names.head(glyph.name) is not None]
    if not any(glyph.box.right <= first for glyph in heads):
        return []
    return [Box(staff.left + 0.1 * staff.space, around.top, first, around.bottom)]


def _around(staff: Staff) -> Box:
    over = _OVER * staff.space
    edge = 0.5 * staff.space
    return Box(staff.left - edge, staff.top - over, staff.right + edge, staff.bottom + over)


def _inside(box: Box, outer: Box) -> bool:
    return (
        outer.left <= box.left
        and box.right <= outer.right
        and outer.top <= box.top
        and box.bottom <= outer.bottom
    )


def _in_one(box: Box, away: Sequence[Box]) -> bool:
    return any(_inside(box, outer) for outer in away)
