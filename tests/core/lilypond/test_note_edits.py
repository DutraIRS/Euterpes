"""Editing notes on the staff: each edit changes what it means to, and no other note."""

from fractions import Fraction

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from euterpes.core.duration import Duration
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import (
    EditError,
    add_to_chord,
    fill_rest,
    insert_after,
    insert_command,
    move,
    set_alteration,
    set_duration,
    set_dynamic,
    set_pitch,
    to_rest,
    toggle_dot,
    toggle_mark,
)
from euterpes.core.pitch import Pitch

QUARTER, EIGHTH, HALF = Duration(2), Duration(3), Duration(1)


def _events(text):
    return list(parse(text).score.events())


def _id(text, index):
    return _events(text)[index].id


def _edit(text, operation, index, *arguments):
    document = parse(text)
    return operation(document, _id(text, index), *arguments).apply(text)


def _pitches(text):
    return ["+".join(n.pitch.name() for n in e.notes) if e.notes else "r" for e in _events(text)]


def test_a_new_pitch_keeps_the_next_note_in_its_octave():
    text = r"\relative c' { c4 g c }"  # G3, then C4
    edited = _edit(text, set_pitch, 0, 0, Pitch.parse("E4"))
    assert edited == r"\relative c' { e4 g, c }"
    assert _pitches(edited) == ["E4", "G3", "C4"]


def test_moving_a_note_follows_the_key_signature_and_octaves_keep_accidentals():
    text = r"\relative c' { \key g \major e4 bes }"
    assert _pitches(text) == ["E4", "Bb3"]  # B flat is a fourth below E
    assert _pitches(_edit(text, move, 0, 0, 1)) == ["F#4", "Bb3"]
    assert _pitches(_edit(text, move, 1, 0, 7)) == ["E4", "Bb4"]


def test_an_accidental_changes_only_the_alteration():
    assert _edit(r"{ c'4 d' }", set_alteration, 0, 0, 1) == r"{ cis'4 d' }"


def test_english_names_stay_english():
    text = r'\language "english" { c4 d }'
    assert _edit(text, set_alteration, 1, 0, -1) == r'\language "english" { c4 df }'


def test_a_shorter_value_leaves_rests_and_the_next_note_keeps_its_length():
    assert _edit(r"{ c'2 d'2 }", set_duration, 0, QUARTER) == r"{ c'4 r4 d'2 }"
    edited = _edit(r"{ c'4 d' e' f' }", set_duration, 1, EIGHTH)
    assert edited == r"{ c'4 d'8 r8 e'4 f' }"
    assert [e.length for e in _events(edited)][3:] == [Fraction(1, 4)] * 2


def test_a_dot_comes_and_goes():
    dotted = _edit(r"{ c'4 d'4 }", toggle_dot, 0)
    assert dotted.startswith(r"{ c'4.")
    assert _edit(dotted, toggle_dot, 0).startswith(r"{ c'4 ")


def test_a_note_becomes_a_rest_and_the_next_note_keeps_its_octave():
    edited = _edit(r"\relative c' { c4 e g c }", to_rest, 1)
    assert _pitches(edited) == ["C4", "r", "G4", "C5"]


def test_a_rest_is_taken_out():
    assert _edit(r"{ c'4 r4 d'4 }", to_rest, 1) == r"{ c'4 d'4 }"


def test_a_note_fills_a_rest_and_rests_fill_the_rest_of_it():
    assert _edit(r"{ c'4 r2. }", fill_rest, 1, Pitch.parse("E4"), QUARTER) == r"{ c'4 e'4 r2 }"
    assert _edit(r"{ c'4 r2. }", fill_rest, 1, Pitch.parse("E4")) == r"{ c'4 e'2. }"


def test_a_note_goes_into_one_bar_of_a_bar_rest():
    edited = _edit(r"{ R1*3 }", fill_rest, 1, Pitch.parse("G4"), HALF)
    assert edited == r"{ R1 g'2 r2 R1 }"


def test_a_note_written_after_another_keeps_the_next_notes_length():
    edited = _edit(r"\relative c' { c4 e }", insert_after, 0, Pitch.parse("D4"), EIGHTH)
    assert edited == r"\relative c' { c4 d8 e4 }"


def test_pitches_are_added_to_make_a_chord():
    chord = _edit(r"{ c'4 }", add_to_chord, 0, Pitch.parse("E4"))
    assert chord == r"{ <c' e'>4 }"
    assert _edit(chord, add_to_chord, 0, Pitch.parse("G4")) == r"{ <c' e' g'>4 }"
    with pytest.raises(EditError):
        _edit(chord, add_to_chord, 0, Pitch.parse("E4"))


def test_marks_and_ties_come_and_go():
    marked = _edit(r"{ c'4 d' }", toggle_mark, 0, "staccato")
    assert marked == r"{ c'4-. d' }"
    assert _edit(marked, toggle_mark, 0, "staccato") == r"{ c'4 d' }"
    assert _edit(r"{ c'4 c' }", toggle_mark, 0, "tie") == r"{ c'4~ c' }"
    assert _edit(r"{ c'4 d' }", toggle_mark, 1, "fermata") == r"{ c'4 d'\fermata }"


def test_a_dynamic_is_added_replaced_and_taken_away():
    loud = _edit(r"{ c'4 }", set_dynamic, 0, "f")
    assert loud == r"{ c'4\f }"
    assert _edit(loud, set_dynamic, 0, "pp") == r"{ c'4\pp }"
    assert _edit(loud, set_dynamic, 0, "f") == r"{ c'4 }"


def test_clefs_replace_the_one_before_a_note_and_times_go_to_the_bar():
    assert _edit(r"{ c'4 d' }", insert_command, 1, r"\clef bass") == r"{ c'4 \clef bass d' }"
    assert _edit(r"{ \clef treble c'4 }", insert_command, 0, r"\clef bass") == r"{ \clef bass c'4 }"
    timed = _edit(r"{ c'4 d' e' f' }", insert_command, 2, r"\time 3/4")
    assert timed.startswith(r"{ \time 3/4 c'4")


NAMES = st.sampled_from(["c", "d", "e", "f", "g", "a", "b"])
MARKS = st.sampled_from(["", "", "'", ","])
VALUES = st.sampled_from(["", "", "4", "8", "2"])


@settings(max_examples=120, deadline=None)
@given(
    st.lists(st.tuples(NAMES, MARKS, VALUES), min_size=3, max_size=8),
    st.data(),
)
def test_an_edit_never_changes_a_note_it_did_not_touch(notes, data):
    text = r"\relative c' { c4 " + " ".join(n + m + v for n, m, v in notes) + " }"
    events = _events(text)
    index = data.draw(st.integers(0, len(events) - 1))
    operation = data.draw(st.sampled_from(["pitch", "move", "rest", "mark", "after"]))
    document = parse(text)
    target = events[index]
    if operation == "pitch":
        edit = set_pitch(
            document, target.id, 0, Pitch.parse(data.draw(st.sampled_from(["A3", "F5"])))
        )
    elif operation == "move":
        edit = move(document, target.id, 0, data.draw(st.sampled_from([-3, -1, 1, 4, 7])))
    elif operation == "rest":
        edit = to_rest(document, target.id)
    elif operation == "mark":
        edit = toggle_mark(document, target.id, "accent")
    else:
        edit = insert_after(document, target.id, Pitch.parse("B4"), EIGHTH)
    after = _events(edit.apply(text))
    before_others = [(e.notes[0].pitch, e.length) for i, e in enumerate(events) if i != index]
    if operation == "after":
        after = after[: index + 1] + after[index + 2 :]
    after_others = [
        (e.notes[0].pitch if e.notes else None, e.length) for i, e in enumerate(after) if i != index
    ]
    assert after_others == before_others
