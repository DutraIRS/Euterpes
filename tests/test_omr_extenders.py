"""The dashed line after ``cresc.`` is followed and written as a dashed wedge."""

from xml.etree import ElementTree

import numpy

from euterpes.omr_extenders import find_extenders, write_extenders
from euterpes.omr_words import Line, Staff

STAFF = Staff(left=20.0, top=100.0, right=600.0, bottom=164.0)
WORD = Line(text="cresc.", left=100, top=180, right=160, bottom=204)


def _page(dashes: int):
    grey = numpy.full((300, 620), 255, dtype=numpy.uint8)
    grey[184:200, 102:158] = 0  # the word
    for number in range(dashes):
        grey[197:199, 170 + number * 30 : 188 + number * 30] = 0
    return grey


def test_a_word_with_dashes_after_it_reaches_to_the_last_dash():
    assert find_extenders(_page(5), [WORD], 16.0) == [(WORD, 308.0)]


def test_a_word_alone_has_no_line():
    assert find_extenders(_page(0), [WORD], 16.0) == []


def test_the_words_become_a_dashed_wedge_that_stops_past_the_line():
    score = ElementTree.fromstring(
        "<score-partwise><part><measure>"
        "<direction><direction-type><words>cresc.</words></direction-type></direction>"
        "<note><pitch/></note><note><pitch/></note><note><pitch/></note>"
        "</measure></part></score-partwise>"
    )
    notes = score.findall(".//note")
    seen = [(note, (x, 130.0)) for note, x in zip(notes, (110.0, 250.0, 360.0), strict=True)]

    write_extenders(score, [(WORD, 308.0)], [STAFF], seen)

    written = [
        child.find("direction-type/wedge").get("type") if child.tag == "direction" else "note"
        for child in score.find("part/measure")
    ]
    assert written == ["crescendo", "note", "note", "stop", "note"]
    assert score.find(".//words") is None
    assert score.find(".//wedge").get("line-type") == "dashed"


def test_a_line_running_off_its_staff_goes_on_to_the_next_dynamic():
    score = ElementTree.fromstring(
        "<score-partwise><part><measure>"
        "<direction><direction-type><words>cresc.</words></direction-type></direction>"
        "<note><pitch/></note>"
        "<direction><direction-type><dynamics><f/></dynamics></direction-type></direction>"
        "<note><pitch/></note>"
        "</measure></part></score-partwise>"
    )
    seen = [(note, (110.0, 130.0)) for note in score.findall(".//note")[:1]]

    write_extenders(score, [(WORD, 590.0)], [STAFF], seen)

    assert [wedge.get("type") for wedge in score.iter("wedge")] == ["crescendo"]


def test_the_tenuto_marks_that_were_a_lines_dashes_go_and_those_elsewhere_stay():
    tenuto = "<notations><articulations><tenuto/></articulations></notations>"
    score = ElementTree.fromstring(
        "<score-partwise><part><measure>"
        "<direction><direction-type><words>cresc.</words></direction-type></direction>"
        "<note id='first'><pitch/></note>"
        f"<note id='under'><pitch/>{tenuto}</note>"
        f"<note id='past'><pitch/>{tenuto}</note>"
        f"<note id='far'><pitch/>{tenuto}</note>"
        "</measure></part></score-partwise>"
    )
    notes = score.findall(".//note")
    seen = [
        (notes[0], (110.0, 130.0)),  # where the word is written
        (notes[1], (200.0, 130.0)),  # under the line
        (notes[2], (500.0, 130.0)),  # past it
        (notes[3], (200.0, 900.0)),  # under it on another line of music
    ]

    write_extenders(score, [(WORD, 308.0)], [STAFF], seen)

    kept = [n.get("id") for n in notes if n.find("notations/articulations/tenuto") is not None]
    assert kept == ["past", "far"]
