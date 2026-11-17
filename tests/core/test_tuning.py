"""Frequencies, note names and cents."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from euterpes.core.tuning import frequency_of, midi_of, note_name, reading


def test_a4_is_440_hertz_and_midi_69():
    assert midi_of(440.0) == 69
    assert frequency_of(69) == 440.0
    assert frequency_of(81) == pytest.approx(880.0)


def test_a_reading_names_the_nearest_note_and_its_cents():
    sharp = reading(445.0)
    assert (sharp.name, sharp.octave, sharp.midi) == ("A", 4, 69)
    assert sharp.cents == pytest.approx(19.56, abs=0.01)
    assert not sharp.in_tune
    flat = reading(261.0)
    assert (flat.name, flat.octave) == ("C", 4)
    assert flat.cents == pytest.approx(-4.14, abs=0.01)  # 1200 * log2(261 / 261.6256)
    assert flat.in_tune


def test_names_with_sharps_or_flats():
    assert note_name(61) == ("C♯", 4)
    assert note_name(61, sharps=False) == ("D♭", 4)
    assert note_name(21) == ("A", 0)
    assert note_name(108) == ("C", 8)


def test_another_reference_moves_every_note():
    assert reading(442.0, reference=442.0).cents == pytest.approx(0.0)
    assert reading(440.0, reference=442.0).cents == pytest.approx(-7.85, abs=0.01)


@given(st.floats(min_value=20.0, max_value=5000.0))
def test_cents_stay_within_half_a_semitone_and_round_trip(frequency):
    found = reading(frequency)
    assert -50.0 <= found.cents <= 50.0
    assert frequency_of(found.midi + found.cents / 100) == pytest.approx(frequency, rel=1e-9)


@pytest.mark.parametrize("bad", [0.0, -1.0])
def test_frequencies_must_be_positive(bad):
    with pytest.raises(ValueError, match="positive"):
        reading(bad)
    with pytest.raises(ValueError, match="positive"):
        midi_of(440.0, reference=bad)
