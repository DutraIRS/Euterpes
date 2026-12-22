"""A page's beams are followed from stem to stem and written on the notes they join."""

from xml.etree import ElementTree

import cv2
import numpy
import pytest

from euterpes.omr_beams import (
    beamed_together,
    each_head,
    filled_heads,
    run_through,
    white_heads,
    write_beams,
)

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


HEADS = [(x - 10, 119, x + 10, 133) for x in COLUMNS]


@pytest.mark.parametrize(
    ("beams", "places"),
    [
        ([(0, 3)], [(0, 4), (1, 4), (2, 4), (3, 4)]),
        ([(0, 2)], [(0, 3), (1, 3), (2, 3), None]),
        ([(0, 1), (2, 3)], [(0, 2), (1, 2), (0, 2), (1, 2)]),
        ([], [None] * 4),
    ],
)
def test_each_note_has_its_place_in_its_beam_and_the_beam_its_size(beams, places):
    found = beamed_together(list(enumerate(HEADS)), _page(beams), SPACE)
    assert [found.get(key) for key in range(4)] == places


def test_a_beam_beside_a_note_with_no_stem_seen_has_no_size():
    """It may have gone on to that note: two of three would pass for a pair."""
    ink = _page([(0, 2)])
    ink[78:119, COLUMNS[2] + 8 : COLUMNS[2] + 10] = False
    assert beamed_together(list(enumerate(HEADS)), ink, SPACE) == {}


def test_a_head_the_print_left_a_pale_spot_in_is_a_filled_one_and_a_white_one_is_not():
    ink = numpy.zeros((60, 160), dtype=numpy.uint8)
    for x in (30, 80, 130):
        cv2.ellipse(ink, (x, 30), (11, 8), -20, 0, 360, 1, -1)
    ink[28:32, 77:82] = 0  # worn
    cv2.ellipse(ink, (130, 30), (8, 4), -20, 0, 360, 0, -1)  # a half note's
    middles = [(left + right) / 2 for left, _top, right, _bottom in filled_heads(ink, SPACE)]
    assert middles == pytest.approx([30, 80], abs=3)


def test_a_note_does_not_take_the_head_its_neighbour_stands_on():
    """The first note's head is not seen: the others keep theirs, and their beam."""
    score, seen = _score()
    page = _page([(1, 3)])
    page[112:140, COLUMNS[0] - 12 : COLUMNS[0] + 7] = False
    page[60:126, COLUMNS[0] - 12 : COLUMNS[0] + 11] = False
    seen[0] = (seen[0][0], (COLUMNS[1] - 30.0, 126.0))

    write_beams(score, page, seen, SPACE)

    assert _written(score) == ["", "begin", "continue", "end"]


def test_the_touching_heads_of_a_chord_are_joined_by_the_chords_stem():
    score, seen = _score()
    ink = _page([(0, 3)]).astype(numpy.uint8)
    for x in COLUMNS[:2]:
        cv2.ellipse(ink, (x, 112), (10, 8), -20, 0, 360, 1, -1)
        cv2.ellipse(ink, (x, 119), (8, 6), 0, 0, 360, 1, -1)

    write_beams(score, ink > 0, seen, SPACE)

    assert len(filled_heads(ink > 0, SPACE)) == 2, "the chords' heads are no single ones"
    assert _written(score) == ["begin", "continue", "continue", "end"]


@pytest.mark.parametrize(
    ("heads", "middles"),
    [
        ([(60, 40), (60, 56)], [40, 56]),  # a third: the heads touch
        ([(60, 40), (60, 56), (60, 72)], [40, 56, 72]),
        ([(60, 40), (60, 64)], [40, 64]),  # a fourth: apart already
        ([(60, 40), (78, 48)], []),  # a second, side by side: which is which is not told
        ([(60, 40), (70, 56)], []),  # as wide as two: a cluster, or no heads at all
    ],
)
def test_the_touching_heads_of_a_chord_are_told_apart(heads, middles):
    ink = numpy.zeros((120, 160), dtype=numpy.uint8)
    for x, y in heads:
        cv2.ellipse(ink, (x, y), (10, 8), -20, 0, 360, 1, -1)
    if heads[1][1] - heads[0][1] == SPACE:  # printed, they run together
        ink[40 : heads[-1][1], 54:67] = 1
    found = [(top + bottom) / 2 for _left, top, _right, bottom in each_head(ink, SPACE)]
    assert found == pytest.approx(middles, abs=2)


def test_a_short_note_sharing_a_white_head_is_joined_by_the_beam_that_reaches_its_stem():
    score, seen = _score()
    ink = _page([(0, 3)]).astype(numpy.uint8)
    cv2.ellipse(ink, (COLUMNS[0], 126), (7, 4), -20, 0, 360, 0, -1)

    write_beams(score, ink > 0, seen, SPACE)

    assert len(filled_heads(ink > 0, SPACE)) == 3
    assert _written(score) == ["begin", "continue", "continue", "end"]


@pytest.mark.parametrize(
    ("rows", "run"),
    [
        ((4, 4), (3, 6)),  # through one row
        ((6, 6), None),  # it ends on the row before
        ((2, 2), None),  # it begins on the row after
        ((7, 12), (10, 15)),  # the longest of two
        ((0, 19), (10, 15)),
        ((19, 25), (19, 20)),  # to the picture's edge, and past it
        ((-4, 0), (0, 1)),
    ],
)
def test_the_run_of_ink_through_some_rows_is_the_longest_there(rows, run):
    column = numpy.zeros(20, "uint8")
    for first, end in ((0, 1), (3, 6), (10, 15), (19, 20)):
        column[first:end] = 255
    assert run_through(column, *rows) == run
    assert run_through(numpy.zeros(20, "uint8"), *rows) is None


@pytest.mark.parametrize("line", [0, 10])
def test_the_head_of_a_half_note_is_found_on_a_line_or_between_two(line):
    ink = numpy.zeros((240, 300), numpy.uint8)
    for y in range(80, 161, 20):
        ink[y - 1 : y + 1] = 1
    cv2.ellipse(ink, (60, 110), (12, 9), -20, 0, 360, 1, -1)
    cv2.ellipse(ink, (150, 100 + line), (13, 9), -20, 0, 360, 1, -1)
    cv2.ellipse(ink, (150, 100 + line), (9, 4), -30, 0, 360, 0, -1)
    ink[99:101] = 1  # the staff line goes on through the white of the head
    ink[40 : 100 + line, 161:163] = 1
    filled = each_head(ink > 0, 20)
    (white,) = white_heads(ink > 0, 20, filled)
    assert len(filled) == 1
    assert abs((white[0] + white[2]) / 2 - 150) <= 2
    assert abs((white[1] + white[3]) / 2 - 100 - line) <= 2


def test_a_bar_line_near_the_stem_of_a_half_note_hides_no_head():
    """The bar line, the stem and two staff lines close off a hole as large as a head's."""
    ink = numpy.zeros((240, 300), numpy.uint8)
    for y in range(80, 161, 20):
        ink[y - 1 : y + 1] = 1
    ink[80:160, 120:124] = 1
    cv2.ellipse(ink, (150, 100), (13, 9), -20, 0, 360, 1, -1)
    cv2.ellipse(ink, (150, 100), (9, 4), -30, 0, 360, 0, -1)
    ink[99:101] = 1
    ink[100:170, 137:139] = 1
    (white,) = white_heads(ink > 0, 20, [])
    assert abs((white[0] + white[2]) / 2 - 150) <= 2
