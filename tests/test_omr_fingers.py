"""The fingerings of a scanned page: digits given to the notes they stand at."""

import itertools
import math
from dataclasses import replace
from xml.etree import ElementTree

import cv2
import numpy
import pytest

from euterpes.omr_fingers import (
    apart,
    digit_boxes,
    digits,
    leans,
    off_graces,
    off_heads,
    off_rests,
    place_fingers,
    set_as_usual,
    without_look_alikes,
    without_staff_lines,
    without_the_pages_number,
    write_fingerings,
    write_triplets,
)
from euterpes.omr_words import Line, Staff

STAFF = Staff(100, 300, 1400, 340)  # 10 pixels a space
LOWER = Staff(100, 500, 1400, 540)


def _digit(page, x, y, text="3"):
    cv2.putText(page, text, (x, y + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55, 0, 2)


def _head(page, x, y, stem):
    """A note's head, its stem up from its right side or down from its left."""
    cv2.ellipse(page, (x, y), (6, 5), -20, 0, 360, 0, -1)
    cv2.line(page, (x + 5 * stem, y), (x + 5 * stem, y - 35 * stem), 0, 2)


_MARKS = {
    "digit": _digit,
    "one": lambda page, x, y: _digit(page, x, y, "1"),  # a solid stroke with a flag
    "broken": lambda page, x, y: (  # a digit whose hairline faded: its two bowls apart
        _digit(page, x, y),
        cv2.line(page, (x - 2, y), (x + 14, y), 255, 1),
    ),
    "block": lambda page, x, y: cv2.rectangle(page, (x, y - 8), (x + 12, y + 8), 0, -1),
    "stem": lambda page, x, y: cv2.line(page, (x, y - 8), (x, y + 8), 0, 2),  # a hairline
    "beam": lambda page, x, y: cv2.rectangle(page, (x - 30, y + 8), (x + 30, y + 13), 0, -1),
    "bare head": lambda page, x, y: cv2.ellipse(page, (x, y), (6, 5), -20, 0, 360, 0, -1),
    "head": lambda page, x, y: _head(page, x, y, 1),
    "head down": lambda page, x, y: _head(page, x, y, -1),
    "beamed": lambda page, x, y: (  # a head, a short stem down from it to a beam
        cv2.ellipse(page, (x, y), (6, 5), -20, 0, 360, 0, -1),
        cv2.line(page, (x - 5, y), (x - 5, y + 18), 0, 2),
        cv2.rectangle(page, (x - 25, y + 18), (x + 15, y + 23), 0, -1),
    ),
    "hollow": lambda page, x, y: (  # a half note: a hollow head, its stem up
        cv2.ellipse(page, (x, y), (9, 6), -25, 0, 360, 0, 2),
        cv2.line(page, (x + 8, y), (x + 8, y - 35), 0, 2),
    ),
    "whole": lambda page, x, y: cv2.ellipse(page, (x, y), (9, 6), -25, 0, 360, 0, 2),
    "slur": lambda page, x, y: cv2.line(page, (x - 7, y + 8), (x + 7, y - 8), 0, 2),  # a piece
    "italic": lambda page, x, y: cv2.line(page, (x - 2, y + 8), (x + 2, y - 8), 0, 3),  # a 1
    "wedge": lambda page, x, y: cv2.fillPoly(  # a staccatissimo: a point down from a wide top
        page, [numpy.array([(x - 4, y - 8), (x + 4, y - 8), (x, y + 9)])], 0
    ),
    "wedge up": lambda page, x, y: cv2.fillPoly(  # one under its note
        page, [numpy.array([(x - 4, y + 8), (x + 4, y + 8), (x, y - 9)])], 0
    ),
    "footed": lambda page, x, y: (  # a 1 with nothing but a wide foot to its stroke
        cv2.rectangle(page, (x - 1, y - 8), (x + 1, y + 8), 0, -1),
        cv2.rectangle(page, (x - 3, y + 6), (x + 4, y + 8), 0, -1),
    ),
}
"""What a mark of each kind draws: a beam's end is a block, a beam touches a digit's foot."""


def _page(*marks):
    """A white page with a staff and, drawn black, ``(kind, x, y)`` marks the size of a digit."""
    page = numpy.full((700, 1500), 255, "uint8")
    for y in range(300, 341, 10):
        cv2.line(page, (100, y), (1400, y), 0, 1)
    for kind, x, y in marks:
        _MARKS[kind](page, x, y)
    return page


def _centres(boxes):
    return [
        ((left + right) // 20, round((top + bottom) / 2, -1)) for left, top, right, bottom in boxes
    ]


def test_ink_the_size_of_a_digit_near_a_staff_is_a_digit_box():
    page = _page(("digit", 300, 280), ("digit", 400, 360), ("block", 500, 280), ("stem", 600, 280))
    boxes = digit_boxes(page, [STAFF], 10.0, [])
    assert _centres(boxes) == [(30, 280), (40, 360)]
    (_l, top, _r, bottom) = boxes[0]
    assert 9 <= bottom - top <= 22  # between 0.9 and 2.2 spaces tall


def test_a_digit_on_the_staff_lines_or_touching_a_beam_or_broken_in_two_is_found_whole():
    page = _page(("digit", 300, 320), ("digit", 400, 280), ("beam", 400, 280), ("broken", 500, 360))
    boxes = digit_boxes(page, [STAFF], 10.0, [])
    assert _centres(boxes) == [(40, 280), (30, 320), (50, 360)]
    assert all(9 <= bottom - top <= 22 for _l, top, _r, bottom in boxes)


def test_a_digit_standing_on_a_staff_line_keeps_its_foot_when_the_lines_are_rubbed_out():
    page = _page(("digit", 300, 292), ("digit", 400, 332))  # feet on the top and bottom lines
    for y in range(300, 341, 10):
        cv2.line(page, (100, y), (1400, y), 0, 3)  # lines thicker than the first drawing
    lines = [[(100.0, float(y)), (1400.0, float(y))] for y in range(300, 341, 10)]
    boxes = digit_boxes(page, [STAFF], 10.0, [], lines)
    assert [x for x, _y in _centres(boxes)] == [30, 40]
    assert boxes[0][3] >= 301 and boxes[1][3] >= 341, "each box reaches over its line"


def test_a_digit_across_the_staff_lines_stays_whole_when_the_lines_are_rubbed_out():
    page = _page(("digit", 300, 312), ("digit", 400, 326))  # over the lines, not on one
    for y in range(300, 341, 10):
        cv2.line(page, (100, y), (1400, y), 0, 3)
    lines = [[(100.0, float(y)), (1400.0, float(y))] for y in range(300, 341, 10)]
    boxes = digit_boxes(page, [STAFF], 10.0, [], lines)
    assert [x for x, _y in _centres(boxes)] == [30, 40]
    middles = [(top + bottom) / 2 for _l, top, _r, bottom in boxes]
    assert all(
        abs(middle - wanted) <= 3 for middle, wanted in zip(middles, (314, 328), strict=True)
    )
    assert all(12 <= bottom - top <= 18 for _l, top, _r, bottom in boxes), "the digit's height"


def test_a_staff_line_traced_a_pixel_or_two_off_its_ink_is_still_rubbed_out():
    page = _page(("digit", 300, 312), ("digit", 400, 314), ("digit", 500, 292))
    for y in range(300, 341, 10):
        cv2.line(page, (100, y), (1400, y), 0, 2)
    lines = [[(100.0, float(y - 2)), (1400.0, float(y - 2))] for y in range(300, 341, 10)]
    boxes = digit_boxes(page, [STAFF], 10.0, [], lines)
    assert [x for x, _y in _centres(boxes)] == [50, 30, 40]
    assert all(12 <= bottom - top <= 20 for _l, top, _r, bottom in boxes), "the digit's height"
    assert all(right - left <= 14 for left, _t, right, _b in boxes), "no line stuck to a digit"


def test_a_page_without_its_staff_lines_keeps_what_crosses_them_whole():
    page = _page(("one", 300, 315), ("head", 500, 320))
    lines = [[(100.0, float(y)), (1400.0, float(y))] for y in range(300, 341, 10)]
    clean = without_staff_lines(page, lines, 10.0)
    alone = numpy.full(page.shape, 255, "uint8")
    _MARKS["one"](alone, 300, 315)
    _MARKS["head"](alone, 500, 320)
    assert (page[300, 200], clean[300, 200]) == (0, 255), "the line is white where it was alone"
    assert (clean[alone == 0] == 0).all(), "the 1 across two lines and the head, whole"
    assert (page == _page(("one", 300, 315), ("head", 500, 320))).all(), "the page, as it was"


def test_a_thin_stroke_leaning_over_is_a_slurs_piece_and_no_digit_box():
    page = _page(("slur", 300, 280), ("italic", 400, 280), ("one", 500, 280), ("slur", 600, 320))
    lines = [[(100.0, float(y)), (1400.0, float(y))] for y in range(300, 341, 10)]
    boxes = digit_boxes(page, [STAFF], 10.0, [], lines)
    assert [x for x, _y in _centres(boxes)] == [40, 50], "the italic 1 and the upright one"


def test_a_solid_piece_tapering_to_a_point_is_a_staccatissimo_and_no_digit_box():
    page = _page(("wedge", 300, 280), ("one", 400, 280), ("wedge", 500, 320), ("italic", 600, 320))
    boxes = digit_boxes(page, [STAFF], 10.0, [], [])
    assert [x for x, _y in _centres(boxes)] == [40, 60], "the 1 and the italic 1"


def test_a_staccatissimo_under_its_note_points_up_and_is_no_digit_box_either():
    page = _page(("wedge up", 300, 370), ("one", 400, 370), ("footed", 500, 370))
    boxes = digit_boxes(page, [STAFF], 10.0, [], [])
    assert sorted(x for x, _y in _centres(boxes)) == [40, 50], "a 1, and one with a wide foot"


def test_a_wedge_is_known_for_one_after_it_was_read_as_well():
    """A staff line parts it on the page; with the lines rubbed out it is whole."""
    page = _page(("wedge", 300, 280), ("one", 400, 280))
    wedge, one = Line("1", 294, 271, 306, 290, 0.95), Line("1", 392, 273, 408, 290, 0.95)
    assert without_look_alikes([wedge, one], page) == [one]


def test_ink_touching_a_stem_is_a_notes_head_or_flag_and_no_digit_box():
    page = _page(("digit", 300, 280), ("head", 400, 280), ("head", 500, 320), ("digit", 600, 320))
    lines = [[(100.0, float(y)), (1400.0, float(y))] for y in range(300, 341, 10)]
    boxes = digit_boxes(page, [STAFF], 10.0, [], lines)
    assert [x for x, _y in _centres(boxes)] == [30, 60], "the head on the staff too"


def test_a_digit_at_the_tip_of_a_stem_is_no_part_of_its_note():
    """Over a stem that points up, a digit touches the tip; a flag hangs along the stem, at its
    right. A digit over the head may touch the stem from the left; a piece of a head does too."""
    page = _page(("digit", 300, 262), ("digit", 512, 285), ("digit", 700, 285), ("digit", 900, 268))
    for x, y in ((312, 330), (512, 330), (712, 330), (912, 284)):
        cv2.line(page, (x, y - 62), (x, y), 0, 2)
        cv2.ellipse(page, (x - 6, y), (6, 5), -20, 0, 360, 0, -1)
    boxes = digit_boxes(page, [STAFF], 10.0, [])
    assert [x for x, _y in _centres(boxes)] == [30, 70]


def test_two_digits_printed_against_each_other_are_found_in_one_box():
    page = _page(("digit", 300, 280), ("digit", 311, 280))
    cv2.putText(page, "mf", (500, 288), cv2.FONT_HERSHEY_SIMPLEX, 0.45, 0, 2)
    ((left, _top, right, _bottom),) = digit_boxes(page, [STAFF], 10.0, [])
    assert (left, right) == pytest.approx((301, 322), abs=2)


SMALL_3 = """
...######...
..###..###..
..##...####.
..###...###.
..##....###.
.......###..
....#####...
......###...
.......####.
..##....###.
.####...###.
..##...####.
..##...####.
...#######..
"""


def test_a_small_digits_narrow_gaps_make_it_no_block():
    """Its pieces are joined across gaps as wide as those between its strokes."""
    page = _page()
    ink = numpy.array([list(row) for row in SMALL_3.split()]) == "#"
    page[270 : 270 + ink.shape[0], 500 : 500 + ink.shape[1]][ink] = 0
    cv2.rectangle(page, (700, 270), (709, 283), 0, -1)
    staff = Staff(100, 300, 1400, 352)
    assert _centres(digit_boxes(page, [staff], 12.9, [])) == [(50, 280)]


@pytest.mark.parametrize("under", [280, 281])  # one row of white between them, and two
def test_a_digit_close_over_a_slur_is_not_joined_to_it(under):
    page = _page(("digit", 300, 240), ("digit", 700, 240))
    cv2.ellipse(page, (372, under), (90, 40), 0, 185, 355, 0, 2)
    boxes = digit_boxes(page, [STAFF], 10.0, [])
    assert [x for x, _y in _centres(boxes)] == [30, 70]


def test_a_digit_standing_on_a_notes_head_is_found_apart_from_the_head():
    page = _page(
        ("digit", 300, 270),
        ("head down", 302, 286),  # touching the digit's foot
        ("one", 500, 270),
        ("head down", 502, 286),  # the 1 runs down the page with the head and its stem
    )
    lines = [[(100.0, float(y)), (1400.0, float(y))] for y in range(300, 341, 10)]
    boxes = digit_boxes(page, [STAFF], 10.0, [], lines)
    assert [x for x, _y in _centres(boxes)] == [30, 50]
    assert all(bottom <= 284 for _l, _t, _r, bottom in boxes), "the head is no part of the box"


def test_the_piece_of_a_chords_stem_between_its_heads_is_no_one():
    page = _page(("head", 300, 280), ("head", 300, 260), ("digit", 500, 280))  # a chord
    cv2.line(page, (305, 280), (305, 260), 0, 2)  # the stem through both heads
    assert [x for x, _y in _centres(digit_boxes(page, [STAFF], 10.0, []))] == [50]
    # A chord in a third, its stem ending at its heads with no room to run on past them.
    page = _page(("bare head", 300, 280), ("bare head", 300, 260), ("digit", 500, 280))
    cv2.line(page, (305, 282), (305, 258), 0, 2)
    assert [x for x, _y in _centres(digit_boxes(page, [STAFF], 10.0, []))] == [50]


def test_the_stem_from_a_head_to_a_beam_is_no_one():
    page = _page(("beamed", 300, 280), ("one", 500, 270), ("beamed", 502, 286), ("digit", 700, 280))
    boxes = digit_boxes(page, [STAFF], 10.0, [])
    assert [x for x, _y in _centres(boxes)] == [50, 70], "the 1 standing on a beamed head too"
    assert boxes[0][3] <= 284, "the head is no part of the 1's box"


def test_a_hollow_head_is_no_pair_of_crescents():
    page = _page(("hollow", 300, 320), ("whole", 400, 325), ("digit", 500, 280))
    boxes = digit_boxes(page, [STAFF], 10.0, [])
    assert _centres(boxes) == [(50, 280)]


def test_a_one_is_a_solid_stroke_and_a_beams_end_a_solid_block():
    page = _page(("one", 300, 280), ("block", 500, 280))
    assert [x for x, _y in _centres(digit_boxes(page, [STAFF], 10.0, []))] == [30]


def _thin_line(page, *points):
    """A line two pixels thick, as a bracket's or a slur's, through points."""
    for (left, first), (right, last) in itertools.pairwise(points):
        for x in range(left, right + 1):
            y = first + round((last - first) * (x - left) / (right - left))
            page[y : y + 2, x] = 0


@pytest.mark.parametrize(
    ("text", "over"),
    [
        *itertools.product("2345", (-6, -3, 0)),
        ("5", 3),  # with the line it is nearly as full as a block
        ("6", 3),
    ],
)
def test_a_digit_that_a_thin_line_runs_through_is_found_by_itself(text, over):
    """As where a fingering is printed on a tuplet's bracket or a slur, sloping or not."""
    alone = _page()
    _digit(alone, 500, 270, text)
    box = digit_boxes(alone, [STAFF], 10.0, [])
    page = alone.copy()
    _thin_line(page, (440, 275 + over), (580, 261 + over))
    (found,) = digit_boxes(page, [STAFF], 10.0, [])
    assert found == pytest.approx(box[0], abs=2)
    clean = without_staff_lines(page, [], 10.0)
    assert (clean[:, 440:480] == 255).all(), "the digit is read without the line"


def test_a_digit_close_to_the_hook_of_a_bracket_is_found_by_itself():
    """The piece of the line between the two is no longer than the digit is wide."""
    page = _page(("one", 500, 270))
    (box,) = digit_boxes(page, [STAFF], 10.0, [])
    hook = int(box[0]) - 8
    _thin_line(page, (hook, 268), (580, 271))
    page[268:280, hook - 1 : hook + 1] = 0
    assert digit_boxes(page, [STAFF], 10.0, []) == [pytest.approx(box, abs=2)]


def test_a_digit_that_a_slur_ends_at_is_found_by_itself():
    page = _page(("digit", 500, 270))
    (box,) = digit_boxes(page, [STAFF], 10.0, [])
    right = int(box[2])
    _thin_line(page, (right - 1, 272), (right + 60, 255))
    assert digit_boxes(page, [STAFF], 10.0, []) == [pytest.approx(box, abs=2)]


@pytest.mark.parametrize("end", [440, 580])
@pytest.mark.parametrize("way", [-14, 14])
def test_the_hook_of_a_bracket_is_no_digit_but_a_1_that_touches_it_is_one(end, way):
    page = _page()
    _thin_line(page, (440, 265), (580, 265))
    first, last = sorted((265, 265 + way))
    page[first:last, end - 1 : end + 1] = 0
    page[first + 1, end - 2 : end + 2] = 0  # a hook as a scan has it: not quite even
    assert digit_boxes(page, [STAFF], 10.0, []) == []
    page[first:last, end - 2 : end + 2] = 0  # a stroke twice as thick
    assert len(digit_boxes(page, [STAFF], 10.0, [])) == 1


def test_a_thin_1_that_a_line_runs_through_is_no_hook():
    page = _page()
    _thin_line(page, (440, 270), (580, 270))
    page[262:278, 499:501] = 0
    page[263, 496:501] = 0
    assert len(digit_boxes(page, [STAFF], 10.0, [])) == 1


def test_ink_far_from_a_staff_or_in_a_line_of_words_is_no_digit_box():
    page = _page(("digit", 400, 150), ("digit", 500, 280), ("digit", 600, 280), ("digit", 700, 280))
    upright = Line("3rd", 480, 265, 560, 295, 0.9)
    slanted = Line("3rd", 560, 240, 720, 300, 0.9, ((580, 240), (720, 270), (700, 300), (560, 270)))
    assert _centres(digit_boxes(page, [STAFF], 10.0, [upright, slanted])) == [(60, 280)]


@pytest.mark.parametrize(
    "said, found", [("4小25", True), ("5bb", True), ("5 ab", False), ("b1", False), ("小", False)]
)
def test_a_digit_read_with_a_sign_or_the_flats_after_it_is_in_no_line_of_words(said, found):
    """The reader takes a mordent for a character of a far script."""
    line = Line(said, 480, 265, 560, 295, 0.9)
    boxes = digit_boxes(_page(("digit", 500, 280)), [STAFF], 10.0, [line])
    assert bool(boxes) == found


@pytest.mark.parametrize(
    "text, y, width, read",
    [
        ("45", 280, 22, [("4", 500, 511), ("5", 511, 522)]),
        ("4", 280, 22, [("4", 500, 522)]),
        ("29", 280, 13, [("29", 500, 513)]),  # one box of a number's, its neighbour half in it
        ("11", 320, 22, [("11", 500, 522)]),  # the strokes that repeat a beat, in a staff
    ],
)
def test_a_finger_printed_against_a_tuplets_figure_is_read_apart_from_it(text, y, width, read):
    each = width / len(text)
    places = tuple((500 + k * each, 500 + (k + 1) * each) for k in range(len(text)))
    line, page = Line(text, 500, y - 10, 500 + width, y + 10, 0.95, places=places), _page()
    assert [(one.text, one.left, one.right) for one in apart([line], page, [STAFF])] == read
    at_its_clef = Staff(490, 300, 1400, 340)
    assert apart([line], page, [at_its_clef]) == [line], "a bar's number"


@pytest.mark.parametrize("lean", [(0.0, 0.06), (0.06, 0.0)])
def test_of_two_digits_printed_against_each_other_the_figure_is_the_one_that_leans(lean):
    page = numpy.full((300, 900), 255, numpy.uint8)
    first, second = (
        _set(page, x, "3", 5, (14, 24), slant) for x, slant in zip((400, 419), lean, strict=True)
    )
    places = ((400.0, 417.0), (417.0, 438.0))
    both = replace(first, text="33", right=second.right, places=places)
    parts = apart([both], page, [STAFF])
    assert [math.isinf(each) for each in leans(parts, page)] == [slant > 0 for slant in lean]
    for pair in (parts, [replace(each, text="2") for each in parts]):
        fingers = without_look_alikes(pair, page, [STAFF])
        assert [each.left < 410 for each in fingers] == [lean[0] == 0]


def digit(text, x, y, score=0.95):
    """A digit 12 pixels wide and 18 tall, centred at (x, y)."""
    return Line(text, x - 6, y - 9, x + 6, y + 9, score)


def test_only_one_digit_from_0_to_5_read_with_confidence_is_a_digit():
    lines = [
        digit("3", 200, 280),
        digit("7", 300, 280),
        digit("12", 400, 280),
        digit("5", 500, 280, score=0.6),  # a stem's foot, taken for a digit
        Line("dolce", 600, 270, 680, 290, 0.9),
        digit(" 1 ", 700, 280),
        digit("(1)", 800, 280),  # a footnote's mark, read as words
        digit("1", 900, 280),  # or as the digit, with its parentheses read beside it
        Line("(", 890, 272, 894, 290, 0.9),
        Line(")", 907, 272, 911, 290, 0.9),
        digit("1", 1000, 280),  # or over it, where the digit's box took one in
        Line("(1", 990, 271, 1006, 289, 0.7),
        digit("5", 1100, 280),  # a parenthesis a line down is another row's
        Line(")", 1107, 300, 1111, 318, 0.9),
    ]
    assert [line.text for line in digits(lines)] == ["3", " 1 ", "5"]


def test_a_digit_with_a_notes_middle_in_it_is_still_that_notes_fingering():
    # a fingering stands close over its head, and homr reads the note's middle a little off:
    # inside the digit's box, or just under it
    assert place_fingers([digit("4", 300, 280)], [STAFF], [(300, 284)]) == [
        (digit("4", 300, 280), 0, True)
    ]
    assert place_fingers([digit("2", 300, 280)], [STAFF], [(300, 292)]) == [
        (digit("2", 300, 280), 0, True)
    ]


def test_a_digit_goes_to_the_note_in_its_column_nearest_it():
    notes = [(200, 320), (250, 310), (300, 330)]
    placed = place_fingers([digit("2", 252, 280), digit("1", 300, 370)], [STAFF], notes)
    assert placed == [(digit("2", 252, 280), 1, True), (digit("1", 300, 370), 2, False)]


def test_a_digit_over_the_staff_reaches_a_note_far_under_it():
    """The staff is 40 tall: the note hangs five ledger lines under it, its stem goes up."""
    far_under, too_far = (250, 390), (350, 440)
    digits_over = [digit("2", 250, 285), digit("1", 350, 285)]
    assert place_fingers(digits_over, [STAFF], [far_under, too_far]) == [(digits_over[0], 0, True)]
    inside = digit("2", 250, 310)  # one that stands in the staff has none between it and the note
    assert place_fingers([inside], [STAFF], [(250, 415)]) == []


def test_a_digit_goes_to_the_note_it_stands_over_before_a_nearer_note_beside_it():
    notes = [(196, 320), (212, 290)]  # the second is nearer, but the digit is over the first
    assert place_fingers([digit("3", 200, 270)], [STAFF], notes) == [
        (digit("3", 200, 270), 0, True)
    ]
    chord = [(200, 320), (203, 300)]  # in one column, the digit goes to the nearest head
    assert place_fingers([digit("3", 202, 270)], [STAFF], chord) == [
        (digit("3", 202, 270), 1, True)
    ]


def test_the_digits_of_a_row_each_get_their_own_note_in_order():
    notes = [(200, 320), (212, 310), (224, 300), (236, 290)]  # a run of close notes
    row = [digit("1", 206, 270), digit("2", 218, 270), digit("3", 231, 270), digit("4", 241, 270)]
    placed = place_fingers(row, [STAFF], notes)
    assert [(line.text, index) for line, index, _above in placed] == [
        ("1", 0),
        ("2", 1),
        ("3", 2),
        ("4", 3),
    ], "nearest alone would give the 2 and the 3 one note"


def _given(found, staves, notes, chords):
    placed = place_fingers(found, staves, notes, chords)
    return sorted((index, line.text) for line, index, _above in placed)


def test_the_digits_one_on_the_other_over_a_chord_are_its_notes():
    notes = [(200, 320), (200, 310), (240, 310), (240, 300)]  # two thirds, over them 4/2 and 5/3
    found = [digit("4", 204, 250), digit("2", 204, 272), digit("5", 244, 240), digit("3", 244, 262)]
    assert _given(found, [STAFF], notes, [1, 1, 2, 2]) == [(0, "2"), (1, "4"), (2, "3"), (3, "5")]


def test_a_stack_is_no_step_in_the_row_beside_it():
    """The lower digit of a stack over a rising beam is level with the upper one of the last."""
    notes = [(200, 330), (200, 320), (228, 320), (228, 310), (256, 310), (256, 300)]
    found = [digit("3", 208, 262), digit("1", 208, 284)]
    found += [digit("2", 236, 262)]  # the 4 over it was not read
    found += [digit("5", 264, 222), digit("3", 264, 244)]
    given = _given(found, [STAFF], notes, [1, 1, 2, 2, 3, 3])
    assert [text for index, text in given if index < 2] == ["1", "3"]
    assert [text for index, text in given if index in (2, 3)] == ["2"]
    assert [text for index, text in given if index > 3] == ["3", "5"]


def test_a_stack_under_a_chord_is_its_lowest_notes():
    notes = [(200, 300), (200, 310), (200, 320)]
    found = [digit("2", 200, 350), digit("4", 200, 372)]
    assert _given(found, [STAFF], notes, [1, 1, 1]) == [(1, "2"), (2, "4")]


CHORD = [(200, 332), (200, 320), (200, 308)]


@pytest.mark.parametrize(
    ("found", "given"),
    [
        ([("5", 306), ("3", 320), ("1", 336)], [(0, "1"), (1, "3"), (2, "5")]),
        ([("5", 306), ("1", 336)], [(0, "1"), (2, "5")]),  # the 3 was not read
        ([("3", 322), ("1", 336)], [(0, "1"), (1, "3")]),
        ([("1", 336)], []),  # alone, it may be a sign beside the head
        ([("5", 294), ("1", 346)], []),  # level with no head
        ([("5", 302), ("4", 312), ("2", 324), ("1", 336)], []),  # more than the chord has notes
    ],
)
def test_digits_before_a_chord_are_each_their_own_notes(found, given):
    lines = [digit(text, 175, y) for text, y in found]
    assert _given(lines, [STAFF], CHORD, [1, 1, 1]) == given


@pytest.mark.parametrize("before", [25, 12])
def test_digits_between_two_chords_are_once_each_the_next_ones(before):
    notes = [(140, y) for _x, y in CHORD] + CHORD
    lines = [digit("5", 200 - before, 306), digit("1", 200 - before, 336)]
    assert _given(lines, [STAFF], notes, [1, 1, 1, 2, 2, 2]) == [(3, "1"), (5, "5")]


def test_digits_far_before_a_chord_or_before_a_note_alone_are_not_the_chords():
    lines = [digit("3", 160, 310), digit("1", 160, 330)]
    assert _given(lines, [STAFF], CHORD, [1, 1, 1]) == []
    assert _given(lines, [STAFF], [(190, 320), *CHORD], [1, 2, 2, 2]) == []


def test_two_digits_over_a_note_alone_are_no_stack():
    found = [digit("4", 200, 250), digit("2", 200, 272)]
    assert _given(found, [STAFF], [(200, 320), (240, 320)], [1, 2]) == [(0, "2"), (0, "4")]


def test_the_touching_heads_of_a_chord_are_no_3():
    notes = [(200, 325), (200, 315)]
    assert _given([digit("3", 200, 320)], [STAFF], notes, [1, 1]) == []
    assert _given([digit("3", 200, 290)], [STAFF], notes, [1, 1]) == [(1, "3")]


def test_a_row_of_digits_vouches_for_one_read_with_less_confidence():
    sure = digit("3", 200, 280)
    assert digits([sure, digit("1", 250, 282, score=0.6)]) == [
        sure,
        digit("1", 250, 282, score=0.6),
    ]
    assert digits([sure, digit("1", 250, 310, score=0.6)]) == [
        sure,
        digit("1", 250, 310, score=0.6),
    ], "one over a higher note too"
    assert digits([sure, digit("1", 250, 340, score=0.6)]) == [sure], "not one a staff lower"
    assert digits([sure, digit("1", 1300, 282, score=0.6)]) == [sure], "nor one a line away"
    assert digits([sure, digit("1", 250, 282, score=0.4)]) == [sure], "nor a wild guess"
    assert digits([digit("1", 250, 282, score=0.6)]) == [], "nor one with no row to vouch"


def test_a_digit_in_no_notes_column_is_not_a_fingering():
    notes = [(200, 320), (300, 320)]
    assert place_fingers([digit("3", 250, 280)], [STAFF], notes) == []  # between the notes


def test_a_bar_number_left_of_the_first_note_is_not_a_fingering():
    notes = [(115, 320), (200, 320)]
    assert place_fingers([digit("5", 112, 280)], [STAFF], notes) == []


def test_a_digit_far_from_every_staff_is_not_a_fingering():
    notes = [(200, 320)]
    assert place_fingers([digit("3", 200, 150)], [STAFF], notes) == []  # a page number


def test_a_digit_over_a_beam_reaches_its_head_on_either_staff():
    notes = [(200, 520)]  # a lower-staff note whose stem and beam rise towards the upper staff
    placed = place_fingers([digit("1", 200, 450)], [STAFF, LOWER], notes)
    assert placed == [(digit("1", 200, 450), 0, True)]


def test_a_digit_too_far_from_any_note_is_dropped():
    notes = [(200, 520)]
    assert place_fingers([digit("1", 200, 400)], [STAFF, LOWER], notes) == []


def _note(xml: str) -> ElementTree.Element:
    return ElementTree.fromstring(f"<note>{xml}</note>")


def test_fingerings_are_written_as_the_notes_technical_notation():
    plain = _note("<pitch><step>C</step><octave>4</octave></pitch><duration>1</duration>")
    slurred = _note("<pitch/><notations><slur type='start'/></notations><lyric/>")
    write_fingerings([(plain, "5", True), (slurred, "1", False)], ElementTree.Element("score"))
    assert plain.find("notations/technical/fingering").text == "5"
    assert plain.find("notations/technical/fingering").get("placement") == "above"
    assert [child.tag for child in slurred] == ["pitch", "notations", "lyric"]
    assert slurred.find("notations/slur") is not None
    assert slurred.find("notations/technical/fingering").get("placement") == "below"


def test_a_staccatissimo_homr_read_where_a_1_stands_was_the_digit():
    wedged = _note(
        "<pitch/><notations><articulations><staccatissimo/><accent/></articulations>"
        "<ornaments><trill-mark/></ornaments></notations>"
    )
    dotted = _note("<pitch/><notations><articulations><staccatissimo/></articulations></notations>")
    write_fingerings([(wedged, "1", True), (dotted, "5", False)], ElementTree.Element("score"))
    assert [a.tag for a in wedged.find("notations/articulations")] == ["accent"]
    assert len(wedged.find("notations/ornaments")) == 0, "a bold 1 is no tr"
    assert dotted.find("notations/articulations/staccatissimo") is not None, "a 5 is no wedge"
    assert wedged.find("notations/technical/fingering").text == "1"


def test_as_many_triplets_as_a_bar_has_are_written():
    """Eight of them, one after the other, in a bar that is still short of its length."""
    plain = "<note><pitch/><duration>3</duration><type>32nd</type></note>"
    score = ElementTree.fromstring(
        "<score><part><measure><attributes><divisions>24</divisions>"
        "<time><beats>4</beats><beat-type>4</beat-type></time></attributes>"
        f"{plain * 24}</measure></part></score>"
    )
    notes = list(score.iter("note"))
    write_triplets(notes[1::3], score)
    assert [note.findtext("duration") for note in notes] == ["2"] * 24
    begun = [each.get("number") for each in score.iter("tuplet") if each.get("type") == "start"]
    assert len(begun) == len(set(begun)) == 8


def test_a_tuplets_figure_is_not_its_notes_fingering():
    triplet = _note(
        "<pitch/><time-modification><actual-notes>3</actual-notes>"
        "<normal-notes>2</normal-notes></time-modification>"
    )
    write_fingerings([(triplet, "3", True), (triplet, "2", True)], ElementTree.Element("score"))
    assert [f.text for f in triplet.iter("fingering")] == ["2"]


def test_a_3_at_the_first_or_last_note_of_a_triplet_is_a_fingering():
    """Repeated notes are fingered 3 2 1; the triplet's own figure stands over the middle one."""
    ends = ('<tuplet type="start"/>', "", '<tuplet type="stop"/>')
    notes = [
        _note(
            "<pitch/><time-modification><actual-notes>3</actual-notes>"
            "<normal-notes>2</normal-notes></time-modification>"
            f"<notations>{end}</notations>"
        )
        for end in ends
    ]
    score = ElementTree.Element("score")
    ElementTree.SubElement(ElementTree.SubElement(score, "part"), "measure").extend(notes)
    write_fingerings([(note, "3", True) for note in notes], score)
    assert [[f.text for f in note.iter("fingering")] for note in notes] == [["3"], [], ["3"]]


def test_every_note_of_a_triplets_first_and_last_chords_is_at_its_edge():
    triple = (
        "<time-modification><actual-notes>3</actual-notes><normal-notes>2</normal-notes>"
        "</time-modification>"
    )
    notes = []
    for end in ('<tuplet type="start"/>', "", '<tuplet type="stop"/>'):
        notes.append(_note(f"<pitch/>{triple}<notations>{end}</notations>"))
        notes += [_note(f"<chord/><pitch/>{triple}") for _ in range(2)]
    score = ElementTree.Element("score")
    ElementTree.SubElement(ElementTree.SubElement(score, "part"), "measure").extend(notes)
    write_fingerings([(note, "3", True) for note in notes], score)
    fingered = [[f.text for f in note.iter("fingering")] for note in notes]
    assert fingered == [["3"]] * 3 + [[]] * 3 + [["3"]] * 3


def _glyph(page, x, lean=0.0, size=(8, 30)):
    """A bar of ink at ``x``, leaning ``lean`` columns a row, and the line read around it."""
    width, height = size
    for row in range(height):
        left = x + round(lean * (height - 1 - row))
        page[100 + row, left : left + width] = 0
    return x - 2.0, 98.0, x + width + round(lean * height) + 2.0, 102.0 + height


def test_an_italic_three_or_five_is_a_tuplets_figure_and_a_wide_nought_a_note_head():
    page = numpy.full((200, 400), 255, numpy.uint8)
    upright = Line("3", *_glyph(page, 20), 0.99)
    italic = Line("3", *_glyph(page, 80, lean=0.25), 0.99)
    head = Line("0", *_glyph(page, 160, size=(30, 20)), 0.99)
    nought = Line("0", *_glyph(page, 240, size=(20, 30)), 0.99)

    assert without_look_alikes([upright, italic, head, nought], page) == [upright, nought]


def test_no_digit_is_wider_than_tall_and_what_is_tells_nothing_of_the_others():
    """A turn is read as a 2 and leans: the 3 beside it is a tuplet's figure all the same."""
    page = numpy.full((200, 400), 255, numpy.uint8)
    turn = Line("2", *_glyph(page, 20, lean=0.5, size=(30, 20)), 0.99)
    italic = Line("3", *_glyph(page, 120, lean=0.25), 0.99)
    two = Line("2", *_glyph(page, 240, size=(20, 30)), 0.99)
    assert without_look_alikes([turn, italic, two], page) == [two]
    assert without_look_alikes([turn, italic], page) == []


def test_one_leaning_digit_among_upright_ones_is_a_flaw_and_no_italic():
    page = numpy.full((200, 400), 255, numpy.uint8)
    leaning = Line("2", *_glyph(page, 20, lean=0.25), 0.99)
    figure = Line("3", *_glyph(page, 100, lean=0.25), 0.99)
    upright = [Line("2", *_glyph(page, x), 0.99) for x in (180, 240)]
    assert without_look_alikes([leaning, figure, *upright], page) == [leaning, *upright]


def test_an_italic_three_whose_strokes_part_leans_all_the_same():
    """The lower half of a small 3 is its largest piece, and alone it stands upright."""
    page = numpy.full((200, 400), 255, numpy.uint8)
    page[100:110, 90:98] = 0
    page[112:130, 82:92] = 0
    three = Line("3", 80, 98, 100, 132, 0.99)
    assert leans([three], page)[0] > 0.1
    assert without_look_alikes([three], page) == []


def test_an_italic_three_leans_by_the_tip_that_stands_apart_from_it():
    """The staff line under it was rubbed out, and with it what joined its stroke's lower tip."""
    page = numpy.full((200, 400), 255, numpy.uint8)
    three = replace(Line("3", *_glyph(page, 80, size=(10, 30)), 0.99), left=80.0)
    assert abs(leans([three], page)[0]) < 0.05
    page[122:131, 72:78] = 0
    assert leans([three], page)[0] > 0.1
    page[122:131, 50:78] = 0  # what goes on is a slur
    assert abs(leans([three], page)[0]) < 0.05
    page[122:131, 50:78], page[112:129, 70:78] = 255, 0  # what is as large is another sign
    assert abs(leans([three], page)[0]) < 0.05
    page[112:129, 70:78], page[122:131, 69:74] = 255, 0  # and so is what stands further off
    assert abs(leans([three], page)[0]) < 0.05


def test_where_fingerings_are_italic_too_an_italic_three_stays():
    page = numpy.full((200, 400), 255, numpy.uint8)
    three = Line("3", *_glyph(page, 20, lean=0.25), 0.99)
    two = Line("2", *_glyph(page, 80, lean=0.25), 0.99)

    assert without_look_alikes([three, two], page) == [three, two]
    in_a_staff = [Staff(0, 95, 400, 140)]  # the 2 is the curl of a flat
    assert without_look_alikes([three, two], page, in_a_staff) == [two]


def test_a_five_leans_back_when_upright_and_little_when_italic():
    page = numpy.full((200, 400), 255, numpy.uint8)
    italic = Line("5", *_glyph(page, 20, lean=0.1), 0.99)
    upright = Line("5", *_glyph(page, 120, lean=-0.05), 0.99)
    assert without_look_alikes([italic, upright], page) == [upright]


def test_a_piece_of_stem_read_as_a_1_is_no_fingering():
    """A stem between a head and its beam is a thin stroke; a printed 1 is a quarter as wide."""
    page = numpy.full((200, 400), 255, numpy.uint8)
    thick = Line("1", *_glyph(page, 100, size=(12, 28)), 0.9)
    thin = Line("1", *_glyph(page, 200, size=(2, 28)), 0.97)
    assert without_look_alikes([thick, thin], page) == [thick]


def test_a_dash_of_a_broken_line_read_as_a_1_is_no_fingering():
    page = numpy.full((200, 400), 255, numpy.uint8)
    one = Line("1", *_glyph(page, 100, size=(12, 28)), 0.9)
    dash = Line("1", *_glyph(page, 200, size=(6, 28)), 0.97)
    assert without_look_alikes([one, dash], page) == [one]


def test_an_eighth_rest_in_a_staff_is_no_4():
    """It is a knob over a thin stem: a 4 has more ink along its rows."""
    page = numpy.full((300, 500), 255, numpy.uint8)
    rest = Line("4", *_glyph(page, 100, size=(4, 40)), 0.8)
    page[100:110, 92:104] = 0
    four = Line("4", *_glyph(page, 200, size=(9, 40)), 0.8)
    assert without_look_alikes([rest, four], page, [Staff(0, 90, 500, 150)]) == [four]
    assert without_look_alikes([rest, four], page, [Staff(0, 200, 500, 260)]) == [rest, four]


def _set(page, x, text, stroke, size=(20, 30), lean=0.0):
    """A digit drawn as an outline of a box ``size`` wide and tall, its strokes this thick."""
    wide, tall = size
    for row in range(tall):
        left = x + round(lean * (tall - 1 - row))
        solid = row < stroke or row >= tall - stroke
        page[100 + row, left : left + (wide if solid else stroke)] = 0
    return Line(text, x, 100, x + wide + lean * tall, 100 + tall, 0.99)


def test_digits_set_lighter_than_a_pages_fingerings_are_none():
    """They are the numbers of its bars and the figures of its tuplets."""
    page, over = numpy.full((300, 900), 255, numpy.uint8), [Staff(0, 200, 900, 240)]
    fingers = [_set(page, 50 * at + 10, text, 10) for at, text in enumerate("1245")]
    figure, number = _set(page, 300, "3", 6), _set(page, 350, "2", 6)
    assert set_as_usual([*fingers, figure, number], page, over) == fingers
    few = [*fingers[1:], figure, number]
    assert set_as_usual(few[:4], page, over) == few[:4], "three do not tell how they are set"
    in_a_staff = [Staff(0, 60, 900, 180)]
    assert set_as_usual([*fingers, figure], page, in_a_staff) == [*fingers, figure]


def test_a_metres_digit_is_no_finger():
    """It fills half of the staff it stands in."""
    page, staff = numpy.full((300, 900), 255, numpy.uint8), Staff(0, 95, 900, 175)
    metre, finger = _set(page, 60, "4", 10, (24, 38)), _set(page, 300, "4", 6, (16, 25))
    over = Line("3", 62, 97, 80, 120, 0.99)  # what is left of the metre's other digit
    assert set_as_usual([metre, over, finger], page, [staff]) == [finger]
    assert set_as_usual([metre, finger], page, [Staff(0, 200, 900, 280)]) == [metre, finger]
    half = Line("3", 49, 97, 59, 120, 0.99)  # its left half, beside the stem of the 4
    assert set_as_usual([metre, half, finger], page, [staff]) == [finger]


def test_a_digit_with_its_notes_stem_in_its_box_is_as_heavy_as_the_others():
    """Along most rows of the box there is the thin stem alone."""
    page, over = numpy.full((300, 900), 255, numpy.uint8), [Staff(0, 200, 900, 240)]
    fingers = [_set(page, 50 * at + 10, text, 10) for at, text in enumerate("1245")]
    stemmed = replace(_set(page, 300, "5", 10), bottom=180.0)
    page[130:180, 318:320] = 0
    assert set_as_usual([*fingers, stemmed], page, over) == [*fingers, stemmed]


def test_the_leaning_letter_of_a_trill_is_no_1_but_a_1_that_touches_a_flag_is():
    page, over = numpy.full((300, 900), 255, numpy.uint8), [Staff(0, 200, 900, 240)]
    fingers = [_set(page, 50 * at + 10, text, 10) for at, text in enumerate("1245")]
    letter = _set(page, 300, "1", 10, (10, 30), 0.3)
    flagged = _set(page, 400, "1", 10, (10, 45), 0.3)
    assert set_as_usual([*fingers, letter, flagged], page, over) == [*fingers, flagged]


def test_the_two_sides_of_a_hollow_head_are_no_fingerings():
    """Rubbing out the staff lines parts a whole note in two, which read as a 1 and a 0."""
    page = numpy.full((200, 400), 255, numpy.uint8)
    left = Line("1", *_glyph(page, 100, size=(10, 20)), 0.9)
    right = Line("0", *_glyph(page, 118, size=(10, 20)), 0.9)
    alone = Line("1", *_glyph(page, 300, size=(10, 20)), 0.9)
    assert without_look_alikes([left, right, alone], page) == [alone]
    beside = [replace(left, text="4"), replace(right, text="2")]
    assert without_look_alikes(beside, page, [Staff(0, 90, 400, 130)]) == []
    assert without_look_alikes(beside, page, [Staff(0, 150, 400, 190)]) == beside, "two fingers"


def test_a_figure_boxed_twice_is_one_fingering_and_a_wide_nought_none():
    tight = Line("5", 100.0, 100.0, 116.0, 124.0, 0.99)
    loose = Line("5", 86.0, 87.0, 128.0, 133.0, 0.97)
    head = Line("0", 200.0, 100.0, 230.0, 122.0, 0.99)
    assert digits([loose, tight, head]) == [tight]


def test_a_digit_in_a_box_wider_than_tall_is_read_with_more_than_itself():
    """The hooks of a tuplet's bracket; where the digit is a finger's, it is boxed alone too."""
    hooked = Line("3", 100.0, 100.0, 168.0, 136.0, 1.0)
    alone = Line("1", 214.0, 106.0, 229.0, 127.0, 0.99)
    assert digits([hooked, Line("1", 183.0, 100.0, 235.0, 134.0, 1.0), alone]) == [alone]


def test_a_grace_notes_stem_and_beam_are_no_1():
    stem, other = Line("1", 100, 100, 112, 130, 0.9), Line("1", 200, 100, 212, 130, 0.99)
    two = Line("2", 300, 100, 312, 130, 0.99)
    assert off_graces([stem, other, two], [(105.0, 125.0), (206.0, 140.0), (306.0, 125.0)]) == [
        other,
        two,
    ]


def test_the_pages_number_is_no_fingering():
    staves = [Staff(100, 700, 1400, 740), Staff(100, 300, 1400, 340)]
    number, middle = Line("3", 1380, 100, 1395, 125, 1.0), Line("3", 700, 100, 715, 125, 1.0)
    low, other = Line("3", 1380, 270, 1395, 295, 1.0), Line("2", 1380, 200, 1395, 225, 1.0)
    found = [number, middle, low, other]
    assert without_the_pages_number(found, 3, staves) == [middle, low, other]
    assert without_the_pages_number(found, 3, []) == found


def test_a_rest_read_as_a_digit_is_no_fingering():
    on_it = Line("2", 100.0, 100.0, 112.0, 120.0, 0.95)
    its_upper_half = Line("2", 300.0, 100.0, 312.0, 120.0, 0.95)
    over_a_note = Line("2", 200.0, 60.0, 212.0, 80.0, 0.95)
    rests = [(108.0, 114.0), (206.0, 130.0), (306.0, 124.0)]
    assert off_rests([on_it, its_upper_half, over_a_note], rests) == [over_a_note]


def test_half_of_a_whole_notes_ring_is_no_fingering():
    """Without the staff lines the ring falls in two; a finger's 4 is set at the head's edge."""
    head = (100.0, 95.0, 118.0, 105.0)
    left, right = (
        Line("4", 100.0, 94.0, 106.0, 106.0, 0.98),
        Line("5", 112.0, 94.0, 118.0, 106.0, 0.9),
    )
    close = Line("4", 104.0, 84.0, 114.0, 107.0, 0.98)
    beside = Line("4", 90.0, 94.0, 100.0, 106.0, 0.98)
    assert off_heads([left, close, right, beside], [head], 10) == [close, beside]


def test_the_rows_of_two_hands_keep_their_own_order():
    """The hands' digits run along side by side; the lower hand's notes come after in the file."""
    upper = [(200, 320), (240, 320)]
    lower = [(200, 380), (240, 380)]
    row = [digit("5", 200, 345), digit("1", 201, 362), digit("4", 240, 345), digit("2", 241, 362)]
    placed = place_fingers(row, [STAFF], upper + lower)
    assert sorted((line.text, index) for line, index, _above in placed) == [
        ("1", 2),
        ("2", 3),
        ("4", 1),
        ("5", 0),
    ]


def _measure(*steps: str) -> tuple[ElementTree.Element, list[ElementTree.Element]]:
    """A score of one bar with each step as a quarter note of a voice of its own, all at once."""
    voices = "<backup><duration>1</duration></backup>".join(
        f"<note><pitch><step>{step[0]}</step><octave>{step[1]}</octave></pitch>"
        "<duration>1</duration></note>"
        for step in steps
    )
    score = ElementTree.fromstring(f"<score><part><measure>{voices}</measure></part></score>")
    return score, list(score.iter("note"))


def _fingers(notes: list[ElementTree.Element]) -> list[list[str]]:
    return [[finger.text for finger in note.iter("fingering")] for note in notes]


def test_the_digits_of_notes_sounding_together_stack_as_the_notes_do():
    score, (low, high) = _measure("E3", "E4")
    # homr read the two heads in the wrong places: the upper digit to the lower note
    write_fingerings([(low, "5", True), (high, "1", False)], score)
    assert _fingers([low, high]) == [["1"], ["5"]]


def test_two_digits_given_to_one_note_are_its_and_the_other_hands():
    score, (high, low) = _measure("A4", "A3")
    write_fingerings([(low, "4", True), (low, "2", False)], score)
    assert _fingers([high, low]) == [["4"], ["2"]]


def test_notes_in_two_columns_do_not_swap_their_digits_whatever_homr_made_of_the_bar():
    score, (high, low) = _measure("A4", "A3")
    placed = [(low, "4", True), (high, "2", True)]
    write_fingerings(placed, score, {high: 200.0, low: 240.0}, 10.0)
    assert _fingers([high, low]) == [["2"], ["4"]]
    score, (high, low) = _measure("A4", "A3")
    write_fingerings([(low, "4", True), (high, "2", True)], score, {high: 200.0, low: 204.0}, 10.0)
    assert _fingers([high, low]) == [["4"], ["2"]], "one over the other they do"


def test_two_digits_of_a_note_alone_stay_on_it():
    score, (note,) = _measure("C4")
    write_fingerings([(note, "4", True), (note, "5", False)], score)
    assert _fingers([note]) == [["4", "5"]]


def test_what_is_written_of_each_digit_is_told_by_the_digits_number():
    score, (low, high) = _measure("E3", "E4")
    written = write_fingerings([(low, "5", True), (high, "1", False)], score)
    assert {number: finger.text for number, finger in written.items()} == {0: "5", 1: "1"}
    assert written[0] in list(high.iter("fingering")), "though it went to the upper note"


def test_a_digit_that_is_not_written_keeps_its_number():
    """One that is the figure of a tuplet, not told to be a finger, is passed over."""
    score, (low, high) = _measure("E3", "E4")
    modification = ElementTree.SubElement(high, "time-modification")
    ElementTree.SubElement(modification, "actual-notes").text = "3"
    ElementTree.SubElement(modification, "normal-notes").text = "2"
    written = write_fingerings([(high, "3", True), (low, "5", False)], score)
    assert {number: finger.text for number, finger in written.items()} == {1: "5"}
