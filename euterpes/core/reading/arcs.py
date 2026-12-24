"""The curves of the slurs and ties of a page, those drawn in dashes or dots too."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise, product
from math import atan2, degrees, dist

from euterpes.core.reading.page import Page, Stroke, once_a_page

_CURVE_CODES = ("MCCCLCCC", "MCCCCCC")

type _Point = tuple[float, float]


@dataclass(frozen=True, slots=True)
class Arc:
    """A slur's or a tie's curve.

    Attributes:
        left: Its left end, as (x, y).
        right: Its right end.
        up: Whether it bends upward (its middle is higher on the page than its ends).
    """

    left: tuple[float, float]
    right: tuple[float, float]
    up: bool


@dataclass(frozen=True, slots=True)
class _Piece:
    """A curve as it is drawn: where it begins and ends, and the height it bends to."""

    first: _Point
    last: _Point
    bend: float

    @property
    def middle(self) -> _Point:
        return (self.first[0] + self.last[0]) / 2, (self.first[1] + self.last[1]) / 2


TINY = 0.3
"""A curve shorter than this, in millimetres, is a tie or nothing: no slur is drawn so short. The
tie of a note set aside in its chord may be hardly more than a dot."""
_DASH = 1.5
"""How long, in millimetres, the dashes and dots of a curve are at most. No curve is so short."""
_APART = 3.0
"""How far each is from the next at most."""
_BEND = 50.0
"""How many degrees the way from one to the next turns at most."""
_STRAIGHT = 5.0
"""How many degrees it may turn against the curve: a page is drawn to so many hundredths."""


@once_a_page
def arcs(page: Page) -> tuple[Arc, ...]:
    """The slurs' and ties' curves of a page."""
    pieces = [
        _Piece(stroke.points[0], stroke.points[3], (stroke.points[1][1] + stroke.points[2][1]) / 2)
        for stroke in page.strokes
        if stroke.shape == "curve" and stroke.filled and _outline(stroke) in _CURVE_CODES
    ]
    found = []
    for run in _runs(pieces):
        if len(run) > 2:
            found.append(_whole(run))
            continue
        for piece in run:
            left, right = sorted((piece.first, piece.last))
            if right[0] - left[0] >= TINY / 3:
                found.append(Arc(left, right, piece.bend < piece.middle[1]))
    return tuple(found)


def _outline(stroke: Stroke) -> str:
    """The codes of a shape, without a last side that only closes it."""
    return stroke.codes[: len(stroke.corners)]


def _runs(pieces: Sequence[_Piece]) -> list[list[_Piece]]:
    """The curves of a page, the dashes and dots of one after another together."""
    found: list[list[_Piece]] = []
    for piece in pieces:
        if found and _goes_on(found[-1], piece):
            found[-1].append(piece)
        else:
            found.append([piece])
    return found


def _whole(run: Sequence[_Piece]) -> Arc:
    """The curve that dashes or dots draw."""
    left, right = min(run[0], run[-1], key=_begins), max(run[0], run[-1], key=_ends)
    ends = min(left.first, left.last), max(right.first, right.last)
    height = sum(piece.middle[1] for piece in run) / len(run)
    return Arc(*ends, height < (ends[0][1] + ends[1][1]) / 2)


def _begins(piece: _Piece) -> float:
    return min(piece.first[0], piece.last[0])


def _ends(piece: _Piece) -> float:
    return max(piece.first[0], piece.last[0])


def _goes_on(run: Sequence[_Piece], piece: _Piece) -> bool:
    """Whether a curve is the next dash of the one drawn just before.

    It is near its end, on the same way across, and turns as that curve has turned so far.
    """
    before = run[-1]
    if min(dist(each.first, each.last) for each in (before, piece)) > _DASH:
        return False
    ends = product((before.first, before.last), (piece.first, piece.last))
    if min(dist(*each) for each in ends) > _APART:
        return False
    middles = [each.middle for each in (*run[-3:], piece)]
    steps = [(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in pairwise(middles)]
    across, up = steps[-1]
    if abs(across) < 0.25 * abs(up):
        return False
    turns = [_turn(*each) for each in pairwise(steps)]
    one_way = not turns or min(turns) >= -_STRAIGHT or max(turns) <= _STRAIGHT
    return one_way and all(abs(turn) <= _BEND for turn in turns)


def _turn(one: _Point, other: _Point) -> float:
    """How many degrees a way turns, from one step to the next; which way, by its sign."""
    across, along = one[0] * other[1] - one[1] * other[0], one[0] * other[0] + one[1] * other[1]
    return degrees(atan2(across, along))
