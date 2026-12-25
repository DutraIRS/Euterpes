"""OpenCV's answers about small shapes, worked out here instead of asked of its Java API.

homr asks some sixty thousand times a page whether a corner lies in a box, whether two boxes
meet, where a tilted box has its corners. OpenCV answers in a microsecond; carrying four points
to Java and back takes three hundred. These are OpenCV's own steps in its own precision, so the
answers are the same to the last bit: ``tests/test_android_shapes.py`` holds each to the
desktop's ``cv2``. What they do not settle, two boxes that may meet, is still asked of OpenCV.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

import numpy as np

Point = tuple[float, float]
Box = tuple[Point, Point, float]
"""A tilted box as cv2 gives it: its middle, its width and height, its angle in degrees."""

APART = 1.0
"""How far apart, in pixels, two shapes are at least to be said not to meet without OpenCV:
far more than what its precision could make of a page's coordinates."""


def _single(number: float) -> float:
    """A number as a C ``float`` holds it."""
    return float(np.float32(number))


def _pairs(points: Any) -> list[list[float]]:
    """Points as OpenCV reads them, whole numbers or C floats, in Python's own numbers."""
    data = np.asarray(points).reshape(-1, 2)
    if data.dtype.kind not in "iub":
        data = data.astype(np.float32)
    return data.tolist()  # type: ignore[no-any-return]


def point_polygon_test(contour: Any, point: Sequence[float]) -> float:
    """Whether a point is in a polygon (1), on its edge (0) or outside it (-1).

    ``cv::pointPolygonTest`` without the distance: the edges a ray from the point crosses.
    """
    corners = _pairs(contour)
    if not corners:
        return -1.0
    x, y = _single(point[0]), _single(point[1])
    crossed = False
    vx, vy = corners[-1]
    for corner in corners:
        ux, uy = vx, vy
        vx, vy = corner
        if (uy <= y and vy <= y) or (uy > y and vy > y) or (ux < x and vx < x):
            if y == vy and (x == vx or (y == uy and (ux <= x <= vx or vx <= x <= ux))):
                return 0.0
            continue
        side = _less(y, uy) * _less(vx, ux) - _less(x, ux) * _less(vy, uy)
        if side == 0:
            return 0.0
        if (side < 0) == (vy < uy):
            crossed = not crossed
    return 1.0 if crossed else -1.0


def _less(first: float, second: float) -> float:
    """The difference of two C floats, a C float too."""
    difference = first - second
    return difference if difference.is_integer() else _single(difference)


def box_points(box: Box) -> np.ndarray:
    """The four corners of a tilted box, as ``cv::RotatedRect::points`` finds them."""
    (cx, cy), (width, height), angle = box
    turned = _single(angle) * math.pi / 180.0
    half = np.float32(0.5)
    across, along = np.float32(math.cos(turned)) * half, np.float32(math.sin(turned)) * half
    x, y, w, h = (np.float32(number) for number in (cx, cy, width, height))
    corners = [
        (x - along * h - across * w, y + across * h - along * w),
        (x + along * h - across * w, y - across * h - along * w),
        (x + along * h + across * w, y - across * h + along * w),
        (x - along * h + across * w, y + across * h + along * w),
    ]
    return np.array(corners, dtype=np.float32)


def bounding_rect(points: Any) -> tuple[int, int, int, int]:
    """The upright box around points: left, top, width and height in whole pixels."""
    data = np.asarray(points).reshape(-1, 2)
    if not len(data):
        return 0, 0, 0, 0
    if data.dtype.kind not in "iub":
        data = np.floor(data.astype(np.float32))
    left, top = data.min(axis=0).tolist()
    right, bottom = data.max(axis=0).tolist()
    return int(left), int(top), int(right - left) + 1, int(bottom - top) + 1


def affine_transform(source: Any, target: Any) -> np.ndarray:
    """The matrix that takes three points to three others, as ``cv::getAffineTransform``."""
    rows, answers = [], []
    for (x, y), to in zip(_pairs(source), _pairs(target), strict=True):
        rows += [[x, y, 1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, x, y, 1.0]]
        answers += to
    found = _solved(rows, [float(answer) for answer in answers])
    return np.array(found, dtype=np.float64).reshape(2, 3)


TINY = 100 * float(np.finfo(np.float64).eps)
"""What OpenCV takes for nothing where it would divide by a number."""


def _solved(rows: list[list[float]], answers: list[float]) -> list[float]:
    """The numbers that solve linear equations, by OpenCV's own steps (``hal::LU64f``).

    All zero, as OpenCV leaves them, where the equations settle nothing.
    """
    count = len(rows)
    for i in range(count):
        pivot = max(range(i, count), key=lambda j: abs(rows[j][i]))
        if abs(rows[pivot][i]) < TINY:
            return [0.0] * count
        rows[i], rows[pivot] = rows[pivot], rows[i]
        answers[i], answers[pivot] = answers[pivot], answers[i]
        inverse = -1 / rows[i][i]
        for j in range(i + 1, count):
            factor = rows[j][i] * inverse
            for k in range(i + 1, count):
                rows[j][k] += factor * rows[i][k]
            answers[j] += factor * answers[i]
    for i in reversed(range(count)):
        left = answers[i]
        for k in range(i + 1, count):
            left -= rows[i][k] * answers[k]
        answers[i] = left / rows[i][i]
    return answers


def boxes_apart(first: Box, second: Box) -> bool:
    """Whether two tilted boxes surely do not meet: a line between them keeps clear of both."""
    one, other = _corners(first), _corners(second)
    return _apart(one, other, first[2]) or _apart(one, other, second[2])


def polygons_apart(first: Any, second: Any) -> bool:
    """Whether two polygons surely do not meet: the upright boxes around them do not."""
    return _apart(_pairs(first), _pairs(second), 0.0)


def _corners(box: Box) -> list[Point]:
    (cx, cy), (width, height), angle = box
    cos, sin = math.cos(math.radians(angle)) / 2, math.sin(math.radians(angle)) / 2
    right, down = (cos * width, sin * width), (-sin * height, cos * height)
    return [
        (cx + i * right[0] + j * down[0], cy + i * right[1] + j * down[1])
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]


def _apart(one: Sequence[Sequence[float]], other: Sequence[Sequence[float]], angle: float) -> bool:
    """Whether a straight line at an angle, or square to it, passes between two shapes."""
    if not one or not other:
        return False
    cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    for along_x, along_y in ((cos, sin), (-sin, cos)):
        near = [along_x * x + along_y * y for x, y in one]
        far = [along_x * x + along_y * y for x, y in other]
        if max(near) + APART < min(far) or max(far) + APART < min(near):
            return True
    return False
