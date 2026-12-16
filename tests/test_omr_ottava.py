"""Octave signs: found with their dashed line, written into the recogniser's score."""

import xml.etree.ElementTree as ElementTree

import pytest

from euterpes.omr_ottava import Shift, find_shifts, write_shifts
from euterpes.omr_words import Line, Staff

SPACE = 20
STAVES = [[Staff(50, 100, 750, 180), Staff(50, 300, 750, 380)]]


def _sign(text: str, left: float, top: float) -> Line:
    return Line(text, left, top, left + 50, top + 30, 0.9)


def _page(dashes: int):
    numpy = pytest.importorskip("numpy")
    page = numpy.full((500, 800), 255, numpy.uint8)
    for dash in range(dashes):
        left = 160 + 30 * dash
        page[52:55, left : left + 14] = 0
    return page


def test_a_sign_reaches_as_far_as_its_dashed_line() -> None:
    pytest.importorskip("cv2")
    (shift,) = find_shifts(_page(8), [_sign("8va", 100, 50)], STAVES, SPACE)
    assert (shift.line, shift.staff, shift.octaves) == (0, 0, 1)
    assert shift.right == pytest.approx(160 + 30 * 7 + 14)


def test_a_bare_figure_without_a_line_is_no_sign() -> None:
    pytest.importorskip("cv2")
    assert find_shifts(_page(1), [_sign("8", 100, 50)], STAVES, SPACE) == []
    assert find_shifts(_page(8), [_sign("18", 100, 50)], STAVES, SPACE) == []


def test_the_notes_under_a_sign_sound_an_octave_higher() -> None:
    measure = "<measure>" + "<note><pitch><step>C</step><octave>5</octave></pitch></note>" * 3
    score = ElementTree.fromstring(
        f"<score-partwise><part>{measure}</measure></part></score-partwise>"
    )
    places = {id(note): (100.0 * at, 120.0) for at, note in enumerate(score.iter("note"), 1)}
    write_shifts(
        score,
        [Shift(0, 0, 90, 210, 1)],
        [[STAVES[0][0]]],
        lambda bar: [(note, places[id(note)]) for note in bar.findall("note")],
        lambda _y: 0,
    )
    assert [octave.text for octave in score.iter("octave")] == ["6", "6", "5"]
    assert [child.tag for child in score.find("part/measure")] == [
        "direction",
        "note",
        "note",
        "direction",
        "note",
    ]
    assert [shift.get("type") for shift in score.iter("octave-shift")] == ["down", "stop"]
