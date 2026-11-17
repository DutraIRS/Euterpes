"""What listening produces: one frame of pitch per analysis step.

The pitch tracker (``euterpes.dsp.pitch``) makes these from microphone sound. The tuner shows
them, and the practice tools turn them into played notes.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PitchFrame:
    """One analysis frame of sound.

    Attributes:
        time: When the frame starts, in seconds of the input stream.
        frequency: The pitch heard, in hertz, or None for silence or no clear pitch.
        level: How loud the frame is, from 0 to 1 (the root mean square of its samples).
    """

    time: float
    frequency: float | None
    level: float
