"""Where the five lines of a staff stand on a page, measured in its ink.

homr says which box a staff is in, from the highest place of its top line to the lowest of its
bottom line, and a little more: a tenth too tall, it puts one note in eight on another line or
space than the page does. Here the lines themselves are looked for. The staff is cut in slices,
and in each the ink is laid under a comb of five teeth: where all five stand in ink, the lines
are. A beam that runs level over a slice may be the first of five such rows and leave the last
line out; but a staff goes on without a leap, so of all the ways from slice to slice the one is
taken that has the most ink under its teeth for the least up and down.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from euterpes.omr_words import Staff

SLICE = 3.0
"""How wide a slice of a staff is, in staff spaces."""
SPACES = 0.5, 1.15
"""The least and the most a staff's own space may be, in the page's: it may be a small staff."""
LEAP = 1.0
"""What it costs a way to go up or down by a space from a slice to the next, in full combs."""
ALIKE = 0.998
"""How much of the most ink a comb of another size has under it that fits as well."""
CLEAR = 0.45
"""How much ink the five lines of a staff have under them, at least, to be believed."""


@dataclass(frozen=True, slots=True)
class Lines:
    """The five lines of a staff: how high the top one is in the middle of each slice.

    Attributes:
        staff: The box the staff is in.
        middles: The middle of each slice, across the page.
        tops: The height of the top line there.
        space: The distance between two lines.
    """

    staff: Staff
    middles: tuple[float, ...]
    tops: tuple[float, ...]
    space: float

    def height(self, x: float, down: float) -> float:
        """How high the page has what stands so many steps under the middle line, at ``x``."""
        return self._top(x) + (4 + down) * self.space / 2

    def down(self, x: float, y: float) -> float:
        """How many steps under the middle line a place of the page is."""
        return (y - self._top(x)) * 2 / self.space - 4

    def _top(self, x: float) -> float:
        import numpy

        return float(numpy.interp(x, self.middles, self.tops))


def lines_of(ink: Any, staves: Sequence[Staff], space: float) -> list[Lines]:
    """The lines of each staff; where the ink shows none, as the staff's box has them.

    Args:
        ink: The page's ink, true on false.
        staves: The boxes of its staves, in its pixels.
        space: The staff space of the page.
    """
    return [_measured(ink, staff, space) or _in_the_box(staff, space) for staff in staves]


def _in_the_box(staff: Staff, space: float) -> Lines:
    """The lines a staff would have in the middle of its box."""
    own = min(space, staff.height / 4)
    return Lines(staff, (staff.left,), ((staff.top + staff.bottom) / 2 - 2 * own,), own)


def _measured(ink: Any, staff: Staff, space: float) -> Lines | None:
    """The lines of a staff as the ink has them; None where five are not to be seen."""
    import numpy

    first, last = max(round(staff.top - space), 0), min(round(staff.bottom + space), ink.shape[0])
    left, right = max(round(staff.left), 0), min(round(staff.right), ink.shape[1])
    count = max(round((right - left) / (SLICE * space)), 1)
    if last - first < 4 * space or right - left < count:
        return None
    edges = numpy.linspace(left, right, count + 1).astype(int)
    page = ink[first:last]
    rows = numpy.stack(
        [page[:, start:end].mean(axis=1) for start, end in itertools.pairwise(edges)]
    )
    combs = [
        (size, _under_the_comb(rows, size))
        for size in numpy.arange(SPACES[0] * space, SPACES[1] * space, 0.1)
        if 4 * size < len(page) - 2
    ]
    full = numpy.array([fits.max(axis=1).sum() for _size, fits in combs])
    alike = numpy.flatnonzero(full >= ALIKE * full.max())  # as thick lines let more than one be
    size, fits = combs[alike[len(alike) // 2]]
    at = _way(fits, LEAP / (2 * size))
    if numpy.median(fits[numpy.arange(count), at]) < CLEAR:
        return None
    middles = (edges[:-1] + edges[1:]) / 2
    return Lines(staff, tuple(map(float, middles)), tuple(map(float, first + at / 2)), float(size))


def _under_the_comb(rows: Any, size: float) -> Any:
    """How much ink the teeth of a comb have under them: for each slice, at each half pixel.

    ``rows`` are the slices, each with how much of every row of it is ink. The tooth with the
    least counts, and all five a little, so that a worn line is not worse than none.
    """
    import numpy

    tops = numpy.arange(0, rows.shape[1] - 4 * size - 1.5, 0.5)
    at = tops[:, None] + size * numpy.arange(5)
    low = at.astype(int)
    found = rows[:, low] * (1 - (at - low)) + rows[:, low + 1] * (at - low)
    return 0.9 * found.min(axis=2) + 0.1 * found.mean(axis=2)


def _way(fits: Any, dear: float) -> Any:
    """The way through the slices with the most ink, each step up or down costing ``dear``."""
    import numpy

    places = numpy.arange(fits.shape[1])
    turn = dear * abs(places[:, None] - places)
    best, came = fits[0], []
    for own in fits[1:]:
        reached = best - turn  # to each place, from each
        came.append(reached.argmax(axis=1))
        best = reached.max(axis=1) + own
    way = [int(best.argmax())]
    for back in reversed(came):
        way.append(int(back[way[-1]]))
    return numpy.array(way[::-1])


def nearest_height(
    lines: Sequence[Lines], place: tuple[float, float], down: int
) -> tuple[float, int]:
    """How high the staff has a step whose own height is nearest to a place, and which it is.

    An endless height where no staff is over or under the place.
    """
    x, y = place
    heights = (
        (each.height(x, down), at)
        for at, each in enumerate(lines)
        if each.staff.left <= x <= each.staff.right
    )
    return min(heights, key=lambda each: abs(each[0] - y), default=(math.inf, 0))
