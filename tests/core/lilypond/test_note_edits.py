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
    move_to_staff,
    rest_of,
    set_alteration,
    set_bar_line,
    set_duration,
    set_dynamic,
    set_pitch,
    span_slur,
    to_rest,
    toggle_dot,
    toggle_mark,
)
from euterpes.core.model import slur_pairs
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


@pytest.mark.parametrize("graces", [r"\grace d'8", r"\grace { d'16 e' }"])
@pytest.mark.parametrize("clicked", ["note", "grace"])
def test_a_bar_line_can_be_set_where_grace_notes_end_the_piece(graces, clicked):
    """A grace note after the last note stands past the last bar, which used to fail."""
    text = rf"{{ c'1 {graces} }}"
    index = 0 if clicked == "note" else -1
    edited = _edit(text, set_bar_line, index, "|.")
    assert edited == rf"""{{ c'1 \bar "|." {graces} }}"""
    document = parse(edited)
    assert document.score.bars[0].barline.value == "|."
    assert _pitches(edited) == _pitches(text)
    assert _edit(edited, set_bar_line, index, "|.") == text


def test_a_bar_line_where_there_is_no_bar_is_refused():
    with pytest.raises(EditError):
        _edit(r"{ \grace d'8 }", set_bar_line, 0, "|.")


def test_document_indexes_find_events_with_the_same_source_start():
    document = parse(r"{ R1*3 }")
    events = tuple(document.score.events())

    assert document.events_in_id_order() == events
    assert tuple(document.event_by_id(event.id) for event in events) == events
    assert document.events_at_start(events[0].span.start) == events
    assert document.event_by_id(max(event.id for event in events) + 1) is None


def test_repairs_keep_notes_after_events_with_a_shared_source_start():
    text = r"\relative c' { R1*2 c4 g c }"
    edited = _edit(text, set_pitch, 2, 0, Pitch.parse("E4"))

    assert edited == r"\relative c' { R1*2 e4 g, c }"
    assert _pitches(edited) == ["r", "r", "E4", "G3", "C4"]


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


def test_a_grace_note_made_a_rest_is_taken_out_with_its_command():
    """A grace note has no rest: Delete or the rest tool takes it away, not the note after."""
    assert _edit(r"{ c'4 \acciaccatura e'8 d'4 }", to_rest, 1) == r"{ c'4 d'4 }"
    assert _edit(r"{ c'4 \appoggiatura e'8 d'4 }", rest_of, 1, EIGHTH) == r"{ c'4 d'4 }"
    assert _edit(r"{ c'4 \grace { e'16 f' } d'4 }", to_rest, 1) == r"{ c'4 \grace { f'16 } d'4 }"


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
    assert marked == r"{ c'4^\markup { cresc. } d' }"
    replaced = _edit(marked, set_text_mark, 0, "dim.")
    assert replaced == r"{ c'4^\markup { dim. } d' }"
    cleared = _edit(replaced, set_text_mark, 0, "")
    assert cleared == r"{ c'4 d' }"
    # A text Euterpes wrote before 1.3.0, with -, is still the one replaced or taken away.
    older = r"{ c'4-\markup { cresc. } d' }"
    assert _edit(older, set_text_mark, 0, "dim.") == r"{ c'4-\markup { dim. } d' }"
    assert _edit(older, set_text_mark, 0, "") == r"{ c'4 d' }"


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


SIGNED = r"{ \clef treble \key g \major \time 3/4 c'4 d' e' }"


@pytest.mark.parametrize(
    ("text", "index", "command", "written"),
    [
        (r"{ \time 4/4 c'4 d' e' f' | g'1 }", 0, r"\time 2/2", r"{ \time 2/2 c'4 d' e' f' | g'1 }"),
        (r"{ c'4 d' e' f' | \time 4/4 g'1 }", 4, r"\time 2/2", r"{ c'4 d' e' f' | \time 2/2 g'1 }"),
        (SIGNED, 0, r"\time 6/8", r"{ \clef treble \key g \major \time 6/8 c'4 d' e' }"),
        # A time signature between the note and its clef or key hides neither of them.
        (SIGNED, 0, r"\key d \major", r"{ \clef treble \key d \major \time 3/4 c'4 d' e' }"),
        (SIGNED, 0, r"\clef bass", r"{ \clef bass \key g \major \time 3/4 c'4 d' e' }"),
        # How the beats are grouped is part of the time signature it stands in.
        (r"{ \time 2,2,3 7/8 c'8 d' e' f' g' a' b' }", 0, r"\time 7/4", None),
        (r"{ \time #'(2 2 3) 7/8 c'8 d' e' f' g' a' b' }", 0, r"\time 7/4", None),
    ],
)
def test_a_time_takes_the_place_of_the_one_before_the_note_and_hides_no_clef_or_key(
    text, index, command, written
):
    new = _edit(text, insert_command, index, command)
    assert new == (written or r"{ \time 7/4 c'8 d' e' f' g' a' b' }")


def test_a_fraction_that_is_no_time_signature_is_left_alone():
    # The length of the note before ends in a fraction too: it is not taken for a time.
    text = r"{ c'2*3/4 d'4 e'4 | f'1 }"
    new = _edit(text, insert_command, 1, r"\clef bass")
    assert new == r"{ c'2*3/4 \clef bass d'4 e'4 | f'1 }"


KEYED = r"<< \new Staff { g'2 a' | \key f \major b'1 } \new Staff { g2 a | b1 } >>"


@pytest.mark.parametrize(
    ("text", "index", "command"),
    [
        (r"{ c'4 d' e' f' | g'1 }", 1, r"\clef bass"),  # written new
        (r"{ c'4 \clef treble d' e' f' | g'1 }", 1, r"\clef bass"),  # in place of another
        (r"{ \clef treble c'4 d' e' f' | g'1 }", 0, r"\clef alto"),
        (r"{ c'4 d' e' f' | \key g \major g'1 }", 4, r"\key d \major"),
        (r"{ c'4 d' e' f' | g'1 }", 4, r"\key d \major"),
        (r"{ \time 4/4 c'4 d' e' f' | g'1 }", 0, r"\time 2/2"),
        (KEYED, 2, r"\key d \major"),  # on both staves, and the first has one there
    ],
)
def test_the_note_a_clef_key_or_time_is_written_before_stays_the_one_in_focus(text, index, command):
    document = parse(text)
    event = _events(text)[index]
    edit = insert_command(document, event.id, command)
    after = parse(edit.apply(text))
    found = after.event_at(edit.focus)
    assert found is not None
    assert (found.onset, [note.pitch for note in found.notes]) == (
        event.onset,
        [note.pitch for note in event.notes],
    )


PIANO = r"<< \new Staff { g'2 a' | b'1 } \new Staff { \clef bass g2 a | b1 } >>"


def test_a_key_or_time_change_goes_to_every_staff_and_a_clef_to_one():
    keyed = _edit(PIANO, insert_command, 2, r"\key d \major")
    assert keyed.count(r"\key d \major b") == 2
    assert all(staff.key_at(Fraction(1)).fifths == 2 for staff in parse(keyed).score.staves)
    timed = _edit(PIANO, insert_command, 3, r"\time 3/4")
    assert timed.count(r"\time 3/4") == 2
    clefed = _edit(PIANO, insert_command, 2, r"\clef alto")
    assert clefed.count(r"\clef alto") == 1


@pytest.mark.parametrize(
    ("header", "command", "written"),
    [
        ('\\include "english.ly"\n', r"\key bes \major", r"\key bf \major"),
        ('\\language "deutsch"\n', r"\key bes \major", r"\key b \major"),
        ('\\language "deutsch"\n', r"\key b \major", r"\key h \major"),
        ('\\language "italiano"\n', r"\key fis \minor", r"\key fad \minor"),
        ("", r"\key bes \major", r"\key bes \major"),
    ],
)
def test_a_key_is_written_in_the_note_names_of_the_score(header, command, written):
    text = header + "{ \\skip 4 \\skip 4 \\skip 2 | R1 }"
    edited = _edit(text, insert_command, 0, command)
    assert edited == header + "{ " + written + " \\skip 4 \\skip 4 \\skip 2 | R1 }"
    document = parse(edited)
    assert [d.text() for d in document.diagnostics] == []
    keys = parse("{ " + command + " c'1 }").score.staves[0].keys
    assert document.score.staves[0].key_at(Fraction(0)) == keys[-1].key


def test_a_transposing_staff_reads_its_key_in_the_note_names_of_the_score():
    text = (
        '\\language "english"\n'
        r"<< \new Staff { c''1 } \new Staff { \transposition bf d''1 } >>"
    )
    edited = _edit(text, insert_command, 0, r"\key as \major")
    assert r"\key af \major c''1" in edited
    assert r"\key bf \major d''1" in edited
    assert [d.text() for d in parse(edited).diagnostics] == []


def test_a_note_written_after_a_skip_has_the_note_names_of_the_score():
    text = '\\language "english"\n{ \\skip 4 r4 r2 }'
    edited = _edit(text, insert_after, 0, Pitch.parse("Bb4"), QUARTER)
    assert "bf'" in edited
    assert [d.text() for d in parse(edited).diagnostics] == []


def test_a_transposing_staff_gets_the_key_it_reads():
    text = (
        r"<< \new Staff { c''1 | d''1 } "
        r"\new Staff { \transposition bes d''1 | e''1 } "
        r"\new Staff { \transposition es a''1 | b''1 } >>"
    )
    keyed = _edit(text, insert_command, 1, r"\key d \major")
    assert r"\key d \major d''1" in keyed  # concert pitch
    assert r"\key e \major e''1" in keyed  # a clarinet in B flat reads a tone higher
    assert r"\key b \major b''1" in keyed  # an alto saxophone a major sixth higher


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


def test_copied_triplets_and_bar_rests_stay_what_they_are():
    text = r"{ \tuplet 3/2 { c'8 d' e' } f'4 g'2 | R1 | a'1 }"
    clips = copy_events(parse(text), _ids(text, 0, 1, 2, 3, 4, 5))
    edited = paste_after(parse(text), _ids(text, 6)[0], clips).apply(text)
    events = list(parse(edited).score.events())
    assert [(e.kind, e.length) for e in events[7:]] == [(e.kind, e.length) for e in events[:6]]
    alone = list(parse(clips_text(clips)).score.events())
    assert [(e.kind, e.length) for e in alone] == [(e.kind, e.length) for e in events[:6]]


@pytest.mark.parametrize("after", [0, 1, 2])
def test_pasting_at_a_note_of_a_triplet_goes_after_the_whole_triplet(after):
    text = r"{ \tuplet 3/2 { c'8 d' e' } f'4 g'2 }"
    clips = copy_events(parse(text), _ids(text, 0, 1, 2))
    edited = paste_after(parse(text), _ids(text, after)[0], clips).apply(text)
    assert edited == r"{ \tuplet 3/2 { c'8 d' e' } \tuplet 3/2 { c'8 d'8 e'8 } f'4 g'2 }"


def test_a_triplet_pasted_in_relative_mode_sounds_as_copied():
    text = r"\relative c' { \tuplet 3/2 { c8 g' e' } c,2. | d1 }"
    clips = copy_events(parse(text), _ids(text, 0, 1, 2))
    edited = paste_after(parse(text), _ids(text, 4)[0], clips).apply(text)
    assert _pitches(edited) == _pitches(text) + _pitches(text)[:3]


def test_copying_from_two_staves_is_refused():
    text = r"<< \new Staff { c'4 d' } \new Staff { e'4 f' } >>"
    with pytest.raises(EditError):
        copy_events(parse(text), _ids(text, 0, 2))


TWO_STAVES = r"<< \new Staff { c'4 d'4 e'4 f'4 } \new Staff { \clef bass g,2 r2 } >>"


def _by_staff(text):
    """The events of each staff, in order."""
    score = parse(text).score
    return [
        [e for v in staff.voices for e in v.events if e.span is not None] for staff in score.staves
    ]


def test_moving_a_note_to_the_other_staff_leaves_a_rest_behind():
    text = r"<< \new Staff { c'4 d'4 e'4 f'4 } \new Staff { \clef bass r2 g,2 } >>"
    edited = _edit(text, move_to_staff, 0, 1)  # the c' of the upper staff
    upper, lower = _by_staff(edited)
    assert [e.notes[0].pitch.name() for e in upper if e.notes] == ["D4", "E4", "F4"]
    assert upper[0].notes == () and upper[0].duration.length == Fraction(1, 4)
    landed = [e for e in lower if e.notes]
    assert [e.notes[0].pitch.name() for e in landed] == ["C4", "G2"]
    assert landed[0].duration.length == Fraction(1, 4)


def test_a_moved_note_keeps_its_sound_and_fills_the_rest_it_left():
    text = r"<< \new Staff { a'1 } \new Staff { \clef bass r1 } >>"
    edited = _edit(text, move_to_staff, 0, 1)
    upper, lower = _by_staff(edited)
    assert upper[0].notes == () and upper[0].duration.length == Fraction(1)
    assert lower[0].notes[0].pitch.name() == "A4"
    assert lower[0].duration.length == Fraction(1)


def test_moving_a_note_to_a_bar_rest_of_the_other_staff_splits_it():
    text = r"<< \new Staff { c'2 } \new Staff { \clef bass R1 } >>"
    edited = _edit(text, move_to_staff, 0, 1)
    lower = _by_staff(edited)[1]
    landed = [e for e in lower if e.notes]
    assert [e.notes[0].pitch.name() for e in landed] == ["C4"]
    assert landed[0].duration.length == Fraction(1, 2)
    assert sum(e.duration.length for e in lower if e.notes == ()) == Fraction(1, 2)


def test_the_move_back_restores_the_two_staves():
    text = r"<< \new Staff { c'4 r4 } \new Staff { \clef bass r4 e,4 } >>"
    down = _edit(text, move_to_staff, 0, 1)  # the bass staff's rest gives its place to c'
    moved = next(e.id for e in _events(down) if e.notes)  # the c' now on the lower staff
    up = _edit(down, move_to_staff, moved, 0)  # and it comes back
    upper, lower = _by_staff(up)
    assert [e.notes[0].pitch.name() for e in upper if e.notes] == ["C4"]
    assert [e.notes[0].pitch.name() for e in lower if e.notes] == ["E2"]


def test_a_note_is_not_moved_to_its_own_staff():
    text = TWO_STAVES
    with pytest.raises(EditError):
        _edit(text, move_to_staff, 0, 0)


def test_a_note_does_not_land_on_a_note_of_the_other_staff():
    text = r"<< \new Staff { c'4 d' } \new Staff { \clef bass e,4 f,4 } >>"
    with pytest.raises(EditError):
        _edit(text, move_to_staff, 0, 1)


def test_a_note_too_far_from_the_other_staff_is_refused():
    text = r"<< \new Staff { c''''4 } \new Staff { \clef bass c,1 } >>"
    with pytest.raises(EditError):
        _edit(text, move_to_staff, 0, 1)  # five octaves below any staff it may read


def test_only_a_written_note_can_change_staff():
    text = r"<< \new Staff { c'4 d' } \new Staff { \clef bass r2 } >>"
    with pytest.raises(EditError):
        _edit(text, move_to_staff, _id(text, 2), 1)  # the rest


def test_an_unknown_staff_is_refused():
    text = TWO_STAVES
    with pytest.raises(EditError):
        _edit(text, move_to_staff, 0, 5)


# Chords --------------------------------------------------------------------------------------


def test_moving_a_chord_note_keeps_the_other_notes_of_the_chord():
    text = r"\relative c' { <c e g>4 d }"
    assert _pitches(_edit(text, move, 0, 1, 7)) == ["C4+E5+G4", "D4"]
    assert _pitches(_edit(text, move, 0, 1, -7)) == ["C4+E3+G4", "D4"]
    assert _pitches(_edit(text, move, 0, 1, 1)) == ["C4+F4+G4", "D4"]
    assert _pitches(_edit(text, move, 0, 0, 7)) == ["C5+E4+G4", "D4"]
    assert _pitches(_edit(text, move, 0, 2, 7)) == ["C4+E4+G5", "D4"]


@settings(max_examples=150, deadline=None)
@given(st.lists(st.tuples(NAMES, MARKS), min_size=2, max_size=4), st.data())
def test_moving_one_note_of_a_chord_never_moves_another_note(chord, data):
    text = r"\relative c' { c4 <" + " ".join(n + m for n, m in chord) + "> e }"
    events = _events(text)
    target = events[1]
    note = data.draw(st.integers(0, len(target.notes) - 1))
    steps = data.draw(st.sampled_from([-7, -3, -1, 1, 2, 7]))
    try:
        edit = move(parse(text), target.id, note, steps)
    except EditError:
        return  # a refusal is allowed; a wrong note is not
    after = _events(edit.apply(text))
    kept = [n.pitch for i, n in enumerate(target.notes) if i != note]
    assert [n.pitch for i, n in enumerate(after[1].notes) if i != note] == kept
    assert after[0].notes[0].pitch == events[0].notes[0].pitch
    assert after[2].notes[0].pitch == events[2].notes[0].pitch


def test_a_reminder_sign_is_put_on_and_taken_off():
    from euterpes.core.lilypond.note_edits import toggle_reminder

    text = r"\relative c' { \key g \major f4 <c e>8 }"
    reminded = _edit(text, toggle_reminder, 0, "!")
    assert reminded == r"\relative c' { \key g \major f!4 <c e>8 }"
    assert _events(reminded)[0].notes[0].forced_accidental
    assert _edit(reminded, toggle_reminder, 0, "!") == text
    courtesy = _edit(reminded, toggle_reminder, 0, "?")
    assert courtesy == r"\relative c' { \key g \major f?4 <c e>8 }"
    assert _edit(text, toggle_reminder, 1, "?") == r"\relative c' { \key g \major f4 <c? e?>8 }"


def test_a_reminder_goes_only_on_a_note():
    from euterpes.core.lilypond.note_edits import toggle_reminder

    with pytest.raises(EditError):
        _edit(r"{ r4 c'4 }", toggle_reminder, 0, "!")


def test_a_note_becomes_a_rest_of_another_value_and_the_bar_stays_full():
    from euterpes.core.lilypond.note_edits import rest_of

    text = r"\relative c' { c2 d2 }"
    edited = _edit(text, rest_of, 0, QUARTER)
    assert edited == r"\relative c' { r4 r4 d2 }"
    assert _pitches(edited) == ["r", "r", "D4"]
    assert _edit(r"{ r2 c'2 }", rest_of, 0, EIGHTH) == r"{ r8 r4. c'2 }"


def test_a_slur_joins_notes_of_any_pitch_across_a_bar_and_comes_off():
    text = r"{ c'4 d'4 | e'4 f'4 }"
    ids = [event.id for event in _events(text)]
    slurred = span_slur(parse(text), ids).apply(text)
    assert slurred == r"{ c'4( d'4 | e'4 f'4) }"
    assert span_slur(parse(slurred), ids).apply(slurred) == text


def test_a_slur_ends_on_a_chord():
    text = r"{ <c' e'>4 g'4 }"
    ids = [event.id for event in _events(text)]
    assert span_slur(parse(text), ids).apply(text) == r"{ <c' e'>4( g'4) }"


@pytest.mark.parametrize(
    ("text", "chosen", "expected"),
    [
        # Inside a slur, and over one: the new slur is a phrasing slur, LilyPond's other kind.
        (r"{ c'4( d'4 e'4) }", (0, 1), r"{ c'4(\( d'4\) e'4) }"),
        (r"{ c'4( d'4) e'4 }", (0, 2), r"{ c'4(\( d'4) e'4\) }"),
        # Under a phrasing slur an ordinary one is still free.
        (r"{ c'4\( d'4 e'4\) }", (0, 1), r"{ c'4\(( d'4) e'4\) }"),
        # Slurs that only meet at a note stay ordinary ones, so words keep their notes.
        (r"{ c'4( d'4) e'4 }", (1, 2), r"{ c'4( d'4)( e'4) }"),
    ],
)
def test_legato_over_a_slur_writes_what_lilypond_accepts(text, chosen, expected):
    ids = [_id(text, index) for index in chosen]
    slurred = span_slur(parse(text), ids).apply(text)
    assert slurred == expected
    again = [_id(slurred, index) for index in chosen]
    assert span_slur(parse(slurred), again).apply(slurred) == text


def test_legato_is_refused_where_both_kinds_of_slur_already_run():
    text = r"{ c'4(\( d'4 e'4)\) }"
    with pytest.raises(EditError):
        span_slur(parse(text), [_id(text, 0), _id(text, 1)])


def test_a_phrasing_slur_pairs_apart_from_a_slur_that_crosses_it():
    events = _events(r"{ c'4\( d'4( e'4\) f'4) }")
    pairs = [(a.id, b.id, phrase) for a, b, phrase in slur_pairs(events)]
    ids = [event.id for event in events]
    assert pairs == [(ids[0], ids[2], True), (ids[1], ids[3], False)]


def test_legato_needs_two_notes():
    text = r"{ c'4 d'4 }"
    with pytest.raises(EditError):
        span_slur(parse(text), [_id(text, 0)])


def test_an_accidental_goes_on_one_note_of_a_chord():
    from euterpes.core.lilypond.commands import altered

    sharpened = _edit(r"{ <c' e' g'>4 }", altered, 0, "sharp", 1)
    assert sharpened == r"{ <c' eis' g'>4 }"
    assert _edit(r"{ <c' e' g'>4 }", altered, 0, "natural", 2) == r"{ <c' e' g'!>4 }"
