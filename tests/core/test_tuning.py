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


def test_standard_tunings_are_from_low_to_high_except_the_ukulele():
    from euterpes.core.tuning import STRINGS

    assert [note_name(midi) for midi in STRINGS["guitar"]] == [
        ("E", 2),
        ("A", 2),
        ("D", 3),
        ("G", 3),
        ("B", 3),
        ("E", 4),
    ]
    assert STRINGS["violin"] == tuple(sorted(STRINGS["violin"]))
    assert note_name(STRINGS["ukulele"][0]) == ("G", 4)


def test_a_fixed_reading_measures_against_one_note_without_folding():
    from euterpes.core.tuning import reading_against

    low = reading_against(frequency_of(43), target=45)  # a G2 string tuned to A2
    assert (low.name, low.octave) == ("A", 2)
    assert low.cents == pytest.approx(-200.0)
    assert not low.in_tune


def test_a_session_log_summarises_offset_spread_tuning_and_drift():
    from euterpes.core.tuning import SessionSummary, TuningLog

    log = TuningLog(limit=100)
    assert log.summary() is None
    for second in range(61):
        log.add(second, -second / 10)  # one cent flatter every ten seconds
    summary = log.summary()
    assert summary is not None
    assert summary.minutes == pytest.approx(1.0)
    assert summary.drift_per_minute == pytest.approx(-6.0)
    assert summary.mean_cents == pytest.approx(-3.0)
    assert summary.in_tune_share == pytest.approx(51 / 61)
    assert SessionSummary.from_mapping(summary.to_mapping()) == summary


def test_the_log_keeps_only_its_newest_readings():
    from euterpes.core.tuning import TuningLog

    log = TuningLog(limit=3)
    for second in range(5):
        log.add(second, 0.0)
    assert [seconds for seconds, _ in log.readings] == [2, 3, 4]
