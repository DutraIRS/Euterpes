"""Staves that homr sees a part of, followed to where their lines end on the page.

homr finds a staff's lines in pieces, and joins them where little stands between. Where many signs
cover the lines over a long way, as at a run of short notes, the pieces stay apart and one is
lost: homr then takes the staff to begin in the middle of the page, or to end there, and reads
nothing of the rest. The lines themselves go on, and here they are followed.
"""

from __future__ import annotations

import copy
from collections.abc import Sequence
from statistics import median
from typing import Any

from euterpes.omr_picture import ink_of

STEP = 10
"""How far apart homr has the points of a staff, in pixels."""
INKED = 0.8
"""How much of its lines a staff shows at least from one point to the next."""
GAP = 1.0
"""How far its lines may be worn away, in staff spaces."""
SHORT = 3.0
"""How far beyond the end that homr saw a staff goes at least, in staff spaces, to be followed:
homr reads two spaces beyond it."""


def follow_staves(page: Any, systems: Sequence[Any]) -> None:
    """Have each staff of a page go as far to the left and to the right as its lines do.

    Args:
        page: The page as a grey picture.
        systems: homr's lines of music on it, whose staves are changed where they are.
    """
    ink = ink_of(page) > 0
    staves = [staff for system in systems for staff in system.staffs]
    for staff in staves:
        beside = [
            (each.min_x, each.max_x)
            for each in staves
            if each is not staff and min(each.max_y, staff.max_y) > max(each.min_y, staff.min_y)
        ]
        before = [right for _left, right in beside if right <= staff.min_x]
        after = [left for left, _right in beside if left >= staff.max_x]
        begins, ends = (
            _on_the_lines(ink, staff.grid, at, step) for at, step in ((0, -STEP), (-1, STEP))
        )
        first = _followed(ink, begins, -STEP, max(before, default=0))
        last = _followed(ink, ends, STEP, min(after, default=ink.shape[1]))
        if first or last:
            staff.grid = [*reversed(first), *staff.grid, *last]
            staff.min_x, staff.max_x = staff.grid[0].x, staff.grid[-1].x
            staff.min_y = min(min(point.y) for point in staff.grid)
            staff.max_y = max(max(point.y) for point in staff.grid)


def _on_the_lines(ink: Any, grid: Sequence[Any], at: int, step: int) -> Any:
    """One end of a staff with its lines where they are printed, which homr's may have slipped off.

    They are as far apart there as they mostly are, and no more than half a space from homr's.
    """
    end = copy.copy(grid[at])
    end.y = []
    for first in range(0, len(grid[at].y), 5):
        lines = range(first, first + 5)
        apart = [median(point.y[line] - point.y[first] for point in grid) for line in lines]
        top = median(grid[at].y[line] - off for line, off in zip(lines, apart, strict=True))
        own, half = copy.copy(end), round(apart[-1] / 8)
        own.y = [top + off for off in apart]
        _shown_most, _level, down = max(
            (_shown(ink, own, step, down), -abs(down), down) for down in range(-half, half + 1)
        )
        end.y = [*end.y, *(height + down for height in own.y)]
    return end


def _followed(ink: Any, end: Any, step: int, limit: float) -> list[Any]:
    """The points of a staff beyond one end of it, one ``step`` after the other, up to a limit."""
    space = (end.y[4] - end.y[0]) / 4
    points: list[Any] = []
    seen, at = 0, end
    while (limit - at.x - step) * step >= 0 and (len(points) - seen) * STEP <= GAP * space:
        ways = [(_shown(ink, at, step, down), -abs(down), down) for down in (-1, 0, 1)]
        shown, _level, down = max(ways)
        at = copy.copy(at)
        at.x += step
        if shown >= INKED:
            at.y = [height + down for height in at.y]
            seen = len(points) + 1
        points.append(at)
    return points[:seen] if seen * STEP >= SHORT * space else []


def _shown(ink: Any, at: Any, step: int, down: int) -> float:
    """How much of its lines a staff shows from a point to the next, that one so much lower.

    None where all between them is black as well, as the edge of a scan may be.
    """
    first, last = sorted((round(at.x), round(at.x) + step))
    rows = [round(height) + down for height in at.y]
    if ink[rows[0] : rows[-1] + 1, first:last].all():
        return 0.0
    inked = [ink[row - 1 : row + 2, first:last].any(axis=0).mean() for row in rows]
    return float(sum(inked)) / len(inked)
