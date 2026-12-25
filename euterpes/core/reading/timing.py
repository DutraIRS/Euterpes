"""A bar timed by its columns: every staff's notes at once, each with when it begins.

The ways to read the bar (:mod:`figures`) are timed one after another by the grid
(:mod:`grid`), and the one that leaves the least to trust is written as voices (:mod:`lanes`).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.reading.between import shared_out
from euterpes.core.reading.figures import Figure, Reading, readings
from euterpes.core.reading.grid import SHORT_BAR, Timed, timed
from euterpes.core.reading.lanes import Lane, Placed, deal, in_tuplets, written
from euterpes.core.reading.notes import Chord

Entries = list[tuple[int, Chord]]
"""Chords of a bar, each with its number in the system."""

SURE = 2.25
"""The most a reading may ask on trust for no unlikelier way of reading the bar to be tried."""
FLAGGED = 4.0
"""A bar whose best reading asks more than this on trust is flagged for the reader to look at."""
_FREE_BAR = 2.0
"""What it costs that a bar lasts longer than its metre."""


_BROKEN = 3.0
"""The most that such a bar may ask besides."""


@dataclass(frozen=True, slots=True)
class Bar:
    """A bar's voices, by staff, as its columns time them.

    Attributes:
        staves: The voices of each staff.
        length: How long the bar lasts.
        cost: How much the reading asks to be taken on trust.
    """

    staves: list[list[Lane]]
    length: Fraction
    cost: float


def is_whole_rest(chord: Chord) -> bool:
    """Whether the chord is a whole rest, which stands for a bar of any length."""
    return chord.rest is not None and chord.value == 0


def rests_through(staff: Entries) -> frozenset[int]:
    """The numbers of the rests of a staff that stand for a bar: a whole rest, or one alone.

    In a bar of four half notes the rest of the bar is a double whole one.
    """
    return frozenset(
        number
        for number, chord in staff
        if is_whole_rest(chord)
        or (len(staff) == 1 and chord.rest is not None and chord.value < 0 and chord.dots == 0)
    )


def _best(
    ways: Sequence[Reading], measure: Fraction, space: float, early: float, most: float
) -> tuple[float, Reading, Timed] | None:
    """The reading that asks least to be taken on trust, with its times and what it asks.

    ``early`` is what it costs that the bar ends before ``measure``. One that asks ``most`` or
    more is not looked for.
    """
    best: tuple[float, Reading, Timed] | None = None
    for reading in ways:
        if best is not None and reading.last and best[0] <= SURE:
            break
        if reading.doubt >= most:
            continue
        found = timed(reading.chords, measure, space, most - reading.doubt, early)
        if found is not None:
            most = found.cost + reading.doubt
            best = (most, reading, found)
    return best


def _longer(
    reading: Reading, measure: Fraction, space: float
) -> tuple[float, Reading, Timed] | None:
    """The bar as written when it lasts longer than its metre, as a cadenza's bar does.

    Taken only when its voices then run on from one note to the next with hardly a break.
    """
    whole = sum((chord.length for chord in reading.chords), Fraction(0))
    if whole <= measure:
        return None
    found = timed(reading.chords, whole, space)
    if found is None or found.end <= measure or found.cost - SHORT_BAR > _BROKEN:
        return None
    return _FREE_BAR + max(0.0, found.cost - SHORT_BAR), reading, found


def _homes(chords: Sequence[Chord]) -> dict[int, int]:
    """The staff of each beam's voice: a beam that joins two staves keeps to that it begins on."""
    homes: dict[int, int] = {-1: -1}
    for chord in sorted(chords, key=lambda chord: chord.x):
        homes.setdefault(chord.group, chord.staff)
    del homes[-1]
    return homes


def timed_bar(
    staves: Sequence[Entries],
    figures: Sequence[Figure],
    sizes: frozenset[int],
    measure: Fraction,
    space: float,
    *,
    early: float = SHORT_BAR,
    most: float = math.inf,
    as_shown: bool = False,
) -> Bar | None:
    """The bar's voices by the columns its notes stand in; None when no reading fits.

    ``early`` is what it costs that the bar ends before ``measure``, as one cut by a repeat may.
    A reading that asks ``most`` or more on trust is of no use, and is not looked for.
    ``sizes`` are the tuplets numbered so far in the piece. A rest of the whole bar takes no
    part in the columns, for it stands in the bar's middle. With ``as_shown`` a whole rest with
    notes on its staff, in a bar that is longer, may last a whole note and no more.
    """
    through = frozenset(n for staff in staves for n in rests_through(staff))
    figured = figures, sizes, measure, space
    bar = _timed_bar(staves, through, figured, early, most)
    if not as_shown or measure <= 1 or not through:
        return bar
    alone = through & {staff[0][0] for staff in staves if len(staff) == 1}
    among = sorted(through - alone)
    kept = [alone, *(alone | {number} for number in among if len(among) > 1)]
    ways = [_timed_bar(staves, rests, figured, early, most) for rests in kept]
    return min((way for way in (*ways, bar) if way is not None), key=lambda b: b.cost, default=None)


def _read(
    chords: Sequence[Chord],
    figured: tuple[Sequence[Figure], frozenset[int], Fraction, float],
    early: float,
    most: float,
) -> tuple[float, Reading, Timed] | None:
    """What the chords of a bar are read as, with their times and what it asks to be believed."""
    figures, sizes, measure, space = figured
    ways = readings(chords, figures, sizes, space, measure)
    best = _best(ways, measure, space, early, most)
    if most > _FREE_BAR and (best is None or best[0] > _FREE_BAR):
        longer = _longer(ways[0], measure, space)
        if longer is not None and (best is None or longer[0] < best[0]):
            best = longer
    if most > SURE and (best is None or best[0] > SURE):
        shared = shared_out(chords, ways, measure, space)
        if shared is not None and (best is None or shared[0] < best[0]):
            best = shared
    return best


def _timed_bar(
    staves: Sequence[Entries],
    through: frozenset[int],
    figured: tuple[Sequence[Figure], frozenset[int], Fraction, float],
    early: float,
    most: float,
) -> Bar | None:
    """The bar's voices when the rests ``through`` it take no part in its columns."""
    entries = [each for staff in staves for each in staff if each[0] not in through]
    best = _read([chord for _, chord in entries], figured, early, most) if entries else None
    if best is None or best[0] >= most:
        return None
    cost, reading, found = best
    groups = in_tuplets(reading.groups, reading.chords, found.onsets)
    group_of: dict[int, list[int]] = {}
    for g in sorted(range(len(groups)), key=lambda g: len(groups[g].members)):
        for k in groups[g].members:
            group_of.setdefault(k, []).append(g)
    placed = [
        Placed(number, chord, onset, *group_of.get(k, [])[:2])
        for k, ((number, _), chord, onset) in enumerate(
            zip(entries, reading.chords, found.onsets, strict=True)
        )
    ]
    voices: list[list[list[Placed]]] = []
    homes = _homes(reading.chords)
    for index, staff in enumerate(staves):
        voices.append(deal([p for p in placed if homes.get(p.chord.group, p.chord.staff) == index]))
        voices[-1] += [[Placed(n, c, Fraction(0))] for n, c in staff if n in through]
    lanes = written(voices, groups, found.end)
    for lane in (lane for staff in lanes for lane in staff):
        lane.whole = any(number in through for number, _ in lane.entries)
    return Bar(lanes, found.end, cost)
