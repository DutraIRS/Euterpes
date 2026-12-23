r"""Lines placed by ``line-break-system-details``: the top of a line's ink at its Y-offset.

LilyPond measures a Y-offset from the top of the page's music area to the top of the system's
ink, whatever the page holds above it. A probe engraved with LilyPond 2.26 (Y-offsets 40.60 and
67.61, top margin 12 mm, staff size 23.05) put the systems' ink tops at 94.23 mm and 148.93 mm,
margin plus offset to the hundredth, with and without a page-number header and titles above.
"""

import pytest

from euterpes.core.engraving import LayoutOptions, Spacing, System, layout_score, metrics
from euterpes.core.engraving.analysis import analyse
from euterpes.core.engraving.drawing import SystemDrawer
from euterpes.core.engraving.pages import page_breaks
from euterpes.core.engraving.planning import Planner
from euterpes.core.engraving.primitives import Glyph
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


def test_at_constant_speed_no_line_stands_at_the_place_of_a_line_of_the_file():
    """Its lines are shorter than the file's: a place would send each to a page of its own."""
    options = LayoutOptions(width=40.0, spacing=Spacing.CONSTANT_SPEED)
    bars = "c''8 d'' e'' f'' g'' f'' e'' d'' | " * 4
    lines = [
        layout_score(
            parse(f"{{ {first} {bars} \\break {second} {bars} }}").score, options, float
        ).systems
        for first, second in (("", ""), (PLACE.format(30), PLACE.format(90)))
    ]
    free, placed = ([(line.start, line.top) for line in found] for found in lines)
    assert len(free) > 2
    assert placed == free
    assert {line.y_offset for line in lines[1]} == {None}


PIANO = r"""\score {{ \new PianoStaff << \new Staff {{ {} c''4 d'' e'' f'' }}
  \new Staff {{ \clef bass \stemUp c''4^5 d''^5 e''^5 f''^5 }} >> }}"""


def test_alignment_distances_hold_whatever_the_ink_does():
    details = r"\once \override Score.NonMusicalPaperColumn.line-break-system-details ="
    placed = parse(PIANO.format(f"{details} #'((Y-offset . 20) (alignment-distances . (7)))"))
    (line,) = layout_score(placed.score, LayoutOptions(width=80.0)).systems
    assert line.staff_tops[1] - line.staff_tops[0] == pytest.approx(7.0)  # into the upper staff
    options = LayoutOptions(width=80.0)
    analysis = analyse(placed.score)
    (plan,) = Planner(analysis, options, None).plans()
    drawing = SystemDrawer(analysis, plan, options, first=True)
    drawing.draw()
    assert drawing.crowding() == {}  # nor is any room asked for
    (free,) = layout_score(parse(PIANO.format("")).score, LayoutOptions(width=80.0)).systems
    assert free.staff_tops[1] - free.staff_tops[0] > 7.0  # moved apart for the ink


@pytest.mark.parametrize(("given", "stands"), [("18 9", [18.0, 27.0]), ("18", [18.0, None])])
def test_each_staff_stands_at_its_own_distance_and_one_without_as_it_would(given, stands):
    details = r"\once \override Score.NonMusicalPaperColumn.line-break-system-details ="
    song = r"""\score {{ << \new Staff {{ {} c''4 d'' e'' f'' }} \new PianoStaff <<
      \new Staff {{ c''4 d'' e'' f'' }} \new Staff {{ \clef bass c4 d e f }} >> >> }}"""
    options = LayoutOptions(width=80.0)
    placed = parse(song.format(f"{details} #'((Y-offset . 20) (alignment-distances . ({given})))"))
    (line,), (free,) = (
        layout_score(score, options).systems
        for score in (placed.score, parse(song.format("")).score)
    )
    first, second, third = line.staff_tops
    usual = free.staff_tops[2] - free.staff_tops[1]
    assert second - first == pytest.approx(stands[0])
    assert third - first == pytest.approx(stands[1] or 18.0 + usual)


CROSSING = r"""\score {{ \new PianoStaff << \new Staff = "upper" {{ \clef treble {} \stemUp {} }}
  \new Staff = "lower" {{ \clef bass s2 }} >> }}"""


def _crossing(music: str) -> System:
    source = CROSSING.format(PLACE.format(12), music)
    (line,) = layout_score(parse(source).score, LayoutOptions(width=80.0)).systems
    return line


def _digit_top(line: System) -> float:
    return min(
        item.y + metrics.layout_box(item.name).top * item.scale
        for item in line.items
        if isinstance(item, Glyph) and item.name.startswith("fingering")
    )


def test_a_beam_across_the_staves_does_not_count_for_the_offset():
    """LilyPond keeps a cross-staff beam, its stems and its fingerings out of the line's skyline.

    Engraved clean by LilyPond 2.26 with a Y-offset of 12 (``g''8[-5`` beamed with ``c'-1`` on
    the lower staff, twice): the upper staff's top line stood 13.70 spaces below the margin,
    fingerings or not, just as with the clef alone, and the digits reached 5.3 spaces above
    the offset. With the same notes on one staff, the digits' top stood at the offset.
    """
    plain = _crossing(r"g''8[-5 g''-5 g''-5 g''-5]")
    assert plain.top == pytest.approx(12.0)
    assert plain.page_top() == pytest.approx(0.0)
    assert _digit_top(plain) == pytest.approx(12.0)  # the digits are the highest ink
    crossing = _crossing(
        r"""g''8[-5 \change Staff = "lower" c'-1 \change Staff = "upper" g''-5"""
        r""" \change Staff = "lower" c'-1] \change Staff = "upper" """
    )
    assert crossing.page_top() == pytest.approx(0.0)  # it stands at its offset all the same
    assert crossing.staff_tops[0] == pytest.approx(_crossing("s2").staff_tops[0])  # the clef
    assert crossing.top < 12.0 - 3.0  # its ink reaches above its place, as LilyPond's does
    assert _digit_top(crossing) == pytest.approx(crossing.top)


SMALL = {
    "layout": r"\score {{ \new PianoStaff << \new Staff {{ {} }} \new Staff {{ c'1 c'1 }} >>"
    r" \layout {{ #(layout-set-staff-size 10) {} }} }}",
    "magnified": r"\score {{ \new Staff \with {{ \magnifyStaff #1/2 }} {{ {} }}"
    r" \layout {{ {} }} }}",
}


@pytest.mark.parametrize("way", SMALL)
def test_a_smaller_score_s_places_count_in_the_page_s_staff_spaces(way: str):
    """As LilyPond 2.26 sets them: a place of 20 is as far down the page as on a full-size line."""
    place = PLACE.replace("))", ") (alignment-distances . (12)))").format(20)
    score = parse(SMALL[way].format(f"{place} c''1 \break c''1", "")).score
    assert [(each.y_offset, each.distances) for each in score.system_places] == [(40.0, (24.0,))]
    assert score.system_places[0].position == 0


@pytest.mark.parametrize("way", SMALL)
def test_a_smaller_score_s_spacing_counts_in_the_page_s_staff_spaces(way: str):
    paper = (
        r"\paper { system-system-spacing = #'((basic-distance . 25) (minimum-distance . 25)"
        " (padding . 1) (stretchability . 0)) }\n"
    )
    apart = (
        r"\context { \PianoStaff \override StaffGrouper.staff-staff-spacing ="
        " #'((basic-distance . 20) (minimum-distance . 20) (padding . 1)) }"
    )
    score = parse(paper + SMALL[way].format(r"c''1 \break c''1", apart)).score
    assert score.system_spacing == (50.0, 2.0)
    assert score.staff_spacing == 40.0
