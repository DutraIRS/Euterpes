r"""Marks as LilyPond prints them: what a file asks for by settings, by names and by markups."""

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.model import EventKind


def _score(text):
    result = parse(text)
    assert not [d for d in result.diagnostics if d.severity.value == "error"]
    return result.score


def _notes(text):
    return [e for e in _score(text).events() if e.kind is EventKind.NOTE]


def _texts(text):
    return [[mark.text for mark in event.texts] for event in _notes(text)]


def _hairpins(text):
    return [
        (e.hairpin_start, e.hairpin_text, e.hairpin_words, e.hairpin_line)
        for e in _notes(text)
        if e.hairpin_start
    ]


def _names(text):
    score = _score(text)
    return [(e.onset, m.text, m.below) for e in score.events() for m in e.texts]


# Hairpins drawn as words ---------------------------------------------------------------------

LINE, CRESC = ("cresc", False, "", True), ("cresc", True, "", True)


@pytest.mark.parametrize("command", ["setTextCresc", "crescTextCresc"])
def test_a_command_draws_the_crescendos_after_it_as_words(command):
    music = r'\version "2.20.0" { c4\< d\! \CRESC c\< d\! c\< d\! \crescHairpin c\< d\! }'
    assert _hairpins(music.replace("CRESC", command)) == [LINE, CRESC, CRESC, LINE]


def test_the_words_of_a_hairpin_may_be_the_files_own():
    music = r"""\version "2.20.0" { \set crescendoText = \markup { \italic "cresc. poco" }
      \set crescendoSpanner = #'text c4\< d\! \setTextDecresc c\> d\! }"""
    drawn = [("cresc", True, "cresc. poco", True), ("dim", True, "decresc.", True)]
    assert _hairpins(music) == drawn


def test_before_version_2_12_the_words_set_were_used_up_by_one_hairpin():
    music = r'\version "2.10.0" { \setTextCresc c4\< d\! c\< d\! }'
    assert _hairpins(music) == [CRESC, LINE]


@pytest.mark.parametrize("asked", ["dash-period = #-1.0", "style = #'none"])
def test_the_words_may_stand_without_their_dashes(asked):
    music = r'\version "2.20.0" { \override DynamicTextSpanner.' + asked + r" c4\cresc d\! }"
    assert _hairpins(music) == [("cresc", True, "", False)]


def test_a_hairpin_begun_while_one_of_its_kind_runs_begins_anew():
    events = _notes(r"{ c4\< d\< e f\! }")
    assert [e.hairpin_start for e in events] == ["cresc", "cresc", "", ""]


# Lines of words ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "override",
    [
        r"\override TextSpanner.bound-details.left.text = \markup { \italic rit. }",
        r"""\override TextSpanner #'(bound-details left text) = "rit." """,
        r"""\override TextSpanner #'bound-details #'left #'text = "rit." """,
    ],
)
def test_the_words_of_a_line_are_read_in_the_way_of_any_version(override):
    (first, _last) = _notes("{ " + override + r" c4\startTextSpan d\stopTextSpan }")
    assert first.text_span == ("start:rit.",)


def test_a_dynamic_at_the_end_of_a_line_of_words_is_the_last_notes():
    right = r"\override TextSpanner.bound-details.right.text = \markup { \dynamic f }"
    (_first, last) = _notes("{ " + right + r" c4\startTextSpan d\stopTextSpan }")
    assert last.dynamic == "f"


# Marks over the score ------------------------------------------------------------------------


def test_the_same_mark_and_tempo_in_two_parts_are_printed_once():
    part = r"\new Staff { \mark \markup { A tempo } \tempo 4 = 60 c'4 }"
    score = _score("<< " + part + part + " >>")
    assert [m.text for e in score.events() for m in e.texts] == ["A tempo"]
    assert len(score.tempos) == 1


def test_fine_is_said_of_the_note_before_it_and_a_name_of_the_note_after():
    assert _texts(r'{ c4 \mark "Fine" d \mark "Trio" e }') == [["Fine"], [], ["Trio"]]


def test_a_tempo_may_be_given_by_a_name():
    score = _score(r'vite = \markup { \italic "Pas vite" } { \tempo \vite c4 }')
    assert [tempo.text for tempo in score.tempos] == ["Pas vite"]


@pytest.mark.parametrize("sign", [r"\breathe", r"\breath"])
def test_a_breath_after_music_in_braces_is_the_last_notes(sign):
    events = _notes(r"breath = \breathe \new Staff { << { c4 d } >> " + sign + " e }")
    assert [e.articulations for e in events] == [(), ("breathe",), ()]


def test_two_notes_of_a_voice_at_one_moment_keep_the_marks_of_both():
    (chord,) = _notes(r"\new Voice << { c'2\f-. } { e'2\startTrillSpan-.^\markup dolce } >>")
    assert len(chord.notes) == 2
    assert chord.dynamic == "f" and chord.articulations == ("staccato",)
    assert chord.trill_span and [mark.text for mark in chord.texts] == ["dolce"]


# Fingerings and signs in markups -------------------------------------------------------------


def test_a_finger_markup_is_a_fingering():
    (note,) = _notes(r'{ c4^\markup \finger "3" }')
    assert note.notes[0].finger == 3 and note.texts == ()


def test_a_change_of_finger_is_words_marked_as_a_fingering():
    (note,) = _notes(r'{ c4^\markup \finger "3 - 5" }')
    assert [(mark.text, mark.fingering) for mark in note.texts] == [("3-5", True)]


def test_a_column_of_fingers_is_a_finger_for_each_line():
    (note,) = _notes(r"{ c4^\markup \finger \column { 5 1 } }")
    (head,) = note.notes
    assert (head.finger, [finger for finger, _below in head.extra_fingers]) == (1, [5])


def test_digits_in_the_font_of_figures_are_fingerings():
    font = r"\override TextScript.font-encoding = #'fetaText "
    (note, plain) = _notes("{ " + font + r'c4^"2" \revert TextScript.font-encoding d^"2" }')
    assert note.notes[0].finger == 2
    assert [mark.text for mark in plain.texts] == ["2"] and plain.notes[0].finger is None


def test_the_signs_of_a_chords_notes_are_the_chords():
    (chord,) = _notes("{ <c'-> e'-3>4-2 }")
    assert chord.articulations == ("accent",)
    assert [note.finger for note in chord.notes] == [2, 3]


def test_a_sign_drawn_in_a_markup_is_the_sign():
    (alone, among) = _notes(
        r"""{ c4^\markup \musicglyph #"scripts.trill"
              d^\markup { tr \musicglyph #"scripts.trill" } }"""
    )
    assert alone.articulations == ("trill",) and alone.texts == ()
    assert [mark.marks for mark in among.texts] == [("trill",)]


def test_what_is_transparent_is_no_word():
    (note,) = _notes(r'{ c4^\markup { \transparent "hidden" seen } }')
    assert [mark.text.strip() for mark in note.texts] == ["seen"]


def test_what_sets_a_dynamics_looks_hides_it_not():
    (note,) = _notes(r'{ c4_\markup { \dynamic \whiteout "pp" sempre } }')
    assert note.dynamic == "pp"


# The names of chords -------------------------------------------------------------------------


def test_chord_names_are_words_over_the_staff_at_their_times():
    text = r"""<< \new ChordNames \chordmode { c1 g2:7 a:m7 s2 r2 d1:m7.5-/f }
      \new Staff { c'1 1 1 1 } >>"""
    assert _names(text) == [
        (0, "C", False),
        (1, "G7", False),
        (1.5, "Am7", False),
        (2.5, "N.C.", False),
        (3, "Dø/F", False),
    ]


def test_chord_names_follow_their_transposition_and_say_only_changes_when_asked():
    text = r"""names = \transpose c d \chordmode { c2 c e:7.9- bes:maj7 }
      << \new ChordNames { \set chordChanges = ##t \names } \new Staff { c'1 1 } >>"""
    assert [name for _at, name, _below in _names(text)] == ["D", "F♯7♭9", "C△"]


def test_the_command_chords_is_a_line_of_chord_names():
    assert _names(r"<< \chords { f1:sus4 } { c'1 } >>") == [(0, "Fsus4", False)]


def test_chord_names_written_after_a_staff_stand_under_it():
    text = r"<< \new Staff { c'1 } \new ChordNames \chordmode { c1 } >>"
    assert _names(text) == [(0, "C", True)]


@pytest.mark.parametrize(
    "music", [r"\new Staff \chordmode { c1:m }", r"\new Staff << { } \chordmode { c1 } >>"]
)
def test_the_notes_of_chords_by_name_in_a_staff_are_not_made(music):
    result = parse(music)
    assert not list(result.score.events())
    assert [d.severity.value for d in result.diagnostics] == ["info"]


def test_chords_by_name_that_are_not_understood_are_kept_and_said():
    result = parse(r"<< \new ChordNames \chordmode { c1 ? } \new Staff { c'1 } >>")
    assert [d.severity.value for d in result.diagnostics] == ["info"]
    assert not [m for e in result.score.events() for m in e.texts]
