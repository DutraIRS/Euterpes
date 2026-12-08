"""Note names for reading: letters, German letters or solfège."""

import pytest

from euterpes.core.naming import GERMAN, LETTERS, SOLFEGE, SYLLABLES, SYSTEMS, named


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("B4", "H4"),
        ("B", "H"),
        ("B♭4", "B4"),
        ("B♭ major", "B major"),
        ("B♯3", "H♯3"),
        ("B𝄫", "H𝄫"),
        ("E♭ minor", "E♭ minor"),
        ("A4", "A4"),
        ("Bar 5", "Bar 5"),
    ],
)
def test_german_letters_call_b_h_and_b_flat_b(text, expected):
    assert named(text, GERMAN) == expected


def test_the_three_systems_are_offered():
    assert SYSTEMS == (LETTERS, GERMAN, SOLFEGE)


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
