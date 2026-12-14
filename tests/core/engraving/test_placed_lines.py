r"""Lines placed by ``line-break-system-details``: the top of a line's ink at its Y-offset.

LilyPond measures a Y-offset from the top of the page's music area to the top of the system's
ink, whatever the page holds above it. A probe engraved with LilyPond 2.26 (Y-offsets 40.60 and
67.61, top margin 12 mm, staff size 23.05) put the systems' ink tops at 94.23 mm and 148.93 mm,
margin plus offset to the hundredth, with and without a page-number header and titles above.
"""

import pytest

from euterpes.core.engraving import LayoutOptions, System, layout_score
from euterpes.core.engraving.pages import page_breaks
from euterpes.core.lilypond import parse

PLACE = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . {}))"
)


def _layout(music: str, header: str = ""):
    score = parse(f"{header}\\score {{ \\new Staff {{ {music} }} }}").score
    return layout_score(score, LayoutOptions(width=80.0))


def _systems(music: str, header: str = "") -> tuple[System, ...]:
    return _layout(music, header).systems


def test_the_first_line_stands_at_its_offset_below_the_top_of_the_page():
    first, second = _systems(f"{PLACE.format(30)} c''1 \\break {PLACE.format(55)} d''1")
    assert first.top == pytest.approx(30.0)  # the layout's 0 is the top of the first page
    assert first.page_top() == pytest.approx(0.0)
    assert second.top - first.top == pytest.approx(25.0)
    assert second.page_top() == pytest.approx(second.top - 55.0)


def test_the_offsets_are_kept_ink_to_ink_not_staff_to_staff():
    first, second = _systems(f"{PLACE.format(30)} c'1 \\break {PLACE.format(55)} a'''1")
    assert second.top - first.top == pytest.approx(25.0)
    assert second.staff_tops[0] - first.staff_tops[0] != pytest.approx(25.0)  # ledger lines


def test_the_titles_do_not_move_a_placed_first_line():
    header = r'\header { title = "A Title" composer = "Anon." }'
    layout = _layout(f"{PLACE.format(40)} c''1", header)
    (low,) = layout.systems
    assert low.top == pytest.approx(40.0)
    assert 0.0 < layout.words < 40.0  # the titles stand above it, from the top of the page
    (high,) = _systems(f"{PLACE.format(1)} c''1", header)
    assert high.top == pytest.approx(1.0)  # over the titles, as LilyPond would set it


def test_a_page_begins_where_its_first_line_asks():
    layout = _layout(f"{PLACE.format(30)} c''1 \\pageBreak {PLACE.format(8)} d''1")
    (first,), (second,) = page_breaks(layout, 100.0)
    assert first.top == pytest.approx(30.0)
    assert second.top - second.page_top() == pytest.approx(8.0)


PIANO = r"""\score {{ \new PianoStaff << \new Staff {{ {} c''4 d'' e'' f'' }}
  \new Staff {{ \clef bass \stemUp c''4^5 d''^5 e''^5 f''^5 }} >> }}"""


def test_alignment_distances_hold_whatever_the_ink_does():
    details = r"\once \override Score.NonMusicalPaperColumn.line-break-system-details ="
    placed = parse(PIANO.format(f"{details} #'((Y-offset . 20) (alignment-distances . (7)))"))
    (line,) = layout_score(placed.score, LayoutOptions(width=80.0)).systems
    assert line.staff_tops[1] - line.staff_tops[0] == pytest.approx(7.0)  # into the upper staff
    (free,) = layout_score(parse(PIANO.format("")).score, LayoutOptions(width=80.0)).systems
    assert free.staff_tops[1] - free.staff_tops[0] > 7.0  # moved apart for the ink
