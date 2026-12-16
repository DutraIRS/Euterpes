r"""A line's ink is measured as LilyPond measures it, so a Y-offset lands it where LilyPond does.

Euterpes draws Bravura, whose clefs, heads and fingering digits are not as tall as LilyPond's
own: the engraver measures them with LilyPond's heights, printed by LilyPond 2.26.0 for the probe
``tests/fixtures/lilypond/extents.ly`` (see its head), so that the staff lines of a placed line
land where LilyPond's do.
"""

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score, metrics
from euterpes.core.lilypond import parse

PLACE = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . {}))"
)


def _system(music: str):
    score = parse(rf"\score {{ \new Staff {{ {music} }} }}").score
    return layout_score(score, LayoutOptions(width=80.0)).systems[0]


@pytest.mark.parametrize(
    ("glyph", "above", "below"),
    [
        ("gClef", 4.799, 2.549),  # 3.799 above the middle line, standing on the G line
        ("gClefChange", 3.966, 2.039),
        ("fClef", 1.0, 2.499),
        ("fClefChange", 0.799, 1.999),
        ("cClef", 1.999, 1.999),
        ("cClefChange", 1.599, 1.599),
        ("noteheadBlack", 0.545, 0.545),
        ("noteheadWhole", 0.545, 0.545),
        ("fingering1", 1.135, 0.0),
        ("fingering5", 1.124, 0.0),
    ],
)
def test_a_glyphs_layout_box_has_lilyponds_height_and_bravuras_width(glyph, above, below):
    box = metrics.layout_box(glyph)
    assert (-box.top, box.bottom) == (pytest.approx(above), pytest.approx(below))
    drawn = metrics.box(glyph)
    assert (box.left, box.right) == (drawn.left, drawn.right)
    assert box.height != pytest.approx(drawn.height, abs=0.001)


def test_a_glyph_lilypond_draws_no_taller_keeps_bravuras_box():
    assert metrics.layout_box("accidentalSharp") == metrics.box("accidentalSharp")


def test_a_line_that_starts_with_a_treble_clef_reaches_as_high_as_lilyponds():
    system = _system(r"\clef treble c'4")
    assert system.staff_tops[0] - system.top == pytest.approx(1.799, abs=0.001)


def test_a_line_topped_by_a_fingering_reaches_as_high_as_lilyponds_digit():
    system = _system(r"\stemUp g'16[-5 g'-5 g'-5 g'-5]")  # the digit's foot 2.74 over the middle
    assert system.staff_tops[0] + 2.0 - system.top == pytest.approx(2.74 + 1.124, abs=0.02)


def test_a_placed_lines_top_line_stands_under_its_offset_as_in_lilypond():
    system = _system(f"{PLACE.format(12)} \\clef treble c'4")
    assert system.staff_tops[0] - system.page_top() == pytest.approx(12 + 1.799, abs=0.001)
