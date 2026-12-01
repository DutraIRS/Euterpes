"""Instruments: clef, transposition and playable range."""

import pytest

from euterpes.core.general_midi import NAMES, program_of
from euterpes.core.instruments import (
    INSTRUMENTS,
    Instrument,
    by_name,
    out_of_range_notes,
    unplayable_notes,
)
from euterpes.core.lilypond import parse
from euterpes.core.model import Clef
from euterpes.core.pitch import Interval, Pitch

from ..builders import simple_score


def test_every_instrument_has_a_unique_name():
    names = [instrument.name for instrument in INSTRUMENTS]
    assert len(names) == len(set(names))


def test_by_name_finds_a_known_instrument():
    assert by_name("Flute").clef == Clef.TREBLE


def test_by_name_raises_for_an_unknown_instrument():
    with pytest.raises(KeyError):
        by_name("Kazoo")


def test_a_non_transposing_instrument_sounds_as_written():
    flute = by_name("Flute")
    written = Pitch.parse("C5")
    assert flute.sounding_pitch(written) == written


def test_a_clarinet_in_b_flat_sounds_a_major_second_lower_than_written():
    clarinet = by_name("Clarinet in B flat")
    assert clarinet.sounding_pitch(Pitch.parse("C5")) == Pitch.parse("Bb4")


def test_written_pitch_is_the_inverse_of_sounding_pitch():
    horn = by_name("French Horn in F")
    sounding = Pitch.parse("F4")
    written = horn.written_pitch(sounding)
    assert horn.sounding_pitch(written) == sounding


def test_out_of_range_is_true_only_outside_the_comfortable_span():
    instrument = Instrument(
        "Test", "flute", Clef.TREBLE, Interval(0, 0), Pitch.parse("C4"), Pitch.parse("C5")
    )
    assert not instrument.out_of_range(Pitch.parse("C4"))
    assert not instrument.out_of_range(Pitch.parse("C5"))
    assert instrument.out_of_range(Pitch.parse("B3"))
    assert instrument.out_of_range(Pitch.parse("C#5"))


def test_out_of_range_notes_finds_notes_above_and_below_the_range():
    instrument = Instrument(
        "Test", "flute", Clef.TREBLE, Interval(0, 0), Pitch.parse("C4"), Pitch.parse("C5")
    )
    score = simple_score("C4:1/4 B3:1/4 C5:1/4 D5:1/4")
    staff = score.staves[0]

    found = out_of_range_notes(staff, instrument)

    assert {note.pitch.name() for _event, note in found} == {"B3", "D5"}


def test_only_staves_that_name_an_instrument_have_unplayable_notes():
    text = (
        "<< \\new Staff \\with { instrumentName = \"Flute\" } { c''4 c2. }\n"
        "   \\new Staff { c,4 c2. } >>"
    )
    score = parse(text).score
    flute_low = score.staves[0].voices[0].events[1]

    assert unplayable_notes(score) == {(flute_low.id, 0)}


def test_out_of_range_notes_is_empty_when_everything_fits():
    flute = by_name("Flute")
    score = simple_score("C5:1/4 D5:1/4")
    assert out_of_range_notes(score.staves[0], flute) == []


def test_general_midi_names_stand_at_their_program_numbers():
    assert len(NAMES) == len(set(NAMES)) == 128
    known = {"acoustic grand": 0, "violin": 40, "french horn": 60, "flute": 73, "gunshot": 127}
    assert {name: program_of(name) for name in known} == known
    assert program_of("kazoo") is None


def test_every_instrument_has_a_general_midi_sound():
    assert all(program_of(instrument.sound) is not None for instrument in INSTRUMENTS)


def test_the_piano_spans_its_eighty_eight_keys():
    piano = by_name("Piano")
    assert (piano.lowest.midi, piano.highest.midi) == (21, 108)
