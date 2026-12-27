"""The dots after notes and rests: one a space, in one column for all the voices of a staff.

The heads of a chord may stand nearer than their dots can, so the dots push one another up and
down until each has a space of its own, moving as little as they can, as LilyPond's do.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction

from euterpes.core.engraving import metrics
from euterpes.core.engraving.canvas import Canvas
from euterpes.core.engraving.notation import y_of
from euterpes.core.engraving.primitives import Glyph
from euterpes.core.model import Event

_GAP, _APART = 0.3, 0.5
"""From the heads to the first dot, and from one dot to the next, each from where it begins."""
_NEAR_GAP, _NEAR_APART = 0.475, 0.9
"""The same where a file places its lines: LilyPond's own."""
_HEAD_HALF = 0.55
"""How far over and under its middle a head keeps a dot off."""
_FLAG_WIDTH = 0.89
_FLAG_LENGTHS = {1: 3.04, 2: 3.54, 3: 4.29}
_LONGEST_FLAG = 5.29
"""How far LilyPond's flags reach right of an upward stem, and down from its end."""


@dataclass(frozen=True, slots=True)
class _Dotted:
    """A head or a rest with dots: where it stands, and whether its dots leave a line downward."""

    event: Event
    position: int
    left: float
    down: bool


@dataclass(slots=True)
class _Moment:
    """What begins together on a staff.

    Attributes:
        top: The y of the staff's top line.
        dotted: The heads and rests that have dots.
        right: The right edge of those heads.
        ink: What else a dot at its height stands past: its right edge, its top and its bottom.
    """

    top: float
    dotted: list[_Dotted] = field(default_factory=list)
    right: float = float("-inf")
    ink: list[tuple[float, float, float]] = field(default_factory=list)


class DotDrawer:
    """Draws the dots of one line of music, once all its heads stand."""

    def __init__(self, canvas: Canvas) -> None:
        self._canvas = canvas
        self._near = canvas.manner.near
        self._moments: dict[tuple[int, Fraction], _Moment] = {}
        self._ends: dict[tuple[int, Fraction], float] = {}

    def add(
        self, staff: int, event: Event, heads: Sequence[tuple[int, float, float]], down: bool
    ) -> None:
        """The heads of a note, or a rest, each with its staff position and its two edges."""
        moment = self._moment(staff, event.onset)
        if event.duration.dots:
            moment.right = max(moment.right, *(right for _position, _left, right in heads))
            taken = {(dotted.position, dotted.left) for dotted in moment.dotted}
            moment.dotted += [  # a head that two voices share has its dots once
                _Dotted(event, position, left, down)
                for position, left, _right in heads
                if (position, left) not in taken
            ]
        if self._near:
            for position, _left, right in heads:
                y = y_of(position, moment.top)
                moment.ink.append((right, y - _HEAD_HALF, y + _HEAD_HALF))

    def add_flag(self, staff: int, event: Event, flags: int, left: float, end: float) -> None:
        """The flag of an upward stem: the stem's left edge, and where it ends."""
        if self._near:
            foot = end + _FLAG_LENGTHS.get(flags, _LONGEST_FLAG)
            self._moment(staff, event.onset).ink.append((left + _FLAG_WIDTH, end, foot))

    def _moment(self, staff: int, onset: Fraction) -> _Moment:
        return self._moments.setdefault((staff, onset), _Moment(self._canvas.tops[staff]))

    def draw(self) -> None:
        """Every dot of the line."""
        gap, apart = (_NEAR_GAP, _NEAR_APART) if self._near else (_GAP, _APART)
        for key, moment in self._moments.items():
            if not moment.dotted:
                continue
            places = dot_places([(dotted.position, dotted.down) for dotted in moment.dotted])
            heights = [y_of(place, moment.top) for place in places]
            reached = [
                right
                for right, top, bottom in moment.ink
                if any(top < height < bottom for height in heights)
            ]
            first = max(moment.right, *reached, float("-inf")) + gap
            for dotted, height in zip(moment.dotted, heights, strict=True):
                for index in range(dotted.event.duration.dots):
                    x = first + index * apart
                    self._canvas.add(Glyph(x, height, "augmentationDot", event_id=dotted.event.id))
                    end = x + metrics.box("augmentationDot").right
                    self._ends[key] = max(end, self._ends.get(key, end))

    def end(self, staff: int, onset: Fraction) -> float | None:
        """Where the dots of a moment end, or None where it has none."""
        return self._ends.get((staff, onset))


def dot_places(heads: Sequence[tuple[int, bool]]) -> list[int]:
    """The staff position of the dot after each head: in a space, and each in its own.

    A head is given by its position and whether its dot leaves a line downward, as a lower
    voice's does. Where two dots would share a space, those already there make room, upward or
    downward, whichever moves the dots less.
    """
    row: dict[int, int] = {}
    for index in sorted(range(len(heads)), key=lambda index: heads[index][0]):
        at = heads[index][0]
        row = _made_free(row, at, heads)
        row[at] = index
        if at % 2 == 0:  # on a line
            row = _made_free(row, at, heads)
    found = {index: at for at, index in row.items()}
    return [found[index] for index in range(len(heads))]


def _made_free(row: dict[int, int], at: int, heads: Sequence[tuple[int, bool]]) -> dict[int, int]:
    """The dots with none left at a place: moved up or down from it, whichever is the less bad."""
    if at not in row:
        return row

    def badness(moved: dict[int, int]) -> int:
        total = 0
        for place, index in moved.items():
            step = place - heads[index][0]
            wanted = step < 0 if heads[index][1] else step > 0
            total += 2 * step * step + (not wanted)
        return total

    return min(_shifted(row, at, -1), _shifted(row, at, 1), key=badness)


def _shifted(row: dict[int, int], at: int, way: int) -> dict[int, int]:
    """The dots with the one at a place moved a space up (1) or down (-1), and all in its way."""
    moved: dict[int, int] = {}
    push = 0
    for place in sorted(row, reverse=way < 0):
        if place == at:
            push = 2 * way
            moved[place + (way if place % 2 == 0 else push)] = row[place]
        else:
            push = push if place in moved else 0
            moved[place + push] = row[place]
    return moved
