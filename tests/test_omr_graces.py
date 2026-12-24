"""The grace notes that the recogniser passed over, put in by their small heads."""

from __future__ import annotations

from typing import Any

import pytest

from euterpes.omr_beams import Head
from euterpes.omr_graces import with_graces_passed_over
from euterpes.omr_lines import Lines
from euterpes.omr_words import Staff

cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
vocabulary = pytest.importorskip("homr.transformer.vocabulary")

SPACE = 20
STAVES = [Lines(Staff(20, 100, 980, 180), (20,), (100,), SPACE)]
B4, C5 = 140, 130
"""How far down two notes are, in the treble clef."""


class _Page:
    """A staff with the notes drawn on it, large and small, and what was read of them."""

    def __init__(self) -> None:
        self.ink = numpy.zeros((400, 1000), numpy.uint8)
        for line in range(100, 181, SPACE):
            self.ink[line : line + 2, 20:980] = 1
        self.black: list[Head] = []
        self.voice = [self.note(100), self.note(500)]

    def note(self, x: int, y: int = B4) -> Any:
        """A crotchet, drawn and read."""
        cv2.ellipse(self.ink, (x, y), (13, 9), 0, 0, 360, 1, -1)
        self.ink[y - 70 : y, x + 11 : x + 13] = 1
        self.black.append((x - 13, y - 9, x + 13, y + 9))
        return _symbol("note_4", (x, y))

    def small(self, x: int, y: int = C5, *, up: bool = True, size: float = 0.7) -> None:
        """A grace note, drawn only: its head, and its stem."""
        wide, tall = round(13 * size), round(9 * size)
        cv2.ellipse(self.ink, (x, y), (wide, tall), 0, 0, 360, 1, -1)
        if up:
            self.ink[y - 50 : y, x + wide - 2 : x + wide] = 1
        else:
            self.ink[y : y + 50, x - wide : x - wide + 2] = 1

    def beam(self, first: int, last: int, y: int, count: int) -> None:
        for at in range(count):
            self.ink[y - 50 + 11 * at : y - 43 + 11 * at, first + 7 : last + 9] = 1

    def read(self, *bars: int) -> str:
        """The notes that there are then, each by its length and where it is."""
        heads = self.black, []
        (out,) = with_graces_passed_over([self.voice], STAVES, heads, [bars], self.ink > 0, SPACE)
        self.voice = out
        return " ".join(
            f"{each.rhythm.partition('_')[2]}@{round(each.image_coordinates[0], -1):.0f}"
            for each in out
            if each.image_coordinates
        )


def _symbol(rhythm: str, place: tuple[float, float] | None) -> Any:
    symbol = vocabulary.EncodedSymbol(rhythm, "B4", "_", "_", "_", "upper")
    symbol.image_coordinates = place
    return symbol


def test_a_small_head_that_no_note_has_is_a_grace_note():
    page = _Page()
    page.small(470)
    assert page.read() == "4@100 8G@470 4@500"
    assert page.voice[1].lift == ""  # not told before its place on the staff is


def test_a_grace_note_is_small_beside_the_heads_of_notes_and_not_what_looks_like_heads():
    page = _Page()
    page.black += [(x, 60, x + 18, 72) for x in (200, 240, 280)]  # the letters of a word, say
    page.small(470)
    assert page.read() == "4@100 8G@470 4@500"


def test_where_no_note_is_at_a_filled_head_nothing_tells_how_small_a_grace_note_is():
    page = _Page()
    page.small(470)
    heads = [], page.black
    (out,) = with_graces_passed_over([page.voice], STAVES, heads, [()], page.ink > 0, SPACE)
    assert out == page.voice


@pytest.mark.parametrize(("beams", "length"), [(1, 8), (2, 16)])
def test_grace_notes_are_as_short_as_their_beams_are_many(beams, length):
    page = _Page()
    page.small(430)
    page.small(470)
    page.beam(430, 470, C5, beams)
    assert page.read() == f"4@100 {length}G@430 {length}G@470 4@500"


def test_a_grace_note_that_was_read_is_there_once():
    page = _Page()
    page.small(470)
    page.voice.insert(1, _symbol("note_8G", (450, C5 + 15)))  # homr is out by a little
    assert page.read() == "4@100 8G@450 4@500"


def test_of_two_grace_notes_the_one_that_was_not_read_is_put_in():
    page = _Page()
    page.small(430)
    page.small(470)
    page.voice.insert(1, _symbol("note_8G", (460, C5)))
    assert page.read() == "4@100 8G@430 8G@460 4@500"


@pytest.mark.parametrize("size", [0.5, 0.9])
def test_a_head_as_large_as_another_or_a_dot_is_no_grace_note(size):
    page = _Page()
    page.small(470, size=size)
    assert page.read() == "4@100 4@500"


def test_a_small_head_with_no_stem_up_is_none():
    page = _Page()
    page.small(470, up=False)
    assert page.read() == "4@100 4@500"


def test_the_ball_of_a_clef_is_none():
    page = _Page()
    page.small(300)
    page.voice.insert(1, _symbol("clef_F4", (320, B4)))
    assert page.read() == "4@100 F4@320 4@500"


def test_a_part_of_a_large_head_is_none():
    page = _Page()
    page.small(470)
    page.black.append((460, C5 - 9, 486, C5 + 9))  # this one was found to be a large head
    assert page.read() == "4@100 4@500"


def test_a_small_head_found_among_the_large_ones_is_a_grace_note():
    page = _Page()
    page.small(470)
    page.black.append((461, C5 - 6, 479, C5 + 6))
    assert page.read() == "4@100 8G@470 4@500"


def test_what_a_note_that_was_read_stands_at_is_none():
    page = _Page()
    page.small(470)
    page.voice.insert(1, _symbol("note_4", (470, C5)))
    assert page.read() == "4@100 4@470 4@500"


def test_a_small_head_on_no_line_or_space_of_a_staff_is_none():
    page = _Page()
    page.small(470, C5 - 5)
    assert page.read() == "4@100 4@500"


def test_a_page_with_no_heads_has_no_grace_notes():
    page = _Page()
    page.small(470)
    page.black.clear()
    page.voice = []
    assert page.read() == ""


@pytest.mark.parametrize(("x", "said"), [(70, "4@200 4@500"), (130, "8G@130 4@200 4@500")])
def test_a_small_piece_of_a_clef_is_no_grace_note(x, said):
    """It is inside something as large as one, right where its staff begins."""
    page = _Page()
    page.voice = [page.note(200), page.note(500)]
    page.black = [head for head in page.black if head[0] > 150]
    page.ink[90:195, 80:120] = 0
    page.small(x)
    cv2.rectangle(page.ink, (x - 28, 68), (x + 28, 200), 1, 9)
    assert page.read() == said
