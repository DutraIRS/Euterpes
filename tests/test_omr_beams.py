"""A page's beams are followed from stem to stem and written on the notes they join."""

from xml.etree import ElementTree

import cv2
import numpy
import pytest

from euterpes.omr_beams import write_beams

SPACE = 16.0
COLUMNS = (100, 160, 220, 280)
"""Where each note head stands, across."""


def _page(beams: list[tuple[int, int]]):
    """Four eighths on one line, stems up, joined as ``beams`` says: first and last note."""
    ink = numpy.zeros((200, 400), dtype=numpy.uint8)
    ink[70:135:16, 40:360] = 1  # the staff
    for x in COLUMNS:
        cv2.ellipse(ink, (x, 126), (10, 7), -20, 0, 360, 1, -1)
        ink[70:126, x + 8 : x + 10] = 1
    for first, last in beams:
        ink[70:78, COLUMNS[first] + 8 : COLUMNS[last] + 10] = 1
    return ink > 0


def _score(kind: str = "eighth"):
    note = f"<note><pitch/><type>{kind}</type><notations/></note>"
    score = ElementTree.fromstring(
        f"<score-partwise><part><measure>{note * 4}</measure></part></score-partwise>"
    )
    seen = [(note, (float(x), 126.0)) for note, x in zip(score.iter("note"), COLUMNS, strict=True)]
    return score, seen


def _written(score) -> list[str]:
    return [note.findtext("beam") or "" for note in score.iter("note")]


@pytest.mark.parametrize(
    ("beams", "written"),
    [
        ([(0, 3)], ["begin", "continue", "continue", "end"]),
        ([(0, 1), (2, 3)], ["begin", "end", "begin", "end"]),
        ([(1, 2)], ["", "begin", "end", ""]),
        ([], ["", "", "", ""]),
    ],
)
def test_the_notes_under_one_beam_are_joined(beams, written):
    score, seen = _score()

    write_beams(score, _page(beams), seen, SPACE)

    assert _written(score) == written


def test_a_beam_goes_before_the_notations_of_its_note():
    score, seen = _score()

    write_beams(score, _page([(0, 3)]), seen, SPACE)

    assert [child.tag for child in score.find("part/measure/note")][-2:] == ["beam", "notations"]


def test_quarters_are_never_beamed():
    score, seen = _score("quarter")

    write_beams(score, _page([(0, 3)]), seen, SPACE)

    assert _written(score) == ["", "", "", ""]
