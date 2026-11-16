"""Tests for the PortAudio adapter with a scripted fake sounddevice."""

from __future__ import annotations

import sys
import types

import pytest

from euterpes.adapters.audio import PortAudioOutput


class FakeStream:
    """A stand-in for ``sounddevice.OutputStream`` that calls its callback on demand."""

    def __init__(self, callback) -> None:
        self.callback = callback
        self.started = False
        self.closed = False

    def start(self) -> None:
        self.started = True

    def close(self) -> None:
        self.closed = True

    def pull(self, frames: int) -> None:
        import numpy as np

        outdata = np.zeros((frames, 1), dtype=np.float32)
        self.callback(None, outdata, frames, None, None)


@pytest.fixture()
def fake_sounddevice(monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """Put a fake ``sounddevice`` module into ``sys.modules`` and return it."""
    module = types.ModuleType("sounddevice")

    def make_stream(**kwargs) -> FakeStream:
        return FakeStream(kwargs["callback"])

    module.OutputStream = make_stream
    monkeypatch.setitem(sys.modules, "sounddevice", module)
    return module


def test_start_calls_render_and_counts_frames(fake_sounddevice: types.ModuleType) -> None:
    output = PortAudioOutput(sample_rate=1000)
    output.start(lambda frames: __import__("numpy").zeros(frames, dtype="float32"))
    stream = output._stream
    stream.pull(100)
    stream.pull(50)
    assert output.stream_time() == pytest.approx(0.15)


def test_start_and_stop_are_idempotent(fake_sounddevice: types.ModuleType) -> None:
    output = PortAudioOutput()
    output.start(lambda frames: __import__("numpy").zeros(frames, dtype="float32"))
    first = output._stream
    output.start(lambda frames: __import__("numpy").zeros(frames, dtype="float32"))
    assert output._stream is first
    output.stop()
    output.stop()
    assert first.closed


def test_missing_device_raises_runtime_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = types.ModuleType("sounddevice")

    def broken(**kwargs) -> FakeStream:
        raise OSError("no device")

    module.OutputStream = broken
    monkeypatch.setitem(sys.modules, "sounddevice", module)
    output = PortAudioOutput()
    with pytest.raises(RuntimeError, match="unavailable"):
        output.start(lambda frames: None)
