"""Rendering a whole score to audio, offline, with the built-in synthesiser."""

import wave
from pathlib import Path

import numpy as np

from euterpes.core.playback import performance
from euterpes.core.timing import Timeline
from euterpes.dsp.offline import TAIL_SECONDS, render_score, write_wav

from ..builders import simple_score

RATE = 8000
"""A low rate, enough to hear the shape of the signal without a slow test."""


def test_render_score_runs_for_the_performance_plus_a_tail():
    score = simple_score("C4:1/4 D4:1/4 E4:1/4 F4:1/4", tempo=120)
    notes = performance(score, Timeline(score))
    expected_seconds = max(note.end for note in notes) + TAIL_SECONDS

    samples = render_score(score, sample_rate=RATE)

    assert samples.dtype == np.float32
    assert samples.shape == (round(expected_seconds * RATE),)
    assert np.all(np.abs(samples) <= 1.0)


def test_render_score_tells_its_progress_rising_to_one():
    score = simple_score("C4:1/4 D4:1/4 E4:1/4 F4:1/4", tempo=120)
    shares: list[float] = []

    render_score(score, sample_rate=RATE, progress=shares.append)

    assert shares == sorted(shares)
    assert shares[0] > 0.0 and shares[-1] == 1.0


def test_a_long_piece_sounds_from_its_first_note_to_its_last():
    # The synthesiser holds 48 voices; every note must still sound, not only the last 48.
    melody = " ".join(f"{name}4:1/8" for name in "CDEFGABCDEFGABCDEFGAB" * 6)
    score = simple_score(melody, tempo=240)
    samples = render_score(score, sample_rate=RATE)
    eighth = round(RATE * 0.125)
    first, last = samples[:eighth], samples[-round(TAIL_SECONDS * RATE) - eighth :][:eighth]
    assert np.sqrt(np.mean(first**2)) > 0.01
    assert np.sqrt(np.mean(last**2)) > 0.01


def test_a_repeated_note_is_struck_again():
    score = simple_score("C4:1/4 C4:1/4", tempo=60)
    samples = render_score(score, sample_rate=RATE)
    second = samples[RATE : RATE + RATE // 50]  # the attack of the second note, at one second
    before = samples[RATE - RATE // 50 : RATE]
    assert np.abs(second).max() > np.abs(before).max()


def test_render_score_of_silence_is_still_the_tail_long():
    score = simple_score("r:1", tempo=120)
    samples = render_score(score, sample_rate=RATE)
    assert samples.shape == (round(TAIL_SECONDS * RATE),)
    assert np.all(samples == 0.0)


def test_write_wav_round_trips_mono_sixteen_bit_samples(tmp_path: Path):
    samples = np.array([0.0, 0.5, -0.5, 1.0, -1.0], dtype=np.float32)
    target = tmp_path / "test.wav"

    write_wav(target, samples, sample_rate=RATE)

    with wave.open(str(target), "rb") as reader:
        assert reader.getnchannels() == 1
        assert reader.getsampwidth() == 2
        assert reader.getframerate() == RATE
        assert reader.getnframes() == len(samples)
        decoded = np.frombuffer(reader.readframes(len(samples)), dtype=np.int16)
    assert decoded.tolist() == [0, 16383, -16383, 32767, -32767]


def test_write_wav_clips_samples_outside_the_unit_range(tmp_path: Path):
    target = tmp_path / "loud.wav"
    write_wav(target, np.array([2.0, -2.0], dtype=np.float32), sample_rate=RATE)
    with wave.open(str(target), "rb") as reader:
        decoded = np.frombuffer(reader.readframes(2), dtype=np.int16)
    assert decoded.tolist() == [32767, -32767]
