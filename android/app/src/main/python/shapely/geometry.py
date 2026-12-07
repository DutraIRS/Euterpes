"""A polygon's area and perimeter, as ``shapely.geometry.Polygon`` gives them."""

from __future__ import annotations

import math
from collections.abc import Sequence


class Polygon:
    """A simple polygon from its corners; the last joins the first."""

    def __init__(self, shell: Sequence[Sequence[float]]) -> None:
        self._points = [(float(point[0]), float(point[1])) for point in shell]
        if len(self._points) > 1 and self._points[0] == self._points[-1]:
            self._points.pop()

    def _sides(self) -> list[tuple[tuple[float, float], tuple[float, float]]]:
        return list(zip(self._points, self._points[1:] + self._points[:1], strict=True))

    @property
    def area(self) -> float:
        """The area enclosed, whichever way round the corners go."""
        if len(self._points) < 3:
            return 0.0
        return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in self._sides())) / 2

    @property
    def length(self) -> float:
        """The perimeter."""
        if len(self._points) < 2:
            return 0.0
        return sum(math.hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in self._sides())
