"""The brackets of tuplets, found by the thin lines at either side of their figures."""

from __future__ import annotations

import itertools
from typing import Any

import pytest

from euterpes.omr_brackets import Bracket, bracket_of
from euterpes.omr_words import Line

cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")

SPACE = 20
FIGURE = Line("3", 292, 188, 308, 212)
"""A figure whose middle is at 300, 200."""


def _page() -> Any:
    ink = numpy.zeros((400, 600), numpy.uint8)
    cv2.putText(ink, "3", (292, 211), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 1, 2)
    return ink


def _line(ink: Any, *places: tuple[int, int], thick: int = 3) -> None:
    for one, other in itertools.pairwise(places):
        cv2.line(ink, one, other, 1, thick)


def _bracket(
    left: int = 200, right: int = 400, hooks: tuple[int, int] = (15, 15), slope: float = 0
) -> Any:
    """A page with a bracket round its figure, its ends turned so far down, or up."""
    ink, down = _page(), round(slope * (right - left) / 2)
    _line(ink, (left, 200 - down + hooks[0]), (left, 200 - down), (285, 200 - round(slope * 15)))
    _line(ink, (315, 200 + round(slope * 15)), (right, 200 + down), (right, 200 + down + hooks[1]))
    return ink


def _found(ink: Any, figure: Line = FIGURE) -> Bracket | None:
    return bracket_of(ink > 0, figure, SPACE)


@pytest.mark.parametrize("slope", [0, 0.3, -0.3])
@pytest.mark.parametrize(("hook", "turned"), [(15, 1), (-15, -1)])
def test_a_bracket_goes_from_hook_to_hook_and_turns_to_its_notes(hook, turned, slope):
    found = _found(_bracket(hooks=(hook, hook), slope=slope))
    assert found is not None
    assert (found.left, found.right) == (pytest.approx(200, abs=2), pytest.approx(400, abs=2))
    assert found.turned == turned
    down = slope * 100
    assert found.heights == pytest.approx((200 - down, 200 + down), abs=2)


def test_a_figure_stands_in_the_middle_of_its_bracket():
    """The curl of a clef is read as a 2, and the staff's lines are beside it."""
    assert _found(_bracket(left=190)) is not None
    assert _found(_bracket(left=150)) is None


def test_a_figure_alone_has_no_bracket():
    assert _found(_page()) is None


@pytest.mark.parametrize("hooks", [(0, 0), (15, 0), (15, -15), (60, 60)])
def test_a_line_that_does_not_end_in_two_short_hooks_that_turn_one_way_is_no_bracket(hooks):
    assert _found(_bracket(hooks=hooks)) is None


def test_a_line_that_goes_on_past_an_upright_is_no_bracket():
    ink = _bracket()
    _line(ink, (160, 200), (200, 200))
    assert _found(ink) is None


def test_an_upright_that_crosses_the_lines_end_is_a_stem():
    ink = _bracket()
    _line(ink, (200, 170), (200, 200))
    assert _found(ink) is None


def test_a_beam_is_no_bracket():
    ink = _page()
    _line(ink, (200, 215), (200, 200), (285, 200), thick=10)
    _line(ink, (315, 200), (400, 200), (400, 215), thick=10)
    assert _found(ink) is None


def test_a_bracket_is_followed_through_what_stands_on_it_but_not_far():
    ink = _bracket()
    cv2.rectangle(ink, (236, 190), (252, 210), 1, -1)  # a finger's digit
    assert _found(ink) is not None
    cv2.rectangle(ink, (236, 190), (272, 210), 1, -1)
    assert _found(ink) is None


def test_a_sloping_bracket_goes_on_past_a_digit_as_it_sloped_before():
    ink = _bracket(slope=0.4)
    cv2.rectangle(ink, (236, 160), (256, 200), 1, -1)
    assert _found(ink) is not None


def test_a_hook_whose_edge_is_worn_is_a_hook():
    ink = _bracket()
    ink[202:, :200] = 0
    assert ink[200, 199]
    assert _found(ink) is not None


def test_a_line_far_from_the_figure_is_not_its_own():
    assert _found(_bracket(), Line("3", 292, 158, 308, 182)) is None
    ink = _page()
    _line(ink, (200, 215), (200, 200), (250, 200))
    _line(ink, (350, 200), (400, 200), (400, 215))
    assert _found(ink) is None


def test_the_lines_of_a_staff_beside_a_figure_are_no_bracket():
    ink = _page()
    for y in range(160, 260, SPACE):
        _line(ink, (0, y), (599, y))
    assert _found(ink) is None


def test_a_figure_at_the_edge_of_the_page_has_no_bracket_past_it():
    assert _found(_bracket()[:, 285:], Line("3", 7, 188, 23, 212)) is None
