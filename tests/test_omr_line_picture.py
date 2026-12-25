"""The picture of a line of words, without what the music draws into its box."""

import numpy
import pytest

from euterpes.omr_line_picture import about_its_ink, alone, of_whole_letters

BOX = (100, 100, 400, 140)
"""A box of a line of words, 40 pixels tall."""
FEET = 130


def _page(*marks):
    """A page with a line of words in the box, and other marks: left, top, right, bottom."""
    page = numpy.full((240, 600), 255, numpy.uint8)
    for left, top, right, bottom in (*_LETTERS, *marks):
        page[top:bottom, left:right] = 0
    return page


_LETTERS = [(left, 112, left + 14, FEET) for left in (110, 130, 150, 220, 240, 260)]


def _left(*marks):
    """What is left of the ink in the box beside the letters' own, and where lines begin in it."""
    page = _page(*marks)
    clear, held = alone(page, BOX)
    own = _page()[100:140, 100:400]
    assert (clear[own == 0] < 128).all(), "a letter's own"
    return int(((clear < 128) & (own > 128)).sum()), held


def test_a_line_of_words_with_nothing_else_in_its_box_is_as_it_was():
    page = _page((110, 60, 160, 90))
    clear, held = alone(page, BOX)
    assert (clear == page[100:140, 100:400]).all()
    assert held == ()


def test_a_bar_line_through_the_box_is_taken_out():
    assert _left((190, 40, 194, 220)) == (0, ())
    assert _left((190, 104, 194, 138))[0] == 4 * 34, "one that ends in it, an *l*"
    assert _left((190, 40, 204, 220))[0] == 14 * 40, "one far wider than a bar line"


def test_a_hyphen_that_a_bar_line_goes_through_stays():
    left, _held = _left((190, 40, 194, 220), (184, 120, 200, 123))
    assert left == 16 * 3


@pytest.mark.parametrize(
    ("mark", "goes"),
    [
        ((190, 80, 196, 108), True),  # the foot of what stands over it
        ((190, 134, 196, 170), True),  # the head of what is under it
        ((190, 80, 196, 125), False),  # deep in the line
        ((190, 94, 196, 108), False),  # hardly out of the box: the dot of an *i*
        ((190, 136, 196, 145), False),
        ((190, 60, 196, 98), None),  # not in the box at all
    ],
)
def test_what_comes_into_the_box_from_beside_it_is_taken_out(mark, goes):
    left, _held = _left(mark)
    inside = max(min(mark[3], 140) - max(mark[1], 100), 0) * 6
    assert left == (0 if goes or goes is None else inside)


def test_the_line_after_a_held_syllable_is_taken_out_and_known():
    left, held = _left((280, 128, 380, 130))
    assert left == 0
    assert held == (pytest.approx(180, abs=2),)


def test_a_line_that_begins_just_after_the_box_is_known_at_its_edge():
    page = _page((396, 128, 560, 130))
    clear, held = alone(page, BOX)
    assert held == (pytest.approx(296, abs=2),)
    assert (clear[:, 290:] > 128).all()


@pytest.mark.parametrize(
    "line",
    [
        (280, 128, 300, 130),  # too short: a hyphen
        (280, 115, 380, 117),  # far over the feet
        (280, 124, 380, 131),  # too thick
        (60, 128, 480, 130),  # through the whole box: a staff's
        (106, 128, 168, 130),  # with letters on it: their own feet, that join
    ],
)
def test_what_is_no_line_of_a_held_syllable_stays(line):
    page = _page(line)
    clear, held = alone(page, BOX)
    assert held == ()
    assert (clear == page[100:140, 100:400]).all()


def _ends(*marks, box=BOX):
    """How far the ends of the box move, for these letters at them."""
    left, top, right, bottom = of_whole_letters(_page(*marks), box)
    assert (top, bottom) == (box[1], box[3])
    return left - box[0], right - box[2]


@pytest.mark.parametrize(
    ("letter", "beyond", "moved"),
    [
        ((390, 112, 406, 130), (), 7),  # by itself: most of it is in the box
        ((394, 112, 410, 130), (), -7),  # most of it is not
        ((390, 112, 406, 130), (409, 112, 420, 130), -11),  # the first letter of what is beyond
        ((390, 104, 396, 130), (409, 112, 420, 130), 0),  # not cut
        ((390, 60, 406, 180), (), 0),  # no letter: far taller
        ((398, 124, 402, 130), (), 0),  # a stop
        ((390, 112, 440, 130), (), 0),  # something wider than any letter
    ],
)
def test_no_letter_is_cut_at_the_end_of_a_box(letter, beyond, moved):
    near = (374, 112, 388, 130)  # the letter before it, near
    marks = [letter, *([beyond] if beyond else [near] if moved >= 0 else [])]
    assert _ends(*marks) == (0, moved)
    mirrored = [(500 - right, top, 500 - left, foot) for left, top, right, foot in marks]
    whole = [(500 - right, top, 500 - left, foot) for left, top, right, foot in _LETTERS]
    page = numpy.full((240, 600), 255, numpy.uint8)
    for left, top, right, foot in (*mirrored, *whole):
        page[top:foot, left:right] = 0
    left, _top, right, _bottom = of_whole_letters(page, BOX)
    assert (left - 100, right - 400) == (-moved, 0)


def test_a_letter_cut_in_a_word_goes_where_most_of_it_is():
    for start, moved in ((390, 7), (394, -7)):
        word = [(start - 17, 112, start - 3, 130), (start, 112, start + 16, 130)]
        assert _ends(*word, (start + 19, 112, start + 33, 130)) == (0, moved)


def test_what_goes_on_over_or_under_the_box_is_no_letter_that_its_end_cuts():
    """The head of a note over it, the figure of a finger under it."""
    assert _ends((390, 80, 406, 114)) == (0, 0)
    assert _ends((390, 126, 406, 160)) == (0, 0)


def test_a_box_has_as_much_paper_over_its_letters_as_under_them():
    ink = _page() < 128
    assert about_its_ink((100.0, 111.0, 400.0, 150.0), ink, 5.0) == (100.0, 107.0, 400.0, 134.0)
    empty = (300.0, 100.0, 400.0, 140.0)
    assert about_its_ink(empty, ink, 5.0) == empty


def test_a_box_with_nothing_but_pieces_of_letters_stays():
    page = numpy.full((240, 600), 255, numpy.uint8)
    page[112:130, 80:112] = page[112:130, 108:140] = 0
    assert of_whole_letters(page, (100, 100, 118, 140)) == (100, 100, 118, 140)


def test_a_page_in_colour_is_read_as_a_grey_one():
    page = numpy.dstack([_page((190, 40, 194, 220), (394, 112, 410, 130))] * 3)
    assert of_whole_letters(page, BOX) == (100, 100, 393, 140)
    clear, _held = alone(page, BOX)
    assert (clear[:, 85:100] > 128).all()
    assert (page[100:140, 190:194] == 0).all(), "the page itself is left as it is"
