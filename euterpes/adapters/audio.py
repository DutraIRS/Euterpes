"""PortAudio through ``sounddevice``: the real sound card behind ``AudioOutput``."""

from __future__ import annotations

from typing import Any

from euterpes.core.ports import RenderCallback


class PortAudioOutput:
    """An ``AudioOutput`` that plays through a ``sounddevice.OutputStream``."""

    def __init__(self, sample_rate: int = 44100) -> None:
        """Store the rate; nothing opens until :meth:`start`."""
        self.sample_rate = sample_rate
        self._stream: Any = None
        self._frames_delivered = 0

    def start(self, render: RenderCallback) -> None:
        """Open the stream; does nothing if already started.

        Raises:
            RuntimeError: If the audio device or driver is unavailable.
        """
        if self._stream is not None:
            return
        import sounddevice  # Imported here so tests can inject a fake.

        try:
            self._stream = sounddevice.OutputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
                callback=self._make_callback(render),
            )
            self._stream.start()
        except Exception as error:  # sounddevice raises many device errors.
            self._stream = None
            raise RuntimeError(f"audio device unavailable: {error}") from error

    def stop(self) -> None:
        """Close the stream; does nothing if already stopped."""
        if self._stream is None:
            return
        self._stream.close()
        self._stream = None

    def stream_time(self) -> float:
        """Seconds of sound delivered since :meth:`start`."""
        return self._frames_delivered / self.sample_rate

    def _make_callback(self, render: RenderCallback) -> Any:
        """Build the sounddevice callback that pulls from ``render``."""

        def callback(_indata: Any, outdata: Any, frames: int, _time: Any, _status: Any) -> None:
            block = render(frames)
            self._frames_delivered += frames
            outdata[:] = block.reshape(-1, 1)

        return callback
