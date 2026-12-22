"""Staves side by side: read from the left, and none cut off where the one beside it begins."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from euterpes.omr_beside import in_reading_order, regions_of


def _staff(left: float, top: float, right: float, bottom: float) -> Any:
    return SimpleNamespace(min_x=left, min_y=top, max_x=right, max_y=bottom)


def _system(*staves: Any) -> Any:
    return SimpleNamespace(staffs=list(staves))


LEFT, RIGHT = _staff(90, 1454, 900, 1515), _staff(1090, 1450, 1910, 1511)
UNDER = _staff(0, 1630, 1900, 1692)


def _limits(systems: list[Any]) -> Any:
    """In the place of homr's ``StaffRegions``: the staves that limit a crop."""
    return [staff for system in systems for staff in system.staffs]


def test_two_in_a_row_are_read_from_the_left_even_where_the_right_one_is_higher():
    systems = [_system(UNDER), _system(RIGHT), _system(LEFT)]
    assert [each.staffs[0] for each in in_reading_order(systems)] == [LEFT, RIGHT, UNDER]


def test_a_system_of_two_hands_stays_over_the_next():
    hands = _system(_staff(0, 100, 900, 160), _staff(0, 250, 900, 310))
    after = _system(_staff(0, 500, 900, 560), _staff(0, 650, 900, 710))
    assert in_reading_order([after, hands]) == [hands, after]


def test_only_a_staff_over_or_under_limits_the_part_of_the_page_one_is_read_from():
    systems = [_system(LEFT), _system(RIGHT), _system(UNDER)]
    region = regions_of(systems, lambda _staff, limits: limits, _limits)
    assert region(LEFT, None) == [LEFT, UNDER]
    assert region(RIGHT, None) == [RIGHT, UNDER]
    assert region(UNDER, None) == [LEFT, RIGHT, UNDER]
