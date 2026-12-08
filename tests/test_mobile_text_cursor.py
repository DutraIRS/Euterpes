"""The Android app's text and score following each other's cursor, as the desktop's do."""

from __future__ import annotations

import json

import pytest

from euterpes import mobile


@pytest.fixture(autouse=True)
def fresh(monkeypatch: pytest.MonkeyPatch):
    """No score open."""
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())


def ids() -> list[int]:
    return [event.id for event in mobile._current().score.events()]


def test_the_note_under_the_cursor_is_found():
    text = "{ c'4 <e' g'>4 r2 }"
    mobile.open_text(text)
    first, chord, rest = ids()
    assert mobile.text_event(text.index("c'")) == str(first)
    assert mobile.text_event(text.index("g'")) == str(chord)  # one of a chord's notes: the chord
    assert mobile.text_event(text.index("r2") + 1) == str(rest)
    assert mobile.text_event(0) == "-1"  # the brace holds no note


def test_a_note_s_place_in_the_text_is_given():
    text = "{ c'4 <e' g'>4 }"
    mobile.open_text(text)
    first, chord = ids()
    start, end = json.loads(mobile.event_text(chord))
    assert text[start:end].startswith("<e' g'>")
    assert json.loads(mobile.event_text(first))[0] == text.index("c'")
    assert json.loads(mobile.event_text(9999)) == []


def test_places_are_counted_as_kotlin_counts_them():
    # 🎵 is two code units in Kotlin, one character in Python: the places after it shift by one.
    text = "{ c'4^\\markup { \"🎵\" } d'4 }"
    mobile.open_text(text)
    second = ids()[1]
    units = text.index("d'") + 1
    assert mobile.text_event(units) == str(second)
    assert json.loads(mobile.event_text(second))[0] == units
