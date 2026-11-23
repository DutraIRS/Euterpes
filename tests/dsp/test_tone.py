"""The reference tone: a steady tone to tune by, mixing it with other sounds."""

import numpy as np
import pytest

from euterpes.dsp.tone import FADE_SECONDS, LEVEL, STRIKE_SECONDS, ReferenceTone, mix

RATE = 44100


def render(tone: ReferenceTone, seconds: float, block: int = 512) -> np.ndarray:
    """Pull ``seconds`` of sound in blocks, as the sound card would."""
    total = round(seconds * RATE)
    blocks = [tone.render(min(block, total - done)) for done in range(0, total, block)]
    return np.concatenate(blocks)


def peak_hertz(samples: np.ndarray) -> float:
    """The dominant frequency in the samples."""
    spectrum = np.abs(np.fft.rfft(samples * np.hanning(len(samples))))
    return float(np.fft.rfftfreq(len(samples), 1.0 / RATE)[np.argmax(spectrum)])


def loudness(samples: np.ndarray) -> float:
    """The RMS loudness of the samples."""
    return float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))


def test_the_tone_has_a_sample_rate():
    tone = ReferenceTone(RATE)
    assert tone.sample_rate == RATE


def test_stopped_tone_is_silent():
    tone = ReferenceTone(RATE)
    block = tone.render(1024)
    assert block.dtype == np.float32
    assert block.shape == (1024,)
    assert not block.any()


def test_a_tone_plays_at_the_asked_frequency():
    tone = ReferenceTone(RATE)
    tone.play(440.0)
    samples = render(tone, 1.0)
    assert peak_hertz(samples) == pytest.approx(440.0, abs=2.0)


@pytest.mark.parametrize(("hertz", "note"), [(261.63, 60), (440.0, 69), (880.0, 81)])
def test_tones_at_different_frequencies(hertz, note):
    tone = ReferenceTone(RATE)
    tone.play(hertz)
    samples = render(tone, 1.0)
    assert peak_hertz(samples) == pytest.approx(hertz, abs=2.0)


def test_a_tone_cannot_play_at_zero_or_negative_frequency():
    tone = ReferenceTone(RATE)
    with pytest.raises(ValueError, match="positive frequency"):
        tone.play(0)
    with pytest.raises(ValueError, match="positive frequency"):
        tone.play(-440.0)


def test_playing_returns_true_only_while_asked_for():
    tone = ReferenceTone(RATE)
    assert not tone.playing
    assert tone.frequency is None
    tone.play(440.0)
    assert tone.playing
    assert tone.frequency == 440.0
    tone.stop()
    assert not tone.playing
    assert tone.frequency is None


def test_the_tone_fades_in_and_out():
    tone = ReferenceTone(RATE)
    tone.play(440.0)
    fade_in = render(tone, FADE_SECONDS * 1.1)
    tone.stop()
    fade_out = render(tone, FADE_SECONDS * 1.1)

    # Fade in: starts quiet, ends loud
    assert loudness(fade_in[:1000]) < loudness(fade_in[-1000:])
    # Fade out: starts loud, ends quiet
    assert loudness(fade_out[:1000]) > loudness(fade_out[-1000:])


def test_a_tone_held_at_peak_is_at_the_set_level():
    tone = ReferenceTone(RATE)
    tone.play(440.0)
    render(tone, FADE_SECONDS * 1.5)  # fade in
    held = render(tone, 0.5)
    peak = np.max(np.abs(held))
    assert peak == pytest.approx(LEVEL, rel=0.3)


def test_the_frequency_can_change_without_a_click():
    tone = ReferenceTone(RATE)
    tone.play(440.0)
    render(tone, FADE_SECONDS * 1.5)  # fade in and settle
    tone.play(880.0)
    samples = render(tone, 0.5)
    assert peak_hertz(samples) == pytest.approx(880.0, abs=2.0)


def test_a_mixer_adds_several_renders():
    tone1 = ReferenceTone(RATE)
    tone2 = ReferenceTone(RATE)
    tone1.play(440.0)
    tone2.play(880.0)

    mixed = mix(tone1.render, tone2.render)
    samples = np.concatenate([mixed(512) for _ in range(86)])  # ~1 second

    spectrum = np.abs(np.fft.rfft(samples * np.hanning(len(samples))))
    freqs = np.fft.rfftfreq(len(samples), 1.0 / RATE)
    peaks = freqs[spectrum > np.max(spectrum) * 0.1]

    assert any(pytest.approx(440.0, abs=2.0) == f for f in peaks)
    assert any(pytest.approx(880.0, abs=2.0) == f for f in peaks)


def test_the_mixer_clips_the_sum_to_avoid_clipping():
    def loud_render(frames: int) -> np.ndarray:
        return np.ones(frames, dtype=np.float32) * 0.6

    mixed = mix(loud_render, loud_render)
    samples = mixed(100)
    assert np.all(samples <= 1.0)
    assert np.all(samples >= -1.0)


def test_a_struck_tone_starts_at_once_dies_away_and_stops_by_itself():
    tone = ReferenceTone(RATE)
    tone.strike(440.0)
    start = render(tone, 0.1)
    assert abs(start[:64]).max() > 0.5 * LEVEL  # no fade in: struck
    assert abs(peak_hertz(start) - 440.0) < 15
    later = render(tone, 1.0)
    assert loudness(later) < loudness(start)
    render(tone, STRIKE_SECONDS)
    assert not tone.playing  # died away
    assert not render(tone, 0.05).any()


def test_playing_after_a_strike_holds_the_tone_again():
    tone = ReferenceTone(RATE)
    tone.strike(440.0)
    render(tone, 0.2)
    tone.play(440.0)
    render(tone, STRIKE_SECONDS + 0.5)
    assert tone.playing
    assert loudness(render(tone, 0.2)) > 0.5 * LEVEL / 2
