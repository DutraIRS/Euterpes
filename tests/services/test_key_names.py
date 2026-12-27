"""A key is named in a list as its language writes keys."""

from __future__ import annotations

import pytest

from euterpes import i18n
from euterpes.core.pitch import Key
from euterpes.services.key_names import key_name


@pytest.fixture
def language():
    yield i18n.load
    i18n.load("en")


@pytest.mark.parametrize(
    ("code", "named"),
    [("en", "E♭ major"), ("de", "E♭-Dur"), ("ja", "E♭長調"), ("ko", "E♭장조")],
)
def test_the_two_parts_of_a_key_are_joined_as_the_language_does(language, code, named):
    """Every language had the English space, which Japanese does not write: "E♭ 長調"."""
    language(code)
    assert key_name(Key(-3), "letters", i18n._) == named


def test_the_note_is_named_in_the_naming_system_asked_for():
    assert key_name(Key(-2), "german") == "B major"
    assert key_name(Key(5), "german") == "H major"
    assert key_name(Key(3, "minor"), "solfege") == "Fa♯ minor"
