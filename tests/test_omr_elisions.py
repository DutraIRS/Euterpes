"""The small ties under the words of a scanned page."""

import cv2
import numpy
import pytest

from euterpes import omr_elisions


def without_small_ties(ink):
    """The ink of a line without its small ties, and where they are."""
    clear, ties = omr_elisions.without_small_ties(numpy.where(ink, 0, 255).astype(numpy.uint8))
    return clear < 128, ties


def _words(*lefts, height=60):
    """The ink of a line of words: letters of 20 by 30 pixels, their feet at 45."""
    ink = numpy.zeros((height, 400), bool)
    for left in lefts:
        ink[15:45, left : left + 20] = True
    return ink


def _bowed(ink, left, right, top=45, deep=7, thick=3):
    """The same with a bow under it, its ends at ``top`` and its middle ``deep`` under them."""
    xs = numpy.arange(left, right + 1)
    ys = top + deep * (1 - ((xs - (left + right) / 2) / ((right - left) / 2)) ** 2)
    drawn = ink.astype(numpy.uint8)
    points = numpy.stack([xs, numpy.round(ys)], axis=1).astype(numpy.int32)
    cv2.polylines(drawn, [points], False, 1, thick)
    return drawn > 0


def test_a_small_tie_is_found_and_the_room_over_it_is_white_again():
    plain = _words(20, 45, 100, 125)
    clear, ties = without_small_ties(_bowed(plain, 65, 100, top=49))
    assert ties == pytest.approx([82.5], abs=1.5)
    assert (clear == plain).all()


def test_one_that_touches_the_letters_over_it_is_found():
    plain = _words(20, 45, 95, 120)
    clear, ties = without_small_ties(_bowed(plain, 60, 100, top=45))
    assert ties == pytest.approx([80], abs=1.5)
    assert (clear[45:] == plain[45:]).all()


def test_the_tail_of_a_comma_that_a_tie_touches_stays():
    comma = _words(20, 100, 125)
    comma[40:46, 61:69] = comma[46:52, 58:65] = True
    clear, ties = without_small_ties(_bowed(comma, 65, 100, top=47))
    assert len(ties) == 1
    assert clear[46:52, 58:62].all()
    assert not clear[46:, 70:].any()


def test_the_tail_of_a_comma_that_reaches_down_as_far_as_the_tie_stays():
    comma = _words(20, 100, 125)
    comma[40:52, 60:68] = True
    clear, ties = without_small_ties(_bowed(comma, 66, 100, top=45))
    assert len(ties) == 1
    assert clear[40:52, 60:68].all()
    assert not clear[45:, 72:].any()


def test_the_letters_stand_no_lower_for_a_tie_that_joins_two_of_them():
    joined = _bowed(_words(20, 60, 95), 75, 100, top=45)
    assert without_small_ties(joined)[1] == pytest.approx([87], abs=2)


def test_each_of_two_is_found():
    ink = _bowed(_bowed(_words(20, 80, 140), 40, 80, top=49), 100, 140, top=49)
    assert without_small_ties(ink)[1] == pytest.approx([60, 120], abs=1.5)


@pytest.mark.parametrize(
    "bow",
    [
        {"left": 45, "right": 95, "deep": 0},  # straight: the line of a held word
        {"left": 20, "right": 120, "deep": 9},  # wide: a slur of notes
        {"left": 59, "right": 81, "deep": 8},  # narrow: a comma, or a piece of a letter
        {"left": 50, "right": 90, "top": 28},  # among the letters
        {"left": 45, "right": 80, "top": 55, "deep": 9},  # far under them
    ],
)
def test_what_has_not_its_form_or_place_is_none(bow):
    ink = _bowed(_words(20, 100, 125, height=70), **bow)
    clear, ties = without_small_ties(ink)
    assert ties == ()
    assert (clear == ink).all()


def test_the_round_foot_of_a_letter_is_none():
    drawn = _words(20, 100, 125, height=75).astype(numpy.uint8)
    cv2.ellipse(drawn, (70, 45), (18, 22), 0, 0, 180, 1, -1)
    assert without_small_ties(drawn > 0)[1] == ()


def test_nothing_is_left_of_a_tie_with_soft_edges():
    ink = _bowed(_words(20, 45, 100, 125), 65, 100, top=51)
    soft = cv2.GaussianBlur(numpy.where(ink, 0, 255).astype(numpy.uint8), (3, 3), 0)
    clear, ties = omr_elisions.without_small_ties(soft)
    assert len(ties) == 1
    assert clear[48:].min() > 200  # no more than a trace


def test_nothing_is_found_where_no_letter_stands():
    ink = _bowed(numpy.zeros((60, 200), bool), 60, 95)
    assert without_small_ties(ink)[1] == ()
