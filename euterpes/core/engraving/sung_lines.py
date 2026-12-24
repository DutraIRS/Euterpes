"""The syllables under the staves of a file that places its own lines, as LilyPond sets them.

A syllable stands under the middle of its note, or begins at its left where it is held over
others. A hyphen is centred between two syllables, and there are more of them where these are far
apart; the line of a held syllable ends with its last note. Both go on over the end of a line of
music where the notes they are held over do.

The numbers are LilyPond 2.26's, read from its PDF in staff spaces.
"""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from euterpes.core.engraving import metrics
from euterpes.core.engraving.canvas import Canvas
from euterpes.core.engraving.notation import notehead
from euterpes.core.engraving.primitives import Anchor, Line, Text
from euterpes.core.lyrics import Sung
from euterpes.core.model import Event, Staff

ROUND = 0.03
"""How far round letters reach under the line of the others."""
STAFF_EDGE = 0.05
"""Half of a staff line's thickness."""

HYPHEN, SHORTEST_HYPHEN = 0.66, 0.3
"""How long a hyphen is, and how short at least where there is less room; with less, none."""
HYPHEN_PAD = 0.07
"""The room a hyphen keeps from the syllables beside it."""
HYPHEN_EACH = 10.0
"""How far apart several hyphens between two syllables are."""
HYPHEN_RISE, HYPHEN_WIDE = 0.485, 0.13
"""How far over the line of the letters the middle of a hyphen is, and how thick it is."""
HELD_PAD = 0.1
"""The room the line of a held syllable keeps from the syllables beside it."""
HELD_RISE, HELD_WIDE = 0.04, 0.08
"""How far over the line of the letters the middle of such a line is, and how thick it is."""


@dataclass(frozen=True, slots=True)
class _Set:
    """A syllable with the edges of its letters; nothing of it where it began on a line before."""

    sung: Sung
    left: float | None = None
    right: float | None = None


class SungLines:
    """Draws the syllables under one staff of a line of music."""

    def __init__(self, canvas: Canvas, staff: Staff) -> None:
        self._canvas, self._staff = canvas, staff
        self._sung = [self._set(each) for each in canvas.analysis.sung(staff) if self._here(each)]

    def draw(self, following: Staff | None) -> None:
        """Draw them, line by line; ``following`` is the next staff of the line of music."""
        if not self._sung:
            return
        drawn: list[Text | Line] = []
        for verse in sorted({each.sung.syllable.verse for each in self._sung}):
            line = [each for each in self._sung if each.sung.syllable.verse == verse]
            drawn.extend(self._line(line, verse * self._canvas.manner.verse))
        first = self._first(drawn, following)
        for item in drawn:
            self._canvas.add(item.moved(0.0, first))

    def _here(self, sung: Sung) -> bool:
        """Whether a syllable is sung on this line, or held on into it."""
        canvas = self._canvas
        return sung.event.onset < canvas.end and sung.last.onset >= canvas.start

    def _begins_here(self, event: Event | None) -> bool:
        return event is not None and self._canvas.start <= event.onset < self._canvas.end

    def _set(self, sung: Sung) -> _Set:
        if not self._begins_here(sung.event):
            return _Set(sung)
        canvas = self._canvas
        style = canvas.manner.sung_style
        wide = canvas.words_width(sung.syllable.text, canvas.manner.lyrics, style.bold)
        middle = canvas.plan.centres[sung.event.onset]
        held = sung.last is not sung.event
        left = middle - (_half(sung.event) if held else wide / 2)
        return _Set(sung, left, left + wide)

    def _first(self, drawn: Sequence[Text | Line], following: Staff | None) -> float:
        """How low the first line of them stands under the staff.

        They keep to one distance from their staff. Where the next one or its notes come near
        they stand nearer, but always clear of all that reaches below their own, however little
        room is left. Their hyphens and held lines keep as clear of it as their letters.
        """
        canvas, own = self._canvas, self._staff.number
        shape = [box for item in drawn for box in canvas.boxes(item)]
        lowest, highest = canvas.tops[own] + 2 + canvas.manner.sung, -math.inf
        if following is not None:
            for box in shape:
                over = [top for top, _bottom in canvas.ink_on(following.number, box)]
                edge = min([canvas.tops[following.number] - STAFF_EDGE, *over])
                lowest = min(lowest, edge - canvas.manner.sung_over - ROUND - box.bottom)
        for box in shape:
            feet = [bottom for _top, bottom in canvas.ink_on(own, box)]
            edge = max([canvas.tops[own] + 4 + STAFF_EDGE, *feet])
            highest = max(highest, edge + canvas.manner.sung_room - box.top)
        return max(highest, lowest)

    def _line(self, line: Sequence[_Set], y: float) -> Iterator[Text | Line]:
        """One line of words with its hyphens and held lines, on ``y``."""
        manner = self._canvas.manner
        for each, after in zip(line, [*line[1:], None], strict=True):
            if each.left is not None:
                words = each.sung.syllable.text
                yield Text(each.left, y, words, manner.lyrics, Anchor.LEFT, manner.sung_style)
            if each.sung.syllable.hyphen:
                yield from self._hyphens(each, after, y - HYPHEN_RISE)
            elif each.sung.syllable.extender:
                yield from self._held(each, after, y - HELD_RISE)

    def _hyphens(self, each: _Set, after: _Set | None, y: float) -> Iterator[Line]:
        left = self._canvas.opened if each.right is None else each.right
        right = self._canvas.plan.right if after is None or after.left is None else after.left
        length = min(HYPHEN, right - left - 2 * HYPHEN_PAD)
        if length < SHORTEST_HYPHEN:
            return
        count = max(1, round((right - left) / HYPHEN_EACH))
        first = (left + right - (count - 1) * HYPHEN_EACH) / 2
        for number in range(count):
            x = first + number * HYPHEN_EACH
            yield Line(x - length / 2, y, x + length / 2, y, HYPHEN_WIDE)

    def _held(self, each: _Set, after: _Set | None, y: float) -> Iterator[Line]:
        """The line after a held syllable, to the end of its last note or to the next syllable."""
        plan = self._canvas.plan
        left = each.right
        if left is None:  # it goes on from the line of music before
            left = min(plan.centres[event.onset] - _half(event) for event in self._held_over(each))
        right = plan.right if after is None or after.left is None else after.left
        right -= HELD_PAD
        last = each.sung.last
        if last is not each.sung.event and self._begins_here(last):
            right = min(right, plan.centres[last.onset] + _half(last))
        if right > left + HELD_PAD:
            yield Line(left + HELD_PAD, y, right, y, HELD_WIDE)

    def _held_over(self, each: _Set) -> list[Event]:
        """The notes of this line that a syllable of one before is held over."""
        return [event for event in each.sung.held if self._begins_here(event)]


def _half(event: Event) -> float:
    return metrics.box(notehead(event.duration)).width / 2
