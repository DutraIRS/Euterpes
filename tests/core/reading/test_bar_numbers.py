"""Whether the lines of a page begin with bar numbers, and how those are set."""

import pytest

from euterpes.core.importers import partwise
from euterpes.core.reading.bar_numbers import keep_numbers, number_over, read_bar_numbers
from euterpes.core.reading.page import Box, Page, Stroke, Word
from euterpes.core.reading.staves import find_systems

LEFT, SPACE = 20.0, 1.75


def _number(text, line, start=None, end=None, over=1.0, size=9.0, italic=False, bold=False):
    """A figure over a line of the page: where it starts or ends, from the staff's end."""
    mm = size * 25.4 / 72
    wide = 0.5 * len(text) * mm
    left = LEFT + (end * SPACE - wide if start is None else start * SPACE)
    bottom = 60 + 40 * line - over * SPACE
    return Word(text, Box(left, bottom - 0.7 * mm, left + wide, bottom), size, "F", bold, italic)


def _read(*words, lines=4):
    staves = tuple(
        Stroke("ML", ((LEFT, y + n * SPACE), (190, y + n * SPACE)), width=0.18)
        for y in (60 + 40 * line for line in range(lines))
        for n in range(5)
    )
    page = Page(0, 210, 297, (), words, strokes=staves)
    return read_bar_numbers([(page, find_systems(page))])


def test_numbers_before_the_staff_end_where_it_begins():
    found = _read(*(_number(str(9 * line), line, end=-0.1) for line in (1, 2, 3)))
    assert (found.shown, found.side, found.size) == (True, "right", 9.0)
    assert (found.bold, found.italic) == (False, False)
    assert found.over == pytest.approx(1.0)


def test_numbers_over_the_clef_keep_their_style():
    found = _read(
        *(
            _number(text, line, start=0.1, over=2.4, size=11.0, italic=True, bold=True)
            for line, text in enumerate(("5", "12", "101"), 1)
        )
    )
    assert (found.shown, found.side, found.size) == (True, "left", 11.0)
    assert (found.bold, found.italic) == (True, True)
    assert found.over == pytest.approx(2.4)


def test_numbers_over_the_end_of_the_staff_have_their_middle_there():
    wide = 0.5 * 2 * 9 * 25.4 / 72 / SPACE
    found = _read(*(_number(str(9 + line), line, start=-wide / 2) for line in (1, 2, 3)))
    assert found.side == "center"


def test_a_line_that_begins_inside_a_bar_has_none_and_a_high_note_lifts_one():
    found = _read(_number("5", 1, end=-0.1), _number("9", 3, end=-0.1), lines=5)
    assert found.shown and found.over == pytest.approx(1.0)
    raised = _read(
        *(
            _number(str(9 * line), line, end=-0.1, over=3.5 if line == 2 else 1.0)
            for line in (1, 2, 3)
        )
    )
    assert raised.over == pytest.approx(1.0)


def test_a_page_without_any_is_not_numbered():
    fingering = Word("3", Box(60, 95, 62, 97), 9.0, "F", False, False)
    page_number = _number("12", 1, start=0.0, over=5.0)
    assert _read(fingering, page_number).shown is False


def test_what_a_page_does_not_tell_is_not_said():
    assert _read(lines=1) is None, "the first line has no number whatever the engraver does"
    some = [_number(str(5 * line), line, end=-0.1) for line in (1, 2)]
    assert _read(*some, lines=6) is None
    assert _read(some[0], lines=6).shown is False, "one figure is no numbering"
    assert _read(_number("1", 0, end=-0.1), lines=2).shown is False, "the first line is not asked"


def _bars(*numbers, begins=()):
    return [partwise.Bar(number=n, staves=int(at in begins)) for at, n in enumerate(numbers)]


def _kept(bars, shown=True):
    keep_numbers(bars, partwise.BarNumbers(shown=shown))
    return [bar.number for bar in bars]


def test_the_numbers_over_the_lines_are_kept_when_they_go_up():
    assert _kept(_bars(3, 0, 9, 0, 14)) == [0, 0, 9, 0, 14]
    assert _kept(_bars(0, 9, 4)) == [0, 0, 0], "something else, such as a fingering"
    assert _kept(_bars(0, 9, 14), shown=False) == [0, 0, 0]


def test_a_second_score_counts_anew():
    assert _kept(_bars(0, 9, 1, 0, 5, begins=(2,))) == [0, 9, 0, 0, 5]


def test_the_number_over_a_line_is_the_figure_there():
    words = (_number("12", 1, end=-0.1),)
    staves = tuple(
        Stroke("ML", ((LEFT, y + n * SPACE), (190, y + n * SPACE)), width=0.18)
        for y in (60, 100)
        for n in range(5)
    )
    page = Page(0, 210, 297, (), words, strokes=staves)
    assert [number_over(page, system) for system in find_systems(page)] == [0, 12]
