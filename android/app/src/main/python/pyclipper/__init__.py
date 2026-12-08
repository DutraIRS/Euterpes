"""The part of ``pyclipper`` RapidOCR uses: a closed polygon grown outward with round corners.

``pyclipper`` (Clipper's Python binding) has no Android build for Chaquopy's Python, so this
module stands in for it inside the app. RapidOCR grows each box of words it finds a little
before reading it (``DBPostProcess.unclip``), then keeps the smallest rectangle around the grown
shape. Its boxes are rectangles, so only a convex polygon need be grown: each side moves out by
the distance, and each corner becomes an arc, in the steps Clipper takes, its points rounded to
whole numbers as Clipper's are. A corner that turns inward, which a convex polygon has none of,
keeps the point itself between the two moved sides, as Clipper does before tidying the shape.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

JT_SQUARE, JT_ROUND, JT_MITER = 0, 1, 2
ET_CLOSEDPOLYGON, ET_CLOSEDLINE, ET_OPENBUTT, ET_OPENSQUARE, ET_OPENROUND = 0, 1, 2, 3, 4

_ARC_TOLERANCE = 0.25
"""How far, at most, Clipper lets an arc's straight steps stray from the circle."""


def _rounded(value: float) -> int:
    """A number rounded half away from zero, as Clipper rounds."""
    return int(value - 0.5) if value < 0 else int(value + 0.5)


class PyclipperOffset:
    """Polygons to grow (or shrink), with ``AddPath`` and ``Execute`` as pyclipper's."""

    def __init__(self, miter_limit: float = 2.0, arc_tolerance: float = _ARC_TOLERANCE) -> None:
        self.MiterLimit = miter_limit
        self.ArcTolerance = arc_tolerance
        self._paths: list[list[tuple[int, int]]] = []

    def AddPath(self, path: Sequence[Sequence[float]], join_type: int, end_type: int) -> None:  # noqa: N802 - pyclipper's name
        """Add a polygon to grow; RapidOCR's kind only: closed, its corners rounded."""
        if join_type != JT_ROUND or end_type != ET_CLOSEDPOLYGON:
            raise NotImplementedError("pyclipper on Android: only closed polygons, round joins")
        points: list[tuple[int, int]] = []
        for x, y in path:
            point = (int(x), int(y))  # Clipper's whole numbers, cut as pyclipper casts them
            if not points or point != points[-1]:
                points.append(point)
        while len(points) > 1 and points[0] == points[-1]:
            points.pop()
        if len(points) >= 3:
            self._paths.append(points)

    def Clear(self) -> None:  # noqa: N802 - pyclipper's name
        """Forget the polygons added."""
        self._paths = []

    def Execute(self, delta: float) -> list[list[list[int]]]:  # noqa: N802 - pyclipper's name
        """Each polygon added, grown by ``delta``: its corners as lists of two whole numbers."""
        return [_grown(path, float(delta), self.ArcTolerance) for path in self._paths]


def _grown(path: list[tuple[int, int]], delta: float, tolerance: float) -> list[list[int]]:
    """One polygon moved out by ``delta`` (in by a negative one), its corners rounded."""
    area = sum(
        x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(path, path[1:] + path[:1], strict=True)
    )
    if area < 0:  # counter-clockwise, so that each side's normal points out
        path = path[::-1]
    if delta == 0:
        return [list(point) for point in path]
    count = len(path)
    normals = []
    for index, (x0, y0) in enumerate(path):
        x1, y1 = path[(index + 1) % count]
        length = math.hypot(x1 - x0, y1 - y0)
        normals.append(((y1 - y0) / length, -(x1 - x0) / length))
    if tolerance <= 0:
        tolerance = _ARC_TOLERANCE
    tolerance = min(tolerance, abs(delta) * _ARC_TOLERANCE)
    steps = math.pi / math.acos(1 - tolerance / abs(delta))
    sin, cos = math.sin(2 * math.pi / steps), math.cos(2 * math.pi / steps)
    if delta < 0:
        sin = -sin
    per_radian = steps / (2 * math.pi)
    out: list[list[int]] = []
    for here in range(count):
        before = (here - 1) % count
        px, py = path[here]
        (bx, by), (hx, hy) = normals[before], normals[here]
        turn = bx * hy - hx * by
        along = bx * hx + by * hy
        if abs(turn * delta) < 1.0 and along > 0:  # nearly straight on: one point does
            out.append([_rounded(px + bx * delta), _rounded(py + by * delta)])
            continue
        turn = max(-1.0, min(1.0, turn))
        if turn * delta < 0:  # a corner turning inward
            out.append([_rounded(px + bx * delta), _rounded(py + by * delta)])
            out.append([px, py])
            out.append([_rounded(px + hx * delta), _rounded(py + hy * delta)])
            continue
        angle = math.atan2(turn, along)
        arc = max(_rounded(per_radian * abs(angle)), 1)
        x, y = bx, by
        for _step in range(arc):
            out.append([_rounded(px + x * delta), _rounded(py + y * delta)])
            x, y = x * cos - sin * y, x * sin + y * cos
        out.append([_rounded(px + hx * delta), _rounded(py + hy * delta)])
    return out
