"""The heads left over on a page, for the notes that found none."""

from __future__ import annotations

from dataclasses import dataclass

import numpy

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


def _places(notes, black, white=(), *, together: bool = False, lines: bool = True):
    """Where the notes are at last, ``black`` and ``white`` the middles of the page's heads."""
    ink = _ink([*black, *white] if lines else [])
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
    heads = [(150, 360), (200, 600)]  # the second nine spaces under the last line
    assert _places(notes, heads) == heads
    assert _places(notes, [(150, 360), (200, 650)])[1] == (205.0, 550.0)


def test_the_head_of_another_place_along_the_line_is_not_its_own():
    assert _places([_Symbol("note_4", (205.0, 215.0))], [(240, 240)]) == [(205.0, 215.0)]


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


def test_a_head_goes_to_one_note_only():
    notes = [_Symbol("note_4", (195.0, 215.0)), _Symbol("note_4", (215.0, 215.0))]
    assert _places(notes, [(203, 240)]) == [(203, 240), (215.0, 215.0)]
