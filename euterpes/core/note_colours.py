"""Which colour each note of a score is drawn in, for reading it: sharps and flats, note names.

Two aids for people who have not yet memorised the staff: every note with an accidental
(sharps in one colour, flats in another), and every note coloured by its name (all the Cs one
colour, all the Ds another). The core decides the *key* of each note's colour; the interface
turns a key into a colour of the person's choosing.
"""

from __future__ import annotations

from euterpes.core.model import Score
from euterpes.core.pitch import STEP_NAMES

NAMES = tuple(STEP_NAMES)
"""The seven note names, in the order of a pitch's ``step``."""

SHARP = "sharp"
FLAT = "flat"
NAME_PREFIX = "name:"

KEYS = (SHARP, FLAT, *(NAME_PREFIX + name for name in NAMES))
"""Every colour key a note can take."""


def note_keys(score: Score, accidentals: bool, names: bool) -> dict[tuple[int, int], str]:
    """The colour key of each note, by (event id, index of the note in its chord).

    Notes with no key (naturals when only accidentals are asked for) are left out. When both
    aids are on, an altered note takes the colour of its accidental and the rest their name's.

    Args:
        score: The score to colour.
        accidentals: Colour sharps and flats (double ones too).
        names: Colour every other note by its name.
    """
    found: dict[tuple[int, int], str] = {}
    if not accidentals and not names:
        return found
    for event in score.events():
        for index, note in enumerate(event.notes):
            pitch = note.pitch
            if accidentals and pitch.alter:
                found[(event.id, index)] = SHARP if pitch.alter > 0 else FLAT
            elif names:
                found[(event.id, index)] = NAME_PREFIX + NAMES[pitch.step]
    return found
