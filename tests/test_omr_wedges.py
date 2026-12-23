"""Hairpins found on a scanned page, placed at its notes and written into homr's MusicXML."""

from typing import Any
from xml.etree import ElementTree

import cv2
import numpy
import pytest

from euterpes.core.importers.musicxml import read_musicxml
from euterpes.omr_wedges import (
    Wedge,
    accents_among,
    find_wedges,
    place_wedges,
    wedges_among,
    write_accents,
    write_wedges,
)
from euterpes.omr_words import Staff

SPACE = 10.0
"""The distance between two lines of the staves here."""
STAFF = Staff(100, 500, 1400, 540)
"""A staff, its lines 10 pixels apart."""


def test_two_lines_that_meet_at_the_left_are_a_crescendo():
    lines = [(300, 580, 500, 572), (300, 580, 500, 588)]
    assert wedges_among(lines, [STAFF], SPACE) == [Wedge(300, 572, 500, 588, True)]


def test_two_lines_that_meet_at_the_right_are_a_diminuendo_whichever_way_found():
    lines = [(500, 580, 300, 572), (300, 588, 500, 580)]  # one found right to left
    assert wedges_among(lines, [STAFF], SPACE) == [Wedge(300, 572, 500, 588, False)]


@pytest.mark.parametrize(
    "lines",
    [
        [(300, 580, 500, 572), (300, 585, 500, 577)],  # a beam's two edges: they never meet
        [(300, 580, 500, 572), (300, 580, 500, 560)],  # both slope up: a slur's, a beam's
        [(300, 580, 500, 562), (300, 580, 500, 598)],  # open four spaces wide: no hairpin is
        [(300, 520, 500, 512), (300, 520, 500, 528)],  # drawn across the staff's lines
        [(300, 580, 310, 579), (300, 580, 310, 581)],  # a speck
        [(300, 580, 500, 556), (300, 580, 500, 580)],  # one level, the other steep
        [(300, 580, 500, 572), (300, 580, 420, 584)],  # one goes on alone
        [(300, 580, 324, 575), (300, 580, 324, 585)],  # a slur and an accent's line under it
    ],
    ids=[
        "parallel",
        "same way",
        "too open",
        "on the staff",
        "too short",
        "lopsided",
        "uneven",
        "an accent turned round",
    ],
)
def test_lines_that_are_no_hairpin_are_left(lines):
    assert wedges_among(lines, [STAFF], SPACE) == []


@pytest.mark.parametrize("crescendo", [True, False])
def test_a_hairpin_squeezed_in_before_a_dynamic_is_short_but_as_open_as_any(crescendo):
    def lines(length, opening):
        near, far = (300, 300 + length) if crescendo else (300 + length, 300)
        return [(near, 580, far, 580 - opening / 2), (near, 580, far, 580 + opening / 2)]

    [found] = wedges_among(lines(16, 14), [STAFF], SPACE)
    assert (found.left, found.right, found.crescendo) == (300, 316, crescendo)
    assert wedges_among(lines(16, 10), [STAFF], SPACE) == [], "an accent's lines"
    assert wedges_among(lines(7.9, 11.8), [STAFF], SPACE) == [], "too short"


def test_on_a_page_photographed_askew_the_lines_are_measured_against_its_staves():
    tilt = 0.05
    staff_lines = [
        (100, top, 1400, top + tilt * 1300) for top in (490.0, 500.0, 510.0, 520.0, 530.0)
    ]
    staff = Staff(100, 490, 1400, 595)
    # a crescendo under the staff, turned with the page
    hairpin = [
        (300, 600, 500, 600 + (tilt - 0.02) * 200),
        (300, 600, 500, 600 + (tilt + 0.02) * 200),
    ]
    found = wedges_among(staff_lines + hairpin, [staff], SPACE)
    assert [(round(w.left), round(w.right), w.crescendo) for w in found] == [(300, 500, True)]
    assert wedges_among(hairpin, [staff], SPACE) == [], "without the staff lines it slopes awry"


def test_a_hairpin_a_barline_cuts_is_one():
    upper = [(300, 580, 396, 576.16), (404, 575.84, 600, 568)]
    lower = [(300, 580, 396, 583.84), (404, 584.16, 600, 592)]
    barline = [(400, 480, 400, 700)]
    found = wedges_among(upper + lower + barline, [STAFF], SPACE)
    assert [(round(w.left), round(w.right), w.crescendo) for w in found] == [(300, 600, True)]


def test_two_hairpins_drawn_tip_to_tip_stay_two():
    closing = [(300, 572, 400, 580), (300, 588, 400, 580)]
    opening = [(406, 580, 506, 572), (406, 580, 506, 588)]  # each line goes on one of the first
    found = wedges_among(closing + opening, [STAFF], SPACE)
    assert [(round(w.left), round(w.right), w.crescendo) for w in found] == [
        (300, 400, False),
        (406, 506, True),
    ]


def test_hairpins_drawn_on_a_page_are_found_in_colour_and_in_grey():
    page = numpy.full((400, 800, 3), 255, "uint8")
    for line in range(5):
        cv2.line(page, (50, 100 + 10 * line), (750, 100 + 10 * line), (0, 0, 0), 1)
    for start, end in (((200, 180), (400, 172)), ((200, 180), (400, 188))):
        cv2.line(page, start, end, (0, 0, 0), 2, cv2.LINE_AA)
    for start, end in (((500, 172), (700, 180)), ((500, 188), (700, 180))):
        cv2.line(page, start, end, (0, 0, 0), 2, cv2.LINE_AA)
    staff = Staff(50, 100, 750, 140)
    for picture in (page, cv2.cvtColor(page, cv2.COLOR_BGR2GRAY)):
        found = find_wedges(picture, [staff], SPACE)
        assert [(round(w.left, -1), round(w.right, -1), w.crescendo) for w in found] == [
            (200, 400, True),
            (500, 700, False),
        ]
    assert find_wedges(numpy.full((400, 800), 255, "uint8"), [staff], SPACE) == []


UPPER, LOWER = Staff(100, 500, 1400, 540), Staff(100, 620, 1400, 660)
"""A piano's two staves, on one line."""
PIANO_NOTES = [(300, 520), (500, 520), (700, 520), (300, 640), (500, 640)]
"""Three notes on the upper staff, two on the lower."""


def test_a_hairpin_begins_at_the_note_at_its_start_and_ends_at_the_note_after_it():
    placed = place_wedges([Wedge(290, 548, 480, 564, True)], [[UPPER, LOWER]], PIANO_NOTES)
    assert placed == [(0, 1, True, False)]


def test_a_hairpin_between_the_staves_goes_to_the_upper_and_one_over_the_lower_to_it():
    middle = Wedge(290, 572, 680, 588, False)  # as far from either staff
    over_lower = Wedge(290, 596, 480, 608, True)
    placed = place_wedges([middle, over_lower], [[UPPER, LOWER]], PIANO_NOTES)
    assert placed == [(0, 2, False, False), (3, 4, True, True)]


def test_a_hairpin_with_no_note_after_its_first_is_left_out():
    assert place_wedges([Wedge(680, 548, 900, 564, True)], [[UPPER, LOWER]], PIANO_NOTES) == []
    assert place_wedges([Wedge(290, 548, 480, 564, True)], [[UPPER, LOWER]], []) == []


LINES = [[Staff(100, 300, 1400, 340)], [Staff(100, 600, 1400, 640)]]
"""Two lines of one staff each."""
LINE_NOTES = [(300, 320), (900, 320), (1300, 320), (250, 620), (700, 620)]
"""Three notes on the first line, two on the second."""


def test_a_hairpin_the_line_cuts_ends_where_its_piece_on_the_next_line_ends():
    first = Wedge(950, 350, 1395, 366, False)
    piece = Wedge(180, 652, 600, 664, False)
    placed = place_wedges([piece, first], LINES, LINE_NOTES)
    assert placed == [(1, 4, False, False)], "one hairpin, from the first line into the second"


def test_a_hairpin_the_line_cuts_with_nothing_after_ends_at_the_next_lines_first_note():
    placed = place_wedges([Wedge(950, 350, 1395, 366, True)], LINES, LINE_NOTES)
    assert placed == [(1, 3, True, False)]


def test_a_hairpin_at_the_next_lines_start_of_the_other_kind_is_its_own():
    first = Wedge(950, 350, 1395, 366, True)
    other = Wedge(180, 652, 600, 664, False)
    placed = place_wedges([first, other], LINES, LINE_NOTES)
    assert placed == [(1, 3, True, False), (3, 4, False, False)]


def test_a_hairpin_the_last_line_of_the_page_cuts_ends_at_its_last_note():
    placed = place_wedges([Wedge(250, 650, 1395, 666, True)], LINES, LINE_NOTES)
    assert placed == [(3, 4, True, False)]


def _measure(*notes):
    """A score of one measure of quarter notes, each ``(step, staff, chord)``."""
    score = ElementTree.fromstring(
        "<score-partwise><part-list><score-part id='P1'><part-name>Piano</part-name>"
        "</score-part></part-list><part id='P1'><measure number='1'><attributes>"
        "<divisions>1</divisions><time><beats>4</beats><beat-type>4</beat-type></time>"
        "<clef><sign>G</sign><line>2</line></clef></attributes></measure></part></score-partwise>"
    )
    measure = score.find("part/measure")
    for step, staff, chord in notes:
        note = ElementTree.SubElement(measure, "note")
        if chord:
            ElementTree.SubElement(note, "chord")
        pitch = ElementTree.SubElement(note, "pitch")
        ElementTree.SubElement(pitch, "step").text = step
        ElementTree.SubElement(pitch, "octave").text = "4"
        ElementTree.SubElement(note, "duration").text = "1"
        ElementTree.SubElement(note, "type").text = "quarter"
        if staff:
            ElementTree.SubElement(note, "staff").text = staff
    return score


def test_a_hairpin_is_written_as_a_wedge_from_its_first_note_to_its_last():
    score = _measure(("C", "1", False), ("D", "1", False), ("E", "1", True), ("F", "1", False))
    notes = score.findall("part/measure/note")
    write_wedges([(notes[0], notes[2], True, False)], score)
    measure = score.find("part/measure")
    assert [child.tag for child in measure] == [
        "attributes",
        "direction",
        "note",
        "direction",  # before the chord the last note is in
        "note",
        "note",
        "note",
    ]
    assert [
        (
            each.find("direction-type/wedge").get("type"),
            each.get("placement"),
            each.findtext("staff"),
        )
        for each in measure.iter("direction")
    ] == [("crescendo", "below", "1"), ("stop", "below", "1")]


def test_the_importer_takes_the_wedges_written_as_a_hairpin():
    score = _measure(("C", "", False), ("D", "", False), ("E", "", False), ("F", "", False))
    notes = score.findall("part/measure/note")
    write_wedges([(notes[0], notes[2], False, True)], score)
    events = [event for event in read_musicxml(ElementTree.tostring(score)).events()]
    assert [(event.hairpin_start, event.hairpin_end) for event in events] == [
        ("dim", False),
        ("", False),
        ("", True),
        ("", False),
    ]


def test_no_hairpin_is_written_across_staves_or_into_a_score_that_has_them():
    score = _measure(("C", "1", False), ("D", "2", False))
    notes = score.findall("part/measure/note")
    write_wedges([(notes[0], notes[1], True, False)], score)
    assert score.find(".//wedge") is None, "its last note is on the other staff"
    score = _measure(("C", "1", False), ("D", "1", False), ("E", "1", False))
    notes = score.findall("part/measure/note")
    write_wedges([(notes[0], notes[1], True, False)], score)
    write_wedges([(notes[1], notes[2], False, False)], score)
    assert [each.get("type") for each in score.iter("wedge")] == ["crescendo", "stop"]


def _two_voices(first, second):
    """One bar of a staff: a voice of quarters, then one of the lengths given, by their names."""
    score = _measure()
    measure = score.find("part/measure")
    named = {}

    def write(names, voice, length):
        for name in names:
            note = ElementTree.SubElement(measure, "note")
            pitch = ElementTree.SubElement(note, "pitch")
            ElementTree.SubElement(pitch, "step").text = "C"
            ElementTree.SubElement(pitch, "octave").text = "4"
            ElementTree.SubElement(note, "duration").text = str(length)
            ElementTree.SubElement(note, "voice").text = voice
            named[name] = note

    write(first, "1", 1)
    backup = ElementTree.SubElement(measure, "backup")
    ElementTree.SubElement(backup, "duration").text = str(len(first))
    write(second, "2", 2)
    return score, named


@pytest.mark.parametrize(
    ("start", "end", "written"),
    [
        ("x", "c", ("a", "c")),  # x begins with a, whose voice the end is in
        ("b", "y", ("b", "c")),  # nothing of the end's voice begins with b, but c begins with y
        ("b", "d", ("b", "d")),
    ],
)
def test_a_hairpin_begins_and_ends_in_one_voice(start, end, written):
    score, notes = _two_voices("abcd", "xy")
    write_wedges([(notes[start], notes[end], True, False)], score)
    children = list(score.find("part/measure"))
    after = [children[children.index(each) + 1] for each in score.iter("direction")]
    assert after == [notes[name] for name in written]


def test_a_short_diminuendo_centred_on_a_note_is_an_accent():
    notes = [(300.0, 520.0), (420.0, 525.0), (311.0, 700.0)]
    wedges = [
        Wedge(289, 560, 311, 571, False),  # over two spaces long, under the first note
        Wedge(340, 560, 362, 571, False),  # as short, between two notes
        Wedge(409, 560, 431, 571, True),  # it opens: no accent does
        Wedge(400, 560, 440, 571, False),  # four spaces long
        Wedge(407, 560, 433, 575, False),  # as short as an accent, but open as a hairpin is
    ]
    assert accents_among(wedges, notes, SPACE) == {0: 0}


def test_an_accent_is_written_once_on_its_chord():
    score = _measure(("C", "1", False), ("D", "1", False), ("E", "1", True), ("F", "1", False))
    _first, chord, upper, last = score.findall("part/measure/note")
    write_accents([upper, chord, last], score)
    write_accents([last], score)
    accented = [len(note.findall("notations/articulations/accent")) for note in score.iter("note")]
    assert accented == [0, 1, 0, 1]


@pytest.mark.parametrize(("thick", "found"), [(2, 1), (9, 0)])
def test_a_slur_that_leaves_a_beam_makes_no_hairpin_with_its_edge(thick, found):
    space = 20.0
    page = numpy.full((400, 900), 255, numpy.uint8)
    for line in range(5):
        cv2.line(page, (50, 100 + 20 * line), (850, 100 + 20 * line), 0, 2)
    cv2.line(page, (300, 240), (420, 255), 0, 2, cv2.LINE_AA)
    below = numpy.array([(300, 270), (420, 256), (420, 256 + thick), (300, 270 + thick)])
    cv2.fillPoly(page, [below], 0, cv2.LINE_AA)
    assert len(find_wedges(page, [Staff(50, 100, 850, 180)], space)) == found


def _drawn_page(*lines: tuple[tuple[int, int], tuple[int, int]], thick: int = 5) -> Any:
    """A page of one staff with thin lines on it, drawn from point to point."""
    page = numpy.full((400, 1300), 255, "uint8")
    for line in range(5):
        cv2.line(page, (50, 100 + 20 * line), (1250, 100 + 20 * line), 0, 2)
    for start, end in lines:
        cv2.line(page, start, end, 0, thick)
    return page


PAGE_STAFF = Staff(50, 100, 1250, 180)


@pytest.mark.parametrize(
    ("upper", "lower"),
    [(240, 285), (246, 262), (240, 260)],
    ids=["aslant downwards", "nearly shut", "one line level"],
)
def test_a_hairpin_engraved_a_little_aslant_is_found_from_end_to_end(upper, lower):
    page = _drawn_page(((300, 260), (700, upper)), ((300, 260), (700, lower)))
    (wedge,) = find_wedges(page, [PAGE_STAFF], 20.0)
    assert wedge.crescendo
    assert (abs(wedge.left - 300) < 12, abs(wedge.right - 700) < 6) == (True, True)


def test_a_hairpin_at_the_foot_of_the_page_is_found():
    page = _drawn_page(((300, 260), (700, 240)), ((300, 260), (700, 280)))[:290]
    (wedge,) = find_wedges(page, [PAGE_STAFF], 20.0)
    assert (abs(wedge.left - 300) < 12, abs(wedge.right - 700) < 6) == (True, True)


def test_a_hairpin_with_a_worn_place_in_a_line_is_one():
    page = _drawn_page(((300, 260), (700, 240)), ((300, 260), (700, 280)))
    page[230:255, 480:486] = 255
    (wedge,) = find_wedges(page, [PAGE_STAFF], 20.0)
    assert (abs(wedge.left - 300) < 12, abs(wedge.right - 700) < 6) == (True, True)


def test_two_slurs_one_under_the_other_are_no_hairpin():
    page = _drawn_page()
    cv2.ellipse(page, (400, 220), (70, 34), 0, 20, 160, 0, 4)
    cv2.ellipse(page, (430, 232), (110, 40), 0, 20, 160, 0, 4)
    assert find_wedges(page, [PAGE_STAFF], 20.0) == []


def test_the_two_edges_of_a_thick_slur_are_no_hairpin():
    page = _drawn_page()
    outline = [(300, 250), (420, 238), (420, 252), (300, 254)]
    cv2.fillPoly(page, [numpy.array(outline)], 0)
    assert find_wedges(page, [PAGE_STAFF], 20.0) == []
