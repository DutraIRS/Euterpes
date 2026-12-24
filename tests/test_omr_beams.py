"""A page's beams are followed from stem to stem and written on the notes they join."""

from xml.etree import ElementTree

import cv2
import numpy
import pytest

from euterpes.omr_beams import (
    Stem,
    are_one,
    beamed_together,
    each_head,
    filled_heads,
    heads_told_apart,
    run_through,
    stem_of,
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
    found = beamed_together([(at, [head]) for at, head in enumerate(HEADS)], _page(beams), SPACE)
    assert [found.get(key) for key in range(4)] == places


def test_a_beam_beside_a_note_with_no_stem_seen_has_no_size():
    """It may have gone on to that note: two of three would pass for a pair."""
    ink = _page([(0, 2)])
    ink[78:119, COLUMNS[2] + 8 : COLUMNS[2] + 10] = False
    assert beamed_together([(at, [head]) for at, head in enumerate(HEADS)], ink, SPACE) == {}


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
        ([(60, 48), (78, 40)], [48, 40]),  # a second, side by side: the left one first
        ([(60, 40), (60, 56), (78, 64)], [40, 56, 64]),  # and one more over it, on its side
        ([(60, 40), (70, 56)], []),  # neither over each other nor side by side: no heads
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


def test_a_chord_whose_stem_goes_down_from_its_top_note_is_joined():
    """homr's first note of a chord is its lowest, and the stem starts at the highest."""
    ink = _page([]).astype(numpy.uint8)[::-1].copy()  # the stems down, on the left of the heads
    ink = numpy.ascontiguousarray(ink[:, ::-1])
    across = [399 - x for x in reversed(COLUMNS)]
    low = 199 - 126
    ink[122:130, across[0] - 10 : across[-1] - 8] = 1
    chords = []
    score = ElementTree.fromstring(
        "<score-partwise><part><measure>"
        + "<note><pitch/><type>eighth</type></note><note><chord/><pitch/><type>eighth</type></note>"
        * 4
        + "</measure></part></score-partwise>"
    )
    for x in across:
        cv2.ellipse(ink, (x, low - 32), (10, 7), -20, 0, 360, 1, -1)
        ink[low - 32 : low, x - 9 : x - 7] = 1
        chords += [(float(x), float(low)), (float(x), float(low - 32))]
    seen = list(zip(score.iter("note"), chords, strict=True))

    write_beams(score, ink > 0, seen, SPACE)

    assert _written(score)[::2] == ["begin", "continue", "continue", "end"]


def test_a_second_at_the_end_of_a_beam_is_joined():
    """Its two heads stand side by side, one on each side of the stem."""
    score, seen = _score()
    ink = _page([(0, 3)]).astype(numpy.uint8)
    cv2.ellipse(ink, (COLUMNS[3] + 19, 118), (10, 7), -20, 0, 360, 1, -1)

    write_beams(score, ink > 0, seen, SPACE)

    assert _written(score) == ["begin", "continue", "continue", "end"]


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


def test_the_hole_of_a_whole_note_of_few_pixels_fills_its_box_and_is_one():
    """A coarse scan made larger: its ring is drawn in squares four pixels wide."""
    ring = ["..####..", ".##..##.", "##....##", "##....##", ".##..##.", "..####.."]
    small = numpy.array([[each == "#" for each in row] for row in ring], numpy.uint8)
    small[2:4, 2:6] = 0
    small[1, 2:6] = small[4, 2:6] = (0, 0, 0, 0)
    small[0, 1:7] = small[5, 1:7] = 1
    small[1, 1] = small[1, 6] = small[4, 1] = small[4, 6] = 1
    small[1, 2] = small[4, 5] = 1
    ink = numpy.zeros((200, 300), numpy.uint8)
    ink[80:104, 100:132] = numpy.kron(small, numpy.ones((4, 4), numpy.uint8))
    (white,) = white_heads(ink > 0, 24.6, [])
    assert abs((white[0] + white[2]) / 2 - 116) <= 2


def _thick_ring(line: int):
    """A whole note of a coarse scan about a staff line, and a filled head with ink worn off."""
    ink = numpy.zeros((240, 300), numpy.uint8)
    for x in (80, 200):
        cv2.ellipse(ink, (x, 100), (17 if x == 80 else 13, 11), 0, 0, 360, 1, -1)
    cv2.ellipse(ink, (80, 100), (6, 7), 0, 0, 360, 0, -1)
    ink[100 - line // 2 : 100 + line - line // 2, 40:260] = 1
    ink[97:103, 197:203] = 0
    return ink > 0


@pytest.mark.parametrize("line", [2, 4, 6])
def test_a_ring_whose_hole_a_thick_staff_line_parts_is_no_filled_head(line):
    ink = _thick_ring(line)
    (black,), (white,) = heads_told_apart(ink, 20)
    assert abs((black[0] + black[2]) / 2 - 200) <= 2
    assert abs((white[0] + white[2]) / 2 - 80) <= 2


def test_a_hole_beside_a_filled_head_or_over_it_makes_that_no_ring():
    ink = numpy.zeros((240, 300), numpy.uint8)
    cv2.ellipse(ink, (80, 100), (13, 9), 0, 0, 360, 1, -1)
    ink[93:108, 86:102], ink[96:105, 90:98] = 1, 0
    cv2.ellipse(ink, (200, 100), (13, 9), 0, 0, 360, 1, -1)
    ink[84:94, 190:210], ink[86:92, 194:206] = 1, 0
    black, white = heads_told_apart(ink > 0, 20)
    assert (len(black), white) == (2, [])


def test_what_a_bar_line_close_after_a_filled_head_closes_off_makes_that_no_ring():
    """The staff lines over and under the head close it too: it is taller than a hole in a head."""
    ink = numpy.zeros((240, 300), numpy.uint8)
    for y in range(80, 161, 20):
        ink[y : y + 2] = 1
    cv2.ellipse(ink, (200, 111), (12, 9), -20, 0, 360, 1, -1)
    ink[60:160, 216:220] = 1
    black, white = heads_told_apart(ink > 0, 20)
    assert (len(black), white) == (1, [])


def test_what_two_bars_close_off_between_two_staff_lines_is_no_hole_of_a_head():
    """In a coarse scan its corners are round, and it is as tall as a staff space."""
    ink = numpy.zeros((240, 300), numpy.uint8)
    for y in range(80, 161, 20):
        ink[y - 1 : y + 2] = 1
    ink[80:160, 100:108] = ink[80:160, 114:122] = 1
    for y in range(80, 160, 20):
        for x in (108, 113):
            ink[y + 2 : y + 6, x] = ink[y + 14 : y + 19, x] = 1
    assert heads_told_apart(ink > 0, 20) == ([], [])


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


def _chord(*heads: tuple[int, int], stem: tuple[int, int, int] = (109, 60, 142)):
    """Heads at their middles and one stem: where it is across, its top and its bottom."""
    ink = numpy.zeros((260, 260), dtype=numpy.uint8)
    for x, y in heads:
        cv2.ellipse(ink, (x, y), (10, 7), -20, 0, 360, 1, -1)
    x, top, bottom = stem
    ink[top:bottom, x - 1 : x + 1] = 1
    return ink > 0, [(x - 10, y - 7, x + 10, y + 7) for x, y in heads]


def test_a_chords_stem_sticks_out_past_its_farthest_head():
    ink, heads = _chord((100, 142), (100, 126), (100, 110))
    stem = stem_of(ink, heads, SPACE)
    assert stem is not None
    assert (stem.up, stem.tip) == (True, pytest.approx(60, abs=1))


def test_a_line_that_goes_on_both_over_and_under_a_head_is_no_stem_of_it():
    ink, heads = _chord((100, 142), stem=(109, 40, 200))
    assert stem_of(ink, heads, SPACE) is None


def test_a_stem_goes_up_on_the_right_of_a_head_and_down_on_its_left():
    ink, heads = _chord((100, 142), stem=(91, 142, 200))
    stem = stem_of(ink, heads, SPACE)
    assert stem is not None
    assert not stem.up
    ink, heads = _chord((100, 142), stem=(91, 80, 142))
    assert stem_of(ink, heads, SPACE) is None  # another note's, beside it


def test_the_beam_over_a_chord_joins_it_to_the_next():
    ink = _page([(0, 3)]).astype(numpy.uint8)
    cv2.ellipse(ink, (COLUMNS[1], 110), (10, 7), -20, 0, 360, 1, -1)
    x = COLUMNS[1]
    chord = [HEADS[1], (x - 10, 103, x + 10, 117)]
    notes = [(0, [HEADS[0]]), (1, chord), (2, [HEADS[2]]), (3, [HEADS[3]])]
    assert beamed_together(notes, ink > 0, SPACE) == {at: (at, 4) for at in range(4)}


def _are_one(*heads: tuple[int, int], stem: tuple[int, int, int] = (109, 60, 142)) -> bool:
    """Whether heads drawn with that stem are found to be on one."""
    ink, boxes = _chord(*heads, stem=stem)
    return are_one(boxes, [stem_of(ink, [box], 20) for box in boxes], stem_of(ink, boxes, 20), 20)


def test_heads_beside_one_stem_are_one_chord():
    assert _are_one((100, 140), (100, 100))
    assert _are_one((100, 140), (100, 120), (100, 100))
    assert _are_one((100, 140), (120, 130))  # a step apart, on either side of it


def test_a_head_that_is_not_right_beside_the_stem_is_another_notes():
    assert not _are_one((100, 140), (88, 100))


def test_two_heads_at_one_height_are_not_one_chord():
    assert not _are_one((100, 140), (120, 140))


def test_a_head_with_a_stem_of_its_own_the_other_way_is_another_notes():
    ink, boxes = _chord((100, 140), (100, 100))
    together = stem_of(ink, boxes, 20)
    assert together is not None and together.up
    down = Stem(together.x, 200, up=False)
    aside = Stem(together.x + 4, together.tip, up=True)
    assert are_one(boxes, [together, None], together, 20)
    assert are_one(boxes, [together, Stem(together.x + 3, together.tip, up=True)], together, 20)
    assert not are_one(boxes, [together, down], together, 20)
    assert not are_one(boxes, [together, aside], together, 20)
    assert not are_one(boxes, [together, None], None, 20)


def test_a_head_with_a_stem_each_way_gives_the_one_that_is_asked_for():
    ink, heads = _chord((100, 142), stem=(109, 80, 142))
    ink[142:220, 90:92] = True
    ways = [stem_of(ink, heads, SPACE, up) for up in (None, True, False)]
    assert [stem is not None and stem.up for stem in ways] == [False, True, False]
    assert stem_of(_chord((100, 142))[0], heads, SPACE, False) is None


def test_a_note_whose_stem_is_told_is_under_the_beam_of_that_one():
    """Longer stems go down from the same heads, those of another voice's quarters."""
    ink = _page([(0, 3)])
    for x in COLUMNS:
        ink[126:199, x - 9 : x - 7] = True
    score, seen = _score()
    for note, _at in seen:
        ElementTree.SubElement(note, "stem").text = "up"
    write_beams(score, ink, seen, SPACE)
    assert _written(score) == ["begin", "continue", "continue", "end"]
