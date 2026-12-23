"""The accidentals of a page, told by their upright strokes, and the head each stands at."""

from __future__ import annotations

import cv2
import numpy
import pytest

from euterpes.omr_accidentals import PLAIN, find_accidentals, rubbed_out, signs_at, without_lines
from euterpes.omr_heads import columns_of

SPACE = 20
LINES = range(100, 181, SPACE)


def _page():
    """A blank page with one staff."""
    ink = numpy.zeros((300, 500), numpy.uint8)
    for line in LINES:
        ink[line : line + 3, 20:480] = 255
    return ink


def _stroke(ink, start: tuple[int, int], end: tuple[int, int], thick: int = 3) -> None:
    cv2.line(ink, start, end, 255, thick)


def _draw(ink, kind: str, x: int, y: int) -> None:
    """A sign as engraved, its left end at ``x``, for the line or the space at ``y``."""
    if kind == "##":
        _cross(ink, x + 11, y)
    elif kind == "bb":
        _draw(ink, "b", x + 15, y)
        _draw(ink, "b", x, y)
    elif kind == "#":
        for at, top, bottom in ((7, -26, 30), (15, -30, 26)):
            _stroke(ink, (x + at, y + top), (x + at, y + bottom))
        for at in (-10, 10):
            _stroke(ink, (x + 1, y + at + 3), (x + 21, y + at - 3), 7)
    elif kind == "N":
        _stroke(ink, (x + 1, y - 30), (x + 1, y + 12))
        _stroke(ink, (x + 14, y - 12), (x + 14, y + 30))
        for at in (-10, 10):
            _stroke(ink, (x + 1, y + at + 1), (x + 14, y + at - 1), 6)
    else:
        _stroke(ink, (x + 1, y - 36), (x + 1, y + 13))
        cv2.ellipse(ink, (x + 7, y), (8, 9), 0, 0, 360, 255, 3)
        ink[y - 10 : y + 14, x - 8 : x] = 0


def _cross(ink, x: int, y: int) -> None:
    for side in (-1, 1):
        _stroke(ink, (x - 7, y - 7 * side), (x + 7, y + 7 * side), 4)
    for dx in (-7, 7):
        for dy in (-7, 7):
            cv2.rectangle(ink, (x + dx - 3, y + dy - 3), (x + dx + 3, y + dy + 3), 255, -1)


def _head(ink, x: int, y: int) -> tuple[int, int, int, int]:
    cv2.ellipse(ink, (x, y), (12, 9), -20, 0, 360, 255, -1)
    return (x - 12, y - 10, x + 13, y + 11)


def _before(ink, *heads: tuple[int, int, int, int]) -> list[str | None]:
    clear = without_lines(ink, SPACE)
    found = signs_at(columns_of(heads, SPACE), find_accidentals(clear, SPACE), clear, SPACE)
    return [found[head] for head in heads]


@pytest.mark.parametrize("kind", ["#", "b", "N", "##", "bb"])
@pytest.mark.parametrize("y", [121, 131])  # on a line, in a space
def test_each_sign_is_told_and_is_the_heads_after_it(kind, y):
    ink = _page()
    _draw(ink, kind, 100, y)
    (sign,) = find_accidentals(without_lines(ink, SPACE), SPACE)
    assert sign.kind == kind
    after = sign.box[2] + 20
    assert _before(ink, _head(ink, after, y), _head(ink, after + 80, y)) == [kind, PLAIN]


def test_the_sign_of_the_note_a_step_off_is_not_its_own():
    ink = _page()
    _draw(ink, "#", 100, 131)
    assert _before(ink, _head(ink, 150, 121)) != ["#"]


def test_the_signs_of_a_chord_stand_one_before_the_other():
    ink = _page()
    _draw(ink, "#", 104, 121)
    _draw(ink, "b", 80, 141)
    assert _before(ink, _head(ink, 148, 121), _head(ink, 148, 141)) == ["#", "b"]


def test_a_sign_stands_before_both_heads_of_a_second():
    ink = _page()
    _draw(ink, "N", 95, 121)
    low, high = _head(ink, 130, 131), _head(ink, 154, 121)
    _stroke(ink, (142, 60), (142, 131))
    low, high = (*low[:2], 142, low[3]), (142, *high[1:])  # as they are told apart
    assert _before(ink, low, high) == [PLAIN, "N"]


def test_two_flats_before_one_head_are_a_double_flat():
    ink = _page()
    _draw(ink, "b", 80, 131)
    _draw(ink, "b", 103, 131)
    assert len(find_accidentals(without_lines(ink, SPACE), SPACE)) == 2
    assert _before(ink, _head(ink, 140, 131)) == ["bb"]


def test_other_ink_before_a_head_leaves_it_open():
    ink = _page()
    _stroke(ink, (90, 150), (140, 105), 5)  # the end of a slur, over where a sign would be
    assert _before(ink, _head(ink, 150, 131)) == [None]


def test_a_note_head_and_a_figure_are_no_double_sharps():
    ink = _page()
    _head(ink, 400, 131)
    cv2.putText(ink, "2", (200, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 255, 3)
    assert not [s for s in find_accidentals(without_lines(ink, SPACE), SPACE) if s.kind]


def test_a_sharp_is_rubbed_out_and_the_head_after_it_is_not():
    """The square in a sharp looks like a white head, and touches the half note after it."""
    ink = _page()
    head = _head(ink, 140, 121)
    alone = ink.copy()
    _draw(ink, "#", 100, 121)
    bare = rubbed_out(ink, find_accidentals(without_lines(ink, SPACE), SPACE))
    of_head = slice(head[1], head[3]), slice(127, head[2])
    assert (bare[of_head] == alone[of_head]).all()
    uprights = slice(88, 98), slice(100, 122)  # over the staff
    assert bare[uprights].mean() < ink[uprights].mean() / 5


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

    page = numpy.full((200, 200), 255, numpy.uint8)
    for y, row in enumerate(_FINGERING_2):
        page[90 + y, 90 : 90 + len(row)] = [0 if mark == "#" else 255 for mark in row]
    ink = 255 - page
    assert [sign.kind for sign in find_accidentals(without_lines(ink, 24), 24)] == [None]
