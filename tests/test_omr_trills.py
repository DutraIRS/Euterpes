"""The letters over a note are its trill; a digit there is none, unless both are printed."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy
import pytest

from euterpes.omr_ornaments import Ornament
from euterpes.omr_trills import is_trill, trills_read, without_digits_as_trills
from euterpes.omr_words import Line

SPACE = 20
LINES = [(20.0, 100.0), (200.0, 280.0)]
FOUR = Line("4", 91.0, 160.0, 109.0, 184.0, 0.99)


@dataclass
class _Symbol:
    articulation: str = "staccato_trill"
    image_coordinates: tuple[float, float] | None = (100.0, 210.0)

    def strip_articulations(self, gone: list[str]) -> tuple[list[str], _Symbol]:
        left = [each for each in self.articulation.split("_") if each not in gone]
        return gone, replace(self, articulation="_".join(left))


def _page(*boxes: tuple[int, int, int, int]) -> numpy.ndarray:
    """Dark where the boxes are, each left, top, right and bottom."""
    ink = numpy.zeros((400, 300), bool)
    for left, top, right, bottom in [(91, 160, 109, 184), *boxes]:
        ink[top:bottom, left:right] = True
    return ink


def _left(ink: numpy.ndarray, *digits: Line, symbol: _Symbol | None = None) -> str:
    voice = [symbol or _Symbol()]
    return without_digits_as_trills(voice, digits, LINES, ink, SPACE)[0].articulation


def test_a_digit_alone_over_a_note_is_no_trill_and_the_notes_other_marks_stay():
    assert _left(_page(), FOUR) == "staccato"


def test_a_trill_printed_with_its_fingering_stays():
    """The letters stand over the digit, a little apart from each other."""
    assert _left(_page((84, 120, 98, 146), (101, 126, 118, 146)), FOUR) == "staccato_trill"


def test_a_slur_or_a_beam_beside_the_digit_is_no_trill():
    assert _left(_page((20, 140, 190, 150)), FOUR) == "staccato"


@pytest.mark.parametrize(
    "digit",
    [
        replace(FOUR, score=0.82),  # as the letters of a trill are read
        replace(FOUR, left=151.0, right=169.0),  # over the next note
        replace(FOUR, top=230.0, bottom=254.0),  # under the note
    ],
)
def test_only_a_sure_digit_over_the_note_itself_tells(digit):
    assert _left(_page(), digit) == "staccato_trill"


@pytest.mark.parametrize("seen", [174.0, 158.0])
def test_a_note_homr_saw_at_the_digit_itself_has_no_trill(seen):
    assert _left(_page(), FOUR, symbol=_Symbol(image_coordinates=(102.0, seen))) == "staccato"


@pytest.mark.parametrize("text", ["tr", "dr", "br", "fr", "tr.", " tr "])
def test_the_letters_of_a_trill_are_known_however_they_are_read(text):
    assert is_trill(Line(text, 90.0, 40.0, 126.0, 80.0, 0.9))


@pytest.mark.parametrize("text", ["or", "er", "t", "b", "3", "trio", "poco tr", "r", "TR"])
def test_words_and_single_letters_are_no_trill(text):
    assert not is_trill(Line(text, 90.0, 40.0, 126.0, 80.0, 0.9))


def test_a_trill_stands_at_the_middle_of_its_letters():
    lines = [Line("dr", 90.0, 40.0, 126.0, 80.0, 0.9), FOUR]
    assert trills_read(lines) == [Ornament("trill-mark", 108.0, 60.0)]
