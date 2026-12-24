"""Every dynamic that is read is drawn, none passed over without a word."""

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, layout_score, metrics
from euterpes.core.engraving.marks import dynamic_glyphs
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.mark_reader import DYNAMICS

PLACE = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30))"
)


def _drawn(dynamic, placed):
    """The left and the right of a dynamic's ink from the middle of its note's head."""
    text = f"\\new Staff {{ \\time 4/4 {PLACE if placed else ''} c''2\\{dynamic} r2 }}"
    system = layout_score(parse(text).score, LayoutOptions(width=100.0)).systems[0]
    glyphs = [item for item in system.items if isinstance(item, Glyph)]
    head = next(item for item in glyphs if item.name == "noteheadHalf")
    boxes = [
        metrics.box(item.name).moved(item.x - head.x - metrics.box(head.name).width / 2, 0.0)
        for item in glyphs
        if item.name.startswith("dynamic")
    ]
    return min(box.left for box in boxes), max(box.right for box in boxes)


@pytest.mark.parametrize("placed", [True, False])
@pytest.mark.parametrize("dynamic", sorted(DYNAMICS))
def test_every_dynamic_that_is_read_is_drawn_at_its_note(dynamic, placed):
    left, right = _drawn(dynamic, placed)
    assert left < 0 < right


@pytest.mark.parametrize(
    ("dynamic", "middle"), [("fz", -0.19), ("rfz", -0.05), ("sfp", 0.0), ("sp", 0.02)]
)
def test_it_stands_under_its_note_as_lilypond_has_it(dynamic, middle):
    """The numbers are LilyPond 2.26's, from its PDF of the same music, in staff spaces."""
    left, right = _drawn(dynamic, placed=True)
    assert (left + right) / 2 == pytest.approx(middle, abs=0.1)


def test_a_dynamic_that_is_none_has_no_glyphs():
    assert dynamic_glyphs("") == ()
    assert dynamic_glyphs("n") == ()
