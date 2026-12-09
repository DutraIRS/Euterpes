"""Listening through a microphone: the pitch heard, for the tuner, and the notes played.

The microphone is open only while something asks to listen (:meth:`Listener.start`) and the
global mute is off (:meth:`Listener.set_muted`). Muting closes the device itself, so nothing is
heard at all, not merely ignored. Sound is analysed in memory, and stored only in a practice
take you asked to record: the queue between the audio thread and the interface holds under a
second of sound, dropping the oldest.

The interface calls :meth:`Listener.tick` often. It analyses what arrived on the interface
thread and puts every frame on the player's clock, so practice can compare heard notes with the
music.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from euterpes.core.frames import PitchFrame
from euterpes.core.ports import AudioInput, Clock, PitchTracker
from euterpes.core.practice import HeardNote, Segmenter
from euterpes.core.tuning import DEFAULT_REFERENCE

BLOCK_LIMIT = 64
"""The most blocks of sound kept between two ticks: under a second with usual block sizes."""


class Listener:
    """Turns the sound of a microphone into pitch frames and notes."""

    def __init__(self, source: AudioInput, tracker: PitchTracker, clock: Clock) -> None:
        self._source = source
        self._tracker = tracker
        self._clock = clock
        self._inbox: deque[tuple[Any, float, float]] = deque(maxlen=BLOCK_LIMIT)
        self._users: set[str] = set()
        """Who asked to listen and has not stopped."""
        self._muted = False
        self._open = False
        self._offset: float | None = None
        self._microphone = ""
        self._reference = DEFAULT_REFERENCE
        self._segmenter = Segmenter(reference=self._reference)
        self.latest: PitchFrame | None = None
        """The last frame analysed, for the tuner. None while the microphone is closed."""
        self.tap: Callable[[Any, float], None] | None = None
        """Given each block of sound with its time on the clock, while a take is recorded."""

    @property
    def sample_rate(self) -> int:
        """Samples per second of the microphone."""
        return self._source.sample_rate

    @property
    def listening(self) -> bool:
        """Whether the microphone is open now."""
        return self._open

    @property
    def wanted(self) -> bool:
        """Whether something asked to listen, muted or not."""
        return bool(self._users)

    @property
    def muted(self) -> bool:
        """Whether the global mute keeps the microphone closed."""
        return self._muted

    @property
    def reference(self) -> float:
        """The frequency of A4 that notes are named by, in hertz."""
        return self._reference

    def microphones(self) -> list[str]:
        """The names of the microphones that can be chosen."""
        return self._source.names()

    def use_microphone(self, name: str) -> None:
        """Listen with this microphone, or with the system's for "". It changes at once.

        Raises:
            RuntimeError: If it is listening and the microphone cannot be opened.
        """
        if name == self._microphone:
            return
        self._microphone = name
        if self._open:
            self._source.stop()
            self._open = False
            self._forget()
        self._source.choose(name)
        self._apply()

    def set_reference(self, hertz: float) -> None:
        """Name notes by another tuning of A4, such as 415 or 442 hertz."""
        self._reference = hertz
        self._segmenter = Segmenter(reference=hertz)

    def start(self, user: str = "") -> None:
        """Ask to listen, for ``user``. The microphone opens unless the global mute is on.

        Raises:
            RuntimeError: If there is no microphone to open.
        """
        asked = user in self._users
        self._users.add(user)
        try:
            self._apply()
        except RuntimeError:
            if not asked:
                self._users.discard(user)
            raise

    def stop(self, user: str | None = None) -> None:
        """``user`` stops listening, and the microphone closes once nobody listens.

        Without a user, it closes whoever asked, as when the program ends.
        """
        if user is None:
            self._users.clear()
        else:
            self._users.discard(user)
        self._apply()

    def set_muted(self, muted: bool) -> None:
        """Turn the global mute on, which closes the microphone, or off, which reopens it if asked.

        Raises:
            RuntimeError: If unmuting fails to open the microphone.
        """
        self._muted = muted
        self._apply()

    def _apply(self) -> None:
        """Open or close the device to match what is wanted and the mute."""
        should = bool(self._users) and not self._muted
        if should and not self._open:
            self._source.start(self._receive)
            self._open = True
        elif not should and self._open:
            self._source.stop()
            self._open = False
            self._forget()

    def _forget(self) -> None:
        """Drop every trace of the sound heard so far."""
        self._inbox.clear()
        self._offset = None
        self._segmenter = Segmenter(reference=self._reference)
        self.latest = None

    def _receive(self, samples: Any, time: float) -> None:
        """Keep a block with the moment it arrived. Runs on the audio thread."""
        self._inbox.append((samples, time, self._clock.now()))

    def tick(self) -> tuple[list[PitchFrame], list[HeardNote]]:
        """Analyse the sound that arrived since the last tick.

        Returns:
            The pitch frames, and the notes that began in them, timed on the player's clock.
        """
        frames: list[PitchFrame] = []
        while self._inbox:
            samples, time, arrived = self._inbox.popleft()
            end = time + len(samples) / self._source.sample_rate
            delay = arrived - end
            self._offset = delay if self._offset is None else min(self._offset, delay)
            if self.tap is not None and self._open:
                self.tap(samples, time + self._offset)
            frames += self._tracker.feed(samples, time)
        if not self._open:
            return [], []
        offset = self._offset or 0.0
        frames = [replace(frame, time=frame.time + offset) for frame in frames]
        if frames:
            self.latest = frames[-1]
        return frames, self._segmenter.feed(frames)
