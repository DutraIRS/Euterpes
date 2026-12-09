"""A long sound exported on Android is encoded and given its copy of the score in blocks."""

import gc
import random
import struct
import tracemalloc
from pathlib import Path

import pytest

from euterpes import mobile, paths
from euterpes.core import carrier

SCORE = "\\relative c' { c4 d e f | }"


@pytest.fixture(autouse=True)
def opened(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    monkeypatch.setattr(paths, "_android_home", None)
    mobile.open_text(SCORE)


def _noise(length: int) -> bytes:
    return random.Random(3).randbytes(length)


def _wav(samples: bytes) -> bytes:
    """A WAV file as the app writes one: a format chunk and a data chunk."""
    form = struct.pack("<4sIHHIIHH", b"fmt ", 16, 1, 1, 44100, 88200, 2, 16)
    body = b"WAVE" + form + struct.pack("<4sI", b"data", len(samples)) + samples
    return b"RIFF" + struct.pack("<I", len(body)) + body


def _peak(action) -> int:
    """The most memory Python held at once while ``action`` ran, beyond what it held before."""
    gc.collect()
    tracemalloc.start()
    try:
        action()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


@pytest.mark.parametrize(
    ("suffix", "content"),
    [
        ("wav", _wav(_noise(3_000_000))),
        ("wav", _wav(b"")),
        ("mp3", b"\xff\xfb" + _noise(3_000_001)),
        # Shapes the app does not write, which the carrier takes whole as before.
        ("mp3", carrier.embed(b"\xff\xfb" + _noise(2000), "mp3", "{ d }")),
        ("wav", carrier.embed(_wav(_noise(2000)), "wav", "{ d }")),
        ("wav", _wav(_noise(2000)) + b"odd"),
    ],
    ids=["wav", "empty wav", "mp3", "mp3 with a copy", "wav with a copy", "wav with a tail"],
)
def test_a_sound_carries_the_score_as_the_carrier_would_keep_it(tmp_path, suffix, content):
    path = tmp_path / f"sound.{suffix}"
    path.write_bytes(content)

    assert mobile.export_carry(str(path))

    assert path.read_bytes() == carrier.embed(content, suffix, SCORE)
    assert carrier.extract_file(path) == SCORE
    assert list(tmp_path.glob(".*")) == []  # nothing left beside it


@pytest.mark.parametrize("suffix", ["wav", "mp3"])
def test_a_long_sound_is_not_held_to_carry_the_score(tmp_path, suffix):
    path = tmp_path / f"sound.{suffix}"
    samples = bytes(24_000_000)
    path.write_bytes(_wav(samples) if suffix == "wav" else b"\xff\xfb" + samples)
    del samples

    assert _peak(lambda: mobile.export_carry(str(path))) < 8_000_000


def _encoded_whole(sound: bytes) -> bytes:
    import lameenc

    encoder = lameenc.Encoder()
    encoder.set_bit_rate(mobile.MP3_KBPS)
    encoder.set_in_sample_rate(44100)
    encoder.set_channels(1)
    encoder.set_quality(2)
    return bytes(encoder.encode(sound) + encoder.flush())


@pytest.mark.parametrize("length", [2, 44_100 * 2, (1 << 20) + 2, 3 * (1 << 20) - 6])
def test_an_mp3_encoded_in_blocks_is_the_one_encoded_whole(tmp_path, length):
    pytest.importorskip("lameenc")
    sound, target = tmp_path / "sound.pcm", tmp_path / "sound.mp3"
    sound.write_bytes(_noise(length))

    assert mobile.encode_mp3(str(sound), str(target), 44100) == ""

    assert target.read_bytes() == _encoded_whole(sound.read_bytes())


def test_a_long_sound_is_not_held_to_encode_it(tmp_path):
    pytest.importorskip("lameenc")
    sound, target = tmp_path / "sound.pcm", tmp_path / "sound.mp3"
    sound.write_bytes(bytes(24_000_000))

    assert _peak(lambda: mobile.encode_mp3(str(sound), str(target), 44100)) < 8_000_000
