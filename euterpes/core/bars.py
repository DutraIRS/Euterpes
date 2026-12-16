"""Cutting written time into bars.

The LilyPond reader and the tests both need this, so it lives apart from either.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from fractions import Fraction

from euterpes.core.model import Bar, Barline, TimeChange, change_at


def build_bars(
    times: Sequence[TimeChange],
    length: Fraction,
    partial: Fraction | None = None,
    barlines: Mapping[Fraction, Barline] | None = None,
    cadenzas: Sequence[tuple[Fraction, Fraction]] = (),
    partials: Mapping[Fraction, Fraction] | None = None,
) -> tuple[Bar, ...]:
    r"""Cut a piece of ``length`` whole notes into bars.

    A bar is as long as the time signature in effect at its start says. It is cut short by a
    time signature change that falls inside it, and the last bar stops where the music stops.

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

    Returns:
        The bars in order, with no gaps. Empty when ``length`` is zero. A pickup bar has
        number 0 and the bars after it count from 1.
    """
    requested = barlines or {}
    remaining = sorted((partials or {}).items(), reverse=True)
    bars: list[Bar] = []
    start = Fraction(0)
    number = 0 if partial else 1
    while start < length:
        full = partial if (partial and not bars) else change_at(times, start).time.bar_length
        end = min(start + full, length, _next_change(times, start) or length)
        for began, stopped in cadenzas:
            if start <= began < end:
                closed = began == start and stopped in requested
                end = min(stopped if closed else max(end, stopped), length)
        while remaining and remaining[-1][0] < end:  # latest first, so the next is at the end
            position, left = remaining.pop()
            if position >= start and left > 0:
                end = min(position + left, length)
        barline = requested.get(end, Barline.NORMAL)
        bars.append(Bar(len(bars), number, start, end - start, barline))
        start, number = end, number + 1
    return tuple(bars)


def _next_change(times: Sequence[TimeChange], position: Fraction) -> Fraction | None:
    """The position of the first time signature change after ``position``, if any."""
    return next((change.position for change in times if change.position > position), None)
