"""Sound output and input through PortAudio, and a silent stand-in without a sound card.

The count of samples delivered to the sound card is the master clock of the program. Between two
callbacks the clock is moved on by the system clock, never by more than one block, so the cursor
moves smoothly and the clock never goes back.
"""

from __future__ import annotations

import ctypes.util
import os
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from euterpes.core.ports import RenderCallback, Samples

BLOCK_FRAMES = 256
"""Samples per callback: about 6 ms at 44.1 kHz."""


class SoundStartError(RuntimeError):
    """PortAudio is there and would not start, as when there is no sound server to reach."""


def _sounddevice() -> Any:
    """The sounddevice module, or a RuntimeError saying why there is none.

    The Windows wheels carry PortAudio; on Linux it is the system's (the libportaudio2 package),
    or else the one a snap or the packaged program carries.
    """
    try:
        with _carried_library("portaudio", "libportaudio.so.2"):
            import sounddevice
    except (OSError, ImportError) as error:  # OSError: sounddevice found no PortAudio
        raise RuntimeError(
            f"PortAudio is not installed (libportaudio2 on Linux): {error}"
        ) from error
    except Exception as error:  # PortAudio's own error, a type only the failed import defines
        raise SoundStartError(f"the sound system would not start: {error}") from error
    return sounddevice


@contextmanager
def _carried_library(name: str, file: str) -> Iterator[None]:
    """While this lasts, let ``find_library`` also find a library carried with the program.

    It asks the system's tools, which know nothing of a snap's own libraries, nor of those in
    the packaged program's folder: inside a Flatpak that folder holds the only PortAudio. The
    system's library, where one is found, comes first.
    """
    carried = _carried(file)
    if carried is None:
        yield
        return
    search = ctypes.util.find_library

    def find(wanted: str) -> str | None:
        found = search(wanted)
        return str(carried) if found is None and wanted == name else found

    ctypes.util.find_library = find
    try:
        yield
    finally:
        ctypes.util.find_library = search


def _carried(file: str) -> Path | None:
    """The library file inside the snap or the packaged program, if either has it."""
    snap = os.environ.get("SNAP")
    if snap and (found := next(Path(snap).glob(f"usr/lib/*/{file}"), None)):
        return found
    packaged = getattr(sys, "_MEIPASS", None)  # set by PyInstaller
    if packaged and (Path(packaged) / file).is_file():
        return Path(packaged) / file
    return None


class PortAudioOutput:
    """An ``AudioOutput`` that plays through ``sounddevice`` (PortAudio)."""

    def __init__(self, sample_rate: int = 44100, block: int = BLOCK_FRAMES) -> None:
        self.sample_rate = sample_rate
        self._block = block
        self._stream: Any = None
        self._progress: tuple[int, float | None] = (0, None)
        self.last_problem = ""
        """The last thing the sound card or the render callback reported, for the log."""

    def start(self, render: RenderCallback) -> None:
        """Open the default output device and start pulling sound from ``render``.

        Raises:
            RuntimeError: If no output device can be opened.
        """
        if self._stream is not None:
            return
        sounddevice = _sounddevice()
        try:
            stream = sounddevice.OutputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
                blocksize=self._block,
                latency="low",
                callback=self._callback(render),
            )
            stream.start()
        except Exception as error:  # PortAudio reports device problems with many types
            raise RuntimeError(f"no sound output: {error}") from error
        self._stream = stream

    def stop(self) -> None:
        """Close the device. Does nothing if it is not open."""
        stream, self._stream = self._stream, None
        if stream is not None:
            stream.close()

    def stream_time(self) -> float:
        """Seconds of sound delivered since the stream started, moving on between callbacks."""
        frames, stamp = self._progress
        seconds = frames / self.sample_rate
        if stamp is None:
            return seconds
        return seconds + min(time.monotonic() - stamp, self._block / self.sample_rate)

    def latency(self) -> float:
        """The output latency PortAudio reports for the open stream, in seconds; 0 when closed."""
        if self._stream is None:
            return 0.0
        try:
            return max(float(self._stream.latency), 0.0)
        except (AttributeError, TypeError, ValueError):
            return 0.0

    def _callback(self, render: RenderCallback) -> Any:
        def fill(outdata: Any, frames: int, _time: Any, status: Any) -> None:
            if status:
                self.last_problem = str(status)
            try:
                outdata[:, 0] = render(frames)
            except Exception as error:  # a fault in the mix must not kill the audio thread
                self.last_problem = f"render failed: {error}"
                outdata.fill(0)
            delivered, _stamp = self._progress
            self._progress = (delivered + frames, time.monotonic())

        return fill


class SilentOutput:
    """An ``AudioOutput`` for machines without a sound card: nothing is heard, time still runs."""

    sample_rate = 44100

    def __init__(self) -> None:
        self._origin = time.monotonic()

    def start(self, render: RenderCallback) -> None:
        """Accept the render callback and never call it."""

    def stop(self) -> None:
        """Nothing to close."""

    def stream_time(self) -> float:
        """Seconds since this output was made."""
        return time.monotonic() - self._origin

    def latency(self) -> float:
        """Nothing is heard, so nothing is late."""
        return 0.0


class PortAudioInput:
    """An ``AudioInput`` that records a microphone through ``sounddevice``.

    PortAudio lists the devices once, when it starts: one plugged in later is not seen
    until the program starts again.
    """

    def __init__(self, sample_rate: int = 44100, block: int = 512) -> None:
        self.sample_rate = sample_rate
        self._block = block
        self._stream: Any = None
        self._name = ""

    def names(self) -> list[str]:
        """The names of the microphones that can be chosen; none without PortAudio."""
        try:
            return list(self._inputs(_sounddevice()))
        except Exception:  # PortAudio reports device problems with many types
            return []

    def choose(self, name: str) -> None:
        """Open this microphone from the next start on; "" or an absent one, the system's."""
        self._name = name

    @staticmethod
    def _inputs(sounddevice: Any) -> dict[str, int]:
        """The index of each input device by name, among those of the system's usual API.

        Windows offers every device through several APIs; one of them is enough.
        """
        usual = sounddevice.default.hostapi
        found: dict[str, int] = {}
        for index, device in enumerate(sounddevice.query_devices()):
            if device["hostapi"] == usual and device["max_input_channels"] > 0:
                found.setdefault(device["name"], index)
        return found

    def start(self, on_block: Callable[[Samples, float], None]) -> None:
        """Open the chosen input device and deliver its sound to ``on_block``.

        Raises:
            RuntimeError: If no input device can be opened.
        """
        if self._stream is not None:
            return
        sounddevice = _sounddevice()
        received = 0

        def take(indata: Any, frames: int, _time: Any, _status: Any) -> None:
            nonlocal received
            on_block(indata[:, 0].copy(), received / self.sample_rate)
            received += frames

        try:
            stream = sounddevice.InputStream(
                device=self._inputs(sounddevice).get(self._name) if self._name else None,
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
                blocksize=self._block,
                callback=take,
            )
            stream.start()
        except Exception as error:  # PortAudio reports device problems with many types
            raise RuntimeError(f"no sound input: {error}") from error
        self._stream = stream

    def stop(self) -> None:
        """Close the device. Does nothing if it is not open."""
        stream, self._stream = self._stream, None
        if stream is not None:
            stream.close()
