"""Bars whose notes ring on over the bar line, as editions of old music print them.

Such a page draws its bar lines between the staves only, not through them, so that a note may
last over one with no tie. Each staff is one voice whose notes follow one another: what the
last note of a bar has left is the first of the next bar's time. Where a note of every staff
rings on, LilyPond draws no bar line at all: the metre then tells where it is.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import pairwise

from euterpes.core.reading.lanes import Gap, Lane
from euterpes.core.reading.notes import Chord
from euterpes.core.reading.timing import Entries, is_whole_rest

_APART = 0.8
"""How far apart, in staff spaces, two notes of one voice begin at least."""


@dataclass(frozen=True, slots=True)
class Overrun:
    """The voice of each staff in a bar, and how long its last note goes on after the bar."""

    lanes: tuple[Lane, ...]
    left_over: tuple[Fraction, ...]


def overrun(
    staves: Sequence[Entries], held: Sequence[Fraction], measure: Fraction, space: float
) -> Overrun | None:
    """The bar with its notes one after another on every staff; None when they do not fill it.

    ``held`` is how much of the bar goes to the last note of the bar before, by staff.
    """
    lanes: list[Lane] = []
    left_over: list[Fraction] = []
    for entries, before in zip(staves, held, strict=True):
        after = _left_over([chord for _, chord in entries], before, measure, space)
        if after is None:
            return None
        blank = [Gap(measure)] if not entries and not before else []
        whole = len(entries) == 1 and is_whole_rest(entries[0][1])
        lanes.append(Lane(list(entries), [*([] for _ in entries), blank], whole))
        left_over.append(after)
    return Overrun(tuple(lanes), tuple(left_over))


def missing_lines(
    staves: Sequence[Entries], held: Sequence[Fraction], measure: Fraction, space: float
) -> tuple[list[float], list[Fraction]]:
    """Where the bar lines are that a stretch of music does not show, and what is left after it.

    The stretch runs from one bar line to the next. There are none when it is one bar, or not so
    many whole bars on every staff. ``held`` is how much of it goes to the notes before.
    """
    nothing = [Fraction(0) for _ in staves]
    onsets: list[tuple[Fraction, float]] = []
    ends: list[Fraction] = []
    for entries, before in zip(staves, held, strict=True):
        time = before
        for _, chord in entries:
            onsets.append((time, chord.x))
            time += chord.length
        ends.append(time)
    count = max((int(onset / measure) for onset, _ in onsets), default=0) + 1
    if any(
        _left_over([c for _, c in entries], before, count * measure, space) is None
        for entries, before in zip(staves, held, strict=True)
    ):
        return [], nothing
    lines: list[float] = []
    for number in range(1, count):
        before_it = max((x for onset, x in onsets if onset < number * measure), default=0.0)
        after_it = min((x for onset, x in onsets if onset >= number * measure), default=0.0)
        if after_it <= before_it:
            return [], nothing
        lines.append((before_it + after_it) / 2)
    return lines, [max(end - count * measure, Fraction(0)) for end in ends]


def _left_over(
    chords: Sequence[Chord], before: Fraction, measure: Fraction, space: float
) -> Fraction | None:
    """How long the last of these notes goes on after the bar; None when they are no such bar."""
    if not chords:
        return max(before - measure, Fraction(0))
    if len(chords) == 1 and is_whole_rest(chords[0]) and not before:
        return Fraction(0)
    if any(two.x - one.x < _APART * space for one, two in pairwise(chords)):
        return None
    end = before + sum((chord.length for chord in chords), Fraction(0))
    if end - chords[-1].length >= measure or end < measure:
        return None
    return end - measure
