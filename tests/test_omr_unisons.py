"""Two notes that were read at one head: each at its own."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from euterpes.omr_unisons import with_a_head_each

cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")

SPACE, STEM, Y = 16, 56, 140


@dataclass
class _Symbol:
    rhythm: str
    position: str
    image_coordinates: tuple[float, float] = (100.0, float(Y))


class _Page:
    """Heads side by side, each with the stems and beams it is given."""

    def __init__(self) -> None:
        self.ink = numpy.zeros((280, 240), dtype=numpy.uint8)
        self.heads: tuple[list, list] = [], []

    def head(self, x: int, *, up: int | None = None, down: int | None = None, y: int = Y) -> None:
        """A head with a stem up or down, or both, each under so many beams."""
        cv2.ellipse(self.ink, (x, y), (10, 7), -20, 0, 360, 1, -1)
        self.heads[0].append((x - 10, y - 7, x + 10, y + 7))
        for way, beams in ((-1, up), (1, down)):
            if beams is not None:
                self.stem(x, y, way, beams)

    def white(self, x: int, way: int) -> None:
        cv2.ellipse(self.ink, (x, Y), (10, 7), -20, 0, 360, 1, 2)
        self.heads[1].append((x - 10, Y - 7, x + 10, Y + 7))
        self.stem(x, Y, way, 0)

    def stem(self, x: int, y: int, way: int, beams: int) -> None:
        side, tip = x - 9 * way, y + STEM * way
        self.ink[min(y, tip) : max(y, tip), side - 1 : side + 1] = 1
        for beam in range(beams):
            middle = tip - way * (4 + 12 * beam)
            self.ink[middle - 4 : middle + 4, side : side + 40] = 1

    def read(self, first: str, second: str, *more: _Symbol) -> list[tuple[str, float]]:
        """Where a note of the first voice and one of the second are, both read at x = 100."""
        group = [_Symbol(first, "upper"), _Symbol(second, "upper2"), *more]
        taken = [each.image_coordinates for each in group]
        with_a_head_each([group], self.heads, taken, self.ink > 0, SPACE)
        return [(each.position, each.image_coordinates[0]) for each in group]


def test_the_note_of_the_other_voice_is_at_the_head_beside_it():
    page = _Page()
    page.head(100, down=2)
    page.head(122, up=0)
    assert page.read("note_4", "note_16") == [("upper", 122), ("upper2", 100)]


def test_which_is_which_is_told_by_the_beams_before_the_voice():
    page = _Page()
    page.head(100, down=2)
    page.head(122, up=0)
    assert page.read("note_16", "note_4") == [("upper", 100), ("upper2", 122)]
    assert page.read("note_2", "note_4")[0] == ("upper", 100)  # no white head is there


def test_a_head_with_two_stems_is_of_both():
    page = _Page()
    page.head(100, up=1, down=2)
    page.head(122, up=0)
    assert page.read("note_8", "note_16") == [("upper", 100), ("upper2", 100)]


def test_a_white_note_is_at_the_white_head_beside_the_filled_one():
    page = _Page()
    page.head(100, up=1)
    page.white(126, 1)
    assert page.read("note_8", "note_2") == [("upper", 100), ("upper2", 126)]
    assert page.read("note_2", "note_4") == [("upper", 126), ("upper2", 100)]


def test_a_white_note_is_at_the_white_head_that_a_filled_one_without_a_stem_of_its_own_touches():
    """The stems of the two are one line, so that the filled head's is seen as the other's."""
    page = _Page()
    page.head(100)
    page.white(80, 1)
    assert page.read("note_2", "note_8") == [("upper", 80), ("upper2", 100)]
    assert page.read("note_4", "note_8") == [("upper", 100), ("upper2", 100)]


def test_one_without_a_head_beside_was_read_twice():
    """It is the one as short as the stem has beams; of two alike the one whose stem goes so."""
    page = _Page()
    page.head(100, up=0)
    assert page.read("note_4", "note_16") == [("upper", 100)]
    assert page.read("note_16", "note_4") == [("upper2", 100)]
    assert page.read("note_4", "note_4") == [("upper", 100)]
    page = _Page()
    page.head(100, down=2)
    assert page.read("note_16", "note_16") == [("upper2", 100)]


def test_a_white_note_stays_where_no_white_head_was_found():
    page = _Page()
    page.head(100, up=1)
    assert page.read("note_8", "note_2") == [("upper", 100), ("upper2", 100)]


@pytest.mark.parametrize(
    "other",
    [
        {"x": 122, "y": Y - 8},  # the next step
        {"x": 150},  # the next note
        {"x": 122, "up": None, "down": 0},  # its stem goes the same way
    ],
)
def test_a_head_that_is_not_the_other_voices_is_not_taken(other):
    page = _Page()
    page.head(100, down=2)
    page.head(**({"up": 0} | other))
    assert page.read("note_4", "note_16") == [("upper2", 100)]


def test_a_head_that_has_a_note_is_not_taken():
    page = _Page()
    page.head(100, down=2)
    page.head(122, up=0)
    known = _Symbol("note_4", "upper", (122.0, float(Y)))
    assert page.read("note_4", "note_16", known) == [("upper2", 100), ("upper", 122)]


def test_two_notes_of_one_voice_are_left_alone():
    page = _Page()
    page.head(100, up=0)
    group = [_Symbol("note_4", "upper"), _Symbol("note_4", "upper")]
    with_a_head_each([group], page.heads, [(100.0, float(Y))], page.ink > 0, SPACE)
    assert len(group) == 2
