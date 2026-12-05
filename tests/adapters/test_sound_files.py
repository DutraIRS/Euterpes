"""Listening to a sound file: how far it has gone, and stopping it."""

import wave
from pathlib import Path

import numpy as np

from euterpes.adapters.sound_files import RATE, SoundFiles
from euterpes.core.ports import Watch


def tone(path: Path, seconds: float) -> Path:
    """A plain A, as a 16-bit mono WAV."""
    times = np.arange(int(RATE * seconds)) / RATE
    samples = (0.4 * np.sin(2 * np.pi * 440 * times) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(samples.tobytes())
    return path


def test_the_listening_says_how_far_it_has_gone(tmp_path):
    shares: list[float] = []
    frames = SoundFiles().listen(tone(tmp_path / "a.wav", 3), 60, Watch(shares.append))
    assert frames
    assert shares == sorted(shares), "it only goes forward"
    assert shares[0] < 0.1 < 0.8 < shares[-1] <= 1


def test_a_stopped_listening_gives_back_what_it_heard_by_then(tmp_path):
    path = tone(tmp_path / "a.wav", 3)
    whole = SoundFiles().listen(path, 60)
    watch = Watch()
    watch.reached = lambda share: watch.stop() if share > 0.3 else None  # type: ignore[method-assign]
    cut = SoundFiles().listen(path, 60, watch)
    assert 0 < len(cut) < len(whole) / 2
