"""Where the letters of a scanned line of words stand, and what the reader of words passed over."""

import numpy
import pytest

from euterpes.omr_letter_places import figure_beside, letters_at, read_along

SMALL = 20
"""How tall an *x* is here."""


def _ink(*letters, height=50, width=400):
    """The ink of a line, each letter as its left, its right, its top and its foot."""
    ink = numpy.zeros((height, width), bool)
    for left, right, top, foot in letters:
        ink[top:foot, left:right] = True
    return ink


def _row(*lefts, wide=14):
    """Letters as tall as an *x*, their feet at 40."""
    return [(left, left + wide, 40 - SMALL, 40) for left in lefts]


def _said(text, *lefts, seen=None, **changes):
    """What a line of small letters at ``lefts`` says, read as ``text``."""
    seen = [left + 7.0 for left in lefts] if seen is None else seen
    return read_along(text, seen, _ink(*_row(*lefts, **changes)))


def test_a_space_that_the_reader_passed_over_is_seen_in_the_picture():
    text, places = _said("leper", 10, 26, 54, 70, 86)
    assert text == "le per"
    assert places[1][1] == pytest.approx(40, abs=1)
    assert places[2][0] == pytest.approx(54, abs=1)
    assert _said("leper", 10, 26, 42, 58, 74)[0] == "leper", "as near as any two letters"
    assert _said("leper", 10, 26, 48, 64, 80)[0] == "leper", "hardly farther"


def test_letters_set_wide_apart_are_one_word():
    assert _said("leper", 10, 34, 58, 84, 108)[0] == "leper"
    assert _said("leper", 10, 34, 58, 90, 114)[0] == "leper", "not twice as far as the others"


def test_a_space_stands_only_between_letters_that_the_reader_saw_on_both_sides():
    """What is cut from the next word at the end of a box is a letter to nobody."""
    ink = _ink(*_row(10, 26, 42), (90, 93, 20, 40))
    assert read_along("gia", [17.0, 33.0, 49.0], ink)[0] == "gia"
    ink = _ink(*_row(10, 26), (70, 73, 20, 40), (74, 77, 20, 40))  # an *r* in two pieces
    assert read_along("gir", [17.0, 25.0, 33.0], ink)[0] == "gir"


def test_a_typewritten_line_has_as_much_room_before_a_stop_and_gets_no_spaces():
    ink = _ink(*_row(10, 26, 42), (70, 74, 36, 40), *_row(92, 108, 124))
    seen = [17.0, 33.0, 49.0, 72.0, 99.0, 115.0, 131.0]
    assert read_along("www.org", seen, ink)[0] == "www.org"
    assert read_along("wwwworg", seen, ink)[0] == "www w org"


def test_a_figure_that_the_reader_has_raised_beside_a_word_stands_apart():
    assert _said("so⁶", 10, 26, 50)[0] == "so 6"


def test_a_line_whose_letters_are_not_all_placed_is_left_as_it_was_read():
    ink = _ink(*_row(10, 26, 54))
    assert read_along("abc", [17.0, 33.0], ink)[0] == "abc"
    assert read_along("a", [17.0], ink) == ("a", letters_at("a", [17.0], ink))


def _placed(text, seen, *letters):
    """Where each letter of a line stands, to the nearest pixel."""
    places = letters_at(text, seen, _ink(*letters))
    return [(round(left), round(right)) for left, right in places]


def test_a_letter_stands_where_its_own_ink_does():
    """The reader goes along a line in even steps, and an *i* is no *m*."""
    stem, wide = (31, 35, 20, 40), (42, 74, 20, 40)
    letters = [*_row(10), stem, wide]
    assert _placed("nim", [17.0, 36.0, 60.0], *letters) == [(10, 24), (31, 35), (42, 74)]


def test_letters_that_touch_share_their_ink_and_one_in_two_pieces_has_both():
    touching = [*_row(10), (28, 56, 20, 40), *_row(60)]
    assert _placed("anna", [17.0, 35.0, 49.0, 67.0], *touching) == [
        (10, 24),
        (28, 42),
        (42, 56),
        (60, 74),
    ]
    parted = [*_row(10), (30, 34, 20, 40), (36, 44, 20, 40), *_row(50)]
    assert _placed("nun", [17.0, 37.0, 57.0], *parted) == [(10, 24), (30, 44), (50, 64)]


def test_what_is_drawn_over_a_line_does_not_close_the_room_between_its_words():
    """The line of a tuplet's bracket, and what the box cuts off the row under this one."""
    words = _row(10, 26, 60, 76)
    apart = [(10, 24), (26, 40), (60, 74), (76, 90)]
    seen = [17.0, 33.0, 67.0, 83.0]
    assert _placed("an on", seen, *words) == apart
    assert _placed("an on", seen, *words, (5, 300, 4, 6)) == apart
    assert _placed("an on", seen, *words, (36, 64, 45, 50)) == apart


def _figure(text, letters, figure):
    """Which letter is a figure beside the words; ``figure`` is its top and its foot."""
    first = text[0].isdigit()
    lefts = [10 + 16 * n for n in range(len(letters))]
    row = [(left, left + 14, 40 - tall, 40) for left, tall in zip(lefts, letters, strict=True)]
    lone = (lefts[-1] + 40, lefts[-1] + 52, *figure)
    if first:
        row = [(left + 60, right + 60, top, foot) for left, right, top, foot in row]
        lone = (10, 22, *figure)
    ink = _ink(*row, lone)
    places = [(float(left), float(right)) for left, right, _top, _foot in [*row, lone]]
    return figure_beside(text, [places[-1], *places[:-1]] if first else places, ink)


@pytest.mark.parametrize(
    ("text", "letters", "figure", "apart"),
    [
        ("Var. 2", (30, 20, 20, 4), (11, 40), None),  # as tall as the capital, on the line
        ("Var. 2", (30, 20, 20, 4), (17, 40), 4),  # smaller
        ("Var. 2", (30, 20, 20, 4), (17, 46), 4),  # as tall, and off the line
        ("pizz. 5", (20, 28, 20, 20, 4), (20, 40), 5),  # no capital there: as tall as an *x*
        ("mezzo 5", (20, 20, 20, 20, 20), (12, 40), None),
        ("5 pizz.", (20, 28, 20, 20, 4), (20, 40), 0),
        ("0 mein", (20, 20, 28, 20), (20, 40), None),  # the word *o*
        ("dolce", (30, 20, 30, 20), (20, 40), None),
    ],
)
def test_a_figure_smaller_than_the_words_or_off_their_line_is_none_of_them(
    text, letters, figure, apart
):
    assert _figure(text, letters, figure) == apart


def test_a_figure_whose_letters_are_not_all_placed_is_left_with_the_words():
    assert figure_beside("Var. 2", [(0.0, 10.0)], _ink((0, 10, 10, 40))) is None
