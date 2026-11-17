"""Note names in every language LilyPond reads, and their spelling."""

import pytest

from euterpes.core.lilypond.names import (
    DUTCH,
    ENGLISH,
    GERMAN,
    LANGUAGES,
    language_named,
    language_of_include,
    note_name,
    spell,
)


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("c", (0, 0)),
        ("cis", (0, 1)),
        ("bes", (6, -1)),
        ("es", (2, -1)),
        ("ees", (2, -1)),
        ("as", (5, -1)),
        ("aes", (5, -1)),
        ("aeses", (5, -2)),
        ("fisis", (3, 2)),
    ],
)
def test_dutch_names(word, expected):
    assert note_name(word, DUTCH) == expected


@pytest.mark.parametrize(
    ("word", "expected"),
    [("bf", (6, -1)), ("cs", (0, 1)), ("fss", (3, 2)), ("ex", (2, 2)), ("g-flat", (4, -1))],
)
def test_english_names(word, expected):
    assert note_name(word, ENGLISH) == expected


def test_german_names_call_b_flat_b_and_b_natural_h():
    assert note_name("b", GERMAN) == (6, -1)
    assert note_name("h", GERMAN) == (6, 0)
    assert note_name("his", GERMAN) == (6, 1)
    assert note_name("es", GERMAN) == (2, -1)
    assert note_name("bes", GERMAN) is None


@pytest.mark.parametrize(
    ("word", "language", "expected"),
    [
        ("sib", "italiano", (6, -1)),
        ("dod", "italiano", (0, 1)),
        ("sol", "francais", (4, 0)),
        ("ré", "francais", (1, 0)),
        ("fas", "espanol", (3, 1)),
        ("lak", "vlaams", (5, 1)),
    ],
)
def test_solfege_names(word, language, expected):
    assert note_name(word, language) == expected


def test_rests_and_other_words_are_not_note_names():
    for word in ("r", "R", "s", "q", "x", "visibility", ""):
        assert note_name(word, DUTCH) is None


def test_includes_and_language_names_switch_languages():
    assert language_of_include("english.ly") == ENGLISH
    assert language_of_include("ly/deutsch.ly") == GERMAN
    assert language_of_include("articulate.ly") is None
    assert language_named("español") == "espanol"
    assert language_named("klingon") is None


@pytest.mark.parametrize("language", sorted(LANGUAGES))
def test_every_spelling_reads_back_as_itself(language):
    for step in range(7):
        for alter in (-2, -1, 0, 1, 2):
            assert note_name(spell(step, alter, language), language) == (step, alter)
