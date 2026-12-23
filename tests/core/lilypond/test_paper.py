r"""The sheet and staff size a file asks for, read from ``\paper`` and Scheme."""

import pytest

from euterpes.core.engraving import LayoutOptions, Text, layout_score
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.paper import (
    first_page_number,
    margin_scale,
    margin_settings,
    margins,
    numbers_first_page,
    paper_size,
    spacing,
    staff_size,
)
from euterpes.core.page_scale import staff_space_mm


@pytest.mark.parametrize(
    ("text", "size"),
    [
        (r"paper-width=258\mmpaper-height=347\mm", (258.0, 347.0)),
        (r"paper-width = #(* 25.8 cm) paper-height = #(* 34.7 cm)", (258.0, 347.0)),
        ('#(set-paper-size "a5")', (148.0, 210.0)),
        ('#(set-paper-size "a4landscape")', (297.0, 210.0)),
        ('#(set-paper-size "letter" \'landscape)', (279.4, 215.9)),
        ("#(set-paper-size '(cons (* 100 mm) (* 200 mm)))", (100.0, 200.0)),
        (r'#(set-paper-size "a5") paper-height = 230\mm', (148.0, 230.0)),
        ("indent = 0", None),
    ],
)
def test_the_sheet_is_read_as_written(text, size):
    found = paper_size(text)
    assert found == size if size is None else found == pytest.approx(size)


def test_a_staff_size_is_read_and_a_wild_one_ignored():
    assert staff_size("#(set-global-staff-size 18)") == 18.0
    assert staff_size("#(layout-set-staff-size 15.5)") == 15.5
    assert staff_size("#(set-global-staff-size 1000)") is None


def test_a_score_s_own_staff_size_leaves_the_page_its_own():
    own = r"\score { { c'1 } \layout { #(layout-set-staff-size 14) } }"
    score = parse("#(set-global-staff-size 18)\n" + own).score
    assert (score.staff_size, score.page_staff_size) == (14.0, 18.0)
    score = parse(own).score
    assert (score.staff_size, score.page_staff_size) == (14.0, 20.0)  # LilyPond's own size


def test_a_file_s_paper_and_staff_reach_the_score():
    score = parse(
        "#(set-global-staff-size 16)\n"
        r"\paper { paper-width = 258\mm paper-height = 347\mm first-page-number = 2 }"
        "\n{ c'1 }"
    ).score
    assert score.paper_mm == pytest.approx((258.0, 347.0))
    assert score.staff_size == 16.0
    assert score.first_page == 2 and score.first_page_numbered is None
    assert score.margins_mm is None  # it sets none: the reader's own
    assert staff_space_mm(score) == pytest.approx(16 * 25.4 / 72.27 / 4)
    plain = parse("{ c'1 }").score
    assert plain.paper_mm is None and plain.staff_size is None and plain.first_page is None
    assert staff_space_mm(plain) == 1.75


def _margins(text):
    return margins(margin_settings(text), margin_scale(text))


def test_margins_are_read_one_or_two_sided():
    one_sided = _margins(r"top-margin = 12\mm left-margin = #(* 1 cm)")
    assert one_sided == (12.0, 10.0, 10.0, 15.0, False)
    sided = r"two-sided = ##t inner-margin = 8.3\mm outer-margin = 22.94\mm bottom-margin = 6\mm"
    # as LilyPond 2.26: the binding offset is added to the inner margin, 5 mm unless set
    assert _margins(sided) == pytest.approx((10.0, 6.0, 13.3, 22.94, True))
    assert _margins(sided + r" binding-offset = 0\mm")[2] == pytest.approx(8.3)
    assert _margins("two-sided = ##t") == (10.0, 10.0, 20.0, 15.0, True)
    assert _margins("paper-width = 200\\mm") is None
    assert _margins(r"binding-offset = 3\mm") is None  # nothing without two sides
    joined = parse(r"\paper { top-margin = 12\mm two-sided = ##t inner-margin = 8\mm } { c'1 }")
    assert joined.score.margins_mm == (12.0, 10.0, 13.0, 15.0, True)


def test_a_margin_below_zero_stops_at_the_sheets_edge():
    """Wohlfahrt's studies set a bottom margin of -2 mm; the page must still be written."""
    assert _margins(r"bottom-margin = -2\mm top-margin = 1\mm") == (1.0, 0.0, 15.0, 15.0, False)


@pytest.mark.parametrize(
    ("sheet", "usual"),
    [
        ('#(set-paper-size "a5")', (7.0, 7.0, 25.0, 11.0)),
        ('#(set-paper-size "a4" \'landscape)', (10.0, 10.0, 25.0, 15.0)),
        ('#(set-paper-size "a4landscape")', (7.0, 7.0, 25.0, 21.0)),
        (r"paper-width = 148\mm", (10.0, 10.0, 25.0, 15.0)),  # only set-paper-size scales
    ],
)
def test_lilyponds_margins_grow_and_shrink_with_a_named_sheet(sheet, usual):
    # LilyPond 2.26's own answers for these, with left-margin = 25\mm
    score = parse(f"\\paper {{ {sheet} left-margin = 25\\mm }} {{ c'1 }}").score
    assert score.margins_mm == (*usual, False)


def test_margins_set_in_several_blocks_add_up():
    score = parse(
        '#(set-default-paper-size "a5")\n'
        r"\paper { left-margin = 25\mm }"
        "\n"
        r"\paper { top-margin = 12\mm }"
        "\n{ c'1 }"
    ).score
    assert score.paper_mm == (148.0, 210.0)
    assert score.margins_mm == (12.0, 7.0, 25.0, 11.0, False)


def test_spacing_is_read_one_part_at_a_time_or_as_a_list():
    whole = "system-system-spacing=#'((basic-distance . 9) (minimum-distance . 8) (padding . 0.5))"
    assert spacing(whole, "system-system-spacing") == {
        "basic-distance": 9.0,
        "minimum-distance": 8.0,
        "padding": 0.5,
    }
    parts = r"347\mmsystem-system-spacing.basic-distance=#14score-system-spacing.padding=#3"
    assert spacing(parts, "system-system-spacing") == {"basic-distance": 14.0}
    worked_out = "system-system-spacing.padding=#(/ obsolete-between-system-padding staff-space)"
    assert spacing(worked_out, "system-system-spacing") == {}


PIANO = r"""\paper { %s }
\layout { %s }
\new PianoStaff << \new Staff { \repeat unfold 24 { c''4 d'' e'' f'' } }
                   \new Staff { \clef bass \repeat unfold 24 { c4 d e f } } >>"""


def _layout(paper="", layout=""):
    return layout_score(parse(PIANO % (paper, layout)).score, LayoutOptions(width=60.0), None)


def test_lines_and_staves_stand_as_far_apart_as_the_file_asks():
    plain = _layout()
    spaced = _layout(
        "system-system-spacing = #'((basic-distance . 30) (padding . 1))",
        r"\context { \PianoStaff \override StaffGrouper.staff-staff-spacing.basic-distance = #12 }",
    )
    first, second = spaced.systems[:2]
    assert second.staff_tops[0] - first.staff_tops[-1] == pytest.approx(30.0)
    assert first.staff_tops[1] - first.staff_tops[0] == pytest.approx(12.0)
    close = _layout("system-system-spacing.basic-distance = #4")  # the ink keeps them apart
    a, b = close.systems[:2]
    assert b.top >= a.bottom + 1.0 - 1e-9
    assert len(plain.systems) == len(spaced.systems)


PLACED = r"""\new PianoStaff
\with { \override StaffGrouper.staff-staff-spacing.basic-distance = #9 }
<< \new Staff { \once \override Score.NonMusicalPaperColumn.line-break-system-details =
                #'((Y-offset . 10) (alignment-distances . (11)))
                c''1 d'' \break
                \once \override Score.NonMusicalPaperColumn.line-break-system-details =
                #'((Y-offset . 26) (alignment-distances . (13)))
                e'' f'' \break g'' a'' }
   \new Staff { \clef bass c1 d e f g a } >>"""


def test_each_line_stands_where_the_file_places_it():
    score = parse(PLACED).score
    assert [(p.y_offset, p.distances) for p in score.system_places] == [
        (10.0, (11.0,)),
        (26.0, (13.0,)),
    ]
    assert score.staff_spacing == 9.0  # from the piano staff's \with
    first, second, third = layout_score(score, LayoutOptions(width=200.0), None).systems
    assert second.top - first.top == pytest.approx(16.0)  # ink to ink: the bar number counts
    assert first.staff_tops[1] - first.staff_tops[0] == pytest.approx(11.0)
    assert second.staff_tops[1] - second.staff_tops[0] == pytest.approx(13.0)
    assert third.staff_tops[1] - third.staff_tops[0] == pytest.approx(9.0)  # its own: none


def test_a_page_opened_by_a_placed_line_puts_it_at_its_offset():
    first, second, third = layout_score(parse(PLACED).score, LayoutOptions(width=200.0)).systems
    # the top of the line's ink stands at the Y-offset below the page's top, as in LilyPond
    assert second.top - second.page_top() == pytest.approx(26.0)
    assert first.top - first.page_top() == pytest.approx(10.0)
    assert third.page_top() == pytest.approx(third.top - 1.0)  # no offset: its ink, a space up


def test_the_first_page_number_and_whether_it_is_printed():
    assert first_page_number("first-page-number=12print-first-page-number=##t") == 12
    assert numbers_first_page("first-page-number=12print-first-page-number=##t") is True
    assert first_page_number("print-first-page-number=##f") is None
    assert numbers_first_page("print-first-page-number=##f") is False


def test_a_justified_line_is_spread_to_its_width_after_its_indent():
    score = parse(
        r"""\markup \line { \hspace #3 \override #'(line-width . 60) \justify-line {
  "Stretch" "between" "the" "fifth" "and" "fourth" "fin-" } }
\markup \line { \line { "gers" "of" "the" "right" "hand." } }
{ c'1 }"""
    ).score
    spread, plain = score.paragraphs
    assert (spread.spread, spread.indent, spread.justified) == (60.0, 3.0, False)
    assert (plain.spread, plain.indent) == (0.0, 0.0)
    layout = layout_score(score, LayoutOptions(width=100.0), None)
    words = {i.text: i for i in layout.header if isinstance(i, Text)}
    first = words["Stretch between the fifth and fourth fin-"]
    assert first.justify == 60.0
    assert first.x == pytest.approx(words["gers of the right hand."].x + 3.0)


def test_an_instrument_name_in_a_larger_font_is_drawn_larger():
    text = r"""\new PianoStaff \with { instrumentName = \markup \fontsize #6 "1." }
<< \new Staff { c''1 } \new Staff { \clef bass c1 } >>"""
    score = parse(text).score
    assert score.staves[0].instrument == "1." and score.staves[0].instrument_size == 6.0
    layout = layout_score(score, LayoutOptions(width=80.0), None)
    name = next(i for i in layout.systems[0].items if isinstance(i, Text) and i.text == "1.")
    plain = parse(text.replace(r"\fontsize #6 ", "")).score
    usual = layout_score(plain, LayoutOptions(width=80.0), None)
    small = next(i for i in usual.systems[0].items if isinstance(i, Text) and i.text == "1.")
    assert name.size == pytest.approx(2 * small.size)


@pytest.mark.parametrize(
    "headers", ["", "oddHeaderMarkup = \\markup \\fromproperty #'page:page-number-string"]
)
def test_print_page_number_off_leaves_every_page_unnumbered(headers):
    score = parse(f"\\paper {{ print-page-number = ##f {headers} }}\n{{ c'1 }}").score
    assert score.page_number_place == "off"


def test_a_negative_indent_and_short_indent_are_read():
    from euterpes.core.lilypond.paper import indents

    assert indents("indent = -10\\mm short-indent = -6\\mm") == (-10.0, -6.0)
    assert indents("indent = #(* -1 cm)") == (-10.0, None)


def test_the_line_width_of_the_paper_or_layout_is_read_in_millimetres():
    from euterpes.core.lilypond.paper import line_width

    assert line_width("line-width = 150\\mm") == 150.0
    assert line_width("line-width = 15\\cm") == 150.0
    assert line_width("left-margin = 10\\mm") is None


def test_a_line_width_sets_the_right_margin_the_sheet_leaves():
    score = parse("\\paper { left-margin = 10\\mm line-width = 150\\mm }\n{ c'1 }").score
    assert score.line_width_mm == 150.0
    assert score.margins_mm == (10.0, 10.0, 10.0, 50.0, False)


def test_a_line_width_in_a_layout_block_sets_the_line_without_other_margins():
    score = parse("\\layout { line-width = 180\\mm }\n{ c'1 }").score
    assert score.line_width_mm == 180.0
    assert score.margins_mm is not None
    assert score.margins_mm[2] + 180.0 + score.margins_mm[3] == pytest.approx(210.0)
