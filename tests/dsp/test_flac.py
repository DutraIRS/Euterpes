"""The FLAC encoder: files a decoder reads back sample for sample."""

import tracemalloc

import numpy as np
import pytest

from euterpes.dsp.flac import BLOCK, encode_flac, pcm16

miniaudio = pytest.importorskip("miniaudio")


def decoded(data: bytes) -> np.ndarray:
    sound = miniaudio.decode(
        data, output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=44100
    )
    return np.frombuffer(sound.samples, dtype=np.int16)


@pytest.mark.parametrize(
    "samples",
    [
        0.5 * np.sin(np.arange(3 * BLOCK + 123) / 7)
        + 0.01 * np.random.default_rng(1).standard_normal(3 * BLOCK + 123),
        np.zeros(BLOCK + 5),
        np.full(10, 0.3),
        np.linspace(-1, 1, 17),
    ],
)
def test_a_flac_file_holds_the_samples_exactly(samples):
    data = encode_flac(samples, 44100)
    assert data.startswith(b"fLaC")
    assert np.array_equal(decoded(data), pcm16(samples))


def test_a_long_sound_is_not_copied_whole_while_it_is_encoded():
    samples = np.zeros(1024 * BLOCK, dtype=np.float32)

    tracemalloc.start()
    try:
        encode_flac(samples, 44100)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()

    assert peak < samples.nbytes / 2


def test_flac_is_smaller_than_the_samples_it_holds():
    tone = 0.5 * np.sin(np.arange(44100) * 2 * np.pi * 440 / 44100)
    assert len(encode_flac(tone, 44100)) < len(tone) * 2 * 0.7
