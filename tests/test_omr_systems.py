"""The staves homr left alone are joined where they make a system built like the page's others."""

from __future__ import annotations

from types import SimpleNamespace

from euterpes.omr_systems import whole_systems

HEIGHT = 60


class System:
    """What homr tells of a system: its staves and whether it is sure they belong together."""

    def __init__(self, staffs: list, connections: list, certain: bool = False) -> None:
        self.staffs, self.connections, self.certain = staffs, connections, certain


def staff(top: int, pair: bool = False) -> SimpleNamespace:
    return SimpleNamespace(min_y=top, max_y=top + HEIGHT, is_grandstaff=pair)


def system(*tops: int, certain: bool = False) -> System:
    return System([staff(top) for top in tops], [], certain)


def sizes(systems: list) -> list[int]:
    return [len(each.staffs) for each in systems]


def tops(systems: list) -> list[list[int]]:
    return [[each.min_y for each in one.staffs] for one in systems]


SURE = [system(1170, 1340, 1510, certain=True), system(1800, 1970, 2140, certain=True)]


def test_the_staves_of_a_first_system_left_alone_are_one_system_like_the_others() -> None:
    page = [system(530), system(710), system(880), *SURE]
    whole = whole_systems(page)
    assert sizes(whole) == [3, 3, 3]
    assert tops(whole)[0] == [530, 710, 880]
    assert whole[0].connections == [] and not whole[0].certain
    assert whole[1:] == SURE


def test_a_system_left_in_two_pieces_is_joined_too() -> None:
    page = [system(530), system(705, 870), *SURE]
    assert sizes(whole_systems(page)) == [3, 3, 3]


def test_the_systems_come_from_the_top_down() -> None:
    page = [SURE[1], system(880), system(530), SURE[0], system(710)]
    assert tops(whole_systems(page))[0] == [530, 710, 880]


def test_staves_farther_apart_than_those_of_a_system_stay_alone() -> None:
    page = [system(100), system(400), system(700), *SURE]
    assert sizes(whole_systems(page)) == [1, 1, 1, 3, 3]


def test_too_few_staves_for_a_system_stay_alone() -> None:
    page = [system(710), system(880), *SURE]
    assert sizes(whole_systems(page)) == [1, 1, 3, 3]


def test_more_staves_than_a_system_has_are_not_cut_into_one() -> None:
    page = [system(360), system(530), system(710, 880), *SURE]
    assert sizes(whole_systems(page)) == [1, 1, 2, 3, 3]


def test_a_staff_far_above_is_not_of_the_system_under_it() -> None:
    page = [system(100), system(530), system(710), system(880), *SURE]
    assert sizes(whole_systems(page)) == [1, 3, 3, 3]


def test_a_page_with_no_system_homr_is_sure_of_is_left_as_it_is() -> None:
    page = [system(530), system(710), system(880), system(1170, 1340, 1510)]
    assert sizes(whole_systems(page)) == [1, 1, 1, 3]


def test_a_page_whose_systems_differ_is_left_as_it_is() -> None:
    page = [system(530), system(710), system(880), SURE[0], system(1800, 1970, certain=True)]
    assert sizes(whole_systems(page)) == [1, 1, 1, 3, 2]


def test_staves_of_another_kind_than_the_systems_have_stay_alone() -> None:
    lone = [System([staff(top, pair=True)], []) for top in (530, 710, 880)]
    assert sizes(whole_systems([*lone, *SURE])) == [1, 1, 1, 3, 3]
