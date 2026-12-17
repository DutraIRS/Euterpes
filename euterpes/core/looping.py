"""Looping bars: a region of the page, the seconds it takes, and a tempo that speeds up.

A loop is chosen as written positions (exact fractions of a whole note), so it survives edits
that do not touch it. The :class:`~euterpes.core.timing.Timeline` turns it into seconds for the
transport. Playing a loop slowly at first and faster on each pass is a pure function of the
pass number.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.model import Bar
from euterpes.core.timing import Timeline

MIN_PERCENT = 25
"""The slowest tempo a loop starts at, in per cent of the written tempo."""

MAX_PERCENT = 100
"""The tempo a ramp stops at."""


@dataclass(frozen=True, slots=True)
class LoopRegion:
    """The stretch of the page that is repeated.

    Attributes:
        start: The written position where it begins.
        end: The written position where it stops, after ``start``.
    """

    start: Fraction
    end: Fraction

    def __post_init__(self) -> None:
        """Check that the region is not empty."""
        if self.end <= self.start:
            raise ValueError(f"not a loop region: {self.start} to {self.end}")


@dataclass(frozen=True, slots=True)
class Ramp:
    """Start a loop slowly and play each pass faster, up to the written tempo.

    Attributes:
        start: The tempo of the first pass, in per cent of the written tempo.
        step: How many per cent faster each pass is.
    """

    start: int
    step: int


def bars_region(bars: Sequence[Bar], first: int, last: int) -> LoopRegion | None:
    """The region from the start of the bar numbered ``first`` to the end of bar ``last``.

    The two numbers may come in either order. None if either bar does not exist.
    """
    low, high = sorted((first, last))
    begin = next((bar for bar in bars if bar.number == low), None)
    finish = next((bar for bar in reversed(bars) if bar.number == high), None)
    if begin is None or finish is None or finish.end <= begin.start:
        return None
    return LoopRegion(begin.start, finish.end)


def loop_seconds(timeline: Timeline, region: LoopRegion) -> tuple[float, float] | None:
    """The performance times where a region starts and stops, the first time it is played.

    None if the region is never played.
    """
    sections = timeline.sections_playing(region.start)
    if not sections:
        return None
    return (
        timeline.seconds_in(sections[0], region.start),
        timeline.seconds_in(sections[0], region.end),
    )


def ramp_rate(ramp: Ramp | None, lap: int) -> float:
    """The speed of a pass: 1.0 is the written tempo. Without a ramp every pass is at full speed.

    Args:
        ramp: How the loop speeds up, or None.
        lap: The pass, counted from 0.
    """
    if ramp is None:
        return 1.0
    percent = ramp.start + ramp.step * max(lap, 0)
    return min(max(percent, MIN_PERCENT), MAX_PERCENT) / 100
