"""Bar lines found on a scanned page, told apart by kind and written into homr's MusicXML."""

from xml.etree import ElementTree

import cv2
import numpy

from euterpes.omr_bars import BarLine, find_bar_lines, place_bar_lines, write_bar_lines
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
