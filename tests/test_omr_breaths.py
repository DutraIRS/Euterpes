"""The breath marks of a page are found by their shape and written on the note before them."""

from xml.etree import ElementTree

import numpy
import pytest

from euterpes.omr_breaths import find_breaths, write_breaths
from euterpes.omr_words import Line, Staff

STAFF = Staff(left=20.0, top=100.0, right=500.0, bottom=164.0)
COMMA = (
    "..###..",
    ".#####.",
    ".#####.",
    "..#####",
    "..#####",
    "...####",
    "...####",
    "...####",
    "...####",
    "...####",
    "...###.",
    "...###.",
    "..###..",
    "..###..",
    "..##...",
    ".###...",
    ".##....",
    "##.....",
    "#......",
)
COARSE = (
    ".######.",
    "########",
    "########",
    "########",
    "########",
    "########",
    ".#######",
    "...#####",
    "...#####",
    "....####",
    "....###.",
    "..####..",
    ".####...",
    ".###....",
)
"""One of a scan of few pixels: as heavy a head as ever, over which its tail begins and ends."""
NINE = (
    "..######..",
    ".########.",
    "####..####",
    "###....###",
    "###....###",
    "####..####",
    ".#########",
    "..########",
    "......####",
    "......####",
    ".....####.",
    "....####..",
    "...####...",
)
WEDGE = ("#######",) * 4 + (".#####.",) * 5 + ("..###..",) * 6 + ("...#...",) * 4
DOT = (".####.", "######", "######", "######", "######", ".####.")


def _page(*drawn: tuple[tuple[str, ...], int, int]):
    ink = numpy.zeros((300, 520), dtype=bool)
    for shape, x, y in drawn:
        for row, text in enumerate(shape):
            for column, mark in enumerate(text):
                ink[y + row, x + column] |= mark == "#"
    return ink


@pytest.mark.parametrize(("comma", "middle"), [(COMMA, (203.5, 99.5)), (COARSE, (204, 97))])
def test_a_comma_over_a_staff_is_a_breath_mark(comma, middle):
    found = find_breaths(_page((comma, 200, 90)), [STAFF], [])

    assert found == [(*middle, 0)]


@pytest.mark.parametrize(
    "drawn",
    [
        [(WEDGE, 200, 82)],
        [(NINE, 200, 90)],
        [(DOT, 200, 90)],
        [(COMMA, 200, 40)],
        [(COMMA, 200, 90), (DOT, 209, 96)],
    ],
)
def test_other_ink_is_no_breath_mark(drawn):
    assert find_breaths(_page(*drawn), [STAFF], []) == []


def test_a_comma_in_a_line_of_words_is_punctuation():
    words = [Line(left=100, top=80, right=300, bottom=120, text="puis, il")]

    assert find_breaths(_page((COMMA, 200, 90)), [STAFF], words) == []


def test_a_breath_mark_is_written_on_the_note_before_it():
    score = ElementTree.fromstring(
        "<score-partwise><part><measure>"
        "<note><pitch/></note><note><pitch/></note><note><pitch/></note>"
        "</measure></part></score-partwise>"
    )
    notes = score.findall(".//note")
    seen = [(note, (x, 120.0)) for note, x in zip(notes, (100.0, 180.0, 260.0), strict=True)]

    write_breaths(score, [(200.0, 100.0, 0)], [STAFF], seen)

    marked = [note.find("notations/articulations/breath-mark") is not None for note in notes]
    assert marked == [False, True, False]
