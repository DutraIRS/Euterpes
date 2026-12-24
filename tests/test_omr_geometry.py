"""The layout of a scanned page, written into homr's MusicXML."""

from dataclasses import replace
from xml.etree import ElementTree

import numpy
import pytest

from euterpes.core.engraving import metrics
from euterpes.omr_geometry import (
    PageLayout,
    after_clefs,
    as_sheet,
    believed,
    settled,
    staff_space,
    write_layout,
)
from euterpes.omr_words import Staff

SPACE = 10.0
UPPER, LOWER = Staff(100, 500, 1400, 540), Staff(100, 620, 1400, 660)
SECOND = [Staff(100, 1100, 1400, 1140), Staff(100, 1220, 1400, 1260)]
LINES = [[UPPER, LOWER], SECOND]
"""Two lines of a piano's two staves, 10 pixels between their lines."""

LAYOUT = PageLayout(
    width=1600,
    height=1600,
    dpi=254.0,  # a pixel is a tenth of a millimetre: a space is 1 mm
    space=SPACE,
    lines=LINES,
    bar_lines=[[700.0, 1400.0], [500.0, 1400.0]],
)


def test_a_title_over_the_usual_margin_moves_it_up():
    assert LAYOUT.top_margin == 100, "ten millimetres"
    assert replace(LAYOUT, head=300.0).top_margin == 100
    assert replace(LAYOUT, head=80.0).top_margin == 80 - SPACE, "a space under it, LilyPond's own"
    assert replace(LAYOUT, head=3.0).top_margin == 0


def test_the_lines_of_a_later_page_stand_under_its_own_margin():
    """Its first line is as far from the top of the sheet as printed, whatever the first page's."""
    first, later = _score(), _score()
    write_layout(first, replace(LAYOUT, head=40.0), MEASURES, True)
    write_layout(later, LAYOUT, MEASURES, False)
    assert first.find("part/measure/print/page-layout") is None, "it is in the head"
    printed = later.find("part/measure/print")
    assert [child.tag for child in printed] == ["page-layout", "system-layout", "staff-layout"]
    margin = "page-layout/page-margins/top-margin"
    assert (first.findtext(f"defaults/{margin}"), printed.findtext(margin)) == ("30.00", "100.00")
    assert len(later.findall("part/measure/print/page-layout")) == 1, "its other lines are chained"


def _score():
    return ElementTree.fromstring(
        "<score-partwise><work/><defaults/><part-list/><part id='P1'>"
        "<measure number='1'><note/></measure>"
        "<measure number='2'><note/></measure>"
        "<measure number='3'><print new-system='yes'/><note/></measure>"
        "<measure number='4'><note/></measure>"
        "</part></score-partwise>"
    )


MEASURES = [[(0, (200.0, 600.0)), (0, (800.0, 1300.0)), (1, (200.0, 400.0)), (1, (600.0, 1300.0))]]


def test_the_sheet_the_staff_size_and_the_margins_are_the_scores_defaults():
    score = _score()
    write_layout(score, LAYOUT, MEASURES, first_page=True)
    defaults = score.find("defaults")
    tags = [child.tag for child in score]
    assert tags[:4] == ["work", "identification", "defaults", "part-list"]
    assert (defaults.findtext("scaling/millimeters"), defaults.findtext("scaling/tenths")) == (
        "4.00",
        "40.00",
    )
    page = defaults.find("page-layout")
    assert (page.findtext("page-width"), page.findtext("page-height")) == ("1600.00", "1600.00")
    margins = page.find("page-margins")
    assert [(m.tag, m.text) for m in margins] == [
        ("left-margin", "100.00"),
        ("right-margin", "200.00"),
        ("top-margin", "100.00"),  # 10 mm
        ("bottom-margin", "100.00"),
    ]
    later = _score()
    write_layout(later, LAYOUT, MEASURES, first_page=False)
    assert later.find("defaults/scaling") is None, "a later page: the first page's head holds it"


def test_a_staff_near_the_top_edge_gets_a_smaller_top_margin():
    high = PageLayout(1600, 1600, 254.0, SPACE, [[Staff(100, 60, 1400, 100)]], [[]])
    assert high.top_margin == 30, "three spaces over the staff"


def test_each_line_is_placed_in_the_print_that_begins_it():
    score = _score()
    write_layout(score, LAYOUT, MEASURES, first_page=True)
    measures = score.findall("part/measure")
    first = measures[0].find("print")
    assert [child.tag for child in measures[0]] == ["print", "note"]
    system = first.find("system-layout")
    assert (
        system.findtext("system-margins/left-margin"),
        system.findtext("system-margins/right-margin"),
        system.findtext("top-system-distance"),
        system.findtext("system-distance"),
    ) == ("0.00", "0.00", "400.00", None)
    assert first.find("staff-layout").get("number") == "2"
    assert first.findtext("staff-layout/staff-distance") == "80.00"
    third = measures[2].find("print")
    assert third.get("new-system") == "yes"
    assert third.findtext("system-layout/system-distance") == "440.00"
    assert [m.find("print") for m in (measures[1], measures[3])] == [None, None]


def test_each_measure_gets_the_width_to_the_bar_line_after_its_notes():
    score = _score()
    write_layout(score, LAYOUT, MEASURES, first_page=True)
    assert [m.get("width") for m in score.findall("part/measure")] == [
        "600.00",
        "700.00",
        "400.00",
        "900.00",
    ]


def test_the_notes_of_a_measure_are_placed_along_it_by_the_left_of_their_heads():
    score = _score()
    notes = [measure.find("note") for measure in score.findall("part/measure")]
    for note, value in zip(notes, ("quarter", "whole", "eighth", None), strict=True):
        if value:
            ElementTree.SubElement(note, "type").text = value
    ElementTree.SubElement(notes[2], "rest")
    xs = dict(zip(notes, (200.0, 800.0, 200.0, 600.0), strict=True))

    def seen(measure):
        return [(note, (xs[note], 0.0)) for note in measure.iter("note")]

    write_layout(score, LAYOUT, MEASURES, first_page=True, seen=seen)
    # From the bar line before, less half a head: a black one, a whole one, a rest, a black one.
    black, whole, rest = (
        10 * metrics.box(name).width / 2 for name in ("noteheadBlack", "noteheadWhole", "rest8th")
    )
    assert black < whole and rest < black
    assert [float(note.get("default-x")) for note in notes] == pytest.approx(
        [100 - black, 100 - whole, 100 - rest, 100 - black], abs=0.01
    )


def test_a_line_with_fewer_bar_lines_than_measures_gets_no_widths():
    score = _score()
    short = PageLayout(1600, 1600, None, SPACE, LINES, [[700.0], [500.0, 1400.0]])
    write_layout(score, short, MEASURES, first_page=True)
    assert score.find("defaults/scaling") is None, "no resolution: no sheet"
    assert [m.get("width") for m in score.findall("part/measure")] == [
        None,
        None,
        "400.00",
        "900.00",
    ]


def test_the_staff_space_is_measured_on_the_pages_own_staff_lines():
    """A staff finder's box overstates a staff by the wander of its lines; the page does not."""
    page = numpy.full((400, 600), 255, numpy.uint8)
    for y in (100, 112, 124, 136, 148):  # a staff 12 pixels between its lines
        page[y : y + 2, 50:550] = 0
    page[90:160, 300:302] = 0  # a stem across it changes nothing
    page[100:150, 200:260] = 0  # nor a dark patch over a tenth of its width
    found = Staff(50, 97, 550, 153)  # the finder's box: three pixels too tall each way
    assert staff_space(page, [found]) == pytest.approx(12.0, abs=0.01)
    assert staff_space(page, [Staff(50, 300, 550, 340)]) is None, "no lines there"


def _staff_drawn(page, left, top, right, apart=10.25):
    """A staff of thin lines, their edges as light as a scan's between two rows of points."""
    for line in range(5):
        at = top + line * apart
        for row in range(int(at) - 2, int(at) + 4):
            dark = max(0.0, min(row + 0.5, at + 1.0) - max(row - 0.5, at - 1.0))
            page[row, left : right + 1] = round(255 * (1 - dark))


def test_a_staff_is_followed_to_where_its_lines_stop_and_its_space_is_told_exactly():
    page = numpy.full((900, 1600), 255, numpy.uint8)
    _staff_drawn(page, 100, 200.3, 1400)
    _staff_drawn(page, 160, 500.6, 1380)
    page[190:260, 698:714] = 0  # a stroke over all of its lines: the staff goes on after it
    page[215:221, 300:420] = 0  # a beam over a line of it
    page[500:545, 900:912] = 255  # a crack across the other
    # The finder has one a little high and only a part of it, and the other past its ends.
    found = [[Staff(400, 196, 900, 236)], [Staff(150, 505, 1395, 545)]]
    ((first,), (second,)), space = settled(page, found, SPACE)
    assert space == pytest.approx(10.25, abs=0.02)
    assert (first.left, first.right) == (100, 1400)
    assert (second.left, second.right) == (160, 1380)
    assert [first.top, second.top] == pytest.approx([200.3, 500.6], abs=0.05)
    assert first.bottom - first.top == pytest.approx(4 * space)


def test_a_line_whose_ink_is_as_dark_in_every_row_is_passed_over():
    """Under strokes side by side nothing tells how high it stands: the other lines do."""
    page = numpy.full((900, 1600), 255, numpy.uint8)
    for line in range(5):
        page[200 + 24 * line, 100:700] = 0
        page[196 + 24 * line, 700:1401] = 0  # the page was joined askew
    page[180:215, 700:1401] = 0
    page[180:215, 700:1401:5] = 255
    with numpy.errstate(all="raise"):
        ((staff,),), space = settled(page, [[Staff(100, 200, 1400, 296)]], 24.0)
    assert space == pytest.approx(24, abs=0.1)
    assert 196 <= staff.top <= 200


def test_a_staff_whose_lines_do_not_show_stays_where_the_finder_has_it():
    page = numpy.full((900, 1600), 255, numpy.uint8)
    assert settled(page, LINES[:1], SPACE) == ([LINES[0]], SPACE)
    page[500:541, 100:1401] = 0  # a black stripe is no staff
    assert settled(page, [[UPPER]], SPACE) == ([[UPPER]], SPACE)


@pytest.mark.parametrize(
    ("dpi", "space", "expected"),
    [(300, 20.7, 300), (72, 5.0, 72), (72, 30.0, None), (1200, 20.7, None), (None, 20.0, None)],
)
def test_a_resolution_is_believed_where_the_staves_are_of_a_printed_size(dpi, space, expected):
    """A camera writes 72 dots an inch: by it a staff of a photo would be 42 mm tall."""
    assert believed(dpi, space) == expected


@pytest.mark.parametrize(
    ("size", "space", "expected"),
    [
        ((2480, 3508), 20.7, (300, 3508)),  # a sheet of A4 at 300 dots an inch
        ((2480, 3307), 20.7, (300, 3507)),  # a camera's 3 : 4: the sheet goes on under it
        ((2480, 300), 20.7, (300, 3507)),  # one line of music, at the top of a sheet
        ((1973, 3508), 20.7, (300, 3508)),  # a telephone's 9 : 16 is as tall as the sheet
        ((600, 300), 40.0, (None, 300)),  # two notes from close by: a staff of 56 mm
    ],
)
def test_a_picture_of_unknown_size_is_taken_as_a_sheet_of_a4(size, space, expected):
    dpi, height = as_sheet(*size, space)
    assert (dpi and round(dpi), round(height)) == expected


def test_the_key_of_a_staff_begins_at_its_first_sign_after_the_clef():
    """Each staff has its own; what is far off, or before the clef ends, is of no key."""
    staves = [[Staff(100, 200, 900, 280)], [Staff(50, 400, 900, 440), Staff(50, 500, 900, 580)]]
    layout = PageLayout(1000, 1400, 300.0, 20.0, staves)
    signs = [(208.0, 230), (190.0, 240), (150.0, 240), (190.0, 330), (300.0, 400)]
    signs += [(95.0, 410.0)]  # by the smaller staff's own spaces
    signs += [(300.0, 540.0)]  # on the last staff only a note's own stands
    assert after_clefs(signs, layout) == [4.5, 4.5]


def test_a_scans_stems_are_left_to_the_engraver():
    """homr points them by the voices it dealt, not as the page has them."""
    score, later = _score(), _score()
    write_layout(score, LAYOUT, MEASURES, first_page=True)
    write_layout(later, LAYOUT, MEASURES, first_page=False)
    said = [each.find("identification/encoding/supports") for each in (score, later)]
    assert said[0].attrib == {"element": "stem", "type": "no"} and said[1] is None
