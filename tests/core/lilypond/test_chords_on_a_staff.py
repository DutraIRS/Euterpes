r"""The notes of ``\chordmode`` on a staff. Each list is what LilyPond 2.26 plays."""

import pytest

from euterpes.core.duration import Duration
from euterpes.core.lilypond import note_edits, parse
from euterpes.core.lilypond.note_edits import EditError
from euterpes.core.model import EventKind
from euterpes.core.pitch import Pitch


def played(text):
    """The notes of each moment, in semitones from middle C."""
    return [
        (float(event.onset * 4), [note.pitch.midi - 60 for note in event.notes])
        for event in parse(text).score.events()
        if event.notes
    ]


@pytest.mark.parametrize(
    ("chord", "notes"),
    [
        ("c", [0, 4, 7]),
        ("c'", [12, 16, 19]),
        ("fis:m7", [6, 9, 13, 16]),
        ("c:5", [0, 7]),
        ("c:m5", [0, 7]),
        ("c:5+", [0, 4, 8]),
        ("c:3", [0, 4]),
        ("c:2", [0, 2]),
        ("c:5.9", [0, 7, 14]),
        ("c:1.3.5", [0, 4, 7]),
        ("c:5.3", [0, 4, 7]),
        ("c:6", [0, 4, 7, 9]),
        ("c:7", [0, 4, 7, 10]),
        ("c:7+", [0, 4, 7, 11]),
        ("c:maj", [0, 4, 7, 11]),
        ("c:maj6", [0, 4, 7, 9, 11]),
        ("c:maj9", [0, 4, 7, 11, 14]),
        ("c:min7", [0, 3, 7, 10]),
        ("c:m7+", [0, 3, 7, 11]),
        ("c:m7.5-", [0, 3, 6, 10]),
        ("c:dim7", [0, 3, 6, 9]),
        ("c:aug7", [0, 4, 8, 10]),
        ("c:8", [0, 4, 7, 10, 12]),
        ("c:11", [0, 4, 7, 10, 14, 17]),
        ("c:12", [0, 4, 7, 10, 14, 19]),
        ("c:13", [0, 4, 7, 10, 14, 21]),
        ("c:13.11", [0, 4, 7, 10, 14, 17, 21]),
        ("c:13^3", [0, 7, 10, 14, 17, 21]),
        ("c:m13", [0, 3, 7, 10, 14, 17, 21]),
        ("c:14", [0, 4, 7, 10, 14, 21]),
        ("c:15", [0, 4, 7, 10, 14, 21]),
        ("c:7.14", [0, 4, 7, 10, 22]),
        ("c:7.9-", [0, 4, 7, 10, 13]),
        ("c:sus", [0, 5, 7]),
        ("c:sus2", [0, 2, 7]),
        ("c:sus4.7", [0, 5, 7, 10]),
        ("c:7sus4", [0, 5, 7, 10]),
        ("c:sus9", [0, 5, 7, 14]),
        ("c:sus4.3", [0, 4, 5, 7]),
        ("c:9^7.5", [0, 4, 14]),
        ("c/g", [-5, 0, 4]),
        ("c/e", [-8, -5, 0]),
        ("c/c", [-12, 4, 7]),
        ("c/d", [-10, 0, 4, 7]),
        ("c/b", [-1, 0, 4, 7]),
        ("c/+e", [-8, 0, 4, 7]),
        ("c:9/e", [-8, -5, -2, 0, 14]),
        ("c:9/d", [-10, 0, 4, 7, 10]),
        ("g/c'", [0, 7, 11, 14]),
    ],
)
def test_a_chord_by_name_is_its_notes(chord, notes):
    text = rf"\new Staff \chordmode {{ {chord} }}"
    assert played(text) == [(0, notes)]
    assert not parse(text).diagnostics


def test_a_chord_is_spelled_by_its_steps_and_with_no_three_flats():
    text = r"\chordmode { c:dim7 aes:m fes:dim7 }"
    spelled = [" ".join(n.pitch.name() for n in e.notes) for e in parse(text).score.events()]
    assert spelled == ["C4 Eb4 Gb4 Bbb4", "Ab4 Cb5 Eb5", "Fb4 Abb4 Cbb5 Db5"]


@pytest.mark.parametrize(
    ("text", "notes"),
    [
        (
            r"{ c4 \chordmode { r2 c2:m s4 g8:7 a:m } d'4 }",
            [(0, [-12]), (3, [0, 3, 7]), (6, [7, 11, 14, 17]), (6.5, [9, 12, 16]), (7, [2])],
        ),
        (
            r"\relative c'' { \chordmode { c1 g' } c4 }",
            [(0, [0, 4, 7]), (4, [19, 23, 26]), (8, [12])],
        ),
        (r"\fixed c'' \chordmode { c1 }", [(0, [24, 28, 31])]),
        (r"\transpose c d \chordmode { c1:7/bes }", [(0, [0, 2, 6, 9])]),
        (
            r"\chordmode { c4 8 <c e>8 q4 \times 2/3 { d8 e4 } }",
            [
                (0, [0, 4, 7]),
                (1, [0, 4, 7]),
                (1.5, [-12, -8]),
                (2, [-12, -8]),
                (3, [2, 6, 9]),
                (10 / 3, [4, 8, 11]),
            ],
        ),
    ],
)
def test_chords_by_name_stand_among_the_music_around_them(text, notes):
    assert played(text) == [(pytest.approx(at), heard) for at, heard in notes]


def test_what_is_written_after_a_chord_by_name_is_its_own():
    first, second, third = parse(r"\chordmode { c4:7\f~ c:7 d2\fermata }").score.events()
    assert first.dynamic == "f"
    assert all(note.tie for note in first.notes)
    assert not any(note.tie for note in second.notes)
    assert third.articulations


def test_a_rest_among_chords_by_name_is_a_rest():
    kinds = [e.kind for e in parse(r"\chordmode { r2 s4 c }").score.events()]
    assert kinds == [EventKind.REST, EventKind.SKIP, EventKind.NOTE]


def test_one_variable_gives_the_names_and_the_notes():
    text = "h = \\chordmode { c1 g:7 }\n" + r"<< \new ChordNames \h \new Staff \h >>"
    (staff,) = parse(text).score.staves
    notes = [note for voice in staff.voices for event in voice.events for note in event.notes]
    names = [t.text for voice in staff.voices for event in voice.events for t in event.texts]
    assert (len(notes), names) == (7, ["C", "G7"])


CHANGES = [
    lambda document, at: note_edits.set_pitch(document, at, 0, Pitch(1, 0, 4)),
    lambda document, at: note_edits.move(document, at, 0, 1),
    lambda document, at: note_edits.set_duration(document, at, Duration(3)),
    lambda document, at: note_edits.insert_after(document, at, Pitch(1, 0, 4), Duration(2)),
    lambda document, at: note_edits.fill_rest(document, at, Pitch(1, 0, 4), Duration(2)),
    lambda document, at: note_edits.add_to_chord(document, at, Pitch(1, 0, 4)),
    lambda document, at: note_edits.toggle_finger(document, at, 1),
    lambda document, at: note_edits.toggle_mark(document, at, "staccato"),
    lambda document, at: note_edits.set_dynamic(document, at, "f"),
    lambda document, at: note_edits.to_rest(document, at),
    lambda document, at: note_edits.make_triplet(document, at),
    lambda document, at: note_edits.delete_many(document, [at]),
    lambda document, at: note_edits.move_many(document, [at], 1),
]


@pytest.mark.parametrize("change", CHANGES)
def test_a_note_of_a_chord_by_name_is_not_changed_on_its_own(change):
    document = parse(r"\new Staff \chordmode { c1 r4 s4 <c e>4 4 }")
    for event in document.score.events():
        with pytest.raises(EditError):
            change(document, event.id)


def test_a_note_beside_chords_by_name_is_changed_as_ever():
    text = r"\relative c' { c4 \chordmode { g2:7 } e4 }"
    document = parse(text)
    *_others, last = document.score.events()
    edit = note_edits.set_pitch(document, last.id, 0, Pitch(3, 0, 4))
    assert edit.apply(text) == r"\relative c' { c4 \chordmode { g2:7 } f4 }"


def test_a_step_a_million_up_is_none_of_the_chord():
    text = rf"\chordmode {{ c1:7.1000000.{'9' * 5000} }}"
    assert played(text) == [(0, [0, 4, 7, 10])]
