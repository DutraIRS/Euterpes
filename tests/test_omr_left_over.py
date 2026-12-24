"""The heads left over on a page, for the notes that found none."""

from __future__ import annotations

from dataclasses import dataclass

import numpy
import pytest

from euterpes.omr_left_over import with_heads_left_over
from euterpes.omr_lines import Lines
from euterpes.omr_words import Staff

SPACE = 20
STAVES = [Lines(Staff(50, top, 950, top + 80), (50,), (top,), SPACE) for top in (100.0, 340.0)]


@dataclass
class _Symbol:
    rhythm: str
    image_coordinates: tuple[float, float] | None = None
    position: str = "upper"


def _head(x: int, y: int) -> tuple[int, int, int, int]:
    return (x - 13, y - 9, x + 13, y + 9)


def _ink(places):
    """A page of nothing but the short lines from a staff to each head far from it."""
    ink = numpy.zeros((800, 1000), bool)
    for x, y in places:
        top = 100 if y < 260 or (x == 200 and y < 330) else 340
        lines = [*range(top - 20, y - 1, -20), *range(top + 100, y + 1, 20)]
        for row in lines:
            ink[row : row + 2, x - 20 : x + 20] = True
    return ink


def _places(
    notes, black, white=(), *, together: bool = False, lines: bool = True, stem=None, ink=None
):
    """Where the notes are at last, ``black`` and ``white`` the middles of the page's heads.

    With a ``stem`` that stands there from a staff down to the last of them.
    """
    ink = _ink([*black, *white] if lines else []) if ink is None else ink
    if stem is not None:
        ink[150 : black[-1][1], stem - 1 : stem + 1] = True
    first = _Symbol("note_4", (100.0, 140.0))
    heads = [_head(*each) for each in [(100, 140), *black]], [_head(*each) for each in white]
    chords = [[first], notes] if together else [[first], *([each] for each in notes)]
    out = with_heads_left_over([first, *notes], chords, STAVES, heads, ink, SPACE)
    assert out[0].image_coordinates == (100.0, 140.0)
    return [each.image_coordinates for each in out[1:]]


def test_a_note_seen_at_no_head_is_at_the_one_left_over_beside_it():
    """Far under a staff homr puts a note where its own scale ends."""
    assert _places([_Symbol("note_4", (205.0, 215.0))], [(200, 240)]) == [(200, 240)]


def test_a_blot_that_no_short_lines_lead_to_is_no_head():
    """The letter o of a text under a staff, as large as a head and as high as one may be."""
    note = _Symbol("note_1", (205.0, 215.0))
    assert _places([note], [], [(200, 240)]) == [(200, 240)]
    assert _places([note], [], [(200, 240)], lines=False) == [(205.0, 215.0)]


def test_a_note_may_be_very_far_under_its_staff_but_not_farther_than_music_goes():
    notes = [_Symbol("note_4", place, "lower") for place in ((150.0, 360.0), (205.0, 550.0))]
    heads = [(150, 360), (200, 680)]  # the second thirteen spaces under the last line
    assert _places(notes, heads) == heads
    assert _places(notes, [(150, 360), (200, 720)])[1] == (205.0, 550.0)


def test_the_head_of_another_place_along_the_line_is_not_its_own():
    seen = (205.0, 215.0)
    assert _places([_Symbol("note_4", seen)], [(230, 240), (300, 240)]) == [seen]
    assert _places([_Symbol("note_4", seen)], [(228, 240), (300, 240)]) == [(228, 240)]


def test_the_other_hands_head_is_not_its_own():
    assert _places([_Symbol("note_4", (205.0, 215.0))], [(200, 380)]) == [(205.0, 215.0)]


def test_a_quarter_takes_no_white_head_and_a_half_no_black_one():
    seen = (205.0, 215.0)
    assert _places([_Symbol("note_4", seen)], [], [(200, 240)]) == [seen]
    assert _places([_Symbol("note_2", seen)], [(200, 240)]) == [seen]
    assert _places([_Symbol("note_2", seen)], [], [(200, 240)]) == [(200, 240)]


def test_a_head_on_no_line_or_space_is_something_else():
    assert _places([_Symbol("note_4", (205.0, 215.0))], [(200, 235)]) == [(205.0, 215.0)]


def test_a_chords_notes_take_the_heads_from_the_top_down():
    notes = [_Symbol("note_4", (205.0, 215.0)), _Symbol("note_4", (205.0, 205.0))]
    heads = [(200, 240), (200, 260)]
    assert _places(notes, heads, together=True) == [(200, 260), (200, 240)]


def test_two_heads_for_one_note_are_not_guessed_between():
    note = _Symbol("note_4", (205.0, 215.0))
    assert _places([note], [(200, 240), (200, 260)]) == [(205.0, 215.0)]


@pytest.mark.parametrize(("seen", "place"), [(215.0, 240), (270.0, 260), (230.0, 240)])
def test_one_of_the_heads_on_a_stem_is_the_note_that_was_read_there(seen, place):
    """Of a chord far under its staff homr reads a note or two; the others are passed over."""
    note = _Symbol("note_4", (205.0, seen))
    assert _places([note], [(200, 240), (200, 260)], stem=212) == [(200, place)]


@pytest.mark.parametrize(
    ("x", "wide", "tall", "place"),
    [
        (118, 40, 50, (110.0, 130.0)),
        (138, 40, 50, (110, 130)),  # its bracket may count to the lines
        (142, 40, 50, (142, 130)),  # so far from the staff's beginning there is no clef
        (118, 34, 50, (118, 130)),  # no clef is as narrow, or as low
        (118, 40, 44, (118, 130)),
        (118, 0, 0, (118, 130)),
        (72, 0, 0, (72, 130)),
        (68, 0, 0, (90.0, 130.0)),  # right at the staff's beginning
    ],
)
def test_a_piece_of_the_clef_is_no_head_but_a_note_may_begin_a_staff_without_one(
    x, wide, tall, place
):
    note = _Symbol("note_4", (110.0 if x > 100 else 90.0, 130.0))
    ink = _ink([])
    for line in range(100, 181, 20):
        ink[line : line + 2, 50:950] = True
    ink[125 : 125 + tall, 100 : 100 + wide] = True
    assert _places([note], [(x, 130)], ink=ink) == [place]


@pytest.mark.parametrize(
    ("head", "place"),
    [
        ((112, 130), (105.0, 130.0)),
        ((86, 130), (86, 130)),  # beside it
        ((112, 110), (112, 110)),  # over it
        ((112, 190), (112, 190)),  # under it
    ],
)
def test_what_a_clef_goes_around_is_no_head(head, place):
    ink = _ink([])
    ink[125:175, 132:140] = ink[165:175, 100:140] = True  # it touches nothing there
    note = _Symbol("note_4", (105.0, 130.0))
    assert _places([note], [head], ink=ink) == [place]


def _far(*chords, black, white=()):
    """Where notes seen far from their places are at last, among those on the staves."""
    chords = [each if isinstance(each, list) else [each] for each in chords]
    symbols = [each for chord in chords for each in chord]
    heads = [_head(*each) for each in black], [_head(*each) for each in white]
    out = with_heads_left_over(symbols, chords, STAVES, heads, _ink([]), SPACE)
    return [each.image_coordinates for each in out if each.rhythm.startswith("note")]


_FIRST, _BAR = _Symbol("note_4", (150.0, 140.0)), _Symbol("barline", (300.0, 140.0), ".")
_LAST = _Symbol("note_4", (700.0, 140.0))


def test_a_chord_is_near_where_any_of_its_notes_was_seen():
    chord = [_Symbol("note_4", (170.0, 130.0)), _Symbol("note_4", (190.0, 150.0))]
    other = _Symbol("note_4", (900.0, 140.0))  # it is not alone without its heads
    seen = _far(_FIRST, chord, other, black=[(150, 140), (200, 120), (200, 160)])
    assert seen[1:] == [(200, 120), (200, 160), (900.0, 140.0)]


def test_a_chord_with_one_of_its_heads_takes_none_far_off():
    chord = [_Symbol("note_4", (200, 120)), _Symbol("note_4", (200.0, 160.0))]
    heads = [(150, 140), (200, 120), (400, 130), (400, 150)]
    assert _far(_FIRST, chord, black=heads)[1:] == [(200, 120), (200.0, 160.0)]


def test_a_note_seen_far_off_is_at_the_one_head_left_over_in_its_bar():
    lost, end = _Symbol("note_2", (900.0, 140.0)), _Symbol("barline", (600.0, 140.0), ".")
    black, white = [(150, 140), (700, 140)], [(330, 150)]
    voice = _FIRST, _BAR, lost, end, _LAST
    assert _far(*voice, black=black, white=white)[1] == (330, 150)
    assert _far(*voice, black=[*black, (330, 150)])[1] == (900.0, 140.0)  # no white one
    white = [(330, 150), (400, 150)]
    assert _far(*voice, black=black, white=white)[1] == (900.0, 140.0)  # which one?
    white = [(250, 150)]
    assert _far(*voice, black=black, white=white)[1] == (900.0, 140.0)  # in another bar
    newline = _Symbol("newline")
    assert _far(_FIRST, newline, lost, _LAST, black=black, white=[(330, 150)])[1] == (330, 150)


def test_the_bars_of_two_notes_seen_far_off_part_their_heads():
    lost = [_Symbol("note_4", (900.0, y)) for y in (120.0, 140.0)]
    heads = [(150, 140), (250, 130), (400, 130)]
    assert _far(_FIRST, lost[0], _BAR, lost[1], black=heads)[1:] == [(250, 130), (400, 130)]


def test_a_note_seen_far_off_is_on_the_staff_of_its_own_line_of_music():
    above = [_Symbol("note_4", (x, 140)) for x in (150, 400)]
    lost = _Symbol("note_4", (900.0, 380.0))
    line = _Symbol("newline"), _Symbol("note_4", (150, 380)), lost
    heads = [(150, 140), (400, 140), (150, 380), (330, 370)]
    assert _far(*above, *line, black=heads)[-1] == (330, 370)


def test_a_head_left_over_is_the_notes_between_whose_neighbours_it_stands():
    before, after = _Symbol("note_4", (400.0, 140.0)), _Symbol("note_4", (500.0, 140.0))
    lost = _Symbol("note_4", (900.0, 140.0))
    black = [(400, 140), (500, 140)]
    assert _far(before, lost, after, black=[*black, (450, 130)])[1] == (450, 130)
    assert _far(before, lost, after, black=[*black, (550, 130)])[1] == (900.0, 140.0)
    assert _far(before, lost, after, black=[*black, (350, 130)])[1] == (900.0, 140.0)


def test_of_two_notes_without_a_head_in_a_bar_none_takes_one_far_off():
    lost = [_Symbol("note_4", (900.0, 140.0)), _Symbol("note_4", (930.0, 140.0))]
    seen = _far(_FIRST, *lost, black=[(150, 140), (450, 130)])
    assert seen[1:] == [(900.0, 140.0), (930.0, 140.0)]


def test_a_head_goes_to_one_note_only():
    notes = [_Symbol("note_4", (195.0, 215.0)), _Symbol("note_4", (215.0, 215.0))]
    assert _places(notes, [(203, 240)]) == [(203, 240), (215.0, 215.0)]


@pytest.mark.parametrize(("second", "are_one"), [((345, 170), True), ((500, 170), False)])
def test_the_heads_of_a_chord_seen_far_off_stand_over_one_another(second, are_one):
    chord = [_Symbol("note_4", (900.0, y)) for y in (120.0, 160.0)]
    end = _Symbol("barline", (600.0, 140.0), ".")
    heads = [(150, 140), (700, 140), (330, 130), second]
    found = _far(_FIRST, _BAR, chord, end, _LAST, black=heads)[1:3]
    assert found == ([(330, 130), second] if are_one else [(900.0, 120.0), (900.0, 160.0)])
