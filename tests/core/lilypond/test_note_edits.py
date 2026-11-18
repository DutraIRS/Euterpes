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


def test_breath_mordent_turn_and_segno_can_be_added_and_taken_away():
    assert _edit(r"{ c'4 d' }", toggle_mark, 0, "breathe") == r"{ c'4\breathe d' }"
    assert _edit(r"{ c'4 d' }", toggle_mark, 0, "mordent") == r"{ c'4\mordent d' }"
    assert _edit(r"{ c'4 d' }", toggle_mark, 0, "turn") == r"{ c'4\turn d' }"
    assert _edit(r"{ c'4 d' }", toggle_mark, 0, "segno") == r"{ c'4\segno d' }"
    assert _edit(r"{ c'4\mordent d' }", toggle_mark, 0, "mordent") == r"{ c'4 d' }"


def test_text_can_be_added_replaced_and_cleared():
    from euterpes.core.lilypond.note_edits import set_text_mark

    marked = _edit(r"{ c'4 d' }", set_text_mark, 0, "cresc.")
    assert marked == r"{ c'4-\markup { cresc. } d' }"
    replaced = _edit(marked, set_text_mark, 0, "dim.")
    assert replaced == r"{ c'4-\markup { dim. } d' }"
    cleared = _edit(replaced, set_text_mark, 0, "")
    assert cleared == r"{ c'4 d' }"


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


# Several notes at once ---------------------------------------------------------------------

from euterpes.core.lilypond.note_edits import (  # noqa: E402
    clips_text,
    copy_events,
    delete_many,
    key_interval,
    move_many,
    paste_after,
    transpose,
)
from euterpes.core.pitch import Interval, Key  # noqa: E402


def _ids(text, *indexes):
    events = _events(text)
    return [events[i].id for i in indexes]


def test_a_selection_moves_together_and_the_rest_keeps_its_pitch():
    text = r"\relative c' { c4 d e f g a }"
    edit = move_many(parse(text), _ids(text, 1, 2, 3), 1)
    assert _pitches(edit.apply(text)) == ["C4", "E4", "F4", "G4", "G4", "A4"]


def test_deleting_a_selection_leaves_rests_and_the_other_octaves_alone():
    text = r"\relative c' { c4 e g c }"
    edit = delete_many(parse(text), _ids(text, 1, 2))
    assert _pitches(edit.apply(text)) == ["C4", "r", "r", "C5"]


def test_the_whole_score_transposes_with_its_key_signature():
    text = r"\relative c' { \key g \major g4 a b d }"
    major_second = Interval(1, 2)
    edited = transpose(parse(text), major_second).apply(text)
    assert r"\key a \major" in edited
    assert _pitches(edited) == ["A3", "B3", "C#4", "E4"]


def test_transposing_spells_by_the_interval_not_the_key():
    text = r"{ bes'4 f'' }"
    edited = transpose(parse(text), Interval(2, 4)).apply(text)  # up a major third
    assert _pitches(edited) == ["D5", "A5"]


def test_a_selection_transposes_down_an_octave_and_a_fifth():
    text = r"\relative c'' { c4 e g c }"
    edited = transpose(parse(text), Interval(-4, -7), _ids(text, 0, 1)).apply(text)
    assert _pitches(edited)[:2] == ["F4", "A4"] and _pitches(edited)[2:] == ["G5", "C6"]


def test_key_interval_takes_the_nearest_way():
    assert key_interval(Key(0), Key(2)) == Interval(1, 2)  # C to D major: up a tone
    assert key_interval(Key(0), Key(-1)) == Interval(3, 5)  # C to F: up a fourth


def test_copy_paste_respells_for_where_the_notes_land():
    text = r"\relative c' { c4 d e f | g a b c }"
    clips = copy_events(parse(text), _ids(text, 0, 1, 2))
    assert [c.pitches[0].name() for c in clips] == ["C4", "D4", "E4"]
    last = _ids(text, 7)[0]
    edited = paste_after(parse(text), last, clips).apply(text)
    assert _pitches(edited)[-3:] == ["C4", "D4", "E4"]
    assert clips_text(clips).startswith(r"\fixed c' {")


def test_copying_from_two_staves_is_refused():
    text = r"<< \new Staff { c'4 d' } \new Staff { e'4 f' } >>"
    with pytest.raises(EditError):
        copy_events(parse(text), _ids(text, 0, 2))
