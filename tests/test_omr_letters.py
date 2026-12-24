"""Letters printed outside the staves that the finder of words passes by."""

from __future__ import annotations

from typing import Any

import pytest

from euterpes.omr_letters import letters_clear, number_boxes
from euterpes.omr_words import Line, Staff

SPACE = 20.0
UPPER, LOWER = Staff(50, 100, 950, 180), Staff(50, 300, 950, 380)


class _Page:
    """Two staves on a page, and shapes drawn on it."""

    def __init__(self) -> None:
        self.ink = pytest.importorskip("numpy").zeros((600, 1000), bool)
        pytest.importorskip("cv2")
        for staff in (UPPER, LOWER):
            for line in range(int(staff.top), int(staff.bottom) + 1, 20):
                self.ink[line : line + 2, 50:950] = True

    def shape(self, x: int, y: int, wide: int = 24, tall: int = 30) -> None:
        self.ink[y : y + tall, x : x + wide] = True

    def letters(self, *words: Line) -> list[Any]:
        return letters_clear(self.ink, [UPPER, LOWER], words, SPACE)

    def numbers(self, *words: Line) -> list[Any]:
        return number_boxes(self.ink, [[UPPER], [LOWER]], words, SPACE)


def test_shapes_side_by_side_are_the_letters_of_one_dynamic():
    page = _Page()
    page.shape(100, 220)
    page.shape(130, 224, 20, 40)
    page.shape(400, 220)
    assert page.letters() == [(100, 220, 150, 264), (400, 220, 424, 250)]


def test_shapes_over_each_other_are_two():
    page = _Page()
    page.shape(100, 200)
    page.shape(130, 235)
    assert len(page.letters()) == 2


@pytest.mark.parametrize(
    ("x", "y", "wide", "tall"),
    [
        (100, 220, 5, 30),  # a stem's end
        (100, 220, 24, 8),  # a tenuto
        (100, 220, 120, 30),  # longer than a letter: a slur, a beam
        (100, 190, 24, 80),  # a brace
        (100, 125, 24, 30),  # on the staff
        (100, 143, 24, 15),  # between two of its lines
        (100, 220, 10, 30),  # a letter alone, too narrow for a word
        (100, 562, 24, 30),  # far from it
    ],
)
def test_what_is_no_letter_near_a_staff_is_not_looked_at(x, y, wide, tall):
    page = _Page()
    page.shape(x, y, wide, tall)
    assert page.letters() == []


def test_thin_strokes_side_by_side_are_no_letters():
    page = _Page()
    page.shape(100, 220, 6)
    page.shape(110, 220, 6)
    assert page.letters() == []


def test_a_line_of_letters_is_left_to_the_finder_of_words():
    page = _Page()
    for at in range(6):
        page.shape(100 + 28 * at, 220)
    assert page.letters() == []


def test_a_speck_beside_a_letter_is_no_part_of_it():
    page = _Page()
    page.shape(100, 230)
    page.shape(127, 250, 1, 1)
    assert page.letters() == [(100, 230, 124, 260)]


def test_what_is_beside_a_staff_is_not_near_it():
    page = _Page()
    page.shape(100, 220)
    assert letters_clear(page.ink, [Staff(400, 100, 950, 180)], [], SPACE) == []


def test_a_thin_shape_as_large_as_a_letter_is_none():
    page = _Page()
    for at in range(30):
        page.ink[220 + at, 100 + at] = True
    assert page.letters() == []


def test_the_letters_of_a_word_that_was_read_are_not_looked_at_again():
    page = _Page()
    page.shape(100, 220)
    page.shape(400, 220)
    assert page.letters(Line("dolce", 90, 215, 180, 255)) == [(400, 220, 424, 250)]


def test_a_thin_letter_a_dot_and_an_accent_belong_to_the_letters_beside_them():
    page = _Page()
    page.shape(100, 230)
    page.shape(130, 232, 6, 28)  # an i, too thin for a letter
    page.shape(130, 222, 6, 6)  # with its dot
    page.shape(106, 216, 10, 6)  # an accent
    page.shape(142, 254, 5, 6)  # a stop
    assert page.letters() == [(100, 216, 147, 260)]


def test_what_is_a_little_farther_off_is_no_part_of_a_word():
    page = _Page()
    page.shape(100, 230)
    page.shape(135, 240, 12, 4)  # a hyphen with room about it
    page.shape(106, 206, 10, 6)  # a staccato dot
    page.shape(106, 264, 10, 6)  # what is under it
    assert page.letters() == [(100, 230, 124, 260)]


@pytest.mark.parametrize(
    ("x", "y", "found"),
    [
        (52, 10, True),  # at the left edge of the music
        (926, 10, True),
        (490, 500, True),  # in the middle, under it
        (250, 10, False),  # nowhere in particular
        (52, 30, False),  # too near the staff
        (490, 440, False),
    ],
)
def test_a_page_number_stands_at_an_edge_or_in_the_middle(x, y, found):
    page = _Page()
    page.shape(x, y, 20, 30)
    assert page.numbers() == ([(x, y, x + 20, y + 30)] if found else [])


def test_the_figures_of_a_page_number_are_read_together():
    page = _Page()
    page.shape(52, 10, 14, 30)
    page.shape(70, 10, 14, 30)
    assert page.numbers() == [(52, 10, 84, 40)]
    assert page.numbers(Line("12", 50, 8, 86, 42)) == []  # read already


@pytest.mark.parametrize("tall", [16, 56])
def test_ink_too_low_or_too_tall_is_no_page_number(tall):
    page = _Page()
    page.shape(52, 500, 20, tall)
    assert page.numbers() == []


def test_a_page_number_stands_at_the_right_edge_of_the_music_whatever_the_margins():
    page = _Page()
    page.shape(840, 10, 20, 30)
    narrow = [[Staff(50, 100, 860, 180)], [Staff(50, 300, 860, 380)]]
    assert number_boxes(page.ink, narrow, [], SPACE) == [(840, 10, 860, 40)]


def test_a_page_whose_lines_all_end_early_has_its_number_at_the_sheets_edge():
    page = _Page()
    page.shape(926, 10, 20, 30)
    short = [[Staff(50, 100, 700, 180)], [Staff(50, 300, 700, 380)]]
    assert number_boxes(page.ink, short, [], SPACE) == [(926, 10, 946, 40)]
