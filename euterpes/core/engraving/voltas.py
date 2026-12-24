"""The brackets over the alternative endings of a repeat, with the passes that take them.

As LilyPond sets them: endings that follow each other share one height, over the highest ink any
of them stands over; a bracket begins at the right of the bar line it starts from, and is closed
where the music ends or goes back.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import groupby

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import barline_strokes
from euterpes.core.engraving.canvas import OUTSIDE_GAP, Canvas
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.planning import at_line_end
from euterpes.core.engraving.primitives import Glyph, Line, Primitive, Text, magnified
from euterpes.core.model import Barline, Volta
from euterpes.core.repeats import volta_numbers

LINE = 0.16
"""How thick a bracket is, in staff spaces."""
HOOK = 2.08
"""How far its uprights reach under the middle of its line."""
RISE = 1.05
"""How far over the staff's top line an upright ends, at the least."""

AFTER_SIGNS = 0.32
"""How far after the clef and signatures a bracket begins that starts with its line..."""
GOES_ON = 0.84
"""...and one that goes on from the line before."""
BEFORE_NOTE = 1.1
"""How far before the middle of a head one begins that starts inside a bar."""

_CLOSED = frozenset({Barline.REPEAT_END, Barline.FINAL})

_DIGITS = 1.27
"""How high the figures are..."""
_LABEL_LEFT, _LABEL_TOP = 0.92, 0.5
"""...and how far inside the bracket's corner, from the middle of its lines."""
_POINT = 0.27
_CLOSE, _APART = 0.06, 0.35
"""The room between a figure and its point, and between one pass and the next."""
_DASH, _DASH_RISE, _DASH_LINE = 0.76, 0.415, 0.17
_PLAIN = re.compile(r"[\d.,–—\-\s]+")
_RANGE = 3
"""From how many passes in a row on only the first and the last are named."""


@dataclass(frozen=True, slots=True)
class _Bracket:
    """One bracket of a line: from the left of its ink to the right, and which ends turn down."""

    left: float
    right: float
    opened: bool
    closed: bool
    label: str


def draw_voltas(canvas: Canvas) -> None:
    """Draw the brackets of a line over the ink it has so far."""
    if not canvas.drawn.staff_numbers:
        return
    run: list[Volta] = []
    for volta in sorted(canvas.score.voltas, key=lambda each: each.start):
        if volta.end <= canvas.start or volta.start >= canvas.end:
            continue
        if run and run[-1].end != volta.start:
            _draw(canvas, [_bracket(canvas, each) for each in run])
            run = []
        run.append(volta)
    _draw(canvas, [_bracket(canvas, each) for each in run])


def _bracket(canvas: Canvas, volta: Volta) -> _Bracket:
    left, opened = canvas.opened + GOES_ON, volta.start >= canvas.start
    if opened:
        left = _begin(canvas, volta.start)
    right, closed = canvas.plan.right, False
    if volta.end <= canvas.end:
        right, closed = _end(canvas, volta.end)
    return _Bracket(left, right, opened, closed, volta.label)


def _begin(canvas: Canvas, position: Fraction) -> float:
    """The left of a bracket: its upright stands on the last stroke of the bar line there."""
    if position == canvas.start:
        return canvas.opened + AFTER_SIGNS
    for bar in canvas.bars:
        if bar.end == position:
            return canvas.plan.barlines[bar.index] + barline_strokes(bar.barline)[1] - LINE
    return _at_note(canvas, position)


def _end(canvas: Canvas, position: Fraction) -> tuple[float, bool]:
    """The right of a bracket, and whether it is closed.

    It ends on the first stroke of the bar line there, or on the last one where the line of
    music ends too.
    """
    for bar in canvas.bars:
        if bar.end == position:
            last = bar is canvas.bars[-1]
            kind = at_line_end(bar.barline) if last else bar.barline
            first, end = barline_strokes(kind)
            x = canvas.plan.barlines[bar.index]
            return x + (end if last else first + LINE), kind in _CLOSED
    return _at_note(canvas, position), False


def _at_note(canvas: Canvas, position: Fraction) -> float:
    later = [onset for onset in canvas.plan.centres if onset >= position]
    return canvas.plan.centres[min(later)] - BEFORE_NOTE if later else canvas.plan.right


def _draw(canvas: Canvas, brackets: Sequence[_Bracket]) -> None:
    """Draw brackets that follow each other, all at the height that clears what is under them."""
    y = canvas.tops[canvas.drawn.staff_numbers[0]] - RISE - HOOK
    parts = [part for bracket in brackets for part in _parts(bracket)]
    for part in parts:
        left, right, foot = _under(canvas, part)
        y = min(y, canvas.sky.highest(left, right) - OUTSIDE_GAP - foot)
    for part in parts:
        canvas.add(part.moved(0.0, y))


def _parts(bracket: _Bracket) -> Iterator[Primitive]:
    """A bracket and its figures, with the middle of its line at 0."""
    left, right, half = bracket.left, bracket.right, LINE / 2
    yield Line(left, 0.0, right, 0.0, LINE)
    if bracket.opened:
        yield Line(left + half, -half, left + half, HOOK, LINE)
        yield from _label(bracket.label, left + half + _LABEL_LEFT)
    if bracket.closed:
        yield Line(right - half, -half, right - half, HOOK, LINE)


def _under(canvas: Canvas, part: Primitive) -> tuple[float, float, float]:
    """From which x to which a part of a bracket stands, and how low it reaches."""
    if isinstance(part, Line):
        half = part.width / 2 if part.y1 != part.y2 else 0.0
        foot = part.y2 if part.y1 != part.y2 else part.y1 + part.width / 2
        return part.x1 - half, part.x2 + half, foot
    if isinstance(part, Glyph):
        box = metrics.box(part.name)
        reach = (box.left * part.scale, box.right * part.scale, box.bottom * part.scale)
        return part.x + reach[0], part.x + reach[1], part.y + reach[2]
    assert isinstance(part, Text)
    return part.x, part.x + canvas.words_width(part.text, part.size), part.y


def _label(label: str, x: float) -> Iterator[Primitive]:
    """The passes in the music's own figures, ``1.2.`` or ``1.–3.``; other words as words."""
    foot = _LABEL_TOP + _DIGITS
    numbers = volta_numbers(label) if _PLAIN.fullmatch(label) else []
    if not numbers:
        size = WORDS * magnified(-2)
        yield Text(x, _LABEL_TOP + 0.72 * size, label, size)
        return
    for place, passes in enumerate(_named(numbers)):
        x += _APART if place else 0.0
        for index, number in enumerate(passes):
            if index:
                yield Line(x, foot - _DASH_RISE, x + _DASH, foot - _DASH_RISE, _DASH_LINE)
                x += _DASH + _CLOSE
            for digit in str(number):
                box = metrics.box(f"timeSig{digit}")
                scale = _DIGITS / (box.bottom - box.top)
                yield Glyph(
                    x - box.left * scale, foot - box.bottom * scale, f"timeSig{digit}", scale
                )
                x += (box.right - box.left) * scale + _CLOSE
            point = metrics.box("augmentationDot")
            scale = _POINT / (point.right - point.left)
            yield Glyph(x - point.left * scale, foot - _POINT / 2, "augmentationDot", scale)
            x += _POINT + (_CLOSE if len(passes) > 1 and not index else 0.0)


def _named(numbers: Sequence[int]) -> Iterator[tuple[int, ...]]:
    """The passes as they are named: each alone, or the first and the last of many in a row."""
    for _, run in groupby(enumerate(sorted(set(numbers))), key=lambda each: each[1] - each[0]):
        row = [number for _, number in run]
        if len(row) >= _RANGE:
            yield row[0], row[-1]
        else:
            yield from ((number,) for number in row)
