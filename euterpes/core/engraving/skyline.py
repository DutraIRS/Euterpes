"""How high a line of music reaches over each place along it.

What stands outside everything else (the brackets of the endings, a tempo, a rehearsal mark) is
set over the highest ink under it, as LilyPond does with its skylines. Slurs count by the way
they arch, and beams by their slope, not by the boxes round them.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Iterator
from itertools import pairwise

from euterpes.core.engraving import metrics
from euterpes.core.engraving.arcs import along
from euterpes.core.engraving.primitives import (
    Anchor,
    Curve,
    Glyph,
    Line,
    Polygon,
    Primitive,
    Text,
)

type Roof = tuple[float, float, float]
"""The top of a piece of ink: from x, to x, and its y."""

_COLUMN = 8.0
"""How wide the columns are that the ink is sorted into, to find what is near a place."""
_PIECE = 0.5
"""How long the pieces of a slope are, each as high as its higher end."""
_CAP = 0.72
"""How far capital letters rise over their line, in times their size."""


class Skyline:
    """The tops of the ink of a line of music, by where they are along it."""

    def __init__(self, items: Iterable[Primitive], width: Callable[[str, float, bool], float]):
        self._width = width
        self._columns: dict[int, list[Roof]] = {}
        for item in items:
            self.add(item)

    def add(self, item: Primitive) -> None:
        """Count one more thing."""
        for roof in self._roofs(item):
            for column in range(int(roof[0] // _COLUMN), int(roof[1] // _COLUMN) + 1):
                self._columns.setdefault(column, []).append(roof)

    def highest(self, left: float, right: float) -> float:
        """The y of the highest ink between two x; infinitely low where there is none."""
        return min(
            (
                top
                for column in range(int(left // _COLUMN), int(right // _COLUMN) + 1)
                for start, end, top in self._columns.get(column, ())
                if end > left and start < right
            ),
            default=math.inf,
        )

    def _roofs(self, item: Primitive) -> Iterator[Roof]:
        if isinstance(item, Glyph):
            box = metrics.box(item.name)
            left, right = item.x + box.left * item.scale, item.x + box.right * item.scale
            yield left, right, item.y + box.top * item.scale
        elif isinstance(item, Text):
            wide = self._width(item.text, item.size, item.style.bold)
            left = item.x - {Anchor.LEFT: 0.0, Anchor.CENTRE: wide / 2}.get(item.anchor, wide)
            yield left, left + wide, item.y - _CAP * item.size
        elif isinstance(item, Line):
            yield from _sloped([(item.x1, item.y1), (item.x2, item.y2)], item.width / 2)
        elif isinstance(item, Curve):
            yield from _sloped(along(item, _curve_steps(item)), item.thickness / 2)
        elif isinstance(item, Polygon):
            yield from _sloped([*item.points, item.points[0]], 0.0)


def _curve_steps(curve: Curve) -> int:
    return max(8, math.ceil(abs(curve.end[0] - curve.start[0]) / _PIECE))


def _sloped(points: Iterable[tuple[float, float]], half: float) -> Iterator[Roof]:
    """The tops of the pieces of a line through these points, ``half`` thick each side of it."""
    for (x1, y1), (x2, y2) in pairwise(points):
        if x1 == x2:  # upright: its thickness is across
            yield x1 - half, x2 + half, min(y1, y2)
            continue
        count = 1 if y1 == y2 else math.ceil(abs(x2 - x1) / _PIECE)
        for piece in range(count):
            (left, y), (right, end) = (
                (x1 + (x2 - x1) * at / count, y1 + (y2 - y1) * at / count)
                for at in (piece, piece + 1)
            )
            yield min(left, right), max(left, right), min(y, end) - half
