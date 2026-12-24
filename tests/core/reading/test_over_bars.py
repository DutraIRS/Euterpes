"""Rehearsal marks, the segno and the coda: marks of the bar whose line they stand over."""

from euterpes.core.importers.partwise import BarMark
from euterpes.core.reading.outlines import Outlines
from euterpes.core.reading.over_bars import read_over_bars
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word
from euterpes.core.reading.staves import find_systems

SPACE = 1.75
FIRST = 40.0
"""Where the first note is."""


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _word(text, middle, bold=True):
    return Word(text, Box(middle - 1.5, 30, middle + 1.5, 33), 12.0, "C059-Bold", bold, False)


def _read(*words, glyphs=(), strokes=()):
    """The marks over a staff from 20 to 180 with bar lines at 80, 130 and 180."""
    lines = [_line(20, 40 + n * SPACE, 180, 40 + n * SPACE) for n in range(5)]
    bars = [_line(x, 40, x, 40 + 4 * SPACE, 0.33) for x in (80, 130, 180)]
    page = Page(0, 210, 297, tuple(glyphs), tuple(words), (*lines, *bars, *strokes))
    systems = find_systems(page)
    found = read_over_bars(page, systems, 0, FIRST, Outlines(page, systems))
    return [(round(each.x), each.mark) for each in found]


def test_a_bold_letter_is_a_mark_over_a_bar_line_or_the_clef_only():
    letter = BarMark("B", bold=True)
    assert _read(_word("B", 80)) == [(80, letter)]
    assert _read(_word("B", 22)) == [(20, letter)]
    assert _read(_word("B", 100)) == []  # words at a note


def test_a_mark_over_the_end_of_a_line_of_music_is_of_no_bar_of_it():
    assert _read(_word("B", 180)) == []


def test_a_plain_letter_or_a_figure_is_a_mark_in_a_frame_only():
    assert _read(_word("B", 80, bold=False)) == _read(_word("12", 80)) == []
    frame = [_line(77, y, 83, y) for y in (29, 34)] + [_line(x, 29, x, 34) for x in (77, 83)]
    assert _read(_word("12", 80), strokes=frame) == [(80, BarMark("12", frame="square", bold=True))]


def test_a_segno_is_a_mark_over_a_bar_line_and_a_sign_at_a_note_elsewhere():
    for middle, marks in ((130, [(130, BarMark(sign="segno"))]), (110, [])):
        sign = Glyph("scripts.segno", Box(middle - 2, 28, middle + 2, 34), middle, 31, 20.0, "E")
        assert _read(glyphs=[sign]) == marks
