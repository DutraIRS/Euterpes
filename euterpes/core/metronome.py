"""The metronome: clicks for a score, a stand-alone pulse, and tap tempo."""

from __future__ import annotations

import math
from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from statistics import median

from euterpes.core.model import Score, TimeSignature
from euterpes.core.timing import Timeline, beat_unit, beats

LONGEST_COUNT_IN = 4
"""The most bars of clicks that come before the music."""


@dataclass(frozen=True, slots=True)
class Click:
    """One click of the metronome.

    Attributes:
        time: When it sounds, in performance seconds. Count-in clicks have negative times.
        accent: Whether it is the first beat of a bar.
        bar: The index of its bar in :attr:`Score.bars`. Count-in bars are -1, -2 and so on,
            counting back from the music. For a :class:`Pulse`, the bar counted from 0.
        beat: Its number within the bar, from 1.
        per_bar: How many clicks a whole bar of its metre has.
    """

    time: float
    accent: bool
    bar: int
    beat: int
    per_bar: int = 4


def clicks(score: Score, timeline: Timeline, count_in_bars: int = 0) -> tuple[Click, ...]:
    """The clicks of a whole performance, in time order.

    Every beat clicks each time it is played. A count-in adds whole bars before time 0 in the
    metre and tempo of the first full bar. With a pickup bar, the count-in leaves out the beats
    the pickup plays, so the count runs straight into the music: in 4/4 with a crotchet pickup,
    one bar of count-in clicks beats 1, 2 and 3, and the pickup is beat 4.

    Raises:
        ValueError: If ``count_in_bars`` is negative.
    """
    if count_in_bars < 0:
        raise ValueError(f"count_in_bars cannot be negative, got {count_in_bars}")
    found = [
        Click(time, beat.accent, beat.bar, beat.beat, beats_in(score.time_at(beat.position)))
        for beat in beats(score)
        for time in timeline.occurrences(beat.position)
    ]
    found.extend(_count_in(score, timeline, count_in_bars))
    return tuple(sorted(found, key=lambda click: click.time))


def beats_in(time: TimeSignature) -> int:
    """How many times the metronome clicks in a bar of this metre: twice in 6/8, thrice in 3/4."""
    return int(time.bar_length / beat_unit(time))


def _count_in(score: Score, timeline: Timeline, bars: int) -> list[Click]:
    """The clicks before the music, counting back from the first full bar."""
    first = next((bar for bar in score.bars if bar.number != 0), None)
    if first is None or bars == 0:
        return []
    time = score.time_at(first.start)
    unit = beat_unit(time)
    per_bar = beats_in(time)
    found = []
    for back in range(1, bars * per_bar + 1):
        position = first.start - back * unit
        if position < 0:
            beat = per_bar - (back - 1) % per_bar
            bar = -((back - 1) // per_bar) - 1
            found.append(Click(timeline.written_seconds(position), beat == 1, bar, beat, per_bar))
    return found


@dataclass(frozen=True, slots=True)
class Swing:
    """Where the pendulum of a metronome is, for drawing it.

    Attributes:
        beats: Clicks gone by since the first, with a fraction: 2.5 is half way between the
            third click and the fourth. The pendulum is at one end of its swing on every whole
            number and at the other end on the next.
        beat: The number within its bar of the last click, from 1.
        accent: Whether the last click began a bar.
        per_bar: How many clicks a whole bar has where the metronome is now.
    """

    beats: float
    beat: int
    accent: bool
    per_bar: int = 4


class Pendulum:
    """Swings in time with the clicks of a performance, whatever their spacing."""

    def __init__(self, clicks: Sequence[Click]) -> None:
        self._clicks = tuple(clicks)
        self._times = [click.time for click in self._clicks]

    def at(self, time: float) -> Swing | None:
        """The pendulum at a performance time, or None with fewer than two clicks.

        Before the first click and after the last, it keeps the pace of the nearest two.
        """
        if len(self._clicks) < 2:
            return None
        last = bisect_right(self._times, time) - 1
        index = min(max(last, 0), len(self._times) - 2)
        start, end = self._times[index], self._times[index + 1]
        fraction = (time - start) / (end - start) if end > start else 0.0
        click = self._clicks[max(last, 0)]
        return Swing(index + fraction, click.beat, click.accent, click.per_bar)


@dataclass(frozen=True, slots=True)
class Pulse:
    """The stand-alone metronome: an endless, regular stream of clicks.

    Time 0 is the first beat of bar 0.

    Attributes:
        per_minute: Beats per minute.
        beats_per_bar: How many beats make a bar. The first of each is accented.
    """

    per_minute: float
    beats_per_bar: int = 4

    def __post_init__(self) -> None:
        if not self.per_minute > 0:
            raise ValueError(f"the tempo must be positive, got {self.per_minute}")
        if self.beats_per_bar < 1:
            raise ValueError(f"a bar needs at least one beat, got {self.beats_per_bar}")

    @property
    def period(self) -> float:
        """Seconds between two clicks."""
        return 60.0 / self.per_minute

    def clicks_between(self, start: float, end: float) -> tuple[Click, ...]:
        """The clicks from ``start`` (included) to ``end`` (excluded).

        Windows that follow each other tile time exactly: no click is lost or doubled, because
        both windows decide their common border with the same calculation.
        """
        first, stop = math.ceil(start / self.period), math.ceil(end / self.period)
        return tuple(self._click(number) for number in range(first, stop))

    def swing_at(self, time: float) -> Swing:
        """The pendulum at a time, counted from the first click."""
        beats = time / self.period
        index = math.floor(beats) % self.beats_per_bar
        return Swing(beats, index + 1, index == 0, self.beats_per_bar)

    def _click(self, number: int) -> Click:
        """The click with this number, counted from 0 at time 0."""
        bar, index = divmod(number, self.beats_per_bar)
        return Click(number * self.period, index == 0, bar, index + 1, self.beats_per_bar)


MARKINGS = (
    (40, "Grave"),
    (60, "Largo"),
    (66, "Larghetto"),
    (76, "Adagio"),
    (108, "Andante"),
    (120, "Moderato"),
    (156, "Allegro"),
    (176, "Vivace"),
    (200, "Presto"),
)
"""Each Italian tempo word with the tempo it reaches up to (not included), in beats a minute."""


def marking(per_minute: float) -> str:
    """The Italian tempo word musicians use for a tempo, such as ``Andante``."""
    return next((name for limit, name in MARKINGS if per_minute < limit), "Prestissimo")


class TapTempo:
    """Finds a tempo from taps on a key or a button.

    The tempo is the median of the recent intervals, so one stray tap does not spoil it. A pause
    longer than ``pause`` seconds starts a new count.
    """

    def __init__(self, memory: int = 8, pause: float = 2.0) -> None:
        if memory < 2:
            raise ValueError(f"need at least two taps to find a tempo, got {memory}")
        self._memory = memory
        self._pause = pause
        self._taps: list[float] = []

    def tap(self, at: float) -> float | None:
        """Record a tap at a time in seconds and return the tempo, or None after one tap."""
        if self._taps and not 0 < at - self._taps[-1] <= self._pause:
            self._taps.clear()
        self._taps.append(at)
        del self._taps[: -self._memory]
        if len(self._taps) < 2:
            return None
        return 60.0 / median(later - earlier for earlier, later in pairwise(self._taps))
