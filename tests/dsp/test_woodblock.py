"""The woodblock: a knock that ends by itself, struck where it is scheduled, silent on demand."""

import numpy as np
import pytest

from euterpes.dsp.woodblock import (
    FADE_SECONDS,
    HIT_SECONDS,
    LEVEL,
    REST_PITCH,
    WoodblockSynth,
    make_woodblock,
)

RATE = 44100


def render(synth: WoodblockSynth, seconds: float, block: int = 512) -> np.ndarray:
    """Pull ``seconds`` of sound in blocks, as the sound card would."""
    total = round(seconds * RATE)
    blocks = [synth.render(min(block, total - done)) for done in range(0, total, block)]
    return np.concatenate(blocks) if blocks else np.zeros(0, dtype=np.float32)


def peak_hertz(samples: np.ndarray) -> float:
    spectrum = np.abs(np.fft.rfft(samples * np.hanning(len(samples))))
    return float(np.fft.rfftfreq(len(samples), 1.0 / RATE)[np.argmax(spectrum)])


def test_a_knock_is_short_and_peaks_at_its_level():
    knock = make_woodblock(RATE)
    assert knock.dtype == np.float32 and len(knock) == round(HIT_SECONDS * RATE)
    assert float(np.abs(knock).max()) == pytest.approx(LEVEL)
    assert float(np.abs(knock[-200:]).max()) < 0.002  # fallen silent by its end


def test_a_higher_pitch_knocks_higher():
    low, high = make_woodblock(RATE, REST_PITCH), make_woodblock(RATE, REST_PITCH + 12)
    assert peak_hertz(low) == pytest.approx(1720.0, abs=40.0)
    assert peak_hertz(high) > peak_hertz(low) * 1.8


def test_a_note_is_struck_where_it_is_scheduled_and_ends_by_itself():
    synth = WoodblockSynth(RATE)
    synth.note_on(REST_PITCH, 127, 0, at=0.5)
    assert not render(synth, 0.49).any()
    heard = render(synth, HIT_SECONDS + 0.02)
    assert heard.any() and float(np.abs(heard).max()) == pytest.approx(LEVEL, abs=0.01)
    assert not render(synth, 0.1).any()  # no note_off was needed
    assert len(synth._knocks) == 0


def test_the_velocity_grows_the_knock():
    loud, soft = WoodblockSynth(RATE), WoodblockSynth(RATE)
    loud.note_on(REST_PITCH, 127, 0, at=0.0)
    soft.note_on(REST_PITCH, 40, 0, at=0.0)
    assert np.abs(render(soft, 0.1)).max() > 0
    assert np.abs(render(loud, 0.1)).max() > np.abs(render(soft, 0.1)).max()


def test_silence_drops_what_is_to_come_and_fades_what_is_sounding():
    synth = WoodblockSynth(RATE)
    synth.note_on(REST_PITCH, 127, 0, at=0.0)
    synth.note_on(REST_PITCH, 127, 0, at=0.3)
    assert render(synth, 0.01).any()
    synth.silence()
    after = render(synth, 0.4)
    fade = round(FADE_SECONDS * RATE)
    assert after[:fade].any() and not after[fade:].any()  # the second knock never sounds


def test_the_clicks_are_the_metronome_s_own():
    synth = WoodblockSynth(RATE)
    synth.click(True, at=0.0)
    heard = render(synth, 0.05)
    assert heard.any() and peak_hertz(heard) == pytest.approx(1568.0, abs=20.0)
    assert not render(synth, 0.05).any()
