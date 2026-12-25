"""Where the clefs stand that change inside a bar, as LilyPond's own pages have them."""

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, layout_score, metrics
from euterpes.core.engraving.clef_changes import clef_left
from euterpes.core.lilypond import parse


def test_it_stands_a_space_before_its_notes():
    assert clef_left([(0, 1.3)], begins=10, head=10, width=2) == pytest.approx(7)
    assert clef_left([], begins=10, head=10, width=2) == pytest.approx(7)


def test_it_stands_before_their_accidentals():
    assert clef_left([(0, 1.3), (8.8, 9.7)], begins=8.7, head=10, width=2) == pytest.approx(5.8)


def test_the_ledger_lines_of_its_notes_are_not_before_them():
    assert clef_left([(9.6, 11.7), (10, 11.3)], begins=10, head=10, width=2) == pytest.approx(7)


def test_it_stands_halfway_where_there_is_little_room():
    assert clef_left([(5, 6.4), (6, 6.6)], begins=10, head=10, width=2) == pytest.approx(7.3)


PLACED = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30)) "
)


def _glyphs(bar):
    """The signs of a line of one bar in a file that places its lines."""
    score = parse(rf"\new Staff {{ {PLACED} {bar} }}").score
    system = layout_score(score, LayoutOptions(width=60.0, title=False)).systems[0]
    glyphs = [item for item in system.items if isinstance(item, Glyph)]
    return [
        (item.name, item.x + metrics.box(item.name).left, item.x + metrics.box(item.name).right)
        for item in sorted(glyphs, key=lambda item: item.x)
    ]


def test_a_laid_out_file_has_the_clef_beside_its_notes():
    signs = _glyphs(r"g'4 g'4 \clef bass c4 c4")
    at = next(n for n, (name, *_) in enumerate(signs) if name == "fClefChange")
    (_, left, right), (_, head, _) = signs[at], signs[at + 1]
    assert head - right == pytest.approx(1.0, abs=0.01)
    assert left - signs[at - 1][2] == pytest.approx(0.9, abs=0.15)


def test_a_clef_that_is_no_change_is_not_printed():
    assert not [name for name, *_ in _glyphs(r"g'4 g'4 \clef treble g'4 g'4") if "Change" in name]
