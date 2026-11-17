"""Finding the notes of one voice in a stream of pitch frames from the microphone.

The pitch tracker says, many times a second, which pitch it hears and how loud. A note begins
when one pitch has been heard steadily for a few frames. A change of pitch begins a new note,
and so does a fresh attack on the same pitch: the sound fading and swelling again, as when a
note is repeated. Short glitches, such as a frame an octave off, are ignored.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

from euterpes.core.frames import PitchFrame
from euterpes.core.tuning import DEFAULT_REFERENCE, midi_of

STEADY_FRAMES = 3
"""How many frames in a row must hear a pitch before it counts as a note."""

FLOOR = 0.01
"""Frames quieter than this level are silence."""

DIP = 0.5
"""A note has faded once its level falls below this share of its peak."""

SWELL = 2.0
"""A faded note is struck again when its level grows this many times above its lowest point."""


@dataclass(frozen=True, slots=True)
class HeardNote:
    """A note found in the sound.

    Attributes:
        time: When it began: the first frame of its steady run.
        pitch: Its MIDI number, rounded to the nearest semitone.
        level: How loud it was when it was recognised, from 0 to 1.
    """

    time: float
    pitch: int
    level: float


class Segmenter:
    """Turns pitch frames into the notes of a single voice."""

    def __init__(
        self,
        steady: int = STEADY_FRAMES,
        floor: float = FLOOR,
        reference: float = DEFAULT_REFERENCE,
    ) -> None:
        self._steady = steady
        self._floor = floor
        self._reference = reference
        self._sounding: int | None = None
        self._candidate: int | None = None
        self._run = 0
        self._since = 0.0
        self._peak = 0.0
        self._valley = math.inf

    def feed(self, frames: Iterable[PitchFrame]) -> list[HeardNote]:
        """Take the next frames, in time order, and return the notes that began in them."""
        found: list[HeardNote] = []
        for frame in frames:
            note = self._take(frame)
            if note is not None:
                found.append(note)
        return found

    def _take(self, frame: PitchFrame) -> HeardNote | None:
        if frame.frequency is None or frame.level < self._floor:
            self._sounding = self._candidate = None
            self._run = 0
            return None
        pitch = round(midi_of(frame.frequency, self._reference))
        if pitch == self._sounding:
            return self._continue(frame, pitch)
        if pitch == self._candidate:
            self._run += 1
        else:
            self._candidate, self._run, self._since = pitch, 1, frame.time
        if self._run < self._steady:
            return None
        self._sounding, self._candidate = pitch, None
        self._peak, self._valley = frame.level, math.inf
        return HeardNote(self._since, pitch, frame.level)

    def _continue(self, frame: PitchFrame, pitch: int) -> HeardNote | None:
        """Follow the level of the sounding note, and report it when it is struck again."""
        self._candidate, self._run = None, 0
        level = frame.level
        if self._valley < math.inf and level >= self._valley * SWELL:
            self._peak, self._valley = level, math.inf
            return HeardNote(frame.time, pitch, level)
        if level < self._peak * DIP:
            self._valley = min(self._valley, level)
        else:
            self._peak = max(self._peak, level)
        return None
