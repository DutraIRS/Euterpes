"""The layout of a scanned page, written into homr's MusicXML."""

from xml.etree import ElementTree

import numpy
import pytest

from euterpes.omr_geometry import PageLayout, as_sheet, believed, staff_space, write_layout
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
    assert [child.tag for child in score][:3] == ["work", "defaults", "part-list"]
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
