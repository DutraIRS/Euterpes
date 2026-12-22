"""The 8 under a treble clef: found on the page, written into the recogniser's score."""

import xml.etree.ElementTree as ElementTree

import pytest

from euterpes.omr_clefs import eights_below, lower_an_octave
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
