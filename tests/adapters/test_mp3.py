"""MP3 encoding with LAME: a rendered sine comes out as a real MP3 of about the right length."""

import tracemalloc

import numpy as np
import pytest

from euterpes.adapters import mp3
from euterpes.adapters.mp3 import BITRATE_KBPS, LameEncoder
from euterpes.dsp import flac

pytest.importorskip("lameenc")

RATE = 44100
BITRATES = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]
"""MPEG-1 layer III bitrates by header index."""


def first_frame(data: bytes) -> tuple[int, int, int]:
    """The (bitrate, sample rate, channels) of the first MPEG audio frame in the data."""
    start = 0
    if data[:3] == b"ID3":  # skip an ID3v2 tag
        start = 10 + int.from_bytes(bytes(b & 0x7F for b in data[6:10]), "big")
    at = data.index(b"\xff", start)
    while data[at + 1] & 0xE0 != 0xE0:
        at = data.index(b"\xff", at + 1)
    header = int.from_bytes(data[at : at + 4], "big")
    assert (header >> 19) & 3 == 3, "MPEG-1"
    assert (header >> 17) & 3 == 1, "layer III"
    bitrate = BITRATES[(header >> 12) & 15]
    rate = [44100, 48000, 32000][(header >> 10) & 3]
    channels = 1 if (header >> 6) & 3 == 3 else 2
    return bitrate, rate, channels


def test_a_sine_becomes_a_mono_mp3_of_the_right_length():
    seconds = 2.0
    t = np.arange(int(RATE * seconds)) / RATE
    sine = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)

    data = LameEncoder().encode(sine, RATE)

    assert first_frame(data) == (BITRATE_KBPS, RATE, 1)
    expected = BITRATE_KBPS * 1000 / 8 * seconds  # constant bitrate: bytes follow the duration
    assert expected * 0.9 < len(data) < expected * 1.15


@pytest.mark.parametrize("count", [0, 1, 1151, 4000, 12345])
def test_encoding_in_chunks_gives_the_file_encoding_at_once_gives(monkeypatch, count):
    samples = np.random.default_rng(1).uniform(-1.2, 1.2, count).astype(np.float32)
    whole = LameEncoder().encode(samples, RATE)

    monkeypatch.setattr(flac, "CHUNK", 1000)  # not a whole number of MP3 frames

    assert LameEncoder().encode(samples, RATE) == whole


def test_a_long_sound_is_not_copied_whole_while_it_is_encoded():
    samples = np.zeros(16 * flac.CHUNK, dtype=np.float32)

    tracemalloc.start()
    try:
        LameEncoder().encode(samples, RATE)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()

    assert peak < samples.nbytes / 2


def test_the_encoder_is_available_when_lameenc_is_installed():
    assert LameEncoder().available()


def test_a_missing_module_is_reported_not_hidden(monkeypatch):
    monkeypatch.setattr(mp3, "_module", lambda: None)
    encoder = LameEncoder()
    assert not encoder.available()
    with pytest.raises(RuntimeError, match="not installed"):
        encoder.encode(np.zeros(100, dtype=np.float32), RATE)
