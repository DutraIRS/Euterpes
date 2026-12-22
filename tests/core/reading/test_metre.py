"""Where a line that prints no bar line is cut into the bars of its metre."""

from fractions import Fraction

from euterpes.core.reading.metre import cuts
from euterpes.core.reading.notes import Chord, Head
from euterpes.core.reading.page import Box, Glyph

MIDDLE = 40.0
THREE_FOUR = Fraction(3, 4)


def _chord(x, value, stem=1, dots=0, y=45.0):
    box = Box(x, y - 0.9, x + 2.3, y + 0.9)
    glyph = Glyph("noteheads.s2", box, x, y, 20.0, "Emmentaler-20")
    return Chord(x, 0, (Head(glyph, 0),), None, value, dots, stem)


def _quarters(*xs):
    return [_chord(x, 2) for x in xs]


def test_a_line_of_four_bars_of_three_quarters_is_cut_where_each_bar_begins():
    line = _quarters(*range(10, 130, 10))
    assert cuts([line], (4, THREE_FOUR), [MIDDLE], 2.0) == [40, 70, 100]


def test_a_note_that_fills_a_bar_begins_one():
    line = [_chord(10, 2), _chord(20, 2), _chord(30, 2), _chord(40, 1, dots=1)]
    assert cuts([line], (2, THREE_FOUR), [MIDDLE], 2.0) == [40]


def test_the_notes_of_every_staff_must_fill_the_line():
    short = _quarters(10, 20, 30, 40, 50)
    full = _quarters(*range(10, 70, 10))
    assert cuts([full, short], (2, THREE_FOUR), [MIDDLE, MIDDLE], 2.0) is None


def test_a_line_that_is_not_a_whole_number_of_bars_is_not_cut():
    line = _quarters(*range(10, 90, 10))
    assert cuts([line], (3, THREE_FOUR), [MIDDLE], 2.0) is None


def test_a_note_across_a_bar_is_not_cut():
    line = [_chord(10, 1), _chord(30, 1), _chord(50, 1), _chord(70, 2)]
    assert cuts([line], (2, THREE_FOUR), [MIDDLE], 2.0) is None


def test_two_staves_are_cut_at_the_same_places():
    top = _quarters(*range(10, 70, 10))
    low = [_chord(10, 1, -1, dots=1), _chord(40, 1, -1, dots=1)]
    assert cuts([top, low], (2, THREE_FOUR), [MIDDLE, MIDDLE], 2.0) == [40]
