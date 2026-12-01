"""Which note is meant on the staff (:mod:`euterpes.core.editing.writing`), and its name shown."""

from __future__ import annotations

from euterpes.core.editing.writing import (
    Writing,
    beat_target,
    dragged_pitch,
    home_voice,
    letter_pitch,
    sounding_at,
    writing_at,
)
from euterpes.core.pitch import STEP_NAMES, Pitch
from euterpes.ui import names


def shown(pitch: Pitch) -> str:
    """A pitch's name as people read it: ``F♯5``, ``B♭4``."""
    signs = {-2: "♭♭", -1: "♭", 0: "", 1: "♯", 2: "♯♯"}
    return names.display(f"{STEP_NAMES[pitch.step]}{signs[pitch.alter]}{pitch.octave}")


__all__ = [
    "Writing",
    "beat_target",
    "dragged_pitch",
    "home_voice",
    "letter_pitch",
    "shown",
    "sounding_at",
    "writing_at",
]
