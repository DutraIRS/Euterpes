"""Staves printed beside each other, as a method's short exercises are, two or three to a row.

homr takes every staff of a page for one under or over the next. It cuts a staff's picture off
where the next staff begins, so of one with another beside it only the edge is left, or nothing at
all, which ends the reading of the page; and it reads the staves by their height alone, so of two
in a row the one a hair higher comes first.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from types import SimpleNamespace
from typing import Any

BESIDE = 0.5
"""How much of the lower one's height two staves share when they stand in one row."""


def in_reading_order(systems: Sequence[Any]) -> list[Any]:
    """A page's systems from the top down, those in one row from the left."""
    rows: list[list[Any]] = []
    for system in sorted(systems, key=lambda each: _extent(each)[1]):
        if rows and all(_beside(_extent(system), _extent(other)) for other in rows[-1]):
            rows[-1].append(system)
        else:
            rows.append([system])
    return [each for row in rows for each in sorted(row, key=lambda each: _extent(each)[0])]


def regions_of(
    systems: Sequence[Any], region: Callable[[Any, Any], Any], bounds: Callable[[list[Any]], Any]
) -> Callable[[Any, Any], Any]:
    """What stands in for homr's ``_calculate_region``: only a staff over or under limits another.

    Args:
        systems: The page's systems, each with its ``staffs``.
        region: homr's own function: the part of the page a staff is read from.
        bounds: homr's ``StaffRegions``: what tells it where the staves around one begin.
    """
    staves = [staff for system in systems for staff in system.staffs]

    def of(staff: Any, _all: Any) -> Any:
        own = _bounds(staff)
        around = [each for each in staves if each is staff or not _beside(own, _bounds(each))]
        return region(staff, bounds([SimpleNamespace(staffs=around)]))

    return of


Bounds = tuple[float, float, float, float]
"""Left, top, right and bottom."""


def _bounds(staff: Any) -> Bounds:
    return staff.min_x, staff.min_y, staff.max_x, staff.max_y


def _extent(system: Any) -> Bounds:
    left, top, right, bottom = zip(*map(_bounds, system.staffs), strict=True)
    return min(left), min(top), max(right), max(bottom)


def _beside(one: Bounds, other: Bounds) -> bool:
    """Whether two stand in one row, neither over the other."""
    if min(one[2], other[2]) > max(one[0], other[0]):
        return False
    shared = min(one[3], other[3]) - max(one[1], other[1])
    return shared > BESIDE * min(one[3] - one[1], other[3] - other[1])
