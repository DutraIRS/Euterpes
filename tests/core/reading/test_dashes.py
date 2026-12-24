"""Dashed lines that a page draws dash by dash."""

from euterpes.core.reading.dashes import with_dashed_lines
from euterpes.core.reading.page import Box, Glyph, Stroke


def _dash(left, right, y=40.0, width=0.2):
    return Stroke("ML", ((left, y), (right, y)), width=width)


def _row(count, y=40.0, length=1.6, gap=0.7):
    step = length + gap
    return [_dash(50 + n * step, 50 + n * step + length, y) for n in range(count)]


def _head(x, y):
    return Glyph("noteheads.s2", Box(x - 1, y - 0.9, x + 1, y + 0.9), x - 1, y, 20.0, "Leland")


def test_a_row_of_even_dashes_is_one_dashed_line_with_its_last_dash_cut_short():
    stem = Stroke("ML", ((70, 30), (70, 40)), width=0.2)
    (line, kept) = with_dashed_lines([*_row(6), _dash(63.8, 64.1), stem], [])
    assert line.dashed and line.points == ((50, 40.0), (64.1, 40.0)) and line.width == 0.2
    assert kept is stem


def test_a_few_lines_or_uneven_ones_are_no_dashed_line():
    few = _row(3)
    assert with_dashed_lines(few, []) == few
    uneven = [_dash(50, 51.6), _dash(52.3, 53.9), _dash(56, 57.6), _dash(58.3, 59.9)]
    assert with_dashed_lines(uneven, []) == uneven


def test_the_ledger_lines_of_even_notes_are_no_dashed_line():
    """Each has a head in its middle, or the next ledger line, which leads to the head."""
    near, far = _row(6, length=3.0), _row(6, y=41.75, length=3.0)
    heads = [_head(51.5 + 3.7 * n, 40.0) for n in range(6)]
    assert with_dashed_lines(near, heads) == near
    assert with_dashed_lines([*near, *far], []) == [*near, *far]
    assert len(with_dashed_lines(near, [_head(51.5 + 3.7 * n, 60.0) for n in range(6)])) == 1
