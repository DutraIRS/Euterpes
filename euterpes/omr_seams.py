"""Two systems of a page that homr took for one, told by the white between them.

The staves of a system are held together by a line down the page: the one that begins it, a
bracket, or the bar lines. Whatever else is printed between them, one of these runs from each
staff to the next, and between two systems none does. homr judges two staves by how they look
together, and where systems stand close it may take two for one; what mends the systems then has
the page's others follow. So each two staves it joined are looked at for a line that joins them.

What mends them also joins two that together have as many staves as most, as it must where the
line is worn away. A page may leave out the staves that rest, and then two lines of music of two
staves are no line of four. They are parted again, where another as large has its line.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise
from typing import Any

import numpy

WORN = 0.5
"""How long a piece of the line may be worn away, in staff spaces."""
CLEAR = 0.3
"""How far from a staff the line is looked for: a head or a dot may hang there."""
THICK = 0.25
"""How far aside the line may go from its way, in staff spaces."""
LEANS = (-0.04, -0.02, 0.0, 0.02, 0.04)
"""How far along the page a line goes for each step down it, where the page lies askew."""


def parted_systems(systems: Sequence[Any], ink: Any) -> list[Any]:
    """A page's systems, one that no line holds together at a place in two there.

    Args:
        systems: homr's: each has its ``staffs``, and says whether it is ``certain``.
        ink: The page's ink, true on false, in the staves' pixels.
    """
    out: list[Any] = []
    for system in systems:
        parts = [[system.staffs[0]]]
        for upper, lower in pairwise(system.staffs):
            if is_joined(upper, lower, ink):
                parts[-1].append(lower)
            else:
                parts.append([lower])
        if len(parts) == 1:
            out.append(system)
        else:
            out += [type(system)(part, [], certain=len(part) > 1) for part in parts]
    return out


def parted_again(systems: Sequence[Any], ink: Any) -> list[Any]:
    """The mended systems of a page, those put together that no line holds in parts again.

    Only on a page that has another built like it, all of whose staves a line does hold.
    """
    parted = [parted_systems([system], ink) for system in systems]
    held = {
        _build(system) for system, parts in zip(systems, parted, strict=True) if len(parts) == 1
    }
    return [
        each
        for system, parts in zip(systems, parted, strict=True)
        for each in (parts if _build(system) in held else [system])
    ]


def _build(system: Any) -> tuple[bool, ...]:
    return tuple(bool(getattr(staff, "is_grandstaff", False)) for staff in system.staffs)


def is_joined(upper: Any, lower: Any, ink: Any) -> bool:
    """Whether a line runs down the page from one staff to the next."""
    left, right = max(upper.min_x, lower.min_x), min(upper.max_x, lower.max_x)
    space = (_space(upper) + _space(lower)) / 2
    top = _middle_of(upper, left, right, -1) + CLEAR * space
    foot = _middle_of(lower, left, right, 0) - CLEAR * space
    band = ink[max(round(top), 0) : max(round(foot), 0)]
    if len(band) < space:
        return True  # so close that there is nothing to see
    return any(_whitest(band, lean, round(THICK * space)) <= WORN * space for lean in LEANS)


def _whitest(band: Any, lean: float, aside: int) -> int:
    """The longest white, in rows, on the way down a band that has the least of it."""
    wide = band.shape[1]
    white, longest = numpy.zeros(wide, int), numpy.zeros(wide, int)
    for row, inked in enumerate(band):
        seen = numpy.flatnonzero(inked) - round(lean * row)
        hit = numpy.zeros(wide, bool)
        for step in range(-aside, aside + 1):
            at = seen + step
            hit[at[(at >= 0) & (at < wide)]] = True
        white = numpy.where(hit, 0, white + 1)
        longest = numpy.maximum(longest, white)
    return int(longest.min())


def _space(staff: Any) -> float:
    return float(numpy.median([(point.y[4] - point.y[0]) / 4 for point in staff.grid]))


def _middle_of(staff: Any, left: float, right: float, line: int) -> float:
    """How far down the page a line of a staff is, between two places along it."""
    heights = [point.y[line] for point in staff.grid if left <= point.x <= right]
    return float(numpy.median(heights or [point.y[line] for point in staff.grid]))
