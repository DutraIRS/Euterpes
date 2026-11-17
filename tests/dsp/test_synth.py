"""The additive synthesiser and the metronome click, as signals."""

import numpy as np
import pytest

from euterpes.dsp.click import CLICK_SECONDS, make_click
from euterpes.dsp.synth import FADE_SECONDS, MAX_VOICES, RELEASE_SECONDS, AdditiveSynth

RATE = 44100


def render(synth: AdditiveSynth, seconds: float, block: int = 512) -> np.ndarray:
    """Pull ``seconds`` of sound in blocks, as the sound card would."""
    total = round(seconds * RATE)
    blocks = [synth.render(min(block, total - done)) for done in range(0, total, block)]
    return np.concatenate(blocks)


def peak_hertz(samples: np.ndarray) -> float:
    spectrum = np.abs(np.fft.rfft(samples * np.hanning(len(samples))))
    return float(np.fft.rfftfreq(len(samples), 1.0 / RATE)[np.argmax(spectrum)])


def loudness(samples: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))


def test_a4_sounds_at_440_hertz():
    synth = AdditiveSynth(RATE)
    synth.note_on(69, 100, 0, at=0.0)
    assert peak_hertz(render(synth, 1.0)) == pytest.approx(440.0, abs=1.0)


@pytest.mark.parametrize(("pitch", "hertz"), [(60, 261.63), (81, 880.0), (36, 65.41), (96, 2093.0)])
def test_each_pitch_sounds_at_its_frequency(pitch, hertz):
    synth = AdditiveSynth(RATE)
    synth.note_on(pitch, 100, 0, at=0.0)
    assert peak_hertz(render(synth, 1.0)) == pytest.approx(hertz, abs=1.5)


def test_output_is_mono_float32_of_the_asked_length():
    block = AdditiveSynth(RATE).render(300)
    assert block.dtype == np.float32
    assert block.shape == (300,)
    assert not block.any()


def test_a_note_starts_on_the_sample_it_was_asked_for():
    synth = AdditiveSynth(RATE)
    synth.note_on(69, 100, 0, at=0.5)
    samples = render(synth, 1.0, block=441)
    first = int(np.flatnonzero(samples)[0])
    assert abs(first - RATE // 2) <= 2


def test_the_block_size_does_not_change_the_sound():
    def play(block: int) -> np.ndarray:
        synth = AdditiveSynth(RATE)
        synth.note_on(64, 90, 0, at=0.01)
        synth.note_off(64, 0, at=0.2)
        synth.click(True, at=0.05)
        return render(synth, 0.5, block=block)

    assert np.allclose(play(64), play(4096), atol=1e-6)


def test_a_time_in_the_past_means_now():
    synth = AdditiveSynth(RATE)
    synth.render(1000)
    synth.note_on(60, 100, 0, at=-5.0)
    assert synth.render(256).any()


def test_a_released_note_dies_away():
    synth = AdditiveSynth(RATE)
    synth.note_on(60, 127, 0, at=0.0)
    synth.note_off(60, 0, at=0.1)
    samples = render(synth, 1.0)
    after = samples[round((0.1 + RELEASE_SECONDS) * RATE) :]
    assert np.max(np.abs(after)) < 1e-3
    assert not samples[round((0.1 + RELEASE_SECONDS) * RATE) + 16 :].any()


def test_a_held_note_fades_like_a_struck_string_but_keeps_sounding():
    synth = AdditiveSynth(RATE)
    synth.note_on(60, 100, 0, at=0.0)
    samples = render(synth, 4.0)
    early, late = loudness(samples[: RATE // 2]), loudness(samples[-RATE // 2 :])
    assert late < 0.6 * early
    assert late > 0.01


def test_a_harder_note_is_louder():
    def level(velocity: int) -> float:
        synth = AdditiveSynth(RATE)
        synth.note_on(60, velocity, 0, at=0.0)
        return loudness(render(synth, 0.3))

    assert level(30) < level(80) < level(127)


def test_note_off_releases_only_its_own_pitch_and_channel():
    synth = AdditiveSynth(RATE)
    synth.note_on(60, 100, 0, at=0.0)
    synth.note_on(60, 100, 1, at=0.0)
    synth.note_off(60, 1, at=0.0)
    synth.note_off(72, 0, at=0.0)  # nothing to release: ignored
    render(synth, 0.5)
    assert peak_hertz(render(synth, 0.5)) == pytest.approx(261.63, abs=3.0)


def test_the_same_pitch_twice_releases_the_later_note_first():
    synth = AdditiveSynth(RATE)
    synth.note_on(64, 100, 0, at=0.0)
    synth.note_on(64, 100, 0, at=0.1)
    synth.note_off(64, 0, at=0.2)
    synth.note_off(64, 0, at=0.3)
    samples = render(synth, 1.0)
    assert np.max(np.abs(samples)) <= 1.0
    assert not samples[round((0.3 + RELEASE_SECONDS) * RATE) + 16 :].any()


def test_many_voices_never_leave_the_range():
    synth = AdditiveSynth(RATE)
    for pitch in range(30, 62):
        synth.note_on(pitch, 127, 0, at=0.0)
    assert np.max(np.abs(render(synth, 0.3))) <= 1.0


def test_the_oldest_note_makes_room_when_too_many_sound():
    synth = AdditiveSynth(RATE)
    synth.note_on(100, 100, 5, at=0.0)  # the oldest: dropped below
    for pitch in range(20, 20 + MAX_VOICES):
        synth.note_on(pitch, 100, 0, at=0.0)
    for pitch in range(20, 20 + MAX_VOICES):
        synth.note_off(pitch, 0, at=0.0)
    render(synth, 0.5)
    assert not render(synth, 0.1).any()


def test_silence_fades_what_sounds_and_drops_what_is_scheduled():
    synth = AdditiveSynth(RATE)
    synth.note_on(60, 100, 0, at=0.0)
    synth.note_on(64, 100, 0, at=0.0)
    synth.note_off(64, 0, at=0.05)
    synth.note_on(67, 100, 0, at=1.0)
    synth.click(True, at=1.0)
    render(synth, 0.1)
    synth.silence()
    tail = render(synth, 2.0)
    assert not tail[round(FADE_SECONDS * RATE) + 16 :].any()


def test_silence_does_not_cut_with_a_jump():
    synth = AdditiveSynth(RATE)
    synth.note_on(57, 127, 0, at=0.0)
    before = render(synth, 0.2)
    synth.silence()
    after = render(synth, 0.05)
    assert abs(float(after[0]) - float(before[-1])) < 0.1


def test_a_click_is_short_and_an_accent_is_louder_and_higher():
    plain, accent = make_click(RATE, accent=False), make_click(RATE, accent=True)
    assert len(plain) == len(accent) == round(CLICK_SECONDS * RATE)
    assert plain.dtype == np.float32
    assert np.max(np.abs(accent)) > np.max(np.abs(plain))
    assert np.max(np.abs(accent)) <= 1.0
    assert abs(float(plain[-1])) < 0.01


def test_a_click_sounds_at_its_time_and_then_ends():
    synth = AdditiveSynth(RATE)
    synth.click(False, at=0.25)
    samples = render(synth, 1.0, block=300)
    first = int(np.flatnonzero(samples)[0])
    assert abs(first - RATE // 4) <= 2
    assert not samples[RATE // 4 + round(CLICK_SECONDS * RATE) + 1 :].any()
