"""Signal tests for the additive synthesiser and the click buffer."""

from __future__ import annotations

import numpy as np

from euterpes.dsp.click import CLICK_SECONDS, make_click
from euterpes.dsp.synth import RELEASE_SECONDS, AdditiveSynth

RATE = 44100


def render_all(synth: AdditiveSynth, total: int, block: int = 1024) -> np.ndarray:
    """Pull ``total`` samples from the synth in blocks and concatenate."""
    out = [synth.render(min(block, total - done)) for done in range(0, total, block)]
    return np.concatenate(out)


def test_spectrum_peaks_at_fundamental() -> None:
    synth = AdditiveSynth(RATE)
    synth.note_on(pitch=69, velocity=100, channel=0, at=0.0)
    synth.note_off(pitch=69, channel=0, at=1.0)
    samples = render_all(synth, RATE // 2)
    spectrum = np.abs(np.fft.rfft(samples))
    peak_hz = np.fft.rfftfreq(len(samples), 1.0 / RATE)[np.argmax(spectrum)]
    assert abs(peak_hz - 440.0) < 1.0


def test_release_decays_to_silence() -> None:
    synth = AdditiveSynth(RATE)
    synth.note_on(pitch=60, velocity=127, channel=0, at=0.0)
    synth.note_off(pitch=60, channel=0, at=0.1)
    samples = render_all(synth, int(1.5 * RATE))
    tail = samples[int(0.1 * RATE) + int(RELEASE_SECONDS * RATE) :]
    assert np.max(np.abs(tail)) < 1e-3


def test_silence_clears_everything() -> None:
    synth = AdditiveSynth(RATE)
    synth.note_on(pitch=60, velocity=100, channel=0, at=0.0)
    synth.click(accent=True, at=0.5)
    synth.silence()
    assert np.max(np.abs(synth.render(4096))) == 0.0


def test_thirty_two_voices_do_not_clip() -> None:
    synth = AdditiveSynth(RATE)
    for pitch in range(30, 62):
        synth.note_on(pitch=pitch, velocity=127, channel=0, at=0.0)
    samples = render_all(synth, 8192)
    assert np.max(np.abs(samples)) <= 1.0


def test_overlapping_same_pitch_notes_are_safe() -> None:
    synth = AdditiveSynth(RATE)
    synth.note_on(pitch=64, velocity=100, channel=0, at=0.0)
    synth.note_on(pitch=64, velocity=80, channel=0, at=0.01)
    synth.note_off(pitch=64, channel=0, at=0.02)
    synth.note_off(pitch=64, channel=0, at=0.03)
    samples = render_all(synth, int(0.5 * RATE))
    assert samples.shape == (int(0.5 * RATE),)
    assert np.max(np.abs(samples)) <= 1.0


def test_past_times_clamp_to_now() -> None:
    synth = AdditiveSynth(RATE)
    synth.render(1000)
    synth.note_on(pitch=60, velocity=100, channel=0, at=-5.0)
    block = synth.render(64)
    assert np.max(np.abs(block)) > 0.0


def test_click_is_short_and_accent_is_louder() -> None:
    quiet = make_click(RATE, accent=False)
    loud = make_click(RATE, accent=True)
    assert len(quiet) == int(CLICK_SECONDS * RATE)
    assert np.max(np.abs(loud)) > np.max(np.abs(quiet))


def test_click_is_heard_in_the_mix() -> None:
    synth = AdditiveSynth(RATE)
    synth.click(accent=True, at=0.0)
    samples = render_all(synth, 4096)
    assert np.max(np.abs(samples)) > 0.0
    assert np.max(np.abs(synth.render(4096))) == 0.0
