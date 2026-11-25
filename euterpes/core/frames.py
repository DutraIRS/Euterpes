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
        attack: How much new sound the frame brings across the spectrum (spectral flux), from
            0; high where a note is struck. 0 when it is not measured, as from the microphone.
    """

    time: float
    frequency: float | None
    level: float
    attack: float = 0.0
