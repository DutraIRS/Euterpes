"""Where a line that prints no bar line is cut into the bars of its metre."""

from fractions import Fraction

from euterpes.core.reading.figures import UNNUMBERED
from euterpes.core.reading.metre import common_length, cuts
from euterpes.core.reading.notes import Chord, Head
from euterpes.core.reading.page import Box, Glyph

THREE_FOUR = Fraction(3, 4)


def _chord(x, value, stem=1, dots=0, y=45.0):
    box = Box(x, y - 0.9, x + 2.3, y + 0.9)
    glyph = Glyph("noteheads.s2", box, x, y, 20.0, "Emmentaler-20")
    return Chord(x, 0, (Head(glyph, 0),), None, value, dots, stem)


def _cuts(staves, measure=THREE_FOUR, **how):
    numbered = [list(enumerate(chords)) for chords in staves]
    return cuts(numbered, [], UNNUMBERED, measure, 2.0, **how)


def _quarters(*xs, y=45.0, stem=1):
    return [_chord(x, 2, stem, y=y) for x in xs]


def test_a_line_of_four_bars_of_three_quarters_is_cut_before_each_bars_first_note():
    assert _cuts([_quarters(*range(10, 130, 10))]) == [35, 65, 95]


def test_a_note_that_fills_a_bar_begins_one():
    line = [_chord(10, 2), _chord(20, 2), _chord(30, 2), _chord(40, 1, dots=1)]
    assert _cuts([line]) == [35]


def test_a_line_that_is_not_a_whole_number_of_bars_is_not_cut():
    assert _cuts([_quarters(*range(10, 90, 10))]) == []


def test_the_last_line_of_a_piece_may_end_in_a_part_of_a_bar():
    assert _cuts([_quarters(*range(10, 90, 10))], partial=True) == [35, 65]


def test_a_number_of_bars_that_fits_does_not_end_the_search_for_a_better_one():
    """Six bars: cut into four they ask a little on trust, into five more, into six nothing."""
    values = [(1, 1), *[(3, 0)] * 6, (1, 0), (2, 0), (2, 0), (1, 0), *[(3, 0)] * 6, (1, 1)]
    line = [_chord(10 + 10 * n, value, dots=dots) for n, (value, dots) in enumerate(values)]
    assert _cuts([line]) == [15, 75, 95, 115, 175]


def test_a_note_across_a_bar_is_not_cut():
    line = [_chord(10, 1), _chord(30, 1), _chord(50, 1), _chord(70, 2)]
    assert _cuts([line]) == []


def test_two_staves_are_cut_at_the_same_places():
    top = _quarters(*range(10, 70, 10))
    low = [_chord(10, 1, -1, dots=1, y=85.0), _chord(40, 1, -1, dots=1, y=85.0)]
    assert _cuts([top, low]) == [35]


def test_a_line_under_a_printed_metre_with_a_voice_that_breaks_off_is_a_cadenza():
    """The lower voice stops with no rest: nothing says that these are two bars of three."""
    top = _quarters(*range(10, 70, 10))
    low = _quarters(20, 30, y=60.0, stem=-1)
    assert _cuts([[*top, *low]]) == []
    assert _cuts([[*top, *low]], partial=True) == [35]


def test_lines_of_whole_bars_tell_the_length_of_one():
    """Lines of six, five and seven bars of three quarters, and no time signature."""
    assert common_length([6 * THREE_FOUR, 5 * THREE_FOUR, 7 * THREE_FOUR]) == THREE_FOUR


def test_the_longest_measure_that_the_lines_share_is_theirs():
    assert common_length([Fraction(6), Fraction(3), Fraction(9)]) == Fraction(3, 2)


def test_two_lines_are_too_few_to_tell_a_measure():
    assert common_length([6 * THREE_FOUR, 5 * THREE_FOUR]) is None


def test_lines_with_no_common_measure_tell_none():
    assert common_length([Fraction(17, 16), Fraction(9, 4), Fraction(5, 16)]) is None
