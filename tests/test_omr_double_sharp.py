"""Double sharps: told from other signs on the page, written into the recogniser's score."""

import xml.etree.ElementTree as ElementTree

import pytest

from euterpes.omr_double_sharp import DoubleSharp, find_double_sharps, write_double_sharps

SPACE = 20


def _double_sharp(cv2, page, x: int, y: int) -> None:
    """A small cross with square ends, as engraved, its middle at (x, y)."""
    for side in (-1, 1):
        cv2.line(page, (x - 7, y - 7 * side), (x + 7, y + 7 * side), 0, 4)
    for dx in (-7, 7):
        for dy in (-7, 7):
            cv2.rectangle(page, (x + dx - 3, y + dy - 3), (x + dx + 3, y + dy + 3), 0, -1)


def test_a_double_sharp_is_told_from_a_note_head_and_found_on_a_staff_line() -> None:
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 500), 255, numpy.uint8)
    for line in range(100, 181, SPACE):
        page[line : line + 3, 20:480] = 0
    _double_sharp(cv2, page, 100, 121)  # on a line
    _double_sharp(cv2, page, 250, 151)  # in a space
    cv2.ellipse(page, (400, 131), (13, 9), -20, 0, 360, 0, -1)
    found = sorted((round(sign.x), round(sign.y)) for sign in find_double_sharps(page, SPACE))
    assert [(round(x, -1), round(y, -1)) for x, y in found] == [(100, 120), (250, 150)]


_FINGERING_2 = (  # as scanned under the staff in Hanon's exercise 1, 24 pixels a space
    "..........######......",
    ".....###...#######....",
    "....####....########..",
    "...####......#######..",
    "..#####.......#######.",
    ".######.......########",
    ".######.......########",
    ".#######......########",
    ".#######......########",
    ".#######.....#########",
    "..######.....########.",
    ".......#....#########.",
    ".......#...########...",
    ".......##########.....",
    ".......#######........",
    "......########........",
    ".....#########........",
    "....##########........",
    "...###########.......#",
    "..#############.....##",
    "..##############...###",
    ".###..################",
    "###....##############.",
    "###.....#############.",
    "##.......###########..",
    "...........########...",
    ".............####.....",
)


def test_a_bold_fingering_2_is_no_double_sharp() -> None:
    """It fills the same corners and is notched alike, but leans one way."""
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((200, 200), 255, numpy.uint8)
    for y, row in enumerate(_FINGERING_2):
        page[90 + y, 90 : 90 + len(row)] = [0 if mark == "#" else 255 for mark in row]
    assert find_double_sharps(page, 24) == []


def test_a_double_sharp_raises_its_note_and_the_same_note_to_the_end_of_the_bar() -> None:
    note = "<note><pitch><step>{}</step>{}<octave>5</octave></pitch><staff>1</staff></note>"
    sharp = "<alter>1</alter>"
    score = ElementTree.fromstring(
        "<score-partwise><part><measure>"
        + note.format("F", "")  # before the sign: left alone
        + note.format("F", "")
        + note.format("G", "")
        + note.format("F", "")
        + note.format("F", sharp)  # cancelled by a sign of its own
        + "</measure><measure>"
        + note.format("F", "")  # the next bar: left alone
        + "</measure></part></score-partwise>"
    )
    seen = [(each, (100.0 * at, 200.0)) for at, each in enumerate(score.iter("note"))]
    write_double_sharps(score, [DoubleSharp(76, 205)], SPACE, lambda _score: seen)
    alters = [each.findtext("pitch/alter") for each in score.iter("note")]
    assert alters == [None, "2", None, "2", "1", None]
