"""Listening through a microphone: the pitch heard, for the tuner, and the notes played.

The sound card delivers blocks of sound on its own thread; :class:`Listener` only queues them.
The interface calls :meth:`Listener.tick` often, which analyses what arrived on the interface
thread and puts every frame on the player's clock, so practice can compare heard notes with the
music.
"""

from __future__ import annotations

from dataclasses import replace
from queue import Empty, SimpleQueue
from typing import Any

from euterpes.core.frames import PitchFrame
from euterpes.core.ports import AudioInput, Clock, PitchTracker
from euterpes.core.practice import HeardNote, Segmenter
from euterpes.core.tuning import DEFAULT_REFERENCE


class Listener:
    """Turns the sound of a microphone into pitch frames and notes."""

    def __init__(self, source: AudioInput, tracker: PitchTracker, clock: Clock) -> None:
        self._source = source
        self._tracker = tracker
        self._clock = clock
        self._inbox: SimpleQueue[tuple[Any, float, float]] = SimpleQueue()
        self._listening = False
        self._offset: float | None = None
        self._reference = DEFAULT_REFERENCE
        self._segmenter = Segmenter(reference=self._reference)
        self.latest: PitchFrame | None = None
        """The last frame analysed, for the tuner."""

    @property
    def listening(self) -> bool:
        """Whether the microphone is open."""
        return self._listening

    @property
    def reference(self) -> float:
        """The frequency of A4 that notes are named by, in hertz."""
        return self._reference

    def set_reference(self, hertz: float) -> None:
        """Name notes by another tuning of A4, such as 415 or 442 hertz."""
        self._reference = hertz
        self._segmenter = Segmenter(reference=hertz)

    def start(self) -> None:
        """Open the microphone. Does nothing if it is open.

        Raises:
            RuntimeError: If there is no microphone to open.
        """
        if not self._listening:
            self._source.start(self._receive)
            self._listening = True

    def stop(self) -> None:
        """Close the microphone."""
        if self._listening:
            self._source.stop()
            self._listening = False
            self.latest = None

    def _receive(self, samples: Any, time: float) -> None:
        """Keep a block with the moment it arrived. Runs on the audio thread."""
        self._inbox.put((samples, time, self._clock.now()))

    def tick(self) -> tuple[list[PitchFrame], list[HeardNote]]:
        """Analyse the sound that arrived since the last tick.

        Returns:
            The pitch frames, and the notes that began in them, timed on the player's clock.
        """
        frames: list[PitchFrame] = []
        while True:
            try:
                samples, time, arrived = self._inbox.get_nowait()
            except Empty:
                break
            end = time + len(samples) / self._source.sample_rate
            delay = arrived - end
            self._offset = delay if self._offset is None else min(self._offset, delay)
            frames += self._tracker.feed(samples, time)
        offset = self._offset or 0.0
        frames = [replace(frame, time=frame.time + offset) for frame in frames]
        if frames:
            self.latest = frames[-1]
        return frames, self._segmenter.feed(frames)
