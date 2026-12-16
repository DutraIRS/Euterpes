"""Slashed stems: told from accidentals and beams, written into the recogniser's score."""

import xml.etree.ElementTree as ElementTree

import pytest

from euterpes.omr_tremolo import Slashed, find_slashed, write_tremolos

SPACE = 20


def _slash(cv2, page, x: int, y: int) -> None:
    cv2.line(page, (x - 13, y + 4), (x + 13, y - 4), 0, 10)


def test_a_slash_through_a_stem_is_told_from_an_accidental() -> None:
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 500), 255, numpy.uint8)
    for x in (80, 250, 262, 400):  # a slashed stem, the two uprights of a sharp, a bare stem
        page[60:140, x : x + 3] = 0
    for x in (81, 251):
        _slash(cv2, page, x, 90)
    (found,) = find_slashed(page, SPACE)
    assert (round(found.x), found.strokes) == (82, 1)


def test_a_coarse_scans_thick_and_crooked_staff_line_is_no_slash() -> None:
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 500), 255, numpy.uint8)
    page[60:140, 80:83] = 0
    page[91:97, 68:80] = 0  # a line of 6 rows, 0.3 of a space, stepping up past the stem
    page[88:94, 83:95] = 0
    assert find_slashed(page, SPACE) == []


def test_strokes_that_go_on_into_something_thick_are_no_slash() -> None:
    """A double beam merged into one block beside the stem, or the next note's head."""
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 500), 255, numpy.uint8)
    page[60:140, 80:83] = 0
    page[94:103, 66:80] = 0  # beside the stem: a stroke as thick as a slash, higher on the right
    page[89:98, 83:97] = 0
    page[85:115, 40:66] = 0  # and on both sides it runs into far thicker ink
    page[85:115, 97:130] = 0
    assert find_slashed(page, SPACE) == []


def test_a_slashed_chord_is_written_as_a_tremolo() -> None:
    score = ElementTree.fromstring(
        "<score-partwise><part><measure>"
        "<note><pitch><step>C</step></pitch>"
        "<notations><ornaments><tremolo type='start'>3</tremolo></ornaments></notations></note>"
        "<note><chord/><pitch><step>E</step></pitch></note>"
        "<note><pitch><step>G</step></pitch></note>"
        "</measure></part></score-partwise>"
    )
    first, second, third = score.iter("note")
    seen = [(first, (100.0, 200.0)), (second, (100.0, 180.0)), (third, (300.0, 200.0))]
    write_tremolos(score, [Slashed(108, 120, 200, 1)], SPACE, lambda _score: seen)
    marks = [
        [(mark.get("type"), mark.text) for mark in note.findall("notations/ornaments/tremolo")]
        for note in (first, second, third)
    ]
    assert marks == [[("single", "1")], [("single", "1")], []]
