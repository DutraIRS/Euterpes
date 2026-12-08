"""Ogg Vorbis writing."""

import io

import numpy as np
import pytest

from euterpes.adapters import ogg


@pytest.mark.skipif(not ogg.available(), reason="no Vorbis encoder here")
def test_a_whole_piece_is_encoded_not_only_a_short_one():
    """A minute handed to libsndfile in one piece ended the whole program."""
    import soundfile

    rate = 44100
    samples = np.sin(np.linspace(0, 440 * 60 * 2 * np.pi, rate * 60)) / 2
    data = ogg.encode_ogg(samples, rate)
    read, read_rate = soundfile.read(io.BytesIO(data), dtype="float32")
    assert read_rate == rate and len(read) == len(samples)
    assert abs(float(np.abs(read).max()) - 0.5) < 0.1
