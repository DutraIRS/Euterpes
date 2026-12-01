"""The PortAudio output, driven by a fake ``sounddevice`` module, and the silent stand-in."""

from __future__ import annotations

import sys
import types

import numpy as np
import pytest

from euterpes.adapters import audio
from euterpes.adapters.audio import PortAudioInput, PortAudioOutput, SilentOutput
from euterpes.adapters.clock import StreamClock, SystemClock


class FakeStream:
    """Stands in for ``sounddevice.OutputStream``: calls its callback when told to."""

    def __init__(self, callback) -> None:
        self.callback = callback
        self.started = False
        self.closed = False

    def start(self) -> None:
        self.started = True

    def close(self) -> None:
        self.closed = True

    def pull(self, frames: int) -> np.ndarray:
        outdata = np.zeros((frames, 1), dtype=np.float32)
        self.callback(outdata, frames, None, None)
        return outdata


@pytest.fixture
def fake_sounddevice(monkeypatch):
    module = types.ModuleType("sounddevice")
    module.OutputStream = lambda **options: FakeStream(options["callback"])
    monkeypatch.setitem(sys.modules, "sounddevice", module)
    return module


@pytest.fixture
def frozen_time(monkeypatch):
    """A monotonic clock the test moves by hand."""
    now = [100.0]
    monkeypatch.setattr(audio.time, "monotonic", lambda: now[0])
    return now


def tone(frames: int) -> np.ndarray:
    return np.full(frames, 0.25, dtype=np.float32)


def test_the_stream_pulls_sound_from_the_render_callback(fake_sounddevice, frozen_time):
    output = PortAudioOutput(sample_rate=1000, block=100)
    output.start(tone)
    assert output._stream.started
    assert np.all(output._stream.pull(100) == 0.25)


def test_stream_time_counts_delivered_frames(fake_sounddevice, frozen_time):
    output = PortAudioOutput(sample_rate=1000, block=100)
    assert output.stream_time() == 0.0
    output.start(tone)
    output._stream.pull(100)
    output._stream.pull(50)
    assert output.stream_time() == pytest.approx(0.15)


def test_stream_time_moves_on_between_callbacks_by_one_block_at_most(fake_sounddevice, frozen_time):
    output = PortAudioOutput(sample_rate=1000, block=100)
    output.start(tone)
    output._stream.pull(100)
    frozen_time[0] += 0.04
    assert output.stream_time() == pytest.approx(0.14)
    frozen_time[0] += 5.0
    assert output.stream_time() == pytest.approx(0.2)  # never further than one block ahead
    output._stream.pull(100)
    assert output.stream_time() == pytest.approx(0.2)  # and never back


def test_a_failing_render_gives_silence_and_is_remembered(fake_sounddevice, frozen_time):
    def broken(frames: int) -> np.ndarray:
        raise ValueError("boom")

    output = PortAudioOutput(sample_rate=1000)
    output.start(broken)
    assert not np.any(output._stream.pull(64))
    assert "boom" in output.last_problem


def test_start_and_stop_twice_are_harmless(fake_sounddevice):
    output = PortAudioOutput()
    output.start(tone)
    stream = output._stream
    output.start(tone)
    assert output._stream is stream
    output.stop()
    output.stop()
    assert stream.closed


def test_a_missing_device_is_reported(monkeypatch):
    module = types.ModuleType("sounddevice")

    def no_device(**options):
        raise OSError("no device")

    module.OutputStream = no_device
    monkeypatch.setitem(sys.modules, "sounddevice", module)
    with pytest.raises(RuntimeError, match="no sound output"):
        PortAudioOutput().start(tone)


def test_the_silent_output_keeps_time_without_a_device(frozen_time):
    output = SilentOutput()
    output.start(tone)
    frozen_time[0] += 2.5
    assert output.stream_time() == pytest.approx(2.5)
    output.stop()


def test_the_stream_clock_reads_the_output():
    class Output:
        def stream_time(self) -> float:
            return 4.25

    assert StreamClock(Output()).now() == 4.25
    first = SystemClock().now()
    assert SystemClock().now() >= first


class FakeInputStream:
    def __init__(self, callback):
        self.callback = callback
        self.closed = False

    def start(self):
        pass

    def close(self):
        self.closed = True


def test_the_microphone_delivers_mono_blocks_with_their_stream_times(monkeypatch):
    from euterpes.adapters.audio import PortAudioInput

    streams = []
    module = types.ModuleType("sounddevice")
    module.InputStream = lambda **options: (
        streams.append(FakeInputStream(options["callback"])) or (streams[-1])
    )
    monkeypatch.setitem(sys.modules, "sounddevice", module)
    heard = []
    microphone = PortAudioInput(sample_rate=1000, block=4)
    microphone.start(lambda block, time: heard.append((block.tolist(), time)))
    microphone.start(lambda block, time: None)
    for value in (1.0, 2.0):
        streams[0].callback(np.full((4, 1), value, dtype=np.float32), 4, None, None)
    assert heard == [([1.0] * 4, 0.0), ([2.0] * 4, 0.004)]
    assert len(streams) == 1
    microphone.stop()
    microphone.stop()
    assert streams[0].closed


def test_a_missing_microphone_is_reported(monkeypatch):
    from euterpes.adapters.audio import PortAudioInput

    module = types.ModuleType("sounddevice")

    def refuse(**_options):
        raise ValueError("no device")

    module.InputStream = refuse
    monkeypatch.setitem(sys.modules, "sounddevice", module)
    with pytest.raises(RuntimeError, match="no sound input"):
        PortAudioInput().start(lambda *_: None)


@pytest.mark.parametrize("device", [PortAudioOutput, PortAudioInput])
def test_missing_portaudio_is_a_sound_error_not_a_crash(device, monkeypatch):
    monkeypatch.setitem(sys.modules, "sounddevice", None)  # as when the library cannot load
    with pytest.raises(RuntimeError, match="PortAudio is not installed"):
        device().start(lambda *_args: None)


@pytest.mark.parametrize("device", [PortAudioOutput, PortAudioInput])
def test_a_portaudio_that_will_not_start_is_a_sound_error(device, monkeypatch):
    class NoServer:
        """Fails the import as sounddevice does, with an error type of its own."""

        def find_spec(self, name, path=None, target=None):
            if name == "sounddevice":
                raise Exception("PulseAudio_Initialize: Can't connect to server")

    monkeypatch.delitem(sys.modules, "sounddevice", raising=False)
    monkeypatch.setattr(sys, "meta_path", [NoServer(), *sys.meta_path])
    with pytest.raises(audio.SoundStartError, match="would not start"):
        device().start(lambda *_args: None)


def test_in_a_snap_the_library_inside_it_is_found(monkeypatch, tmp_path):
    library = tmp_path / "usr" / "lib" / "x86_64-linux-gnu" / "libportaudio.so.2"
    library.parent.mkdir(parents=True)
    library.write_bytes(b"")
    monkeypatch.setenv("SNAP", str(tmp_path))
    monkeypatch.setattr(audio.ctypes.util, "find_library", lambda name: None)
    search = audio.ctypes.util.find_library
    with audio._carried_library("portaudio", "libportaudio.so.2"):
        assert audio.ctypes.util.find_library("portaudio") == str(library)
        assert audio.ctypes.util.find_library("another") is None
    assert audio.ctypes.util.find_library is search  # as it was


def test_the_packaged_program_finds_its_own_library(monkeypatch, tmp_path):
    """As inside a Flatpak, where the system has no PortAudio."""
    library = tmp_path / "libportaudio.so.2"
    library.write_bytes(b"")
    monkeypatch.delenv("SNAP", raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    monkeypatch.setattr(audio.ctypes.util, "find_library", lambda name: None)
    with audio._carried_library("portaudio", "libportaudio.so.2"):
        assert audio.ctypes.util.find_library("portaudio") == str(library)


def test_the_system_s_library_comes_before_the_carried_one(monkeypatch, tmp_path):
    (tmp_path / "libportaudio.so.2").write_bytes(b"")
    monkeypatch.delenv("SNAP", raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    monkeypatch.setattr(audio.ctypes.util, "find_library", lambda name: "of the system")
    with audio._carried_library("portaudio", "libportaudio.so.2"):
        assert audio.ctypes.util.find_library("portaudio") == "of the system"


def test_the_output_reports_the_device_s_latency(fake_sounddevice):
    output = PortAudioOutput()
    assert output.latency() == 0.0  # nothing open yet
    output.start(tone)
    output._stream.latency = 0.085
    assert output.latency() == pytest.approx(0.085)
    assert SilentOutput().latency() == 0.0


def test_the_chosen_microphone_is_opened_and_an_absent_one_means_the_system_s(monkeypatch):
    opened = []

    class Stream:
        def __init__(self, **options):
            opened.append(options["device"])

        def start(self):
            pass

        def close(self):
            pass

    def device(name, inputs, hostapi=0):
        return {"name": name, "max_input_channels": inputs, "hostapi": hostapi}

    devices = [device("Speakers", 0), device("Built-in", 2), device("USB", 1)]
    devices.append(device("USB", 1, hostapi=1))
    fake = types.SimpleNamespace(
        default=types.SimpleNamespace(hostapi=0), query_devices=lambda: devices, InputStream=Stream
    )
    monkeypatch.setitem(sys.modules, "sounddevice", fake)
    microphone = PortAudioInput()
    assert microphone.names() == ["Built-in", "USB"]
    for name in ("USB", "gone", ""):
        microphone.choose(name)
        microphone.start(lambda *_: None)
        microphone.stop()
    assert opened == [2, None, None]
