"""The systems of a page: which of its staves are played together.

homr says of each two neighbouring staves whether they are of one system. Of a piece's first
system it is often wrong: that one begins farther in, with the names of its parts before it, and
looks like no other of the page. Its staves are then read one after another, as lines of a single
part, and from its first bar on the piece has too few parts, and the notes of the others in a
wrong place.

The systems of a page are built alike, and the staves of a system stand closer than two systems
do. So the staves homr left alone are a system where, one under the other, they are as many and of
the same kinds as in each system it is sure of, and stand no farther apart than the staves there.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise
from typing import Any

APART = 1.25
"""How far apart the staves of a system may stand, in the widest gap of the systems homr is
sure of: the names before a first system and the words under its staves push them a little."""


def whole_systems(systems: Sequence[Any]) -> list[Any]:
    """A page's systems from the top down, the staves left alone joined where they make one.

    ``systems`` are homr's: each has its ``staffs`` and says whether it is ``certain``. Nothing
    changes on a page whose certain systems are not all built alike.
    """
    systems = sorted(systems, key=lambda each: each.staffs[0].min_y)
    sure = [each for each in systems if _is_sure(each)]
    builds = {_build(each.staffs) for each in sure}
    if len(builds) != 1:
        return list(systems)
    (build,) = builds
    reach = APART * max(gap for each in sure for gap in _gaps(each.staffs))
    whole: list[Any] = []
    for close in _close_ones(systems, reach):
        staves = [staff for each in close for staff in each.staffs]
        if len(close) > 1 and _build(staves) == build and max(_gaps(staves)) <= reach:
            whole.append(type(close[0])(staves, [], certain=False))
        else:
            whole += close
    return whole


def _close_ones(systems: Sequence[Any], reach: float) -> list[list[Any]]:
    """The systems in runs: those homr is not sure of that stand within ``reach`` of the last."""
    runs: list[list[Any]] = []
    for system in systems:
        last = runs[-1][-1] if runs else None
        if (
            last is not None
            and not _is_sure(last)
            and not _is_sure(system)
            and system.staffs[0].min_y - last.staffs[-1].max_y <= reach
        ):
            runs[-1].append(system)
        else:
            runs.append([system])
    return runs


def _is_sure(system: Any) -> bool:
    return bool(getattr(system, "certain", False)) and len(system.staffs) > 1


def _build(staves: Sequence[Any]) -> tuple[bool, ...]:
    """How a system is built: of each staff, whether it is a pair of staves under a brace."""
    return tuple(bool(getattr(staff, "is_grandstaff", False)) for staff in staves)


def _gaps(staves: Sequence[Any]) -> list[float]:
    """The white between each staff and the next under it."""
    return [float(lower.min_y - upper.max_y) for upper, lower in pairwise(staves)]
