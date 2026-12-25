"""What an edition prints beside the music to be played: incipits, ranges of voices, and ossias.

An edition of old music may show, before the first system, how each part begins in its source: a
short staff with the old clef and a note or two, the incipit. And before the clef of each voice
it may show the lowest and the highest note the voice sings, two heads and a line between them.
Over a line of music it may show another way to play a bar or two, on a short staff of their own.
None of these is a line of the music, so they are taken off the page before it is read.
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


_LINE = 0.4
"""How far a line reaches over what it is drawn to, in millimetres."""
_SMALLER = 0.9
"""How large an ossia's staff is at most, of the other's, when nothing else tells it."""
_BESIDE = 12.0
"""How far an ossia stands from the staff it is for at most, in that staff's spaces."""


def without_prefaces(page: Page) -> Page:
    """The page without its incipits, its voices' ranges and its ossias."""
    systems = find_systems(page)
    away = [_around(staff) for staff in _incipits(page, systems)]
    away += _ossias(page, systems)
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


def _ossias(page: Page, systems: Sequence[System]) -> list[Box]:
    """The space of each staff that stands over or under a part of a longer one, up to half way."""
    staves = [(staff, system) for system in systems for staff in system.staves]
    found = []
    for staff, mine in staves:
        near = [
            other
            for other, its in staves
            if _is_beside(staff, other)
            and _is_of_bars(staff, other, its)
            and (staff.space < _SMALLER * other.space or _is_within(staff, mine, other))
        ]
        if near:
            around = _around(staff)
            over = [(staff.top - other.bottom) / 2 for other in near if other.top < staff.top]
            under = [(other.top - staff.bottom) / 2 for other in near if other.top > staff.top]
            top = max([around.top, *(staff.top - half for half in over)])
            bottom = min([around.bottom, *(staff.bottom + half for half in under)])
            found.append(Box(around.left, top, around.right, bottom))
            found += [box for other in near for box in _bars_between(page, staff, other)]
    return found


def _bars_between(page: Page, staff: Staff, other: Staff) -> list[Box]:
    """The bar lines that join two staves: the parts of them that stand between the two."""
    top, bottom = min(staff.bottom, other.bottom), max(staff.top, other.top)
    return [
        stroke.box
        for stroke in page.strokes
        if stroke.box.width <= 2 * _LINE
        and abs(stroke.box.top - top) <= _LINE
        and abs(stroke.box.bottom - bottom) <= _LINE
    ]


def _is_of_bars(staff: Staff, other: Staff, its: System) -> bool:
    """Whether a staff is over some whole bars of another: it begins and ends at its bar lines.

    A shorter line of the music itself, as a first one set in, has its bar lines elsewhere.
    """
    lines = [other.left, *((line.left + line.right) / 2 for line in its.boundaries), other.right]
    return all(
        any(abs(end - line) <= other.space for line in lines) for end in (staff.left, staff.right)
    )


def _is_within(staff: Staff, mine: System, other: Staff) -> bool:
    """Whether a staff joined to no other begins past the start of another and ends before it."""
    past = staff.left - other.left, other.right - staff.right
    return len(mine.staves) == 1 and past[0] > 4 * other.space and past[1] > 2 * other.space


def _is_beside(staff: Staff, other: Staff) -> bool:
    """Whether a staff is near another and as long as a part of it, which it may show otherwise."""
    gap = max(other.top - staff.bottom, staff.top - other.bottom)
    if not 0 < gap <= _BESIDE * other.space:
        return False
    if not other.left - 1 < staff.left < staff.right < other.right + 1:
        return False
    begins = staff.left > other.left + 4 * other.space
    return begins or staff.right < other.right - 2 * other.space


def _old_clef(page: Page, staff: Staff) -> bool:
    around = _around(staff)
    return any(names.is_old_clef(glyph.name) and glyph.box.within(around) for glyph in page.glyphs)


def _ranges(page: Page, staff: Staff) -> list[Box]:
    """The space before a staff's opening clef, where note heads stand in it."""
    around = _around(staff)
    mine = [glyph for glyph in page.glyphs if glyph.box.within(around)]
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


def _in_one(box: Box, away: Sequence[Box]) -> bool:
    return any(box.within(outer) for outer in away)
