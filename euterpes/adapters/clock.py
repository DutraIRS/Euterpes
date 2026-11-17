"""Clocks behind the ``Clock`` port."""

from __future__ import annotations

import time

from euterpes.core.ports import AudioOutput


class SystemClock:
    """A ``Clock`` reading the monotonic system clock."""

    def now(self) -> float:
        """Seconds since an arbitrary start; never goes back."""
        return time.monotonic()


class StreamClock:
    """A ``Clock`` reading the sound card's clock, so playback and the cursor share one time."""

    def __init__(self, output: AudioOutput) -> None:
        self._output = output

    def now(self) -> float:
        """Seconds of sound delivered so far."""
        return self._output.stream_time()
