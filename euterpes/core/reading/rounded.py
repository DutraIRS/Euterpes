"""Lines and beams that are drawn as the outline of what the pen leaves, with its round corners.

LilyPond's PostScript draws a beam's four corners with a round pen. A program that prints the page
anew, and LilyPond's own Cairo output, draw the edge of that ink instead: four straight sides and
four small arcs. With its corners made sharp it is the shape that is meant. A ledger line is one
stroke of a pen as thick as it: the arcs at each of its ends meet, and it is that stroke again.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise
from math import dist

from euterpes.core.reading.page import Stroke

_ARC = 0.5
"""How far apart the ends of an arc at a corner are at most, in millimetres."""
_MEET = 0.02
"""How near the arcs of a round end come to one another, in millimetres."""

_Point = tuple[float, float]


def with_sharp_corners(stroke: Stroke) -> Stroke:
    """A shape of four sides without the arcs at its corners; any other, as a dot, as it is.

    One whose two ends are round all over is the line of a pen.
    """
    codes, points = stroke.codes, stroke.points
    if not stroke.filled or codes.count("C") != 12 or codes.count("M") != 1:
        return stroke
    corners: list[_Point] = []
    arcs: list[tuple[_Point, _Point]] = []
    number = 1
    while number < len(codes):
        if codes[number] != "C":
            number += 1
            continue
        corner = _corner(points[number - 1], *points[number : number + 3])
        if corner is None:
            return stroke
        corners.append(corner)
        arcs.append((points[number - 1], points[number + 2]))
        number += 3
    sides = [dist(one[1], two[0]) for one, two in pairwise([*arcs, arcs[0]])]
    if max(sides) <= _MEET or not any(dist(a, b) > _ARC for a, b in pairwise(corners)):
        return stroke
    return _pen_line(corners, arcs) or Stroke(
        "MLLLL", (*corners, corners[0]), stroke.width, True, stroke.dashed
    )


def _pen_line(corners: Sequence[_Point], arcs: Sequence[tuple[_Point, _Point]]) -> Stroke | None:
    """The line of a pen whose round ends the arcs draw, two at each end; None for a beam."""
    for first in (0, 1):
        ends = [(first, first + 1), (first + 2, (first + 3) % 4)]
        if all(dist(arcs[one][1], arcs[two][0]) <= _MEET for one, two in ends):
            thick = dist(corners[first], corners[first + 1])
            (ax, ay), (bx, by) = (
                ((corners[a][0] + corners[b][0]) / 2, (corners[a][1] + corners[b][1]) / 2)
                for a, b in ends
            )
            part = thick / 2 / dist((ax, ay), (bx, by))
            along, down = part * (bx - ax), part * (by - ay)
            return Stroke("ML", ((ax + along, ay + down), (bx - along, by - down)), thick)
    return None


def _corner(begin: _Point, leaves: _Point, comes: _Point, end: _Point) -> _Point | None:
    """Where the two sides that an arc joins would meet; None for a curve that is no corner."""
    if dist(begin, end) > _ARC:
        return None
    ax, ay = leaves[0] - begin[0], leaves[1] - begin[1]
    bx, by = comes[0] - end[0], comes[1] - end[1]
    turn = ax * by - ay * bx
    if abs(turn) < 1e-9:
        return None
    along = ((end[0] - begin[0]) * by - (end[1] - begin[1]) * bx) / turn
    return begin[0] + along * ax, begin[1] + along * ay
