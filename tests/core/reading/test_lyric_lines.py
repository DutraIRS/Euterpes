"""How the lyrics of a piece are set, told by where its syllables are printed."""

import pytest

from euterpes.core.reading.lyric_lines import SungAt, first_verses, read_lyric_lines
from euterpes.core.reading.page import Box, Word
from euterpes.core.reading.staves import Staff

SPACE = 1.75


def _line(under, top=60.0, verse=1, page=0, text="la la la", size=11.0, italic=False, bold=False):
    """The syllables of a line that stands so many spaces under the top line of its staff."""
    staff = Staff(tuple(top + n * SPACE for n in range(5)), 20.0, 190.0)
    foot = top + under * SPACE
    sung = []
    for place, syllable in enumerate(text.split()):
        tail = 0.2 * size * 25.4 / 72 if set(syllable) & set("gjpqy,") else 0.0
        left = 30.0 + 12 * place
        box = Box(left, foot - 0.7 * size * 25.4 / 72, left + 6, foot + tail)
        sung.append(SungAt(Word(syllable, box, size, "F", bold, italic), verse, staff, page))
    return sung


def test_syllables_stand_on_their_line_whatever_hangs_under_it():
    lines = read_lyric_lines(_line(8.5, text="gay la, joy"))
    assert (lines.size, lines.bold, lines.italic) == (11.0, False, False)
    assert lines.under == pytest.approx((8.5,))


def test_most_of_the_lines_tell_where_a_verse_stands():
    pushed = [*_line(10.9), *_line(8.52, top=90), *_line(8.48, top=120), *_line(7.0, top=150)]
    assert read_lyric_lines(pushed).under == pytest.approx((8.5,), abs=0.03)


def test_the_same_place_on_two_pages_is_two_lines():
    first = _line(9.4, text="la la la la la la")
    others = [*_line(8.5, page=1), *_line(8.5, page=2)]
    assert read_lyric_lines(first + others).under == pytest.approx((8.5,))


def test_verses_are_told_by_the_distance_between_them():
    one = [*_line(8.5), *_line(8.5, top=90), *_line(8.5, top=120)]
    two = [*_line(10.4, top=150), *_line(13.4, top=150, verse=2)]
    three = [*_line(9.0, top=180), *_line(12.0, top=180, verse=2), *_line(15, top=180, verse=3)]
    assert read_lyric_lines(one + two + three).under == pytest.approx((8.5, 11.5, 14.5))
    second = _line(11.0, top=210, verse=2)  # sung to notes that the first verse has no words for
    assert read_lyric_lines(one + two + second).under == pytest.approx((8.5, 11.5))


def test_the_letters_are_those_of_most_syllables():
    lines = read_lyric_lines(
        [*_line(8.5, size=9.0, italic=True, bold=True), *_line(8.5, top=90, text="la")]
    )
    assert (lines.size, lines.bold, lines.italic) == (9.0, True, True)


def test_lines_over_the_staff_say_nothing_of_those_under_it():
    over = [*_line(-3.0), *_line(-3.0, top=90)]
    assert read_lyric_lines(over).under == ()
    assert read_lyric_lines(over + _line(8.5, top=120)).under == pytest.approx((8.5,))


def test_a_piece_that_is_not_sung_says_nothing():
    assert read_lyric_lines([]) is None


def test_the_first_verse_of_each_staff_of_a_line_of_music_is_told():
    upper, lower = _line(8.5, text="la la joy"), _line(9.7, top=100)
    second = _line(12.4, top=100, verse=2)
    staves = [upper[0].staff, Staff((80, 81, 82, 83, 84), 20.0, 190.0), lower[0].staff]
    found = first_verses([*upper, *lower, *second], staves)
    assert found == {0: pytest.approx(8.5), 2: pytest.approx(9.7)}
