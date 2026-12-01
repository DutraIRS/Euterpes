"""YIN pitch tracking on synthetic signals."""

import numpy as np
import pytest

from euterpes.core.tuning import midi_of
from euterpes.dsp.pitch import HOP, YinTracker

RATE = 44100


def tone(frequency, seconds=0.5, shape="sine", level=0.5):
    t = np.arange(int(RATE * seconds)) / RATE
    if shape == "sine":
        return level * np.sin(2 * np.pi * frequency * t)
    harmonics = range(1, int(RATE / 2 / frequency) + 1)  # none above what the rate can hold
    saw = sum(np.sin(2 * np.pi * frequency * k * t) / k for k in harmonics)
    return level * saw / np.max(np.abs(saw))


def cents(found, frequency):
    return 100 * abs(midi_of(found) - midi_of(frequency))


@pytest.mark.parametrize(
    "frequency",  # from a double bass's low E to a piano's top C
    [41.2, 65.41, 110.0, 261.63, 440.0, 987.77, 1567.98, 2637.02, 4186.01],
)
@pytest.mark.parametrize("shape", ["sine", "saw"])
def test_a_steady_tone_is_found_within_twenty_cents(frequency, shape):
    frames = YinTracker(RATE).feed(tone(frequency, shape=shape), 0.0)
    assert frames
    assert all(frame.frequency is not None for frame in frames)
    assert max(cents(frame.frequency, frequency) for frame in frames) < 20


def test_vibrato_is_followed():
    t = np.arange(RATE) / RATE
    wobble = 440 * 2 ** (0.5 / 12 * np.sin(2 * np.pi * 5 * t))
    signal = 0.5 * np.sin(2 * np.pi * np.cumsum(wobble) / RATE)
    found = [frame.frequency for frame in YinTracker(RATE).feed(signal, 0.0)]
    assert all(value is not None for value in found)
    assert 0.3 < 12 * np.log2(max(found) / min(found)) < 1.2


def test_silence_and_noise_have_no_pitch():
    tracker = YinTracker(RATE)
    assert all(frame.frequency is None for frame in tracker.feed(np.zeros(8192), 0.0))
    noise = np.random.default_rng(7).normal(0, 0.2, RATE // 2)
    voiced = [frame for frame in YinTracker(RATE).feed(noise, 0.0) if frame.frequency]
    assert len(voiced) <= 2


def test_frames_come_every_hop_with_their_times_and_levels():
    tracker = YinTracker(RATE)
    signal = tone(220.0, seconds=0.2, level=0.4)
    frames = []
    for start in range(0, len(signal), 300):
        frames += tracker.feed(signal[start : start + 300], 5.0 + start / RATE)
    assert frames[0].time == 5.0
    assert frames[1].time == pytest.approx(5.0 + HOP / RATE)
    assert frames[0].level == pytest.approx(0.4 / np.sqrt(2), rel=0.05)


def test_a_gap_in_the_stream_starts_it_afresh():
    tracker = YinTracker(RATE)
    tracker.feed(tone(220.0, seconds=0.03), 0.0)
    frames = tracker.feed(tone(220.0, seconds=0.1), 9.0)
    assert frames[0].time == 9.0
