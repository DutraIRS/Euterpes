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


def _dotted(row: int = 60, hook: int = 0, worn: bool = False, word: bool = False, dots: int = 30):
    """An 8 that a row of dots begins at: ``hook`` the way it turns at its end, 1 for down."""
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((500, 800), 255, numpy.uint8)
    for middle, high in ((row - 8, 8), (row + 8, 9)):
        cv2.ellipse(page, (120, middle), (9, high), 0, 0, 360, 0, 4)
    if worn:
        cv2.ellipse(page, (120, row - 8), (8, 7), 0, 0, 360, 0, -1)
    if word:  # the letter before it, in the same word
        cv2.rectangle(page, (88, row - 12), (102, row + 12), 0, 3)
    for dot in range(dots):
        page[row - 2 : row + 2, 140 + 12 * dot : 145 + 12 * dot] = 0
    for dot in range(1, 4):
        if hook:
            at = row + hook * 8 * dot
            page[at - 2 : at + 2, 140 + 12 * (dots - 1) : 145 + 12 * (dots - 1)] = 0
    return page


@pytest.mark.parametrize("worn", [False, True])
def test_an_8_that_a_row_of_dots_begins_at_is_a_sign_though_no_word_reader_read_it(worn) -> None:
    (shift,) = find_shifts(_dotted(worn=worn), [], STAVES, SPACE)
    assert (shift.line, shift.staff, shift.octaves) == (0, 0, 1)
    assert (shift.left, shift.right) == pytest.approx((109, 145 + 12 * 29), abs=3)


def test_a_sign_the_word_reader_read_too_is_one() -> None:
    assert len(find_shifts(_dotted(), [_sign("8", 100, 45)], STAVES, SPACE)) == 1


@pytest.mark.parametrize(
    "drawn",
    [{"dots": 6}, {"worn": True, "word": True}],
    ids=["a few dots", "the last letter of a word"],
)
def test_a_figure_or_letter_before_some_dots_is_no_sign(drawn) -> None:
    assert find_shifts(_dotted(**drawn), [], STAVES, SPACE) == []


@pytest.mark.parametrize(
    ("hook", "staff", "octaves"),
    [(1, 1, 1), (-1, 0, -1), (0, 1, 1)],
    ids=["down", "up", "none"],
)
def test_the_hook_of_a_line_between_two_staves_points_at_its_notes(hook, staff, octaves) -> None:
    """The line stands nearer the upper staff, as over high notes of the lower one."""
    (shift,) = find_shifts(_dotted(row=220, hook=hook), [], STAVES, SPACE)
    assert (shift.line, shift.staff, shift.octaves) == (0, staff, octaves)
