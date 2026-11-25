"""Note names for reading: letters or solfège."""

import pytest

from euterpes.core.naming import LETTERS, SOLFEGE, SYLLABLES, named


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("C", "Do"),
        ("F♯5", "Fa♯5"),
        ("B♭4", "Si♭4"),
        ("G major", "Sol major"),
        ("E flat minor", "Mi flat minor"),
        ("A4", "La4"),
    ],
)
def test_solfege_changes_the_letter_and_leaves_the_rest(text, expected):
    assert named(text, SOLFEGE) == expected


def test_letters_and_other_words_are_left_alone():
    assert named("F♯5", LETTERS) == "F♯5"
    for text in ("Allegro", "Bar 5", "Dolce", "", "–", "Fine", "x"):
        assert named(text, SOLFEGE) == text


def test_every_letter_has_its_syllable_and_do_is_c():
    assert list(SYLLABLES) == list("CDEFGAB")
    assert SYLLABLES["C"] == "Do" and SYLLABLES["A"] == "La"
