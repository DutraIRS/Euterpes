"""A metronome: click schedules, a stand-alone click track and tap tempo.

All rhythm arithmetic is exact (:class:`~fractions.Fraction`); seconds appear only at the
edge, as the ``time`` field of a :class:`Click`.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import pairwise
from statistics import median

from euterpes.core.bars import build_bars
from euterpes.core.model import (
    DEFAULT_TEMPO,
    Bar,
    Score,
    TempoMark,
    TimeChange,
    TimeSignature,
    change_at,
)

MetreSpec = TimeSignature | tuple[int | Sequence[int], int]
"""A metre: a time signature, or ``(numerator, denominator)`` where the numerator may be
a list of groups, such as ``((3, 2, 2), 8)`` for 3+2+2 over 8."""


@dataclass(frozen=True, slots=True)
class Click:
    """One click of the metronome.

    Attributes:
        time: When it sounds, in seconds. Count-in clicks are negative.
        position: Where it falls in written time, in whole notes from the start of the
            piece. Count-in clicks have negative positions.
        accent: Whether it is the first beat of its bar.
    """

    time: float
    position: Fraction
    accent: bool


@dataclass(frozen=True, slots=True)
class _Metre:
    """A metre resolved into beat groups and a denominator."""

    groups: tuple[int, ...]
    denominator: int


@dataclass(frozen=True, slots=True)
class _Beat:
    """One beat of a bar.

    Attributes:
        offset: Where the beat begins, in whole notes from the start of the bar.
        unit: How long it lasts, in whole notes.
        accent: Whether it is the first beat of the bar.
    """

    offset: Fraction
    unit: Fraction
    accent: bool


def click_schedule(score: Score, *, count_in: int = 0) -> list[Click]:
    """The clicks for a whole score.

    Args:
        score: The piece to click through. Its bars decide the click positions, so a
            pickup bar is honoured and time signature changes are followed.
        count_in: How many clicks to sound before the music, at negative times.

    Returns:
        The clicks in order: count-in first, then every beat of every bar.
    """
    partial = score.bars[0].length if (score.bars and score.bars[0].number == 0) else None
    return click_track(
        score.times, score.length, partial=partial, tempos=score.tempos, count_in=count_in
    )


def click_track(
    times: Sequence[TimeChange],
    length: Fraction,
    *,
    partial: Fraction | None = None,
    tempos: Sequence[TempoMark] = (),
    count_in: int = 0,
) -> list[Click]:
    """The clicks for a piece given as time signatures and a length.

    Args:
        times: Time signature changes, sorted, the first at position 0.
        length: The written length of the music, in whole notes.
        partial: The length of a pickup bar, if there is one. The pickup sounds only its
            last beats, end-aligned with the first full bar's grid.
        tempos: Tempo marks in order. Empty means 60 crotchets a minute.
        count_in: How many clicks to sound before time 0, at negative times. They sit on
            the bar grid extended backwards, so the last one runs straight into the music.

    Returns:
        The clicks in order: count-in first, then every beat of every bar. The first
        beat of every numbered bar is accented; pickup beats are not.

    Raises:
        ValueError: If ``count_in`` is negative.
    """
    if count_in < 0:
        raise ValueError(f"count_in cannot be negative, got {count_in}")
    bars = build_bars(times, length, partial)
    clicks: list[Click] = []
    if count_in:
        clicks.extend(_count_in(times, bars, tempos, count_in))
    for bar in bars:
        clicks.extend(_bar_clicks(change_at(times, bar.start).time, bar, tempos))
    return clicks


def _bar_clicks(time: TimeSignature, bar: Bar, tempos: Sequence[TempoMark]) -> list[Click]:
    """The beats of one bar as clicks. A pickup bar sounds only its grid-aligned beats."""
    beats = _beats(_metre_of(time))
    full = beats[-1].offset + beats[-1].unit
    lead = full - bar.length  # how far the pickup's grid sits left of the full bar's grid
    clicks = []
    for beat in beats:
        if bar.number == 0:
            # A pickup keeps the bar's last beats, aligned with its end: the grid of the
            # full bar, slid left by the part the pickup leaves out.
            if beat.offset < lead:
                continue
            offset = beat.offset - lead
        else:
            if beat.offset >= bar.length:
                continue
            offset = beat.offset
        accent = beat.accent and bar.number != 0
        position = bar.start + offset
        clicks.append(Click(float(_seconds_at(position, tempos)), position, accent))
    return clicks


def standalone(
    metre: MetreSpec, *, qpm: float | None = None, bpm: float | None = None
) -> Iterator[Click]:
    """An endless click track from time 0, at a steady tempo.

    Args:
        metre: The metre: a :class:`~euterpes.core.model.TimeSignature`, or
            ``(numerator, denominator)`` where the numerator may be a list of groups,
            such as ``((3, 2, 2), 8)``. Compound metres such as 6/8 and 9/8 click in
            dotted crotchets; an asymmetric metre clicks once per group, accented at
            the start of the bar and lightly on the first beat of each group.
        qpm: Crotchets per minute.
        bpm: Beats per minute, where the beat is the metre's beat unit: the denominator
            value in simple and asymmetric metres, the dotted beat in compound metres.

    Returns:
        A generator of clicks for ever, with written positions from 0.

    Raises:
        ValueError: Unless exactly one of ``qpm`` and ``bpm`` is given, or if it is not
            positive.
    """
    if (qpm is None) == (bpm is None):
        raise ValueError("give exactly one of qpm and bpm")
    resolved = _metre(metre)
    if qpm is not None:
        crotchets = qpm
    else:
        assert bpm is not None
        crotchets = bpm * _beat_unit(resolved) * 4
    if crotchets <= 0:
        raise ValueError(f"tempo must be positive, got {crotchets}")
    rate = Fraction(240) / Fraction(str(crotchets))  # seconds per whole note
    beats = _beats(resolved)
    time = Fraction(0)
    position = Fraction(0)
    index = 0
    while True:
        beat = beats[index % len(beats)]
        yield Click(float(time), position, beat.accent)
        time += rate * beat.unit
        position += beat.unit
        index += 1


def tap_tempo(taps: Sequence[float]) -> float:
    """The best-fit tempo of a list of taps, in beats per minute.

    The estimate is the median inter-tap interval, so a stray tap among steady ones is
    ignored: the median of an odd number of intervals skips the outlier.

    Args:
        taps: When the taps fell, in seconds, in any order.

    Returns:
        Beats per minute.

    Raises:
        ValueError: If there are fewer than two taps.
    """
    if len(taps) < 2:
        raise ValueError(f"need at least two taps, got {len(taps)}")
    intervals = [b - a for a, b in pairwise(sorted(taps))]
    interval = median(intervals)
    if interval <= 0:
        raise ValueError("taps must not fall together")
    return float(Fraction(60) / Fraction(str(interval)))


def _metre(spec: MetreSpec) -> _Metre:
    """Resolve a metre specification into groups and a denominator."""
    if isinstance(spec, TimeSignature):
        return _Metre((spec.numerator,), spec.denominator)
    numerator, denominator = spec
    if isinstance(numerator, Sequence):
        return _Metre(tuple(numerator), denominator)
    return _Metre((numerator,), denominator)


def _metre_of(time: TimeSignature) -> _Metre:
    """A time signature as a metre."""
    return _Metre((time.numerator,), time.denominator)


def _beat_unit(metre: _Metre) -> Fraction:
    """The beat unit of a metre: a quaver in 5/8, a dotted crotchet in 6/8."""
    if len(metre.groups) > 1:
        return Fraction(metre.groups[0], metre.denominator)
    numerator = metre.groups[0]
    if metre.denominator in (8, 16) and numerator >= 6 and numerator % 3 == 0:
        return Fraction(3, metre.denominator)
    return Fraction(1, metre.denominator)


def _beats(metre: _Metre) -> tuple[_Beat, ...]:
    """The beats of one bar of a metre, with the first accented."""
    if len(metre.groups) == 1:
        return tuple(
            _Beat(index * _beat_unit(metre), _beat_unit(metre), index == 0)
            for index in range(
                metre.groups[0] // 3
                if _beat_unit(metre) == Fraction(3, metre.denominator)
                else metre.groups[0]
            )
        )
    beats: list[_Beat] = []
    offset = Fraction(0)
    for group in metre.groups:
        beats.append(_Beat(offset, Fraction(group, metre.denominator), not beats))
        offset += Fraction(group, metre.denominator)
    return tuple(beats)


def _count_in(
    times: Sequence[TimeChange], bars: Sequence[Bar], tempos: Sequence[TempoMark], count: int
) -> list[Click]:
    """The clicks before time 0, on the bar grid extended backwards."""
    first = bars[0] if bars else None
    metre = _metre_of(change_at(times, first.start).time) if first else _Metre((4,), 4)
    beats = _beats(metre)
    bar_length = beats[-1].offset + beats[-1].unit
    anchor = first.end if (first is not None and first.number == 0) else Fraction(0)
    collected: list[Click] = []
    while len(collected) < count:
        anchor -= bar_length
        for beat in reversed(beats):
            position = anchor + beat.offset
            if position >= 0:
                continue
            collected.append(Click(float(_seconds_at(position, tempos)), position, beat.accent))
            if len(collected) == count:
                break
    collected.reverse()
    return collected


def _seconds_at(position: Fraction, tempos: Sequence[TempoMark]) -> Fraction:
    """The exact time in seconds of a written position, under the tempo marks.

    A position before the first mark is extrapolated at the first tempo, so count-in
    clicks get times. Marks without a number, such as ``Allegro``, do not count.
    """
    marks = [mark for mark in tempos if mark.per_minute is not None] or [DEFAULT_TEMPO]
    rate = Fraction(60) / (Fraction(str(marks[0].per_minute)) * marks[0].beat)
    if position < 0:
        return rate * position
    total = Fraction(0)
    previous = Fraction(0)
    for index, mark in enumerate(marks):
        limit = marks[index + 1].position if index + 1 < len(marks) else position
        if position <= limit:
            return total + rate * (position - previous)
        total += rate * (limit - previous)
        previous = limit
        rate = Fraction(60) / (Fraction(str(mark.per_minute)) * mark.beat)
    return total
