"""Staves that homr sees a part of go to the ends of their lines."""

from types import SimpleNamespace

import numpy
import pytest

from euterpes.omr_whole_staves import follow_staves

SPACE = 20
LEFT, RIGHT = 100, 1900


def _page(*staves, slope=0.0):
    """A page with staves, each from its left end to its right one, at the height of its top."""
    page = numpy.full((900, 2000), 255, numpy.uint8)
    for left, right, top in staves:
        for x in range(left, right):
            for line in range(5):
                y = round(top + line * SPACE + slope * (x - left))
                page[y - 1 : y + 2, x] = 0
    return page


def _staff(left, right, *tops, slope=0.0, begins=LEFT):
    """A staff as homr sees it; one of two tops is a piano's."""
    grid = [
        SimpleNamespace(
            x=float(x),
            y=[top + line * SPACE + slope * (x - begins) for top in tops for line in range(5)],
        )
        for x in range(left, right + 1, 10)
    ]
    heights = [y for point in grid for y in point.y]
    return SimpleNamespace(
        grid=grid, min_x=grid[0].x, max_x=grid[-1].x, min_y=min(heights), max_y=max(heights)
    )


def _followed(page, *staffs):
    follow_staves(page, [SimpleNamespace(staffs=[staff]) for staff in staffs])
    return [(staff.min_x, staff.max_x) for staff in staffs]


@pytest.mark.parametrize(
    ("seen", "whole"),
    [((800, 1900), (100, 1900)), ((100, 900), (100, 1900)), ((700, 1200), (100, 1900))],
)
def test_a_staff_goes_to_the_ends_of_its_lines(seen, whole):
    staff = _staff(*seen, 300)
    assert _followed(_page((LEFT, RIGHT, 300)), staff) == [whole]
    assert [point.x for point in staff.grid] == [float(x) for x in range(100, 1901, 10)]


def test_a_staff_that_ends_where_its_lines_do_is_left_as_homr_saw_it():
    staff = _staff(140, 1860, 300)  # homr reads two spaces beyond either end
    before = list(staff.grid)
    assert _followed(_page((LEFT, RIGHT, 300)), staff) == [(140, 1860)]
    assert staff.grid == before


def test_the_lines_are_followed_up_and_down():
    page = _page((LEFT, RIGHT, 300), slope=0.03)
    staff = _staff(1000, 1900, 300, slope=0.03)
    assert _followed(page, staff) == [(100, 1900)]
    assert staff.grid[0].y == pytest.approx([300, 320, 340, 360, 380], abs=2)
    assert staff.min_y == min(staff.grid[0].y)
    assert staff.max_y == max(staff.grid[-1].y)


def test_the_lines_are_followed_over_a_worn_place_but_not_over_a_gap():
    worn = _page((LEFT, RIGHT, 300))
    worn[:, 600:615] = 255
    assert _followed(worn, _staff(900, 1900, 300)) == [(100, 1900)]
    broken = _page((LEFT, RIGHT, 300))
    broken[:, 560:600] = 255
    assert _followed(broken, _staff(900, 1900, 300)) == [(600, 1900)]


def test_a_pianos_staves_are_followed_as_far_as_both_go():
    page = _page((LEFT, RIGHT, 300), (500, RIGHT, 500))
    staff = _staff(900, 1900, 300, 500)
    assert _followed(page, staff) == [(500, 1900)]


def test_a_staff_is_not_followed_into_the_one_beside_it():
    page = _page((LEFT, RIGHT, 300), (LEFT, RIGHT, 600))
    left, right, under = _staff(100, 700, 300), _staff(1000, 1900, 300), _staff(100, 1900, 600)
    ends = _followed(page, left, right, under)
    assert ends[0][1] <= ends[1][0]
    assert ends == [(100, 1000), (1000, 1900), (100, 1900)]


def test_a_short_staff_over_or_under_one_does_not_hold_it_up():
    page = _page((LEFT, RIGHT, 300), (LEFT, 600, 600))
    assert _followed(page, _staff(900, 1900, 300), _staff(100, 600, 600))[0] == (100, 1900)


def test_a_staff_is_not_followed_into_the_black_edge_of_a_scan():
    page = _page((LEFT, RIGHT, 300))
    page[:, :LEFT] = 0
    assert _followed(page, _staff(900, 1900, 300)) == [(100, 1900)]


@pytest.mark.parametrize("off", [[0, 2, 4, -8, -8], [-7, -7, -7, -7, -7], [-15, 0, 0, 0, 0]])
def test_a_staff_is_followed_though_its_trace_slipped_off_its_lines_at_the_end(off):
    staff = _staff(900, 1900, 300)
    staff.grid[0].y = [y + slip for y, slip in zip(staff.grid[0].y, off, strict=True)]
    assert _followed(_page((LEFT, RIGHT, 300)), staff) == [(100, 1900)]
    assert staff.grid[0].y == pytest.approx([300, 320, 340, 360, 380], abs=2)
