"""A bar timed by one staff whose notes fill it: the other staves' notes between its columns.

Where a rhythm has no figure (two notes against three, in a piece that has left off printing
it), the notes' values do not add up, but the page still aligns them. Notes of a staff that
stand in the columns of the staff that fills the bar begin with them, and those between two
such columns share the time between them in proportion to their values.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import pairwise

from euterpes.core.reading.figures import Group, Reading
from euterpes.core.reading.grid import Timed, agree
from euterpes.core.reading.notes import Chord

_COLUMN = 2.1
"""Spaces: how far apart two notes that begin together may stand."""
_ORDER = 0.3
_MOST_PARTS = 12
"""The largest number a tuplet's ratio may hold."""
_ASKS = 1.5
"""What such a reading asks to be taken on trust."""
_NEW_RATIO = 0.1
_UNEVEN = 0.3
_BETWEEN = 0.05
_SLOWED = 0.8


@dataclass
class _Shared:
    """The chords as far as they are timed, with the tuplets found between the columns."""

    chords: list[Chord]
    onsets: dict[int, Fraction]
    groups: list[Group]
    between: int = 0
    """How many notes stand in no column of the staff that leads."""


def shared_out(
    chords: Sequence[Chord], ways: Sequence[Reading], measure: Fraction, space: float
) -> tuple[float, Reading, Timed] | None:
    """The bar's times by the columns of one staff that fills it; None when none tells them.

    ``chords`` are as printed, ``ways`` the readings in which a staff may fill the bar.
    """
    staves = sorted({chord.staff for chord in chords})
    if len(staves) < 2:
        return None
    lines = {staff: _line(chords, staff, space) for staff in staves}
    best: tuple[float, Reading, Timed] | None = None
    for reading in ways:
        for lead in staves:
            line = lines[lead]
            if line is None or _lasting(reading, line) != measure:
                continue
            found = _around(chords, reading, lines, lead, measure, space)
            if found is None:
                continue
            doubt = _ASKS + _NEW_RATIO * len(_ratios(found.groups))
            doubt += _UNEVEN * _uneven(found) + _BETWEEN * found.between
            doubt += _SLOWED * any(top > below for below, top in _ratios(found.groups))
            if best is None or doubt < best[0]:
                onsets = tuple(found.onsets[k] for k in range(len(chords)))
                made = Reading(tuple(found.chords), tuple(found.groups), doubt)
                best = (doubt, made, Timed(onsets, measure, 0.0))
    return best


def _lasting(reading: Reading, line: Sequence[int]) -> Fraction:
    return sum((reading.chords[k].length for k in line), Fraction(0))


def _ratios(groups: Sequence[Group]) -> set[tuple[int, int]]:
    return {group.ratio for group in groups if not group.printed}


def _uneven(found: _Shared) -> int:
    """How often a longer step in time is given no more room than a shorter one beside it."""
    columns: dict[Fraction, float] = {}
    for k, onset in found.onsets.items():
        x = found.chords[k].x
        columns[onset] = min(columns.get(onset, x), x)
    steps = [
        (after - before, columns[after] - columns[before])
        for before, after in pairwise(sorted(columns))
    ]
    return sum(
        1
        for one, two in pairwise(steps)
        if one[0] != two[0] and max(one, two)[1] < 1.1 * min(one, two)[1]
    )


def _line(chords: Sequence[Chord], staff: int, space: float) -> list[int] | None:
    """A staff's chords from the left; None when two of them stand in one column."""
    line = sorted((k for k, c in enumerate(chords) if c.staff == staff), key=lambda k: chords[k].x)
    for one, two in pairwise(line):
        if chords[two].x - chords[one].x <= _ORDER * space:
            return None
    return line


def _around(
    chords: Sequence[Chord],
    reading: Reading,
    lines: dict[int, list[int] | None],
    lead: int,
    measure: Fraction,
    space: float,
) -> _Shared | None:
    """The other staves timed by the staff that leads; None when a staff does not fit it."""
    line = lines[lead]
    assert line is not None
    mine = set(line)
    kept = [
        replace(group, members=tuple(k for k in group.members if k in mine))
        for group in reading.groups
    ]
    found = _Shared(list(chords), {}, [group for group in kept if group.members])
    now = Fraction(0)
    for k in line:
        found.chords[k] = reading.chords[k]
        found.onsets[k] = now
        now += reading.chords[k].length
    columns = [(chords[k].x, found.onsets[k]) for k in line]
    for staff, other in lines.items():
        if staff == lead:
            continue
        if other is None or not _fitted(found, other, columns, measure, space):
            return None
    placed = [(chord, found.onsets[k]) for k, chord in enumerate(found.chords)]
    return found if agree(placed, space) else None


def _fitted(
    found: _Shared,
    line: Sequence[int],
    columns: Sequence[tuple[float, Fraction]],
    measure: Fraction,
    space: float,
) -> bool:
    """Time one staff's chords by the columns; whether each stretch is a tuplet that may be."""
    marks: list[tuple[int, Fraction]] = []
    for place, k in enumerate(line):
        away, time = min((abs(x - found.chords[k].x), time) for x, time in columns)
        if place == 0 or (away <= _COLUMN / 2 * space and time > marks[-1][1]):
            marks.append((place, time if place else Fraction(0)))
    marks.append((len(line), measure))
    for (first, start), (after, end) in pairwise(marks):
        some = line[first:after]
        found.between += len(some) - 1
        written = sum((found.chords[k].written for k in some), Fraction(0))
        part = (end - start) / written
        if max(part.numerator, part.denominator) > _MOST_PARTS or not Fraction(1, 2) < part < 2:
            return False
        ratio = (part.denominator, part.numerator)
        now = start
        for k in some:
            found.chords[k] = replace(found.chords[k], ratio=ratio if part != 1 else None)
            found.onsets[k] = now
            now += found.chords[k].written * part
        if part != 1:
            found.groups.append(Group(tuple(some), ratio, False))
    return True
