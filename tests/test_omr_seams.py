"""Two systems that homr took for one: told by whether a line holds their staves together."""

from __future__ import annotations

from types import SimpleNamespace

import numpy
import pytest

from euterpes import omr_worker
from euterpes.omr_seams import parted_again, parted_systems

SPACE = 10
LEFT, RIGHT = 60, 560


class System:
    def __init__(self, staffs: list, connections: list, certain: bool = False) -> None:
        self.staffs, self.connections, self.certain = staffs, connections, certain


def _staff(top: int, lines: int = 5) -> SimpleNamespace:
    heights = [top + SPACE * line for line in range(5)]
    heights += [top + 70 + SPACE * line for line in range(lines - 5)]
    grid = [SimpleNamespace(x=x, y=heights) for x in range(LEFT, RIGHT + 1, 10)]
    return SimpleNamespace(grid=grid, min_x=LEFT, max_x=RIGHT, min_y=top, max_y=heights[-1])


def _page(*tops: int) -> numpy.ndarray:
    ink = numpy.zeros((900, 620), bool)
    for top in tops:
        ink[[top + SPACE * line for line in range(5)], LEFT:RIGHT] = True
    return ink


def _sizes(tops: list[int], ink: numpy.ndarray) -> list[int]:
    whole = System([_staff(top) for top in tops], [], certain=True)
    return [len(system.staffs) for system in parted_systems([whole], ink)]


def test_two_systems_taken_for_one_are_parted_where_no_line_joins_their_staves():
    tops = [50, 150, 250, 350]
    ink = _page(*tops)
    ink[50:191, LEFT] = ink[250:391, LEFT] = True
    ink[200:225, LEFT + 40 : LEFT + 60] = True  # a word between the two
    assert _sizes(tops, ink) == [2, 2]


@pytest.mark.parametrize("x", [LEFT, LEFT + 200, RIGHT - 1])
def test_one_line_anywhere_holds_a_system_together(x):
    """The line at its left, or the bar lines: before a first system small old staves may stand."""
    ink = _page(50, 150)
    ink[50:191, x] = True
    assert _sizes([50, 150], ink) == [2]


def test_a_line_that_leans_or_is_worn_holds_as_well():
    ink = _page(50, 200)
    for row in range(50, 241):
        ink[row, LEFT + 100 + row // 30] = not 140 <= row < 144
    assert _sizes([50, 200], ink) == [2]


def test_what_goes_only_a_part_of_the_way_joins_nothing():
    """The tips of two brackets, and the number of a bar, one over the other."""
    ink = _page(50, 150)
    ink[90:115, LEFT] = ink[128:150, LEFT] = True
    assert _sizes([50, 150], ink) == [1, 1]


def test_a_pair_of_staves_under_a_brace_is_joined_at_the_nearer_of_the_two():
    """homr has a piano's two staves as one of ten lines."""
    ink = _page(50, 120, 220)
    pair, voice = _staff(50, lines=10), _staff(220)
    assert len(parted_systems([System([pair, voice], [])], ink)) == 2
    ink[160:221, LEFT] = True
    assert len(parted_systems([System([pair, voice], [])], ink)) == 1


def test_a_part_of_several_staves_is_a_system_for_certain():
    tops = [50, 150, 250]
    ink = _page(*tops)
    ink[50:191, LEFT] = True
    system = System([_staff(top) for top in tops], [], certain=True)
    assert [each.certain for each in parted_systems([system], ink)] == [True, False]


def test_two_short_lines_put_together_for_one_are_parted_again():
    """The page's first line has four staves; two are left out of each line after it."""
    tops = [50, 150, 250, 350, 450, 550, 650, 750]
    ink = _page(*tops)
    ink[50:391, LEFT] = ink[450:591, LEFT] = ink[650:791, LEFT] = True
    lines = [System([_staff(top) for top in each], []) for each in (tops[:4], tops[4:])]
    assert [len(each.staffs) for each in parted_again(lines, ink)] == [4, 2, 2]


def test_systems_put_together_stay_so_where_the_page_shows_no_line_of_any():
    tops = [50, 150, 250, 350]
    ink = _page(*tops)
    lines = [System([_staff(top) for top in each], []) for each in (tops[:2], tops[2:])]
    assert [len(each.staffs) for each in parted_again(lines, ink)] == [2, 2]


def test_homr_mends_the_systems_once_they_are_parted():
    tops, seen = [50, 150], []

    def mended(_debug, systems: list) -> list:
        seen.append(len(systems))
        return systems

    homr = SimpleNamespace(repair_systems=mended)
    ((_homr, _name, repair_systems),) = omr_worker._grouping_patches(homr)
    page = numpy.where(_page(*tops), 0, 255).astype("uint8")
    system = System([_staff(top) for top in tops], [])
    repair_systems(SimpleNamespace(original_image=page), [system])
    repair_systems(SimpleNamespace(original_image=None), [system])  # no page: as homr has them
    assert seen == [2, 1]
