"""Scores made from another: one staff of it, or its staves with nothing written on them yet."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction

from euterpes.core.bars import build_bars
from euterpes.core.duration import Duration
from euterpes.core.model import Bar, Event, EventKind, Score, Staff, TimeChange, Voice


def extract_part(score: Score, staff_number: int) -> Score:
    """One staff of ``score``, as a complete score of its own, renumbered to staff 0.

    Everything about the piece as a whole (its time signatures, tempo marks, bars and play
    order) is kept; the other staves and any group bracing them are dropped.

    Raises:
        ValueError: If no staff of this number is in the score.
    """
    staves = (candidate for candidate in score.staves if candidate.number == staff_number)
    staff = next(staves, None)
    if staff is None:
        raise ValueError(f"no staff numbered {staff_number}")
    return replace(score, staves=(replace(staff, number=0),), groups=())


def rests_like(score: Score, bars: int) -> Score:
    """A new score for the players of ``score``: its staves, with a rest in every bar.

    The staves keep their names, instruments, braces and the clef they begin with; the key and
    the time are those the piece begins with. Its words, tempo and page are not copied: the new
    score is another piece.

    Args:
        score: The score to take after.
        bars: How many bars the new one has.
    """
    time = score.times[0].time
    times = (TimeChange(Fraction(0), time),)
    empty = build_bars(times, bars * time.bar_length)
    return Score(
        staves=tuple(_rested(staff, empty) for staff in score.staves),
        groups=score.groups,
        times=times,
        bars=empty,
        numeric_time=score.numeric_time,
    )


def _rested(staff: Staff, bars: tuple[Bar, ...]) -> Staff:
    """A staff with a rest in every bar, shown on every line although it has no note."""
    first = staff.number * len(bars)
    rests = tuple(
        Event(first + bar.index, EventKind.MEASURE_REST, bar.start, bar.length, Duration(0))
        for bar in bars
    )
    return replace(
        staff,
        voices=(Voice(0, rests),),
        clefs=(replace(staff.clefs[0], forced=False),),
        keys=staff.keys[:1],
        sounding_changes=(),
        unlined=(),
        remove_empty=False,
        remove_first=False,
    )
