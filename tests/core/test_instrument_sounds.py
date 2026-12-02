"""An instrument's sound survives MusicXML and MIDI, and a part's name can suggest it."""

import io

import pytest

from euterpes.core.exporters.musicxml import write_musicxml
from euterpes.core.general_midi import program_for_name, program_of
from euterpes.core.importers import read_midi, read_musicxml
from euterpes.core.lilypond import parse
from euterpes.core.midifile import write_midi
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline

VIOLIN = r"""\version "2.24.0"
\score {
  \new Staff \with { instrumentName = "Violino I" midiInstrument = "violin" } { c'4 d' e' f' }
}
"""


def test_the_sound_comes_back_through_musicxml():
    score = parse(VIOLIN).score
    back = read_musicxml(write_musicxml(score).encode("utf-8"))
    assert back.staves[0].program == program_of("violin") == 40


def test_the_sound_comes_back_through_midi():
    score = parse(VIOLIN).score
    out = io.BytesIO()
    write_midi(performance(score, Timeline(score)), out, score=score)
    assert read_midi(out.getvalue()).staves[0].program == 40


@pytest.mark.parametrize(
    ("name", "sound"),
    [
        ("Violino I.", "violin"),
        ("Flauti", "flute"),
        ("Clarinetti in B.", "clarinet"),
        ("Corni in Es.", "french horn"),
        ("Fagotti.", "bassoon"),
        ("Basso.", "contrabass"),
        ("Violoncello", "cello"),
        ("English Horn", "english horn"),
        ("Hautbois", "oboe"),
        ("3 Tromboni", "trombone"),
    ],
)
def test_a_part_named_for_an_instrument_plays_it(name, sound):
    assert program_for_name(name) == program_of(sound)


@pytest.mark.parametrize("name", ["Voice", "Staff 2", "", "Piano", "Part 3"])
def test_a_name_that_is_no_instrument_plays_the_chosen_sound(name):
    assert program_for_name(name) is None
