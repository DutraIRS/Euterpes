"""The arcs of ties and slurs: their points, and how one keeps outside another."""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from dataclasses import replace
from itertools import pairwise

from euterpes.core.engraving.primitives import Curve

_CLEAR = 0.4
"""The least room, in staff spaces, between an arc and one it runs around."""
_STEP = 0.25
"""How far an arc is moved out at a time."""
_TRIES = 12
_REACH = 4.0
"""An arc further inside than this is not one this arc runs around: it is on another staff."""
_PIECE = 0.5
"""How long the pieces are that a curve's ink is told by."""
_ABUT = 0.3
"""Ends closer than this meet: an arc that starts where another stops is drawn a little apart."""


def along(curve: Curve, steps: int = 14) -> list[tuple[float, float]]:
    """Points along a curve, to tell whether it runs through something."""
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = curve.start, curve.control1, curve.control2, curve.end
    points = []
    for step in range(steps + 1):
        t = step / steps
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3
        points.append((a * x0 + b * x1 + c * x2 + d * x3, a * y0 + b * y1 + c * y2 + d * y3))
    return points


def boxes(curve: Curve) -> Iterator[tuple[float, float, float, float]]:
    """The left, right, top and bottom of a curve's ink, a short piece of it at a time."""
    half = curve.thickness / 2
    steps = max(8, math.ceil(abs(curve.end[0] - curve.start[0]) / _PIECE))
    for (x1, y1), (x2, y2) in pairwise(along(curve, steps)):
        yield min(x1, x2), max(x1, x2), min(y1, y2) - half, max(y1, y2) + half


def bulge(curve: Curve) -> float:
    """Which way a curve bows: -1 up the page, 1 down it."""
    up = (curve.control1[1] + curve.control2[1]) < (curve.start[1] + curve.end[1])
    return -1.0 if up else 1.0


def width(curve: Curve) -> float:
    """How far a curve reaches along its line."""
    return curve.end[0] - curve.start[0]


def outside(arc: Curve, inner: Sequence[Curve]) -> Curve:
    """``arc`` moved clear of the ties and shorter slurs it runs around.

    Only arcs bowing the same way matter. An end that would sit on theirs moves out from the
    notes, and the middle bows deeper where one of them comes too close, so that a tie stays
    by its heads, a slur goes round it and a phrasing slur round both.
    """
    side = bulge(arc)
    near = [
        other
        for other in inner
        if bulge(other) == side
        and other.start[0] < arc.end[0] + _ABUT
        and other.end[0] > arc.start[0] - _ABUT
    ]
    for other in near:
        arc = _parted(arc, other)
    points = [point for other in near for point in along(other)]
    for _ in range(_TRIES):
        first, last = _crowded(arc, points, side)
        if not (first or last):
            break
        arc = _moved(arc, side * _STEP * first, side * _STEP * last)
    return arc


def _parted(arc: Curve, other: Curve) -> Curve:
    """``arc`` with an end drawn in, where it would touch the end of one it follows or leads."""
    if abs(other.end[0] - arc.start[0]) < _ABUT:
        arc = replace(arc, start=(arc.start[0] + _ABUT, arc.start[1]))
    if abs(other.start[0] - arc.end[0]) < _ABUT:
        arc = replace(arc, end=(arc.end[0] - _ABUT, arc.end[1]))
    return arc


def _crowded(arc: Curve, points: list[tuple[float, float]], side: float) -> tuple[bool, bool]:
    """Whether any of ``points`` is too close to the arc near its start, and near its end."""
    line = along(arc, 40)
    first = last = False
    for x, y in points:
        if not arc.start[0] <= x <= arc.end[0]:
            continue
        height = next((here for there, here in line if there >= x), line[-1][1])
        if -_REACH < side * (height - y) < _CLEAR:
            share = (x - arc.start[0]) / max(width(arc), 0.01)
            first = first or share < 2 / 3
            last = last or share > 1 / 3
    return first, last


def _moved(arc: Curve, first: float, last: float) -> Curve:
    """The arc with its start moved down by ``first`` and its end by ``last``."""
    return replace(
        arc,
        start=(arc.start[0], arc.start[1] + first),
        control1=(arc.control1[0], arc.control1[1] + first),
        control2=(arc.control2[0], arc.control2[1] + last),
        end=(arc.end[0], arc.end[1] + last),
    )
