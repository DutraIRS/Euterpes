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
from euterpes.core.model import Score
from euterpes.core.pitch import STEP_NAMES, Pitch
from euterpes.core.timing import beat_at
from euterpes.i18n import _
from euterpes.ui import names


def shown(pitch: Pitch) -> str:
    """A pitch's name as people read it: ``F♯5``, ``B♭4``."""
    signs = {-2: "♭♭", -1: "♭", 0: "", 1: "♯", 2: "♯♯"}
    return names.display(f"{STEP_NAMES[pitch.step]}{signs[pitch.alter]}{pitch.octave}")


def described(score: Score, event_id: int, note: int | None) -> str:
    """What a note is and when, in words: "D5 · bar 14, beat 2 1/2"; empty when it is not there.

    ``note`` is which of a chord's; None for a rest.
    """
    event = next((event for event in score.events() if event.id == event_id), None)
    place = beat_at(score, event.onset) if event is not None else None
    if event is None or place is None:
        return ""
    bar, beat = place
    whole, part = divmod(beat, 1)
    return _("{note} · bar {bar}, beat {beat}").format(
        note=_("Rest") if note is None else shown(event.notes[note].pitch),
        bar=bar.number,
        beat=f"{whole} {part}" if part else whole,
    )


__all__ = [
    "Writing",
    "beat_target",
    "described",
    "dragged_pitch",
    "home_voice",
    "letter_pitch",
    "shown",
    "sounding_at",
    "writing_at",
]
