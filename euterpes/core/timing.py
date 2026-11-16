"""Timing: tempo, play order and the grid of bars and beats.

Written time is the time of the page, where a repeated passage appears once, and
every position is an exact :class:`~fractions.Fraction` of a whole note. Three
things live here:

- :class:`TempoMap` converts written positions to seconds and back, exactly,
  honouring the score's tempo marks.
- :class:`PlayOrder` maps between written time and performance written time,
  the time of the piece played out, repeats included.
- :func:`beat_times` and :func:`bar_starts` give the metronome and the cursor
  the grid they click and draw on, and :func:`metronome` puts it in seconds.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.model import (
    DEFAULT_TEMPO,
    Bar,
    Score,
    Section,
    TempoMark,
    TimeSignature,
)

WHOLE = Fraction(1)
SECONDS_PER_MINUTE = Fraction(60)


@dataclass(frozen=True, slots=True)
class _TempoSegment:
    """One stretch of written time at a constant rate.

    Attributes:
        position: The written position where the segment starts.
        rate: Seconds per whole note.
        seconds: The seconds value at ``position``, accumulated from the start.
    """

    position: Fraction
    rate: Fraction
    seconds: Fraction


class TempoMap:
    r"""Written positions in whole notes, mapped to seconds and back.

    The map honours the numeric marks of ``score.tempos``: each mark fixes the
    length of its beat and how many beats fit in a minute, which gives a rate
    of seconds per whole note that holds until the next mark. A piece without
    a tempo plays at :data:`DEFAULT_TEMPO`. Seconds are exact
    :class:`~fractions.Fraction`\ s, so both directions are exact inverses;
    callers that need floats convert at the edge.
    """

    def __init__(self, score: Score) -> None:
        """Build the map from a score's tempo marks.

        Word-only marks (``per_minute`` is None) change nothing. The default
        tempo covers everything before the first numeric mark.
        """
        marks = [m for m in score.tempos if m.per_minute is not None]
        if not marks or marks[0].position > 0:
            marks.insert(0, DEFAULT_TEMPO)
        self._segments = _build_segments(marks)

    @property
    def end(self) -> Fraction:
        """The written position of the last tempo mark."""
        return self._segments[-1].position

    def written_to_seconds(self, position: Fraction | int) -> Fraction:
        """The seconds value of a written position.

        Positions before the first mark extrapolate backwards, which gives the
        count-in its times.
        """
        p = Fraction(position)
        segment = _segment_at(self._segments, p)
        return segment.seconds + (p - segment.position) * segment.rate

    def seconds_to_written(self, seconds: Fraction | float | int) -> Fraction:
        """The written position of a seconds value.

        The exact inverse of :meth:`written_to_seconds`.
        """
        s = Fraction(seconds)
        segment = self._segments[0]
        for candidate in self._segments:
            if candidate.seconds <= s:
                segment = candidate
            else:
                break
        return segment.position + (s - segment.seconds) / segment.rate


def _build_segments(marks: Sequence[TempoMark]) -> tuple[_TempoSegment, ...]:
    """Turn sorted tempo marks into segments with accumulated seconds."""
    segments: list[_TempoSegment] = []
    seconds = Fraction(0)
    for mark in marks:
        if segments:
            previous = segments[-1]
            seconds = previous.seconds + (mark.position - previous.position) * previous.rate
        segments.append(_TempoSegment(mark.position, _rate(mark), seconds))
    return tuple(segments)


def _rate(mark: TempoMark) -> Fraction:
    """Seconds per whole note for a mark: a beat lasts ``60 / per_minute``."""
    if mark.per_minute is None:
        return _rate(DEFAULT_TEMPO)
    return SECONDS_PER_MINUTE / (Fraction(mark.per_minute) * mark.beat)


def _segment_at(segments: Sequence[_TempoSegment], position: Fraction) -> _TempoSegment:
    """The segment that governs a written position."""
    segment = segments[0]
    for candidate in segments:
        if candidate.position <= position:
            segment = candidate
        else:
            break
    return segment


@dataclass(frozen=True, slots=True)
class _PlaySpan:
    """One section as played: performance time maps linearly onto the page.

    Attributes:
        performance: Where the section starts in performance written time.
        page: Where it starts on the page.
        length: How long it runs, in whole notes.
    """

    performance: Fraction
    page: Fraction
    length: Fraction


class PlayOrder:
    """The map between page written time and performance written time.

    A section ``(start, end)`` of the page is played from ``start`` to ``end``
    without a jump; the sections of ``Score.play_order`` in order make the
    performance. A repeat is simply the same section twice, so the page
    position of a moment in the second pass is the same as in the first.
    """

    def __init__(self, sections: Iterable[Section] = ()) -> None:
        """Build the map from the sections of a play order."""
        spans: list[_PlaySpan] = []
        performance = Fraction(0)
        for section in sections:
            length = section.end - section.start
            if length < 0:
                raise ValueError(f"section ends before it starts: {section}")
            spans.append(_PlaySpan(performance, section.start, length))
            performance += length
        self._spans = tuple(spans)

    @property
    def total_length(self) -> Fraction:
        """The written length of the performance: every pass added up."""
        return self._spans[-1].performance + self._spans[-1].length if self._spans else Fraction(0)

    def performance_to_written(self, position: Fraction | int) -> Fraction:
        """The page position heard at a moment of the performance."""
        p = Fraction(position)
        if not self._spans:
            return p
        span = self._spans[0]
        for candidate in self._spans:
            if candidate.performance <= p:
                span = candidate
            else:
                break
        return span.page + (p - span.performance)

    def passages(
        self,
    ) -> Iterator[tuple[Fraction, Fraction, Fraction]]:
        """Yield ``(performance_start, page_start, page_end)`` for each pass.

        Every section of the play order in turn, repeats included, so a
        consumer can walk the page once per pass without mapping each moment
        back by hand.
        """
        for span in self._spans:
            yield span.performance, span.page, span.page + span.length

    def written_to_performance(self, position: Fraction | int) -> Fraction:
        """The first performance time at which a page position is heard.

        A repeated position is heard more than once; this returns the first
        pass, which is what the cursor jumps back from.
        """
        w = Fraction(position)
        for span in self._spans:
            if span.page <= w < span.page + span.length:
                return span.performance + (w - span.page)
        if not self._spans:
            return w
        last = self._spans[-1]
        if w >= last.page + last.length:
            return last.performance + last.length
        return self._spans[0].performance


def beat_length(time: TimeSignature) -> Fraction:
    """The length of one metronome beat under a time signature, in whole notes.

    Compound metres (6/8, 9/8, 12/8 and the like, whose upper number is a
    multiple of 3 above 3) beat on the dotted unit: 6/8 clicks dotted crotchets.
    """
    if time.numerator % 3 == 0 and time.numerator > 3:
        return Fraction(3, time.denominator)
    return Fraction(1, time.denominator)


def bar_starts(score: Score) -> tuple[Fraction, ...]:
    """The written position of every bar start, in order."""
    return tuple(bar.start for bar in score.bars)


def beat_times(score: Score) -> Iterator[tuple[Fraction, bool]]:
    """Yield ``(position, accent)`` for every metronome beat of the page.

    The first beat of each bar carries the accent. Each bar beats from its own
    start with the beat length of the time signature in effect there, so
    signature changes take effect at the next bar line.
    """
    for bar in score.bars:
        yield from _bar_beats(score, bar)


def _bar_beats(score: Score, bar: Bar) -> Iterator[tuple[Fraction, bool]]:
    """The beats of one bar, the first accented."""
    step = beat_length(score.time_at(bar.start))
    position = bar.start
    accent = True
    while position < bar.end:
        yield position, accent
        position += step
        accent = False


def metronome(
    score: Score, tempos: TempoMap | None = None, order: PlayOrder | None = None
) -> Iterator[tuple[Fraction, bool]]:
    """Yield ``(seconds, accent)`` for every click of a whole performance.

    Repeats click again, in performance order, at the written tempo.
    """
    tempo_map = tempos if tempos is not None else TempoMap(score)
    play_order = order if order is not None else PlayOrder(score.play_order)
    for performance_start, page_start, page_end in play_order.passages():
        for bar in score.bars:
            if bar.start < page_start or bar.start >= page_end:
                continue
            for position, accent in _bar_beats(score, bar):
                yield (
                    tempo_map.written_to_seconds(performance_start + position - page_start),
                    accent,
                )
