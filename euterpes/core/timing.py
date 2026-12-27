"""Written time, performance time, and the beats of the bars.

A score is *written* once: a repeated passage appears on the page one time, and positions are
exact fractions of a whole note. A *performance* plays the sections of
:attr:`~euterpes.core.model.Score.play_order` one after the other, at the tempo of the marks, so
its time is seconds from the start of playing. :class:`Timeline` maps one to the other.

The tempo follows the rule LilyPond's MIDI output uses: playing walks the sections in order with
a running tempo, and a numeric tempo mark takes effect when the walk reaches it, also after a
jump back for a repeat. Words such as *rit.* bend it (:mod:`~euterpes.core.tempo_words`).
A fermata holds the time under its note or rest: the music there runs
slower, for every staff. Seconds are computed exactly and become floats only at the edge.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import pairwise

from euterpes.core.bars import gone_by
from euterpes.core.model import DEFAULT_TEMPO, Bar, Score, Section, TempoMark, TimeSignature
from euterpes.core.tempo_words import Bend, bends

_SECONDS_PER_MINUTE = 60

FERMATAS = {
    "veryshortfermata": Fraction(5, 4),
    "shortfermata": Fraction(3, 2),
    "fermata": Fraction(2),
    "longfermata": Fraction(5, 2),
    "verylongfermata": Fraction(3),
}
"""How many times its written length each fermata holds a note or rest."""

CAESURA_PAUSE = Fraction(1, 4)
r"""How much time a ``\caesura`` adds after its note or rest, in whole notes of silence."""

type _Holds = Sequence[tuple[Fraction, Fraction, Fraction]]
"""The held stretches of the page: from, to, and how many times as long they last."""


@dataclass(frozen=True, slots=True)
class Location:
    """A moment of the performance, as a place on the page.

    Attributes:
        position: The written position heard at that moment.
        section: The index into the play order of the section being played.
    """

    position: Fraction
    section: int


@dataclass(frozen=True, slots=True)
class Beat:
    """One metronome beat of the written music.

    Attributes:
        position: Where it falls, in whole notes from the start of the piece.
        bar: The index of its bar in :attr:`Score.bars`.
        beat: Its number within the bar, from 1.
        accent: Whether it is the first beat of a full bar.
    """

    position: Fraction
    bar: int
    beat: int
    accent: bool


@dataclass(frozen=True, slots=True)
class _Pass:
    """A stretch of one section, played at one tempo.

    Attributes:
        section: The index of the section in the play order.
        start: The written position where the stretch begins.
        end: The written position where it stops.
        seconds: The performance time at ``start``.
        rate: Seconds per whole note.
    """

    section: int
    start: Fraction
    end: Fraction
    seconds: Fraction
    rate: Fraction

    @property
    def end_seconds(self) -> Fraction:
        """The performance time at ``end``."""
        return self.seconds + (self.end - self.start) * self.rate

    def at(self, position: Fraction) -> Fraction:
        """The performance time of a written position, extended beyond the stretch if need be."""
        return self.seconds + (position - self.start) * self.rate


class Timeline:
    """The map between written positions and seconds of a performance at the written tempo.

    A slower or faster practice tempo is not part of it: the transport applies that as a rate.
    """

    def __init__(self, score: Score) -> None:
        sections = score.play_order
        if not sections and score.length:
            sections = (Section(Fraction(0), score.length),)
        self._sections = sections
        changes = _tempo_changes(score.tempos)
        passes, starts = _walk(sections, changes, _holds(score), bends(score))
        self._passes = passes
        self._in_section: list[list[_Pass]] = [[] for _ in starts]
        for item in passes:
            self._in_section[item.section].append(item)
        self._pass_seconds = [item.seconds for item in passes]
        self._section_seconds = starts
        self._total = passes[-1].end_seconds if passes else Fraction(0)
        self._written = _WrittenClock(passes)
        # The staves of a large score ask for the same few times over and over.
        self._found: dict[tuple[int, Fraction], float] = {}

    @property
    def duration(self) -> float:
        """The length of the whole performance, in seconds."""
        return float(self._total)

    def tempo_changes(self) -> tuple[tuple[float, float], ...]:
        """Each change of speed of the performance, held notes included.

        Returns:
            The seconds at which it happens and the crotchets per minute from there on.
        """
        found: list[tuple[float, float]] = []
        for item in self._passes:
            speed = float(4 * _SECONDS_PER_MINUTE / item.rate)
            if not found or found[-1][1] != speed:
                found.append((float(item.seconds), speed))
        return tuple(found)

    def sections_playing(self, position: Fraction) -> tuple[int, ...]:
        """The indices of the sections that play a written position, in play order.

        A position at the border of two sections belongs to the section that starts there.
        """
        return tuple(
            index
            for index, section in enumerate(self._sections)
            if section.start <= position < section.end
        )

    def seconds_in(self, section: int, position: Fraction) -> float:
        """The performance time of a written position while a given section plays.

        Positions outside the section are extended at its tempo, so a note tied beyond the end
        of a section still gets an end time.

        Raises:
            IndexError: If there is no such section.
        """
        found = self._found.get((section, position))
        if found is None:
            found = float(self._exact_seconds_in(section, position))
            self._found[section, position] = found
        return found

    def seconds(self, position: Fraction, occurrence: int = 0) -> float:
        """The performance time of a written position the n-th time it is played.

        The very end of the piece is the end of the last section.

        Raises:
            ValueError: If the position is never played, or not that many times.
        """
        times = self.occurrences(position)
        if not 0 <= occurrence < len(times):
            raise ValueError(f"position {position} is not played {occurrence + 1} time(s)")
        return times[occurrence]

    def occurrences(self, position: Fraction) -> tuple[float, ...]:
        """Every performance time of a written position, in order. Empty if never played."""
        times = [
            self._exact_seconds_in(index, position) for index in self.sections_playing(position)
        ]
        if self._sections and position == self._sections[-1].end:
            times.append(self._total)
        return tuple(float(time) for time in times)

    def passage(self, start: Fraction, end: Fraction) -> tuple[float, float] | None:
        """The performance times from a written position on to a later one, by the shortest way.

        That is the first time the two are played without a jump between them. Where a repeat
        ends between them, it is the pass that goes on after the repeat, and where no pass goes
        straight from one to the other, the one with the fewest jumps. None if ``start`` is
        never played; if ``end`` is not played after it, the music up to the next jump.
        """
        ways = [
            (last - first, first, last)
            for first in self.sections_playing(start)
            if (last := self._section_reaching(end, first)) is not None
        ]
        if ways:
            _jumps, first, last = min(ways)
            return self.seconds_in(first, start), self.seconds_in(last, end)
        alone = next(iter(self.sections_playing(start)), None)
        if alone is None:
            return None
        return self.seconds_in(alone, start), self.seconds_in(alone, self._sections[alone].end)

    def _section_reaching(self, end: Fraction, first: int) -> int | None:
        """The first section from number ``first`` on that plays up to a written position."""
        return next(
            (
                index
                for index in range(first, len(self._sections))
                if self._sections[index].start < end <= self._sections[index].end
            ),
            None,
        )

    def locate(self, seconds: float) -> Location:
        """The place on the page heard at a moment of the performance.

        Moments before the start or after the end are taken as the start or the end.
        """
        if not self._passes:
            return Location(Fraction(0), 0)
        moment = min(max(Fraction(seconds), Fraction(0)), self._total)
        stretch = self._passes[max(bisect_right(self._pass_seconds, moment) - 1, 0)]
        if moment >= stretch.end_seconds:
            return Location(stretch.end, stretch.section)
        return Location(stretch.start + (moment - stretch.seconds) / stretch.rate, stretch.section)

    def written_seconds(self, position: Fraction) -> float:
        """How long the page takes to play from its start to a position, each passage once.

        Every written stretch counts at the tempo it has the first time it is played, so the
        value grows steadily along the page, which is what a layout at constant speed needs.
        Stretches that are never played take the tempo before them. Positions before the start
        are extended at the first tempo, which gives a count-in its times.
        """
        return float(self._written.at(position))

    def _exact_seconds_in(self, section: int, position: Fraction) -> Fraction:
        """:meth:`seconds_in`, as an exact fraction."""
        stretches = self._in_section[section]
        if not stretches:
            return self._section_seconds[section]
        index = bisect_right(stretches, position, key=lambda stretch: stretch.end)
        return stretches[min(index, len(stretches) - 1)].at(position)


class _WrittenClock:
    """Seconds along the page, every written stretch once, at its first tempo."""

    def __init__(self, passes: Sequence[_Pass]) -> None:
        points = sorted({item.start for item in passes} | {item.end for item in passes})
        rates = [_first_rate(passes, start, end) for start, end in pairwise(points)]
        known = [rate for rate in rates if rate is not None]
        fallback = known[0] if known else _rate(DEFAULT_TEMPO)
        filled: list[Fraction] = []
        for rate in rates:
            filled.append(rate if rate is not None else (filled[-1] if filled else fallback))
        self._points = points or [Fraction(0)]
        self._rates = filled or [fallback]
        self._seconds = [self._points[0] * self._rates[0]]
        for (start, end), rate in zip(pairwise(self._points), self._rates, strict=False):
            self._seconds.append(self._seconds[-1] + (end - start) * rate)

    def at(self, position: Fraction) -> Fraction:
        """The seconds value of a written position."""
        index = bisect_right(self._points, position) - 1
        if index < 0:
            return self._seconds[0] - (self._points[0] - position) * self._rates[0]
        rate = self._rates[min(index, len(self._rates) - 1)]
        return self._seconds[index] + (position - self._points[index]) * rate


def _first_rate(passes: Sequence[_Pass], start: Fraction, end: Fraction) -> Fraction | None:
    """The tempo of the first stretch, in play order, that covers ``start`` to ``end``."""
    return next((item.rate for item in passes if item.start <= start and end <= item.end), None)


def _rate(mark: TempoMark) -> Fraction:
    """Seconds per whole note under a numeric tempo mark."""
    assert mark.per_minute is not None
    return Fraction(_SECONDS_PER_MINUTE) / (Fraction(mark.per_minute) * mark.beat)


def _tempo_changes(tempos: Sequence[TempoMark]) -> dict[Fraction, Fraction]:
    """The rate set by the numeric marks, by position. The last mark at a position wins."""
    return {mark.position: _rate(mark) for mark in tempos if mark.per_minute is not None}


def _holds(score: Score) -> _Holds:
    """The stretches of the page a fermata holds, or a caesura adds its pause to."""
    found = []
    for event in score.events():
        if event.grace or not event.length:
            continue
        factor = max((FERMATAS.get(name, 1) for name in event.articulations), default=1)
        if "caesura" in event.articulations:  # its note's share is released early, in playback
            factor = max(factor, (event.length + CAESURA_PAUSE) / event.length)
        if factor > 1:
            found.append((event.onset, event.end, Fraction(factor)))
    return found


def _walk(
    sections: Sequence[Section],
    changes: Mapping[Fraction, Fraction],
    holds: _Holds,
    gradual: Sequence[Bend] = (),
) -> tuple[tuple[_Pass, ...], tuple[Fraction, ...]]:
    """Play the sections in order and cut them where the speed changes.

    Returns the stretches in play order and the performance time at the start of each section.
    """
    edges = {point for start, end, _factor in holds for point in (start, end)}
    edges.update(point for bend in gradual for point in bend.steps())
    rate = changes.get(Fraction(0), _rate(DEFAULT_TEMPO))
    seconds = Fraction(0)
    passes: list[_Pass] = []
    starts: list[Fraction] = []
    for index, section in enumerate(sections):
        starts.append(seconds)
        position = section.start
        points = changes.keys() | edges
        cuts = sorted(point for point in points if section.start <= point < section.end)
        for cut in [*cuts, section.end]:
            if cut > position:
                held = max(
                    (f for start, end, f in holds if start <= position < end), default=Fraction(1)
                )
                held *= _bent(gradual, (position + cut) / 2)
                passes.append(_Pass(index, position, cut, seconds, rate * held))
                seconds += (cut - position) * rate * held
                position = cut
            if cut < section.end:
                rate = changes.get(cut, rate)
    return tuple(passes), tuple(starts)


def _bent(gradual: Sequence[Bend], position: Fraction) -> Fraction:
    """How many times its written length the time at ``position`` lasts under a rit. or accel."""
    return next(
        (bend.stretch(position) for bend in gradual if bend.start <= position < bend.end),
        Fraction(1),
    )


def beat_unit(time: TimeSignature) -> Fraction:
    """The length of one metronome beat in a metre, in whole notes.

    Compound metres, whose upper number is a multiple of three above three (6/8, 9/8, 12/8,
    6/4), beat in dotted notes: 6/8 has two beats of three quavers. Other metres beat in the
    note of the lower number: 3/4 has three crotchet beats, 5/8 five quaver beats.
    """
    if time.numerator > 3 and time.numerator % 3 == 0:
        return Fraction(3, time.denominator)
    return Fraction(1, time.denominator)


def beats(score: Score) -> tuple[Beat, ...]:
    r"""Every metronome beat of the written music, bar by bar.

    A pickup bar holds the last beats of a bar, so its beats line up with its end; so does a bar
    that ``\partial`` begins late, and the rest of a bar cut in two goes on counting. A bar cut
    short holds the beats that fit. Only the first beat of a full bar is accented.
    """
    return tuple(beat for bar in score.bars for beat in _bar_beats(score, bar))


def beat_at(score: Score, position: Fraction) -> tuple[Bar, Fraction] | None:
    """The bar a written position is in, and the beat it is on, as they are counted aloud.

    1 is the first beat and 5/2 halfway from the second to the third. None outside the piece.
    """
    bar = score.bar_at(position)
    if bar is None:
        return None
    time = score.time_at(bar.start)
    gone = gone_by(score.bars, bar.index, time.bar_length) + position - bar.start
    return bar, 1 + gone / beat_unit(time)


def _bar_beats(score: Score, bar: Bar) -> Iterator[Beat]:
    """The beats of one bar."""
    time = score.time_at(bar.start)
    unit = beat_unit(time)
    lead = gone_by(score.bars, bar.index, time.bar_length)
    for index in range(int(time.bar_length / unit)):
        offset = index * unit - lead
        if 0 <= offset < bar.length:
            yield Beat(bar.start + offset, bar.index, index + 1, index == 0 and bar.number != 0)
