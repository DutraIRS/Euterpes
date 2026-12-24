r"""Rests of several bars printed as one, with their number, as orchestral parts have them.

``\compressMMRests`` and ``\compressEmptyMeasures`` ask for them (:attr:`.Score.joined`). The
score is drawn with the bars of each such rest folded into one long bar with one rest in it;
its text, its sound and its cursor know every bar as before.
"""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import replace
from fractions import Fraction

from euterpes.core.engraving import metrics
from euterpes.core.engraving.primitives import Glyph, Polygon, Primitive
from euterpes.core.model import Event, EventKind, Score, Voice

EXPAND_LIMIT = 10
r"""Rests of up to so many bars are printed with the old signs of 8, 4, 2 and 1 bars, longer
ones as a thick bar: LilyPond's ``MultiMeasureRest.expand-limit``."""
_ROOM = 2.0
"""How much wider the bar gets each time the number of bars doubles."""
_APART = 1.0
"""How much wider it gets for each sign after the first."""
_WHOLE = 1.5
"""The width of a whole rest, which the room of a bar of rest counts in."""
_BAR = 0.4
"""What the thick bar counts for in its place: it takes the room there is."""
_SHARE = 0.7
"""How much of the bar the thick bar fills, from one of its end strokes to the other."""
_THICK, _END, _TALL, _OVER = 0.66, 0.2, 1.0, 0.13
"""How thick it is, how thick its end strokes are, how far they reach up and down, and how far
it comes out past them."""
_TWIN = 0.6
"""The room between the two halves of the sign of eight bars."""
_NUMBER_GAP = 0.4
"""The room between the number and what is under it."""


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


def expand_limit(event: Event) -> int:
    """The most bars that the old signs stand for, as the file sets it or LilyPond does."""
    given = event.place("MultiMeasureRest.expand-limit")
    return int(given[0]) if given else EXPAND_LIMIT


def _signs(bars: int) -> Iterator[int]:
    """The bars each of the old signs of a rest stands for, longest first."""
    for each in (8, 4, 2, 1):
        while bars >= each:
            bars -= each
            yield each


def _width(sign: int) -> float:
    """How wide the sign of so many bars is."""
    if sign == 8:
        return 2 * metrics.box("restLonga").width + _TWIN
    return metrics.box({4: "restLonga", 2: "restDoubleWhole", 1: "restWhole"}[sign]).width


def more_room(event: Event) -> float:
    """How much wider the bar of a long rest is than that of one bar's rest."""
    if event.bars < 2:
        return 0.0
    grown = _ROOM * math.log2(event.bars) - _WHOLE
    if event.bars > expand_limit(event):
        return grown + _BAR
    widths = [_width(sign) for sign in _signs(event.bars)]
    return grown + sum(widths) + _APART * (len(widths) - 1)


def long_rest(
    event: Event, left: float, right: float, middle: float, top: float, *, numbered: bool
) -> list[Primitive]:
    """A long rest between two bar lines: its thick bar, or its old signs, and its number.

    Args:
        event: The rest.
        left: Where the room it stands in begins.
        right: Where the bar line after it stands.
        middle: The y it is centred on: the middle line, but for a voice of its own.
        top: The y of the staff's top line.
        numbered: Whether its number is printed.
    """
    if event.bars > expand_limit(event):
        signs = _thick_bar(event.id, left, right, middle)
    else:
        signs = _old_signs(event, left, right, middle)
    if not numbered:
        return signs
    digits = [f"timeSig{digit}" for digit in str(event.bars)]
    width = sum(metrics.advance(name) for name in digits)
    half = metrics.box(digits[0]).height / 2
    x, y = (left + right - width) / 2, min(top, middle - _TALL) - _NUMBER_GAP - half
    for name in digits:
        signs.append(Glyph(x, y, name, event_id=event.id))
        x += metrics.advance(name)
    return signs


def _thick_bar(event_id: int, left: float, right: float, middle: float) -> list[Primitive]:
    inset = (1 - _SHARE) / 2 * (right - left)
    start, end = left + inset, right - inset

    def block(x1: float, x2: float, reach: float) -> Polygon:
        corners = ((x1, middle - reach), (x2, middle - reach))
        return Polygon((*corners, (x2, middle + reach), (x1, middle + reach)), event_id)

    return [
        block(start - _OVER, end + _OVER, _THICK / 2),
        block(start, start + _END, _TALL),
        block(end - _END, end, _TALL),
    ]


def _old_signs(event: Event, left: float, right: float, middle: float) -> list[Primitive]:
    """The signs of 8, 4, 2 and 1 bars beside each other, the ends half as far again apart."""
    signs = list(_signs(event.bars))
    widths = [_width(sign) for sign in signs]
    gap = (right - left - sum(widths)) / (len(signs) + 2)
    x = left + 1.5 * gap
    drawn: list[Primitive] = []
    for sign, width in zip(signs, widths, strict=True):
        if sign == 1:  # it hangs from the line over the middle one
            drawn.append(Glyph(x, middle - 1.0, "restWhole", event_id=event.id))
        elif sign == 2:
            drawn.append(Glyph(x, middle, "restDoubleWhole", event_id=event.id))
        else:
            drawn.append(Glyph(x, middle, "restLonga", event_id=event.id))
            if sign == 8:
                second = x + metrics.box("restLonga").width + _TWIN
                drawn.append(Glyph(second, middle, "restLonga", event_id=event.id))
        x += width + gap
    return drawn
