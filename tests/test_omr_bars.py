"""Bar lines found on a scanned page, told apart by kind and written into homr's MusicXML."""

from dataclasses import dataclass
from xml.etree import ElementTree

import cv2
import numpy
import pytest

from euterpes.omr_bars import (
    BarLine,
    beginning_at_the_left,
    find_bar_lines,
    place_bar_lines,
    write_bar_lines,
)
from euterpes.omr_words import Staff

SPACE = 10.0
UPPER, LOWER = Staff(100, 500, 1400, 540), Staff(100, 620, 1400, 660)
"""A piano's two staves on one line, their lines 10 pixels apart."""


def _page():
    """The line's staves, with a bar line of each kind joining the two, a stem with its head
    and a stroke too short to be a bar line."""
    page = numpy.full((800, 1600), 255, "uint8")
    for staff in (UPPER, LOWER):
        for line in range(5):
            y = int(staff.top + line * SPACE)
            cv2.line(page, (int(staff.left), y), (int(staff.right), y), 0, 2)

    def stroke(x, width, top=500, bottom=660):
        cv2.rectangle(page, (x, top), (x + width - 1, bottom), 0, -1)

    def dots(x):
        for y in (515, 525):  # the upper staff's second and third spaces
            cv2.circle(page, (x, y), 3, 0, -1)

    stroke(300, 2)  # a plain bar line
    stroke(500, 2), stroke(505, 2)  # a double bar
    stroke(700, 2), stroke(704, 6)  # a final bar
    dots(892), stroke(900, 2), stroke(904, 6)  # a repeat's end
    stroke(1100, 6), stroke(1108, 2), dots(1117)  # a repeat's start
    stroke(1250, 2, 480, 560), cv2.ellipse(page, (1257, 560), (7, 4), 0, 0, 360, 0, -1)  # a stem
    stroke(1350, 2, 505, 535)  # too short
    return page


def test_the_bar_lines_drawn_on_a_page_are_found_and_told_apart_by_kind():
    found = find_bar_lines(_page(), [[UPPER, LOWER]], SPACE)
    assert [[(round(sign.x), sign.kind) for sign in line] for line in found] == [
        [(301, "|"), (504, "||"), (705, "|."), (905, ":|."), (1105, ".|:")]
    ]
    assert found[0][2] == BarLine(700, 499, 710, 662, "|.")  # with the staff lines it joins
    assert find_bar_lines(numpy.full((800, 1600), 255, "uint8"), [[UPPER, LOWER]], SPACE) == [[]]


def test_a_sign_in_colour_and_a_line_without_staves_cost_nothing():
    colour = cv2.cvtColor(_page(), cv2.COLOR_GRAY2BGR)
    found = find_bar_lines(colour, [[UPPER, LOWER], []], SPACE)
    assert [len(line) for line in found] == [5, 0]


def _kinds(*strokes, line=(UPPER, LOWER), staves=None, dots=()):
    """What is found on a line of music with these strokes, each ``(x, width, top, bottom)``."""
    page = numpy.full((800, 1600), 255, "uint8")
    for staff in line:
        for y in range(int(staff.top), int(staff.bottom) + 1, 10):
            cv2.line(page, (100, y), (1400, y), 0, 2)
    for x, width, top, bottom in strokes:
        cv2.rectangle(page, (x, top), (x + width - 1, bottom), 0, -1)
    for x in dots:
        for y in (515, 525):
            cv2.circle(page, (x, y), 3, 0, -1)
    (found,) = find_bar_lines(page, [list(staves or line)], SPACE)
    return [(round(sign.left), sign.kind) for sign in found]


THREE = [(x, 2, 500, 660) for x in (300, 600, 1300)]
"""Three plain bar lines of a piano's two staves."""


def test_the_stem_of_a_white_note_after_a_bar_line_makes_it_no_double_one():
    assert _kinds(*THREE, (609, 2, 505, 541)) == [(300, "|"), (600, "|"), (1300, "|")]
    alone = [(x, 2, 500, 540) for x in (300, 600, 1300)]
    after, before = (609, 2, 505, 541), (293, 2, 499, 536)
    found = _kinds(*alone, after, before, line=[UPPER])
    assert found == [(300, "|"), (600, "|"), (1300, "|")]


def test_a_stem_as_tall_as_one_of_two_staves_is_no_bar_line():
    assert _kinds(*THREE, (450, 2, 500, 540)) == [(300, "|"), (600, "|"), (1300, "|")]


def test_what_joins_the_staves_at_the_left_does_not_say_how_the_bar_lines_are_drawn():
    """A bracket and a line join them, where the bar lines of each staff are its own."""
    joins = (90, 8, 500, 660), (102, 2, 500, 660)
    alone = (600, 2, 620, 660), (1300, 2, 620, 660)
    assert [x for x, _kind in _kinds(*joins, *alone)][-2:] == [600, 1300]


def test_a_bar_line_that_the_scan_broke_goes_on_after_the_gap():
    broken = (450, 2, 500, 634), (450, 2, 641, 660)
    kinds = [(300, "|"), (450, "|"), (600, "|"), (1300, "|")]
    assert _kinds(*THREE, *broken) == kinds
    assert _kinds(*THREE, (450, 2, 500, 565), (450, 2, 600, 634), (450, 2, 641, 660)) == [
        each for each in kinds if each[0] != 450
    ]


@pytest.mark.parametrize(
    ("upper", "lower", "found"),
    [
        ((450, 2, 500, 523), (452, 2, 516, 540), [(450, "|")]),
        ((452, 2, 500, 523), (450, 2, 516, 540), [(450, "|")]),
        ((450, 3, 500, 523), (453, 3, 516, 540), []),  # together as wide as a letter's stroke
        ((450, 2, 500, 523), (453, 2, 516, 540), []),  # not one stroke
        ((450, 2, 500, 512), (452, 2, 508, 540), [(450, "|")]),
        ((450, 2, 500, 506), (452, 2, 502, 540), [(452, "|")]),
        ((450, 2, 500, 540), (452, 2, 500, 520), [(450, "|")]),  # one that is thick in part
        ((450, 2, 500, 506), (452, 2, 505, 540), []),  # no part of one, but some dirt
        ((450, 2, 500, 519), (452, 2, 505, 525), []),  # together no staff tall
    ],
)
def test_a_bar_line_may_step_aside_on_its_way_down(upper, lower, found):
    """So it is on a coarse picture of a page a little askew."""
    alone = [(x, 2, 500, 540) for x in (300, 600, 1300)]
    kinds = _kinds(*alone, upper, lower, line=[UPPER])
    assert [each for each in kinds if each[0] not in (300, 600, 1300)] == found
    assert len(kinds) == 3 + len(found)


def test_the_digits_of_a_time_signature_over_each_other_are_no_bar_line_that_steps_aside():
    alone = [(x, 2, 500, 540) for x in (300, 600, 1300)]
    three_and_four = (450, 2, 500, 523), (452, 2, 516, 540)
    curves = (447, 3, 503, 506), (447, 3, 513, 516)
    assert len(_kinds(*alone, *three_and_four, line=[UPPER])) == 4
    assert len(_kinds(*alone, *three_and_four, *curves, line=[UPPER])) == 3


def test_bar_lines_drawn_on_each_staff_alone_are_kept():
    alone = (300, 2, 500, 540), (700, 2, 620, 660)
    assert _kinds(*alone) == [(300, "|"), (700, "|")]
    assert _kinds(*alone, (900, 2, 500, 660)) == [(300, "|"), (700, "|"), (900, "|")]


@pytest.mark.parametrize(
    ("strokes", "kind"),
    [
        ([(800, 6), (809, 6)], ":..:"),
        ([(800, 3), (806, 5)], ":..:"),  # as thick, on a coarse picture
        ([(800, 2), (804, 6), (812, 2)], ":|.|:"),
    ],
)
def test_a_repeat_ended_and_begun_has_two_thick_strokes_or_one(strokes, kind):
    drawn = [(x, width, 500, 660) for x, width in strokes]
    after = strokes[-1][0] + strokes[-1][1] + 8
    found = _kinds(*THREE, *drawn, dots=(792, after))
    assert found == [(300, "|"), (600, "|"), (800, kind), (1300, "|")]


def test_the_bar_lines_of_a_staff_seen_too_tall_are_found():
    """homr sees a line half a space off, at one place of a staff."""
    seen = Staff(100, 495, 1400, 545)
    strokes = [(300, 2, 501, 540), (700, 2, 501, 540)]
    assert _kinds(*strokes, line=[UPPER], staves=[seen]) == [(300, "|"), (700, "|")]


def test_the_bar_lines_of_staves_that_slope_across_the_page_are_found():
    """The boxes homr gives them are as tall as they are from their highest to their lowest."""
    slope = numpy.float32([[1, 0, 0], [0.02, 1, -2]])
    page = cv2.warpAffine(_page(), slope, (1600, 800), borderValue=255)
    boxes = [Staff(each.left, each.top, each.right, each.bottom + 26) for each in (UPPER, LOWER)]
    (found,) = find_bar_lines(page, [boxes], SPACE)
    assert [(round(sign.x), sign.kind) for sign in found] == [
        (301, "|"),
        (504, "||"),
        (705, "|."),
        (905, ":|."),
        (1105, ".|:"),
    ]


@pytest.mark.parametrize(
    ("top", "bottom", "found"), [(518, 521, [300, 700]), (517, 521, [300]), (513, 516, [300])]
)
def test_a_piece_of_a_thick_staff_line_does_not_hang_on_a_stroke_but_a_beam_does(
    top, bottom, found
):
    """In a coarse scan a staff line is two pixels thick, and broken here and there."""
    page = numpy.full((800, 1600), 255, "uint8")
    for y in range(500, 541, 10):
        cv2.rectangle(page, (100, y - 2), (1400, y + 1), 0, -1)
    for x in (300, 700):
        cv2.rectangle(page, (x, 498), (x + 1, 541), 0, -1)
    cv2.rectangle(page, (680, 505), (699, 524), 255, -1)
    cv2.rectangle(page, (702, 505), (730, 524), 255, -1)
    cv2.rectangle(page, (702, top), (712, bottom), 0, -1)
    (signs,) = find_bar_lines(page, [[UPPER]], SPACE)
    assert [round(sign.left) for sign in signs] == found


def _up_to_the_edge(top, bottom):
    """The bar lines of a staff that reaches the edge of the page, where a repeat's dots stand
    before a stroke from ``top`` to ``bottom``."""
    page = numpy.full((800, 1410), 255, "uint8")
    for y in range(500, 541, 10):
        cv2.line(page, (100, y), (1409, y), 0, 2)
    cv2.rectangle(page, (600, 500), (601, 540), 0, -1)
    for y in (515, 525):
        cv2.circle(page, (1399, y), 3, 0, -1)
    cv2.rectangle(page, (1407, top), (1409, bottom), 0, -1)
    (found,) = find_bar_lines(page, [[UPPER]], SPACE)
    return [(round(sign.left), sign.kind) for sign in found]


def test_the_dark_edge_of_a_scan_is_no_bar_line_but_a_repeat_there_is():
    assert _up_to_the_edge(0, 799) == [(600, "|")]
    assert _up_to_the_edge(500, 540) == [(600, "|"), (1407, ":|.")]


def test_dirt_between_two_strokes_does_not_hang_on_them():
    """Nor does a staff line that the scan broke not far from them."""
    page = numpy.full((800, 1600), 255, "uint8")
    for y in range(500, 541, 10):
        cv2.line(page, (100, y), (1400, y), 0, 2)
    for x, top, bottom in ((300, 500, 540), (700, 500, 540), (706, 500, 540)):
        cv2.rectangle(page, (x, top), (x + 1, bottom), 0, -1)
    cv2.rectangle(page, (702, 503), (705, 507), 0, -1)
    cv2.rectangle(page, (714, 518), (730, 523), 255, -1)
    cv2.rectangle(page, (708, 519), (713, 522), 0, -1)
    (found,) = find_bar_lines(page, [[UPPER]], SPACE)
    assert [(round(sign.left), sign.kind) for sign in found] == [(300, "|"), (700, "||")]


def test_the_stem_of_a_white_note_in_the_top_space_is_no_bar_line():
    """The ring of its head may be too thin to be seen hanging on it."""
    assert _kinds((300, 2, 500, 540), (700, 2, 504, 541), line=[UPPER]) == [(300, "|")]


def test_a_bar_line_that_stops_a_little_short_of_the_outer_lines_is_one():
    page = _page()
    cv2.rectangle(page, (290, 490), (310, 501), 255, -1)  # the line is worn off there
    cv2.rectangle(page, (300, 502), (301, 510), 0, -1)
    (found,) = find_bar_lines(page, [[UPPER, LOWER]], SPACE)
    assert (round(found[0].left), found[0].top) == (300, 502)


@pytest.mark.parametrize(
    ("strokes", "wide", "kind"),
    [([3], 1, "|"), ([3, 3], 2, "||"), ([10], 1, "|."), ([3, 3], 1, "|."), ([1, 2], 1, "||")],
)
def test_on_a_coarse_picture_the_other_bar_lines_tell_how_wide_a_thin_one_is(strokes, wide, kind):
    """A thick one may be no wider than thin ones elsewhere, and two strokes may be one."""
    plain = [(x, wide, 500, 540) for x in (300, 500, 700)]
    drawn = [(1000 + 6 * at, width, 500, 540) for at, width in enumerate(strokes)]
    assert _kinds(*plain, *drawn, line=[UPPER])[-1] == (1000, kind)


def test_the_thick_strokes_that_begin_repeats_do_not_say_how_wide_a_thin_one_is():
    begun = [(x + at, wide, 500, 540) for x in (300, 500, 700) for at, wide in ((0, 5), (9, 1))]
    plain = [(x, 1, 500, 540) for x in (900, 1000)]
    final = (1200, 3, 500, 540), (1206, 3, 500, 540)
    found = _kinds(*begun, *plain, *final, line=[UPPER], dots=(317, 517, 717))
    assert [kind for _x, kind in found] == [".|:"] * 3 + ["|"] * 2 + ["|."]


def test_a_thick_stroke_is_one_however_wide_the_others_are():
    """A page of a choir with a bracket before each line has as many wide ones."""
    brackets = [(x, 5, 500, 540) for x in (300, 500, 700)]
    final = (1000, 2, 500, 540), (1005, 5, 500, 540)
    assert _kinds(*brackets, *final, line=[UPPER])[-1] == (1000, "|.")


SIGNS = [
    [
        BarLine(300, 500, 302, 661, "|"),
        BarLine(500, 500, 507, 661, "||"),
        BarLine(700, 500, 710, 661, "|."),
        BarLine(900, 500, 910, 661, ":|."),
        BarLine(1100, 500, 1110, 661, ".|:"),
    ],
    [BarLine(500, 1100, 507, 1261, "||")],
]
LINES = [[UPPER, LOWER], [Staff(100, 1100, 1400, 1140), Staff(100, 1220, 1400, 1260)]]


def test_each_measure_ends_at_the_sign_between_its_notes_and_the_next_measures():
    measures = [
        [(200, 520), (250, 640)],
        [(400, 520), (450, 520)],
        [(600, 520)],
        [(800, 520), (850, 640)],
        [(1000, 520)],
        [(1200, 520), (1300, 640)],  # the line's last: a plain bar line ends it
        [(300, 1120)],  # the next line
        [(700, 1120)],
    ]
    assert place_bar_lines(SIGNS, LINES, measures) == [
        (1, "||"),
        (2, "|."),
        (3, ":|."),
        (4, ".|:"),
        (6, "||"),
    ]


def _begun(before, *kinds):
    """What is placed of two lines of two measures, the first ending at ``before``, the second
    beginning with ``kinds``."""
    signs = [
        [BarLine(1390, 500, 1397, 661, before)],
        [BarLine(200 + 20 * at, 1100, 207, 1261, kind) for at, kind in enumerate(kinds)],
    ]
    return place_bar_lines(signs, LINES, [[(400, 520)], [(300, 1120)], [(700, 1120)]])


def test_a_repeat_that_begins_a_line_begins_with_the_lines_first_measure():
    assert _begun("|", "|", ".|:") == [(0, ".|:")]
    assert _begun("||", ".|:") == [(0, "||"), (0, ".|:")]
    assert _begun("|", "||") == []  # the stroke that begins a line of staves


def test_a_repeat_begins_a_line_once_whatever_measure_of_it_has_no_notes():
    signs = [[BarLine(200, 500, 207, 661, ".|:"), BarLine(700, 500, 702, 661, "|")], []]
    measures = [[(300, 520)], [], [(900, 520)]]
    assert place_bar_lines(signs, LINES, measures) == [(-1, ".|:")]


def test_a_repeat_ended_and_begun_over_a_lines_end_is_one_sign():
    assert _begun(":|.", ".|:") == [(0, ":..:")]


def test_a_repeat_may_begin_a_page():
    signs = [[BarLine(200, 500, 207, 661, ".|:")], []]
    assert place_bar_lines(signs, LINES, [[(300, 520)]]) == [(-1, ".|:")]


def test_a_measure_without_notes_seen_ends_at_no_sign_and_the_one_before_at_the_next():
    assert place_bar_lines(SIGNS, LINES, [[], [(400, 520)], []]) == [(1, "||")]


def _measures(count):
    return [ElementTree.Element("measure", number=str(n + 1)) for n in range(count)]


def test_the_kinds_are_written_as_bar_styles_and_repeats_and_homrs_own_are_kept():
    measures = _measures(5)
    homrs = ElementTree.SubElement(measures[2], "barline", location="right")
    ElementTree.SubElement(homrs, "repeat", direction="backward")
    write_bar_lines(
        [
            (measures[0], "||", measures[1]),
            (measures[1], ".|:", measures[2]),
            (measures[2], "|.", measures[3]),
            (measures[3], ":|.|:", measures[4]),
            (measures[4], ":|.", None),
        ]
    )
    written = [
        [
            (b.get("location"), b.findtext("bar-style"), b.find("repeat"))
            for b in measure.findall("barline")
        ]
        for measure in measures
    ]
    assert [
        [(where, style, None if rep is None else rep.get("direction")) for where, style, rep in m]
        for m in written
    ] == [
        [("right", "light-light", None)],
        [],  # a repeat's start is the next measure's
        [("left", "heavy-light", "forward"), ("right", None, "backward")],
        [("right", "light-heavy", "backward")],
        [("left", "heavy-light", "forward"), ("right", "light-heavy", "backward")],
    ]
    assert [child.tag for child in measures[2]] == ["barline", "barline"]


def test_a_measure_homr_has_between_two_repeats_has_both():
    """homr's writer has a repeat's start at the right, where its end then finds no place."""

    @dataclass
    class Symbol:
        rhythm: str

    def right(measure):
        sign = measure.find("barline[@location='right']")
        if sign is None:
            sign = ElementTree.SubElement(measure, "barline", location="right")
        return sign

    def homrs(symbol, line):
        if line.find("repeat") is None:
            way = "forward" if symbol.rhythm == "repeatStart" else "backward"
            ElementTree.SubElement(line, "repeat", direction=way)

    (measure,) = _measures(1)
    for rhythm in ("repeatStart", "repeatEnd"):
        beginning_at_the_left(homrs)(Symbol(rhythm), right(measure))
    assert [
        (line.get("location"), line.find("repeat").get("direction"))
        for line in measure.findall("barline")
    ] == [("left", "forward"), ("right", "backward")]


def test_a_repeat_that_begins_a_page_is_written_into_its_first_measure():
    (measure,) = _measures(1)
    write_bar_lines([(None, ".|:", measure)])
    assert [b.get("location") for b in measure.findall("barline")] == ["left"]


def test_the_sign_on_the_page_is_worth_more_than_homrs_but_for_a_repeat():
    plain, repeated = _measures(2)
    for measure in (plain, repeated):
        sign = ElementTree.SubElement(measure, "barline", location="right")
        if measure is plain:
            ElementTree.SubElement(sign, "bar-style").text = "light-heavy"
    ElementTree.SubElement(sign, "repeat", direction="backward")  # homr says no style for one
    write_bar_lines([(plain, "||", repeated), (repeated, "||", None)])
    assert [b.findtext("bar-style") for b in plain.findall("barline")] == ["light-light"]
    assert [b.findtext("bar-style") for b in repeated.findall("barline")] == [None]
    for kind, style in ((":|.", "light-heavy"), (":..:", "heavy-heavy")):
        write_bar_lines([(repeated, kind, None)])
        assert [b.findtext("bar-style") for b in repeated.findall("barline")] == [style]
    assert [child.tag for child in repeated.find("barline")] == ["bar-style", "repeat"]


def test_a_fermata_over_a_bar_line_stays_when_the_line_is_told_better():
    (measure,) = _measures(1)
    ElementTree.SubElement(
        ElementTree.SubElement(measure, "barline", location="right"), "fermata", type="upright"
    )
    write_bar_lines([(measure, "||", None)])
    (sign,) = measure.findall("barline")
    assert [child.tag for child in sign] == ["bar-style", "fermata"]
