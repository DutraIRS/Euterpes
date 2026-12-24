"""How words are set round the music: how large, and how near it.

The program has a manner of its own. A file that places its own lines of music reproduces an
edition, so its words are as large and stand as near as LilyPond would set them.
"""

from __future__ import annotations

from dataclasses import dataclass

from euterpes.core.engraving.primitives import magnified
from euterpes.core.model import Score

WORDS = 2.2
"""LilyPond's size of plain words: 11 points to a staff of 20, in staff spaces."""


@dataclass(frozen=True, slots=True)
class Manner:
    """The sizes of the words on a line of music and their distances, in staff spaces.

    Attributes:
        words: The size of words at a note, of a *cresc.* and of an octave sign.
        tempo: The size of a tempo mark.
        lyrics: The size of the syllables sung.
        verse: From one line of lyrics to the next.
        number: The size of a bar number.
        instrument: The size of an instrument's name before its staff.
        near: Whether words stand as near the staff as its ink allows, lyrics too, a tempo's
            number is set in plain letters, and a bar number ends where its staff begins.
    """

    words: float = 1.6
    tempo: float = WORDS
    lyrics: float = 1.7
    verse: float = 2.3
    number: float = 1.3
    instrument: float = 1.7
    near: bool = False


HOUSE = Manner()
LILYPOND = Manner(
    words=WORDS,
    tempo=WORDS,
    lyrics=WORDS * magnified(1),
    verse=2.8,
    number=WORDS * magnified(-2),
    instrument=WORDS,
    near=True,
)


def manner_of(score: Score) -> Manner:
    """The manner a score's words are set in."""
    return LILYPOND if score.places_lines else HOUSE
