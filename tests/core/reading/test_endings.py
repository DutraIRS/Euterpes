"""The brackets over a repeat's endings."""

import pytest

from euterpes.core.reading.endings import read_endings
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word
from euterpes.core.reading.staves import find_systems

SPACE = 1.75


def _line(x1, y1, x2, y2):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=0.18)


def _word(text, x, y):
    return Word(text, Box(x, y, x + 1.2 * len(text), y + 1.7), 7.0, "CenturySchL-Roma")


def _read(strokes, words=(), glyphs=(), first=30.0):
    """The endings over one staff from 20 to 180, with bar lines at 60, 100 and 180."""
    staff = [_line(20.0, 40.0 + n * SPACE, 180.0, 40.0 + n * SPACE) for n in range(5)]
    bars = [_line(x, 40.0, x, 47.0) for x in (60.0, 100.0, 180.0)]
    page = Page(0, 210, 297, tuple(glyphs), tuple(words), (*staff, *bars, *strokes))
    return read_endings(page, find_systems(page), 0, first)


def _bracket(left, right, closed=True):
    ends = [left, right] if closed else [left]
    return [_line(left, 32.0, right, 32.0), *(_line(x, 32.0, x, 35.5) for x in ends)]


def test_a_bracket_from_a_bar_line_with_a_number_in_its_corner_is_an_ending():
    words = [_word("1.", 61.5, 32.8), _word("2.", 101.5, 32.8)]
    found = _read([*_bracket(60.0, 99.5), *_bracket(100.0, 180.0, closed=False)], words)
    assert [(ending.numbers, ending.closed) for ending in found] == [("1", True), ("2", False)]
    assert [ending.ink for ending in found] == [(words[0],), (words[1],)]


@pytest.mark.parametrize(
    ("label", "numbers"), [("1.–3.", "1,2,3"), ("1.,2.", "1,2"), ("1.2.", "1,2"), ("2", "2")]
)
def test_a_label_names_the_passes(label, numbers):
    assert _read(_bracket(60.0, 99.5), [_word(label, 61.5, 32.8)])[0].numbers == numbers


def test_the_number_may_be_set_in_the_music_font():
    box = Box(61.5, 32.8, 62.7, 34.6)
    one = Glyph("one", box, 61.5, 34.6, 8.0, "Emmentaler-20")
    assert [ending.numbers for ending in _read(_bracket(60.0, 99.5), (), [one])] == ["1"]


def test_the_name_of_a_chord_under_a_bracket_is_no_part_of_its_number():
    words = [_word("1.", 61.5, 32.8), _word("D", 62.0, 35.8)]
    (found,) = _read(_bracket(60.0, 99.5), words)
    assert (found.numbers, found.ink) == ("1", (words[0],))


def test_a_bracket_that_begins_at_a_note_is_a_tuplets():
    """Half a tuplet's bracket is a line with one hook too; here a finger stands under it."""
    assert _read(_bracket(70.0, 90.0, closed=False), [_word("1", 71.5, 32.8)]) == []


def test_a_bracket_with_no_number_goes_on_from_the_line_before():
    (found,) = _read([_line(27.0, 32.0, 60.0, 32.0)])
    assert (found.numbers, found.closed) == ("", False)
    assert _read([_line(62.0, 32.0, 99.0, 32.0)]) == []  # past the first note: nothing goes on


def test_a_line_that_leads_to_a_number_is_half_a_tuplets_bracket():
    """It begins right after the bar line, over a note with a finger."""
    figure = Word("6", Box(90.8, 31.1, 92.0, 32.9), 7.0, "C059-Italic", False, True)
    lines = _bracket(61.0, 90.0, closed=False)
    assert _read(lines, [_word("1", 62.0, 32.8), figure]) == []
    assert len(_read(lines, [_word("1", 62.0, 32.8)])) == 1


def test_a_bracket_pushed_high_goes_on_when_the_next_ending_begins_where_it_ends():
    """High notes under it: it stands nearer to the line of music above."""
    first = [_line(27.0, 14.0, 60.0, 14.0), _line(60.0, 14.0, 60.0, 17.5)]
    second = [_line(60.4, 14.0, 99.0, 14.0), _line(60.4, 14.0, 60.4, 17.5)]
    assert _read(first) == []
    found = _read([*first, *second], [_word("2.", 61.9, 14.8)])
    assert [ending.numbers for ending in found] == ["", "2"]
