"""Cutting written time into bars.

The LilyPond reader and the tests both need this, so it lives apart from either.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import replace
from fractions import Fraction
from itertools import pairwise

from euterpes.core.model import (
    Bar,
    Barline,
    Event,
    EventKind,
    Score,
    TimeChange,
    Voice,
    change_at,
)


def build_bars(
    times: Sequence[TimeChange],
    length: Fraction,
    partial: Fraction | None = None,
    barlines: Mapping[Fraction, Barline] | None = None,
    cadenzas: Sequence[tuple[Fraction, Fraction]] = (),
    partials: Mapping[Fraction, Fraction] | None = None,
    endings: Mapping[Fraction, Fraction] | None = None,
) -> tuple[Bar, ...]:
    r"""Cut a piece of ``length`` whole notes into bars.

    A bar is as long as the time signature in effect at its start says. It is cut short by a
    time signature change that falls inside it, but not by the same one printed again, and the
    last bar stops where the music stops.

    Args:
        times: Time signature changes, sorted, the first at position 0.
        length: The written length of the music.
        partial: The length of a pickup bar before the first full bar, if there is one.
        barlines: Barlines the composer asked for, by the position where each bar ends.
            Bars without an entry end with a normal line.
        cadenzas: Stretches of music with no bar lines of their own (``\cadenzaOn`` to
            ``\cadenzaOff``): the bar that holds the start of one lasts to its end. One that
            begins with its bar and ends at a bar line asked for ends that bar there, however
            short: LilyPond counts no time in it, so a whole bar follows.
        partials: ``\partial`` written after the start of the piece, by position: how much
            of the bar there is still to come from that point.
        endings: Where each ending of a repeat after the first begins, and where that first one
            does. LilyPond goes back there to the place in the bar where the first began, and to
            bars as long as they were: the bar before it ends there, and if it was not full the
            next has its number.

    Returns:
        The bars in order, with no gaps. Empty when ``length`` is zero. A pickup bar has
        number 0 and the bars after it count from 1. One that a cadenza fills is not counted:
        the bar after it has its number.
    """
    requested = barlines or {}
    remaining = sorted((partials or {}).items(), reverse=True)
    again = endings or {}
    cuts = sorted({at.position for now, at in pairwise(times) if at.time != now.time} | {*again})
    bars: list[Bar] = []
    start = Fraction(0)
    number = 0 if partial else 1
    while start < length:
        whole = _whole_at(start, times, again)
        lead = _gone_again(bars, again.get(start), whole)
        due = start + (partial if (partial and not bars) else whole - lead)
        limit = min([length, *cuts[bisect_right(cuts, start) :][:1]])
        end = min(due, limit)
        closed = False
        for began, stopped in cadenzas:
            if start <= began < end:
                closed = began == start and stopped in requested
                end = min(stopped if closed else max(end, stopped), length)
        while remaining and remaining[-1][0] < end:  # latest first, so the next is at the end
            position, left = remaining.pop()
            if position >= start and left > 0:
                due = position + left
                end = min(due, limit)
                lead = whole - left if position == start and bars else lead
        barline = requested.get(end, Barline.NORMAL)
        bars.append(Bar(len(bars), number, start, end - start, barline, max(lead, Fraction(0))))
        start, number = end, number + (not closed and not (end in again and end < due))
    return tuple(bars)


def _whole_at(
    position: Fraction, times: Sequence[TimeChange], endings: Mapping[Fraction, Fraction]
) -> Fraction:
    """How long a bar is that begins at a position; see :func:`build_bars` for the endings."""
    change = change_at(times, position)
    ending = max((at for at in endings if change.position < at <= position), default=None)
    if ending is None:
        return change.time.bar_length
    return _whole_at(endings[ending], times, endings)


def _gone_again(bars: Sequence[Bar], first: Fraction | None, whole: Fraction) -> Fraction:
    """How much of a bar has gone by where an ending begins whose repeat's first is given."""
    if first is None:
        return Fraction(0)
    held = next(bar for bar in reversed(bars) if bar.start <= first)
    gone = first - held.start + gone_by(bars, held.index, whole)
    return gone if gone < whole else Fraction(0)


def split_bars(
    bars: tuple[Bar, ...], breaks: Iterable[Fraction], signs: Mapping[Fraction, Barline]
) -> tuple[Bar, ...]:
    r"""The bars, those cut in two where a line is broken at a bar line inside one.

    LilyPond breaks a line at a ``\bar`` or a repeat sign in the middle of a bar. The bar is
    then two, one ending with that sign, each on its line and both of the bar's number.

    Args:
        bars: The bars in order.
        breaks: Where ``\break`` and ``\pageBreak`` stand.
        signs: The bar lines and repeat signs asked for, by position.
    """
    cuts = sorted(at for at in breaks if at in signs)
    split: list[Bar] = []
    for bar in bars:
        start = bar.start
        for at in cuts:
            if start < at < bar.end:
                part = replace(bar, index=len(split), start=start, length=at - start)
                split.append(replace(part, barline=signs[at], goes_on=start > bar.start))
                start = at
        part = replace(bar, index=len(split), start=start, length=bar.end - start)
        split.append(replace(part, goes_on=start > bar.start))
    return tuple(split)


def renumbered(bars: tuple[Bar, ...], numbers: Mapping[Fraction, int]) -> tuple[Bar, ...]:
    r"""The bars, counted on from each number that is set (``\set Score.currentBarNumber``).

    A bar takes the number set at its start. One set later in a bar counts from the next, or
    from the rest of the bar where a line break cuts it there; so does one set in a pickup,
    which stays bar 0.

    Args:
        bars: The bars in order.
        numbers: The numbers set, by position.
    """
    waiting = sorted(numbers.items(), reverse=True)
    ahead = 0  # how far the numbers are ahead of the count
    found: list[Bar] = []
    for bar in bars:
        while waiting and waiting[-1][0] <= bar.start and bar.number:
            ahead = waiting.pop()[1] - bar.number
        found.append(replace(bar, number=bar.number + ahead) if bar.number else bar)
        while waiting and waiting[-1][0] < bar.end:
            ahead = waiting.pop()[1] - max(bar.number, 1)
    return tuple(found)


def folded(score: Score) -> tuple[Score, list[range]]:
    """The score as it is printed, and the bars of the score that each printed bar stands for."""
    if not score.joined:
        return score, [range(bar.index, bar.index + 1) for bar in score.bars]
    counts = dict(score.joined)
    printed: list[range] = []
    at = 0
    while at < len(score.bars):
        printed.append(range(at, at + counts.get(at, 1)))
        at = printed[-1].stop
    bars = []
    within: dict[Fraction, tuple[int, Fraction]] = {}
    for index, held in enumerate(printed):
        first, last = score.bars[held.start], score.bars[held.stop - 1]
        length = last.end - first.start
        bars.append(replace(first, index=index, length=length, barline=last.barline))
        if len(held) > 1:
            within[first.start] = len(held), length
            within.update((score.bars[each].start, (0, length)) for each in held[1:])
    staves = tuple(
        replace(staff, voices=tuple(_with_long_rests(voice, within) for voice in staff.voices))
        for staff in score.staves
    )
    return replace(score, bars=tuple(bars), staves=staves, joined=()), printed


def _with_long_rests(voice: Voice, within: dict[Fraction, tuple[int, Fraction]]) -> Voice:
    """A voice with one rest for the bars folded into each other, the others left out."""
    events: list[Event] = []
    for event in voice.events:
        if event.kind is not EventKind.MEASURE_REST or event.onset not in within:
            events.append(event)
            continue
        bars, length = within[event.onset]
        if bars:
            events.append(replace(event, bars=bars, length=length))
    return replace(voice, events=tuple(events))


def joined_bars(
    bars: Sequence[Bar],
    moments: Iterable[Fraction],
    joins: Callable[[Fraction], bool],
) -> tuple[tuple[int, int], ...]:
    """The bars that print as one: the first of each such run and how many there are.

    As LilyPond joins them, for the sake of rests of several bars: from a bar where joining is
    on to the next moment at which anything in the score begins or ends, be it a mark or the
    rest of another staff. A long note holds no bar line up either.

    Args:
        bars: The bars of the score.
        moments: Where anything begins or ends, a rest of several bars as one thing.
        joins: Whether joining is on at a position.
    """
    turns = sorted(moments)
    found = []
    index = 0
    while index < len(bars):
        start, last = bars[index].start, index + 1
        if joins(start):
            at = bisect_right(turns, start)
            until = turns[at] if at < len(turns) else bars[-1].end
            while last < len(bars) and bars[last].start < until:
                last += 1
        if last > index + 1:
            found.append((index, last - index))
        index = last
    return tuple(found)


def is_continuation(bars: Sequence[Bar], index: int) -> bool:
    """Whether a bar is the rest of the one before it, which a line break cut in two."""
    return index > 0 and bars[index].goes_on


def is_counted(bars: Sequence[Bar], index: int) -> bool:
    """Whether a bar begins a number: not the rest of one, nor what follows a cadenza."""
    return index == 0 or bars[index - 1].number != bars[index].number


def gone_by(bars: Sequence[Bar], index: int, full: Fraction) -> Fraction:
    r"""How much of its metre has gone by where a bar begins, ``full`` being a whole bar of it.

    Nothing, but for a pickup, a bar begun late by ``\partial`` and the rest of one cut in two.
    """
    bar = bars[index]
    if is_continuation(bars, index):
        return gone_by(bars, index - 1, full) + bars[index - 1].length
    if bar.number == 0:
        return full - sum(part.length for part in bars if part.number == 0)
    return bar.lead
