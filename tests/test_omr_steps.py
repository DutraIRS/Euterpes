"""How high a note stands on its staff, and which note it is."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from euterpes.omr_accidentals import PLAIN
from euterpes.omr_lines import Lines
from euterpes.omr_steps import (
    NOT_TOLD,
    as_high_as_written,
    with_steps_as_printed,
    with_the_clef_in_force,
)
from euterpes.omr_words import Staff

SPACE = 20
UPPER, LOWER = (
    Lines(Staff(50, top, 950, top + 80), (50,), (top,), SPACE) for top in (100.0, 340.0)
)
"""The two staves of a piano, their lines 20 pixels apart."""


@dataclass
class _Symbol:
    rhythm: str
    image_coordinates: tuple[float, float] | None = None
    pitch: str = "."
    position: str = "."
    lift: str = "_"


def _hand(clef: str, position: str, *notes: tuple[str, float, float]) -> list[_Symbol]:
    return [
        _Symbol(clef, (60, 140), "_", position.rstrip("2")),  # a clef is both voices'
        *(_Symbol("note_8", (x, y), pitch, position) for pitch, x, y in notes),
    ]


@pytest.mark.parametrize(
    ("clef", "position", "pitch", "seen", "height"),
    [
        ("clef_G2", "upper", "G4", 175, 160),  # on the clef's own line, the second from below
        ("clef_G2", "upper", "C4", 230, 200),  # a ledger line under the staff
        ("clef_G2", "upper2", "A5", 60, 80),  # a second voice's, over it
        ("clef_F4", "lower", "F3", 395, 360),
        ("clef_F4", "lower", "C4", 300, 320),  # nearer the other hand's notes than its own
        ("clef_C3", "upper", "C4", 175, 140),
    ],
)
def test_a_note_is_as_high_as_its_pitch_is_on_its_staff(clef, position, pitch, seen, height):
    voice = _hand(clef, position, (pitch, 300, seen))
    placed = as_high_as_written(voice, [UPPER, LOWER], SPACE)
    assert placed[1].image_coordinates == (300, height)
    assert voice[1].image_coordinates == (300, seen)  # what homr read is not changed


def test_the_height_follows_a_change_of_clef_in_the_same_hand():
    voice = [
        *_hand("clef_F4", "lower", ("C3", 200, 390)),
        *_hand("clef_G2", "lower", ("G4", 400, 390)),
    ]
    placed = as_high_as_written(voice, [UPPER, LOWER], SPACE)
    assert [each.image_coordinates for each in placed[1::2]] == [(200, 390), (400, 400)]


def test_a_note_seen_far_from_where_its_pitch_is_stays_where_it_was_seen():
    """homr has the pitch wrong, or the clef: an octave is three and a half spaces."""
    voice = _hand("clef_G2", "upper", ("G5", 300, 160))
    assert as_high_as_written(voice, [UPPER, LOWER], SPACE) == voice


def test_a_rest_and_a_note_before_any_clef_stay_where_they_were_seen():
    voice = [_Symbol("note_8", (200, 150), "G4", "upper"), _Symbol("rest_8", (300, 150), "_")]
    assert as_high_as_written(voice, [UPPER, LOWER], SPACE) == voice


def test_a_note_seen_far_from_its_pitch_is_on_the_staff_of_the_notes_beside_it():
    """homr is surer of the pitch: seen anywhere, a low note of the left hand is one."""
    voice = _hand("clef_F4", "lower", ("F3", 200, 362), ("D2", 300, 300), ("G2", 400, 418))
    placed = as_high_as_written(voice, [UPPER, LOWER], SPACE)
    assert [each.image_coordinates for each in placed[1:]] == [(200, 360), (300, 450), (400, 420)]


def test_the_notes_of_another_line_do_not_say_which_staff_a_note_is_on():
    voice = _hand("clef_F4", "lower", ("F3", 200, 362))
    voice += [_Symbol("newline"), *_hand("clef_F4", "lower", ("D2", 300, 290))]
    assert as_high_as_written(voice, [UPPER, LOWER], SPACE)[-1].image_coordinates == (300, 290)


def _read(key: int, *notes: tuple[Any, ...], heads: bool = True) -> list[str]:
    """What notes are at last, each homr's pitch and alteration and how high its head stands.

    A note may have what is printed before its head as well.
    """
    voice = [_Symbol(f"keySignature_{key}"), _Symbol("clef_G2", (60, 140), "_", "upper")]
    before: dict[Any, str | None] = {}
    for at, (pitch, lift, y, *sign) in enumerate(notes):
        if pitch == "|":
            voice.append(_Symbol("barline"))
        else:
            voice.append(_Symbol("note_8", (100 + 40 * at, y), pitch, "upper", lift))
            before[100 + 40 * at, y] = sign[0] if sign else None
    out = with_steps_as_printed(voice, [UPPER, LOWER], before if heads else {})
    return [each.pitch + each.lift.strip("_") for each in out if each.rhythm == "note_8"]


def test_a_note_is_the_one_its_head_stands_on():
    assert _read(0, ("B4", "_", 140), ("B4", "_", 130), ("C6", "_", 60)) == ["B4", "C5", "C6"]
    assert _read(0, ("F2", "_", 280)) == ["B2"]  # far under the staff homr is out by more


def test_a_note_far_off_is_on_the_staff_of_its_hands_other_notes():
    """homr took a treble clef's low notes for a bass clef's: the upper staff has those nearer."""
    notes = ("B4", "_", 380), ("C5", "_", 370), ("E1", "_", 490)
    assert _read(0, *notes) == ["B4", "C5", "E3"]


def test_one_note_far_off_does_not_move_the_hand_to_another_staff():
    notes = ("E1", "_", 490), ("E1", "_", 490), ("B4", "_", 380)  # one is sure, two are not
    assert _read(0, *notes) == ["E3", "E3", "B4"]


def test_no_note_is_put_under_the_lowest_there_is():
    assert _read(0, ("B4", "_", 380), ("C0", "_", 740)) == ["B4", "C0"]


def test_a_note_seen_at_no_head_stays_what_homr_took_it_for():
    assert _read(0, ("B4", "_", 130), heads=False) == ["B4"]


def test_a_head_between_a_line_and_a_space_tells_nothing():
    assert _read(0, ("B4", "_", 125.5)) == ["B4"]


@pytest.mark.parametrize(
    ("key", "homr", "y", "note"),
    [
        (-3, ("C5", "_"), 140, "B4b"),  # as the key alters it
        (-3, ("B4", "b"), 130, "C5"),  # and not as it altered the note homr had
        (2, ("E5", "_"), 100, "F5#"),
        (-3, ("C5", "#"), 140, "B4#"),  # an accidental homr saw at it is still at it
    ],
)
def test_a_note_put_on_its_step_is_altered_as_the_key_says(key, homr, y, note):
    assert _read(key, (*homr, y)) == [note]


def test_a_note_put_on_its_step_is_altered_as_the_one_before_it_in_the_bar():
    assert _read(0, ("B4", "b", 140), ("C5", "_", 140)) == ["B4b", "B4b"]
    assert _read(0, ("B4", "b", 140), ("|", "", 0), ("C5", "_", 140)) == ["B4b", "B4"]


def test_the_sign_printed_before_a_head_is_the_notes():
    assert _read(0, ("B4", "_", 140, "bb"), ("B4", "b", 140, "N")) == ["B4bb", "B4N"]
    assert _read(-2, ("B4", "b", 140, "#")) == ["B4#"]


@pytest.mark.parametrize("sign", ["N", "#"])
def test_a_sign_holds_for_what_is_right_of_it_at_its_moment(sign):
    voice = [_Symbol("keySignature_-1"), _Symbol("clef_G2", (60, 140), "_", "upper")]
    places = {(130, 140): PLAIN, (104, 140): sign}  # two voices, the right one read first
    second = [_Symbol("note_8", place, "B4", "upper", "_") for place in places]
    voice += [_Symbol("note_8", (60, 120), "D5", "upper", "_")]
    voice += [second[0], _Symbol("chord"), second[1], _Symbol("note_8", (160, 120), "D5", "upper")]
    out = with_steps_as_printed(voice, [UPPER, LOWER], places)
    assert [each.image_coordinates for each in out] == [each.image_coordinates for each in voice]
    assert [each.lift for each in out if each.pitch == "B4"] == [sign, sign]


def test_with_no_sign_printed_the_key_and_the_bar_say_how_a_note_is_altered():
    assert _read(0, ("B4", "#", 140, PLAIN)) == ["B4"]
    assert _read(-1, ("B4", "_", 140, PLAIN)) == ["B4b"]
    assert _read(0, ("B4", "_", 140, "b"), ("B4", "_", 140, PLAIN)) == ["B4b", "B4b"]


def test_a_note_nobody_read_is_altered_as_the_key_and_the_bar_say_where_no_sign_is_sure():
    assert _read(-1, ("C4", NOT_TOLD, 140)) == ["B4b"]
    assert _read(0, ("B4", "#", 140, "#"), ("C4", NOT_TOLD, 140)) == ["B4#", "B4#"]
    assert _read(-1, ("C4", NOT_TOLD, 140, "N")) == ["B4N"]


def test_a_note_put_in_at_a_small_head_is_the_one_its_head_stands_on():
    assert _read(-1, ("C4", NOT_TOLD, 140), heads=False) == ["B4b"]


def test_no_note_is_left_with_an_alteration_that_is_not_told():
    voice = [_Symbol("clef_G2", (60, 140), "_", "upper")]
    voice.append(_Symbol("note_8", (100, 140), "C4", "upper", NOT_TOLD))
    assert with_steps_as_printed(voice, [UPPER, LOWER], {})[-1].lift == "_"


def test_a_note_without_a_pitch_is_the_one_its_head_stands_on_and_none_where_no_head_is():
    voice = [_Symbol("clef_G2", (60, 140), "_", "upper"), _Symbol("note_8", (100, 140), "B4")]
    for place, pitch in (((100, 140), "_"), ((140, 130), "_"), ((180, 180), ".")):
        voice += [_Symbol("chord"), _Symbol("note_8", place, pitch)]
    voice.append(_Symbol("rest_8", (300, 140), "_"))
    for symbol in voice[1:]:
        symbol.position = "upper" if symbol.rhythm != "chord" else "."
    heads = {(100, 140): PLAIN, (140, 130): PLAIN}
    out = with_steps_as_printed(voice, [UPPER, LOWER], heads)
    said = [each.rhythm + (each.pitch if "note" in each.rhythm else "") for each in out]
    assert said == ["clef_G2", "note_8B4", "chord", "note_8C5", "rest_8"]
    assert voice[5].pitch == "_"  # what homr read is not changed


def test_a_tie_carries_an_alteration_over_the_bar_line():
    first, over = ("B4", "b", 140, "b"), ("B4", "b", 140, PLAIN)
    assert _read(0, first, ("|", "", 0), over) == ["B4b", "B4b"]
    assert _read(0, first, ("|", "", 0), ("B4", "#", 140, PLAIN)) == ["B4b", "B4"]
    assert _read(0, first, ("|", "", 0), ("C5", "_", 130), ("|", "", 0), over)[-1] == "B4"


def _in_force(*symbols: str, printed: bool = False) -> str:
    """What is left of lines of music, each symbol ``upper:note_4:A3`` or a clef, all in G major."""
    voice = [_Symbol("clef_G2", (60, 140), "_", "upper"), _Symbol("keySignature_1")]
    voice.append(_Symbol("clef_F4", (60, 380), "_", "lower"))
    for each in symbols:
        position, rhythm, pitch = (
            (*each.split(":"), ".", ".")[:3] if ":" in each else (".", each, ".")
        )
        lift = pitch[2:] or "_"
        voice.append(_Symbol(rhythm, (100, 140), pitch[:2], position, lift))
    left = with_the_clef_in_force(voice, lambda _clef: printed)
    assert left[:3] == voice[:3]
    said = {"clef": lambda each: each.rhythm, "note": lambda each: each.pitch + each.lift}
    return " ".join(said.get(each.rhythm[:4], lambda each: each.rhythm)(each) for each in left[3:])


def test_a_line_goes_on_in_the_clef_before_it_where_the_one_read_is_not_printed():
    line = ("newline", "upper:clef_F4", "upper:note_4:G3", "upper:note_4:A3", "upper:note_4:A3b")
    assert _in_force(*line) == "newline E5_ F5# F5b"  # as the key has each, but for a sign's
    assert _in_force(*line, "upper:note_4:A3b") == "newline E5_ F5# F5b F5b"
    assert _in_force(*line, printed=True) == "newline clef_F4 G3_ A3_ A3b"


def test_the_line_after_the_first_may_begin_with_a_made_up_clef_too():
    lines = ("upper:note_4:G4", "newline", "upper:clef_F4", "upper:note_4:G3")
    assert _in_force(*lines) == "G4_ newline E5_"


def test_a_sign_read_in_the_made_up_clef_holds_for_the_bar_as_it_did_there():
    line = ("newline", "upper:clef_F4", "upper:note_4:G3#", "upper:note_4:G3")
    assert _in_force(*line) == "newline E5# E5_"  # the second is read with a natural


def test_a_clef_read_again_where_it_is_in_force_is_none():
    assert (
        _in_force("upper:note_4:G4", "upper:clef_G2", "upper:note_4:A4", printed=True) == "G4_ A4_"
    )


def test_the_clef_a_line_goes_back_to_after_one_made_up_was_never_left():
    lines = ("newline", "upper:clef_F4", "upper:note_4:G3", "newline", "upper:clef_G2")
    assert _in_force(*lines, "upper:note_4:G4") == "newline E5_ newline G4_"


def test_only_a_clef_that_a_line_of_its_own_hand_begins_with_may_be_made_up():
    assert _in_force("upper:rest_4", "upper:clef_F4", "upper:note_4:G3") == "rest_4 clef_F4 G3_"
    other = ("lower:note_4:C3", "upper:clef_F4", "upper:note_4:G3", "lower:note_4:C3")
    assert _in_force(*other) == "C3_ E5_ C3_"
