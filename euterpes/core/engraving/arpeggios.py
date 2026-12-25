r"""The sign of a rolled chord: a wavy line before it.

Where the file places its lines it is LilyPond's, with an arrow at an end or without.

A bracket or a parenthesis in its place asks for the notes together. Where a file joins them
(``\set PianoStaff.connectArpeggios = ##t``), those of one moment are a single line through all
the staves of the brace, which stands before the leftmost of their heads and accidentals.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction

from euterpes.core.engraving.analysis import Placed
from euterpes.core.engraving.canvas import Canvas
from euterpes.core.engraving.notation import y_of
from euterpes.core.engraving.primitives import Curve, Line, Polygon
from euterpes.core.model import Event

_GAP = 0.45
"""How far before a chord, or its accidentals, the middle of the wavy line stands."""
_REACH = 0.6
"""How far past the middle of the outer heads it goes."""
_STEP, _SWING, _LINE = 0.5, 0.22, 0.16
"""The height of each stroke of the wave, half its swing, and its thickness."""

_NEAR_GAP = 0.5
"""How far before a chord LilyPond's sign ends."""
_WIDTH = 0.8
"""How wide its wave is, one of whose turns is a staff space high."""
_BEYOND, _SECOND_BEYOND = 0.5, 1.0
"""How far under the lowest head the wave begins, and where the heads are closer than a third."""
_TIP = 0.22
"""How far past its last turn the wave tapers out, at either end."""
_PEN = (0.10, 0.16)
"""Half the width of the wave where it crosses its middle, and what it swells by at its turns."""
_SIDEWAYS = 0.17
"""How far to either side the middle of the wave swings."""
_POINTED = 0.4
"""How wide its tips are, by its width before them."""

_ARROWS = frozenset({"up", "down"})
_HEAD = ((0.0, -0.22), (0.64, 0.8), (0.21, 0.64), (-0.28, 0.67), (-0.64, 0.8))
"""An arrow's head, from the middle of the line and the top of its last turn."""
_BARB = 0.6
"""Where under that top the wave begins under an arrow's head."""

_BESIDE = 0.55
"""How far before a chord a bracket or a parenthesis ends."""
_BRACKET, _HOOK, _RULE = 0.7, 0.4, 0.1
"""How far a bracket reaches past the outer heads, how long its ends are, and its thickness."""
_PARENTHESIS = 0.13
"""How far under the middle of the outer heads the ends of a parenthesis stand."""
_THICKNESS = 0.175
"""How thick it is in its middle."""
_FURTHEST, _STEEPNESS, _INWARD = 1.5, 1 / 3, 3.1
"""How far it bows at most, how steeply it begins to, and how soon: as a slur on its end."""


@dataclass(slots=True)
class _Joined:
    """The arpeggios of one moment that are one line: their edge, top and bottom heads."""

    events: list[Event] = field(default_factory=list)
    edge: float = math.inf
    top: float = math.inf
    bottom: float = -math.inf


class ArpeggioDrawer:
    """Draws the arpeggios of one line of music."""

    def __init__(self, canvas: Canvas) -> None:
        self._canvas = canvas
        self._joined: dict[tuple[int, Fraction], _Joined] = {}

    def add(self, item: Placed, places: Sequence[int], edge: float) -> None:
        """The arpeggio of a chord, whose heads and accidentals begin at ``edge``."""
        event, top = item.event, self._canvas.top(item.staff)
        highest, lowest = y_of(max(places), top), y_of(min(places), top)
        if not self._canvas.manner.near:
            self._zigzag(event, edge - _GAP, highest - _REACH, lowest + _REACH)
            return
        group = self._group_of(item.staff.number) if event.arpeggio_joined else None
        if group is None:
            self._draw(event, event.arpeggio_shape, edge, highest, lowest)
            return
        joined = self._joined.setdefault((group, event.onset), _Joined())
        joined.events.append(event)
        joined.edge = min(joined.edge, edge)
        joined.top, joined.bottom = min(joined.top, highest), max(joined.bottom, lowest)

    def draw_joined(self) -> None:
        """The lines through several staves, once these have their places.

        Nothing else makes room for them between the staves: they are drawn after all of it.
        """
        for each in self._joined.values():
            shape = each.events[0].arpeggio_shape if len(each.events) == 1 else ""
            self._draw(each.events[0], shape, each.edge, each.top, each.bottom)

    def _group_of(self, staff: int) -> int | None:
        """The innermost group of staves that a staff is in, by its place among them."""
        groups = self._canvas.score.groups
        around = [n for n, group in enumerate(groups) if staff in group.staves]
        return min(around, key=lambda n: len(groups[n].staves), default=None)

    def _draw(self, event: Event, shape: str, edge: float, top: float, bottom: float) -> None:
        """One sign, from the middle of its highest head to that of its lowest."""
        if shape == "bracket":
            self._bracket(event, edge, top - _BRACKET, bottom + _BRACKET)
        elif shape == "parenthesis":
            ends = top + _PARENTHESIS, bottom + _PARENTHESIS
            self._canvas.add(_bowed(edge - _BESIDE, *ends, event.id))
        else:
            self._wave(event, shape, edge - _NEAR_GAP - _WIDTH / 2, top, bottom)

    def _bracket(self, event: Event, edge: float, top: float, foot: float) -> None:
        """The line and its two short ends, that point to the chord."""
        right = edge - _BESIDE
        left = right - _HOOK
        self._canvas.add(Line(left, top, right, top, _RULE, event.id))
        self._canvas.add(Line(left, top, left, foot, _RULE, event.id))
        self._canvas.add(Line(left, foot, right, foot, _RULE, event.id))

    def _wave(self, event: Event, shape: str, x: float, top: float, bottom: float) -> None:
        """As LilyPond's: whole turns, from under the lowest head up to the highest or past it."""
        close = bottom - top < 1
        foot = bottom + (_SECOND_BEYOND if close else _BEYOND)
        turns = 2 if close else math.ceil(bottom - top + _BEYOND - 1e-6)
        begins = _BARB if shape == "up" else -_TIP
        ends = turns - _BARB if shape == "down" else turns + _TIP
        self._canvas.add(Polygon(_waved(x, foot - turns, turns, (begins, ends)), event.id))
        if shape in _ARROWS:
            self._canvas.add(_arrow(x, foot - turns if shape == "up" else foot, shape, event.id))

    def _zigzag(self, event: Event, x: float, y: float, foot: float) -> None:
        """The house's own: a wavy line in slanted strokes, whatever the sign."""
        side = 1.0
        while y < foot:
            following = min(y + _STEP, foot)
            left, right = x - side * _SWING, x + side * _SWING
            self._canvas.add(Line(left, y, right, following, _LINE, event.id))
            y, side = following, -side


def _waved(
    x: float, top: float, turns: int, between: tuple[float, float]
) -> tuple[tuple[float, float], ...]:
    """The outline of a wave drawn with a broad pen, down one of its edges and up the other."""
    begins, ends = between
    steps = max(round((ends - begins) * 12), 2)
    left, right = [], []
    for step in range(steps + 1):
        y = begins + (ends - begins) * step / steps
        middle = x + _SIDEWAYS * math.sin(2 * math.pi * y)
        half = _PEN[0]
        if 0 <= y <= turns:
            half += _PEN[1] * abs(math.sin(math.pi * y))
        elif step in (0, steps):
            half *= _POINTED
        left.append((middle - half, top + y))
        right.append((middle + half, top + y))
    return (*left, *reversed(right))


def _arrow(x: float, y: float, shape: str, event_id: int) -> Polygon:
    """The head at the upper or at the lower end of a wavy line."""
    way = 1 if shape == "up" else -1
    return Polygon(tuple((x + dx, y + way * dy) for dx, dy in _HEAD), event_id)


def _bowed(x: float, top: float, foot: float, event_id: int) -> Curve:
    """A parenthesis: a slur on its end, that bows to the left as one of its length does."""
    length = foot - top
    most = 2 * _FURTHEST / math.pi
    bow = most * math.atan(_STEEPNESS * length / most)
    inward = length / (length / (2 * _FURTHEST) + _INWARD)
    controls = (x - bow, top + inward), (x - bow, foot - inward)
    return Curve((x, top), *controls, (x, foot), _THICKNESS, event_id)
