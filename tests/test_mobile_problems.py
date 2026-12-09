"""The Android app's list of problems: what the desktop marks in the text, told with the text."""

from __future__ import annotations

import json

import pytest

from euterpes import i18n, mobile


@pytest.fixture(autouse=True)
def fresh(monkeypatch: pytest.MonkeyPatch):
    """No score open, and the app's words in English again afterwards."""
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    yield
    i18n.load("en")


def marks(text: str) -> list[dict]:
    return json.loads(mobile.open_text(text))["marks"]


def test_a_text_that_reads_well_has_none():
    assert marks("\\relative c' { c4 d e f | g1 }") == []


def test_errors_and_warnings_in_the_text_s_order_with_their_lines():
    text = "\\relative c' { c4 d e f |\n  g2 a4 b c8 d e f g1 | c,='4 q }"
    found = marks(text)
    assert [(each["line"], each["error"]) for each in found] == [(2, False), (2, False), (2, True)]
    bar, octave, repeat = found
    assert bar["message"] == "Bar check failed: the bar is not full here"
    assert octave["message"] == "Octave check failed; corrected"
    assert repeat["message"] == "q has no chord before it to repeat"
    assert text[repeat["start"] : repeat["end"]] == "q"
    assert repeat["written"] == "g2 a4 b c8 d e f g1 | c,='4 q }"


def test_a_long_line_is_cut_to_what_is_around_the_problem():
    line = "  { " + "r4 " * 300 + "q8 " + "r4 " * 300 + "}"
    (repeat,) = [each for each in marks(line) if each["error"]]
    shown = repeat["written"]
    assert len(shown) == 202
    assert shown.startswith("…") and shown.endswith("…")
    assert "r4 q8 r4" in shown


def test_a_long_line_s_start_and_end_are_not_marked_as_cut():
    first, last = [each for each in marks("{ q8 " + "r4 " * 300 + "q8 }") if each["error"]]
    assert first["written"].startswith("{ q8 ") and first["written"].endswith("…")
    assert last["written"].startswith("…") and last["written"].endswith("q8 }")


def test_many_problems_on_one_line_do_not_carry_the_line_each_time():
    out = mobile.open_text("{ " + "q " * 3000 + "}")
    assert len(out) < 400 * len(json.loads(out)["marks"]) + 10_000


def test_the_count_of_errors_alone_is_kept():
    shown = json.loads(mobile.open_text("\\relative c' { c4 d |\n e f g a b | q }"))
    assert shown["problems"] == 1
    assert len(shown["marks"]) == 3  # a bar too short, a bar too long, and the error


def test_notes_for_the_reader_alone_are_left_out():
    # An unknown command is read on, and the desktop marks nothing for it.
    assert marks("\\relative c' { c4 \\foo d e f }") == []


def test_places_are_counted_as_kotlin_counts_them():
    text = "% 🎵 a tune\n\\relative c' { c4 d e q }"
    (repeat,) = marks(text)
    # The note symbol takes two of Kotlin's units, one of Python's.
    assert text[repeat["start"] - 1 : repeat["end"] - 1] == "q"
    assert repeat["line"] == 2


def test_a_place_at_the_very_end_stays_inside_the_text():
    text = "\\relative c' { c4 d e f | g1"
    (brace,) = marks(text)
    assert brace["error"]
    assert 0 <= brace["start"] < brace["end"] <= len(text)


def test_messages_are_in_the_app_s_language():
    i18n.load("de")
    (repeat,) = marks("\\relative c' { c4 d e q }")
    assert repeat["message"] == i18n._("q has no chord before it to repeat")
    assert repeat["message"] != "q has no chord before it to repeat"


def test_an_edit_tells_the_problems_too():
    mobile.open_text("\\relative c' { c4 d e f }")
    assert json.loads(mobile.set_text("\\relative c' { c4 d e q }"))["marks"][0]["error"]
