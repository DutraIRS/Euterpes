"""The 8 under a treble clef: found on the page, written into the recogniser's score."""

import xml.etree.ElementTree as ElementTree
from types import SimpleNamespace

import pytest

from euterpes.omr_clefs import clefs_printed, eights_below, lower_an_octave
from euterpes.omr_lines import Lines
from euterpes.omr_words import Staff

SPACE = 20


def test_an_eight_under_a_staff_is_told_from_other_digits() -> None:
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((600, 400), 255, numpy.uint8)
    staves = [Staff(50, top, 380, top + 4 * SPACE) for top in (40, 240, 440)]
    for staff, digit in zip(staves, ("8", "3", ""), strict=True):
        at = (70, int(staff.bottom) + 2 * SPACE)
        cv2.putText(page, digit, at, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)
    assert eights_below(page, [[staff] for staff in staves], SPACE) == [[True], [False], [False]]


def test_an_eight_that_the_tail_of_the_clef_touches_is_found() -> None:
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 400), 255, numpy.uint8)
    staff = Staff(50, 40, 380, 120)
    cv2.putText(page, "8", (70, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)
    cv2.ellipse(page, (74, 125), (18, 18), 0, 0, 180, 0, 3)  # as wide as no 8 is
    assert eights_below(page, [[staff]], SPACE) == [[True]]


def test_two_letters_with_a_hole_each_are_no_eight() -> None:
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 400), 255, numpy.uint8)
    for x in (70, 82):
        cv2.circle(page, (x, 150), 6, 0, 2)
    assert eights_below(page, [[Staff(50, 40, 380, 120)]], SPACE) == [[False]]


def test_the_treble_staff_with_an_eight_sounds_an_octave_lower() -> None:
    score = ElementTree.fromstring(
        "<score-partwise><part><measure>"
        "<attributes><staves>2</staves>"
        "<clef number='1'><sign>G</sign><line>2</line></clef>"
        "<clef number='2'><sign>F</sign><line>4</line></clef></attributes>"
        "<note><pitch><step>C</step><octave>5</octave></pitch><staff>1</staff></note>"
        "<note><pitch><step>C</step><octave>3</octave></pitch><staff>2</staff></note>"
        "</measure></part></score-partwise>"
    )
    lower_an_octave(score, [[True, True], [True, False], [False, False]])
    assert [octave.text for octave in score.iter("octave")] == ["4", "3"]
    assert [clef.findtext("clef-octave-change") for clef in score.iter("clef")] == ["-1", None]


@pytest.mark.parametrize(
    ("clef", "x", "width", "height", "is_one"),
    [
        ("clef_F4", 100, 42, 60, True),
        ("clef_C3", 100, 42, 60, True),
        ("clef_G2", 100, 42, 60, False),  # a bass clef is no treble clef
        ("clef_G2", 100, 42, 120, True),
        ("clef_F4", 100, 32, 88, False),  # a black note and its stem on a coarse picture
        ("clef_F4", 100, 42, 40, False),  # a whole note, and the ink of the line it is on
        ("clef_F4", 200, 42, 60, False),
    ],
)
def test_a_clef_is_printed_where_there_is_ink_as_large_as_one(clef, x, width, height, is_one):
    numpy = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    ink = numpy.zeros((400, 400), bool)
    for line in range(100, 181, SPACE):
        ink[line : line + 2, 20:380] = True
    ink[141 - height // 2 : 141 + height // 2, x - width // 2 : x + width // 2] = True
    staves = [Lines(Staff(20, top, 380, top + 80), (20,), (top,), SPACE) for top in (100, 300)]
    is_printed = clefs_printed(ink, staves, SPACE)
    read = SimpleNamespace(rhythm=clef, image_coordinates=(110.0, 150.0))
    assert is_printed(read) == is_one
    read.image_coordinates = (110.0, 340.0)
    assert not is_printed(read)  # that of the staff over it
    read.image_coordinates = None
    assert is_printed(read)  # as far as is known


def test_a_clef_that_the_rest_of_a_staff_line_ties_to_the_bar_line_is_printed():
    """That line goes on to the staff over it, where a pair of staves begins, and to its clef."""
    numpy = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    ink = numpy.zeros((500, 400), bool)
    for top in (100, 300):
        for line in range(top, top + 81, SPACE):
            ink[line : line + 2, 20:380] = True
    ink[100:382, 18:24] = True
    for middle in (140, 340):  # a thick piece of a line is left where the thin ones are taken off
        ink[middle - 4 : middle + 6, 20:80] = True
        ink[middle - 60 : middle + 60, 60:102] = True
    staves = [Lines(Staff(20, top, 380, top + 80), (20,), (top,), SPACE) for top in (100, 300)]
    is_printed = clefs_printed(ink, staves, SPACE)
    for middle in (140.0, 340.0):
        assert is_printed(SimpleNamespace(rhythm="clef_G2", image_coordinates=(80.0, middle)))
