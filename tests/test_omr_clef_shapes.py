"""The clef a line of music begins with, told by its shape."""

from __future__ import annotations

from dataclasses import dataclass

import numpy
import pytest

from euterpes.omr_clef_shapes import clefs_by_shape, named, with_clefs_as_printed
from euterpes.omr_lines import Lines
from euterpes.omr_words import Staff

SPACE = 20
STAFF = Lines(Staff(50, 100, 950, 180), (50,), (100,), SPACE)


@dataclass
class _Symbol:
    rhythm: str
    image_coordinates: tuple[float, float] | None = None
    pitch: str = "."
    position: str = "upper"
    lift: str = "_"


@pytest.mark.parametrize(
    ("tall", "down", "clef"),
    [
        (7.3, -0.1, "clef_G2"),
        (8.5, 1.0, "clef_G2"),  # with an 8 hung on it
        (3.1, -1.0, "clef_F4"),
        (4.0, 0.0, "clef_C3"),
        (4.1, -1.9, "clef_C4"),
        (4.0, 4.0, "clef_C1"),
        (4.0, -1.0, None),  # between two lines: no C clef is
        (3.1, 1.5, None),
        (3.55, -1.0, None),  # a tall bass clef or a short C clef
        (5.0, 0.0, None),
        (7.5, -3.5, None),
    ],
)
def test_a_clef_is_told_by_how_tall_it_is_and_where_its_middle_stands(tall, down, clef):
    assert named(tall, down) == clef


def _page(tall: float, middle: float) -> numpy.ndarray:
    """A staff with a sign before its notes, so tall and its middle so high up, in pixels."""
    ink = numpy.zeros((300, 1000), bool)
    ink[[*range(100, 181, SPACE)], 50:950] = True
    ink[round(middle - tall * SPACE / 2) : round(middle + tall * SPACE / 2), 70:112] = True
    ink[60:140, 300:330] = True  # a note
    return ink


def test_the_clef_of_a_staff_is_seen_on_the_page_and_none_where_there_is_none():
    voice = [_Symbol("clef_C3", (90, 140))]
    printed = clefs_by_shape(_page(4.0, 120), [STAFF], [1])
    assert printed(voice)(0, "upper") == ("clef_C4", STAFF)
    assert printed(voice)(1, "upper") is None  # no such line
    assert printed(voice)(0, "lower") is None
    assert printed([_Symbol("clef_C3")])(0, "upper") is None  # homr did not say where
    assert clefs_by_shape(_page(1.0, 120), [STAFF], [1])(voice)(0, "upper") is None


def test_a_note_where_a_clef_was_cut_off_is_none():
    ink = _page(1.0, 140)
    ink[100:180, 120:150] = True  # beamed, and as tall as a C clef
    assert clefs_by_shape(ink, [STAFF], [1])([_Symbol("clef_C3", (90, 140))])(0, "upper") is None


def test_a_hand_has_the_same_place_in_every_line_of_music():
    second = Lines(Staff(50, 400, 950, 480), (50,), (400,), SPACE)
    ink = numpy.zeros((600, 1000), bool)
    ink[:300], ink[300:] = _page(4.0, 120), _page(4.0, 140)
    voice = [_Symbol("clef_C3", (90, 140))]
    assert clefs_by_shape(ink, [STAFF, second], [1, 1])(voice)(1, "upper") == ("clef_C3", second)
    assert clefs_by_shape(ink, [STAFF, second], [2])(voice)(1, "upper") is None
    # a line with more staves than the first does not say which of them is the part's
    assert clefs_by_shape(ink, [STAFF, second, second], [1, 2])(voice)(1, "upper") is None


def _said(voice: list[_Symbol], *clefs: str | None) -> str:
    """What is left of a part, each line of music printed with the clef given for it.

    The page's heads stand where homr saw the notes.
    """
    shown = [(clef, STAFF) if clef else None for clef in clefs]
    heads = [each.image_coordinates for each in voice if each.rhythm.startswith("note")]
    read = with_clefs_as_printed(voice, lambda line, _hand: shown[line], heads)
    return " ".join(
        each.rhythm if each.pitch == "." else each.pitch + each.lift.strip("_") for each in read
    )


def test_notes_read_wrong_with_their_clef_follow_the_one_printed():
    """An alto clef for a tenor: what is on the middle line is no C, but the A under it."""
    voice = [
        _Symbol("clef_C3", (90, 140)),
        _Symbol("note_4", (300, 141), "C4"),
        _Symbol("note_4", (400, 119), "E4"),
    ]
    assert _said(voice, "clef_C4") == "clef_C4 A3 C4"
    assert _said(voice, None) == _said(voice, "clef_C3") == "clef_C3 C4 E4"
    assert voice[0].rhythm == "clef_C3"  # what homr read is not changed


def test_notes_read_right_under_a_wrong_clef_stay():
    voice = [
        _Symbol("clef_F4", (90, 140)),
        _Symbol("note_4", (300, 141), "A3"),
        _Symbol("note_4", (400, 119), "C4"),
    ]
    assert _said(voice, "clef_C4") == "clef_C4 A3 C4"


def test_a_clef_after_the_first_notes_of_a_line_is_not_judged_by_its_beginning():
    voice = [
        _Symbol("clef_G2", (90, 140)),
        _Symbol("note_4", (300, 140), "B4"),
        _Symbol("clef_F4", (350, 140)),
        _Symbol("note_4", (400, 140), "D3"),
    ]
    assert _said(voice, "clef_G2") == "clef_G2 B4 clef_F4 D3"


def test_the_heads_say_whether_the_notes_are_wrong_not_where_homr_saw_them():
    clef, note = _Symbol("clef_C3", (90, 140)), _Symbol("note_4", (300, 124), "C4")
    for height, said in ((140, "A3"), (120, "C4")):  # it is seen nearer to the upper one
        read = with_clefs_as_printed([clef, note], lambda *_: ("clef_C4", STAFF), [(315, height)])
        assert [each.pitch for each in read[1:]] == [said]


NEW_LINE = _Symbol("newline", position=".")


def test_a_line_that_homr_says_no_clef_of_begins_with_the_one_printed():
    """It took the line before for one in this clef, and so says nothing new here."""
    low = _Symbol("note_4", (300, 140), "D3")
    voice = [_Symbol("clef_F4", (90, 140)), low, NEW_LINE, low, NEW_LINE]
    assert _said(voice, "clef_C3", "clef_F4", None) == "clef_C3 C4 newline clef_F4 D3 newline"
    assert _said(voice, "clef_F4", "clef_F4", None) == "clef_F4 D3 newline D3 newline"


def test_whether_the_notes_are_wrong_with_their_clef_is_asked_of_each_line():
    clef, wrong = _Symbol("clef_C3", (90, 140)), _Symbol("note_4", (300, 141), "C4")
    right = _Symbol("note_4", (300, 141), "A3")
    voice = [clef, wrong, NEW_LINE, right, NEW_LINE, wrong]
    said = "clef_C4 A3 newline A3 newline A3"
    assert _said(voice, "clef_C4", "clef_C4", "clef_C4") == said


def test_a_change_of_clef_that_homr_read_at_a_new_line_stays_where_it_is():
    voice = [
        _Symbol("clef_G2", (90, 140)),
        _Symbol("note_4", (300, 140), "B4"),
        NEW_LINE,
        _Symbol("clef_F4", (90, 140)),
        _Symbol("note_4", (300, 140), "D3"),
    ]
    assert _said(voice, "clef_G2", "clef_F4") == "clef_G2 B4 newline clef_F4 D3"
    assert _said(voice, "clef_G2", None) == "clef_G2 B4 newline clef_F4 D3"
    assert _said(voice, "clef_G2", "clef_G2") == "clef_G2 B4 newline clef_G2 B4"
