"""Tempo marks an engine reads as words: ``J 120``, ``Moderato (J = 80)``."""

from fractions import Fraction

import pytest

from euterpes.core.importers.tempo_text import metronome_words


@pytest.mark.parametrize(
    ("text", "words", "beat", "speed"),
    [
        ("J 120", "", Fraction(1, 4), 120),
        ("J = 120", "", Fraction(1, 4), 120),
        ("♩ = 80", "", Fraction(1, 4), 80),
        ("Moderato (J = 80)", "Moderato", Fraction(1, 4), 80),
        ("Allegro J=132", "Allegro", Fraction(1, 4), 132),
        ("♪ = 160", "", Fraction(1, 8), 160),
        ("J. = 56", "", Fraction(3, 8), 56),
    ],
)
def test_a_drawn_note_and_a_number_is_a_tempo(text, words, beat, speed):
    found = metronome_words(text)
    assert found is not None
    assert (found.words, found.beat, found.per_minute) == (words, beat, speed)


@pytest.mark.parametrize("text", ["Allegro", "Bar 12", "dolce 3", "1685", "p 4", "Allegro 120", ""])
def test_other_words_are_not(text):
    assert metronome_words(text) is None
