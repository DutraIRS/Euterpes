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


def event_keys(score: Score, accidentals: bool, names: bool) -> dict[int, str]:
    """The colour key of a whole event, when every note of it takes the same one.

    The parts an event's notes share — the stem, a flag, the dots — may be coloured only then:
    a stem shared with a plainer note (a chord of F sharp and A) stays in ink. Beams are drawn
    as a segment for each note, so a coloured note paints only its own stretch of the beam.
    """
    keys = note_keys(score, accidentals, names)
    found: dict[int, str] = {}
    for event in score.events():
        own = [keys.get((event.id, index)) for index in range(len(event.notes))]
        if own and own[0] is not None and all(key == own[0] for key in own):
            found[event.id] = own[0]
    return found
