"""The score model and the builders the other tests use to make scores by hand."""

from fractions import Fraction

import pytest

from euterpes.core.duration import QUARTER
from euterpes.core.model import (
    DEFAULT_TEMPO,
    DEFAULT_TIME,
    Clef,
    ClefChange,
    Event,
    EventKind,
    KeyChange,
    Note,
    Score,
    Span,
    Staff,
    TimeChange,
    TimeSignature,
    Tuplet,
    change_at,
)
from euterpes.core.pitch import Key, Pitch
from tests.builders import melody, score, simple_score, staff


def test_a_span_contains_its_start_and_not_its_end():
    span = Span(3, 6)
    assert span.contains(3) and span.contains(5)
    assert not span.contains(2) and not span.contains(6)


def test_a_triplet_scales_lengths_by_two_thirds():
    assert Tuplet(0, 3, 2).ratio == Fraction(2, 3)


def test_an_event_ends_after_its_length():
    event = Event(0, EventKind.REST, Fraction(1, 2), Fraction(1, 4), QUARTER)
    assert event.end == Fraction(3, 4)


def test_only_note_events_carry_notes():
    middle_c = Note(Pitch.parse("C4"))
    with pytest.raises(ValueError, match="notes"):
        Event(0, EventKind.REST, Fraction(0), Fraction(1, 4), QUARTER, notes=(middle_c,))
    with pytest.raises(ValueError, match="notes"):
        Event(0, EventKind.NOTE, Fraction(0), Fraction(1, 4), QUARTER)


def test_an_event_cannot_have_a_negative_length():
    with pytest.raises(ValueError, match="negative"):
        Event(0, EventKind.REST, Fraction(0), Fraction(-1, 4), QUARTER)


def test_a_time_signature_knows_its_bar_length_and_refuses_nonsense():
    assert TimeSignature(6, 8).bar_length == Fraction(3, 4)
    with pytest.raises(ValueError, match="time signature"):
        TimeSignature(0, 4)


def test_the_defaults_match_what_lilypond_assumes():
    assert TimeSignature(4, 4) == DEFAULT_TIME
    assert DEFAULT_TEMPO.beat == Fraction(1, 4)
    assert DEFAULT_TEMPO.per_minute == 60


def test_change_at_gives_the_last_change_at_or_before_a_position():
    changes = (
        ClefChange(Fraction(0), Clef.TREBLE),
        ClefChange(Fraction(2), Clef.BASS),
        ClefChange(Fraction(5), Clef.ALTO),
    )
    assert change_at(changes, Fraction(0)).clef is Clef.TREBLE
    assert change_at(changes, Fraction(3, 2)).clef is Clef.TREBLE
    assert change_at(changes, Fraction(2)).clef is Clef.BASS
    assert change_at(changes, Fraction(99)).clef is Clef.ALTO


def test_a_staff_reports_the_clef_and_key_in_effect():
    g_major = Key(1)
    st = Staff(
        number=0,
        clefs=(ClefChange(Fraction(0), Clef.BASS), ClefChange(Fraction(1), Clef.TREBLE)),
        keys=(KeyChange(Fraction(0), Key(0)), KeyChange(Fraction(2), g_major)),
    )
    assert st.clef_at(Fraction(1, 2)) is Clef.BASS
    assert st.clef_at(Fraction(1)) is Clef.TREBLE
    assert st.key_at(Fraction(3)) == g_major


def test_a_staff_and_a_score_need_their_signatures_at_the_start():
    with pytest.raises(ValueError, match="clef"):
        Staff(number=0, clefs=(ClefChange(Fraction(1), Clef.BASS),))
    with pytest.raises(ValueError, match="key"):
        Staff(number=0, keys=())
    with pytest.raises(ValueError, match="time signature"):
        Score(times=(TimeChange(Fraction(1), DEFAULT_TIME),))


def test_an_empty_score_has_no_length_and_no_title():
    empty = Score()
    assert empty.length == 0
    assert empty.title == ""
    assert list(empty.events()) == []
    assert empty.bar_at(Fraction(0)) is None


def test_the_melody_builder_reads_notes_chords_rests_ties_and_triplets():
    voice = melody("C4:1/4 r:1/8 C4+E4+G4:1/8 D4:1/2~ D4:1/12 E4:1/12 F4:1/12 s:1/4")
    kinds = [event.kind for event in voice.events]
    assert kinds == [EventKind.NOTE, EventKind.REST, *[EventKind.NOTE] * 5, EventKind.SKIP]
    assert [event.onset for event in voice.events[:4]] == [
        0,
        Fraction(1, 4),
        Fraction(3, 8),
        Fraction(1, 2),
    ]
    chord = voice.events[2]
    assert [note.pitch.name() for note in chord.notes] == ["C4", "E4", "G4"]
    assert voice.events[3].notes[0].tie
    triplet = voice.events[4]
    assert triplet.tuplets == (Tuplet(1, 3, 2),)
    assert triplet.duration.length == Fraction(1, 8)
    assert triplet.length == Fraction(1, 12)


def test_the_melody_builder_refuses_a_length_no_note_can_have():
    with pytest.raises(ValueError, match="no note value"):
        melody("C4:5/8")


def test_the_score_builder_numbers_staves_and_events_and_cuts_bars():
    built = score(
        staff(melody("C4:1/2 D4:1/2 E4:1"), clef=Clef.TREBLE),
        staff(melody("C3:1 G2:1"), clef=Clef.BASS),
        time=(4, 4),
        tempo=90,
        header=(("title", "Two staves"),),
    )
    assert [st.number for st in built.staves] == [0, 1]
    assert [event.id for event in built.events()] == [0, 1, 2, 3, 4]
    assert built.length == 2
    assert [(bar.number, bar.start, bar.length) for bar in built.bars] == [(1, 0, 1), (2, 1, 1)]
    assert built.title == "Two staves"
    assert built.header_field("composer") == ""
    assert built.tempos[0].per_minute == 90
    assert built.play_order[0].end == 2
    assert built.time_at(Fraction(3, 2)) == TimeSignature(4, 4)
    assert built.bar_at(Fraction(3, 2)).number == 2
    assert built.bar_at(Fraction(2)) is None


def test_simple_score_makes_one_staff_with_one_voice():
    built = simple_score("C4:1/4 D4:1/4", time=(2, 4))
    assert len(built.staves) == 1
    assert len(built.staves[0].voices) == 1
    assert built.tempos == ()
