"""How words are set round the music: how large, and how near it.

The program has a manner of its own. A file that places its own lines of music reproduces an
edition, so its words are as large and stand as near as LilyPond would set them.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from euterpes.core.engraving.primitives import TextStyle, magnified, text_style
from euterpes.core.model import LyricLook, Score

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
        sung: How far below the middle of the staff the first of them stands.
        sung_room: How far they keep from what reaches below their staff, near it.
        sung_over: How far they keep over the next staff and its notes, where they can.
        sung_style: How their letters are set.
        number: The size of a bar number.
        instrument: The size of an instrument's name before its staff.
        near: Whether words stand as near the staff as its ink allows, lyrics too, a tempo's
            number is set in plain letters, and a bar number ends where its staff begins.
    """

    words: float = 1.6
    tempo: float = WORDS
    lyrics: float = 1.7
    verse: float = 2.3
    sung: float = 6.2
    sung_room: float = 0.5
    sung_over: float = 1.5
    sung_style: TextStyle = TextStyle.REGULAR
    number: float = 1.3
    instrument: float = 1.7
    near: bool = False


def _singing(manner: Manner, look: LyricLook) -> Manner:
    """The manner with its lyrics set as a file asks."""
    return replace(
        manner,
        lyrics=WORDS * magnified(look.steps),
        verse=look.apart,
        sung=look.under,
        sung_room=look.room,
        sung_over=look.next_room,
        sung_style=text_style(look.bold, look.italic),
    )


HOUSE = Manner()
LILYPOND = _singing(
    Manner(
        words=WORDS,
        tempo=WORDS,
        number=WORDS * magnified(-2),
        instrument=WORDS,
        near=True,
    ),
    LyricLook(),
)


def manner_of(score: Score) -> Manner:
    """The manner a score's words are set in."""
    return _singing(LILYPOND, score.lyric_look) if score.places_lines else HOUSE
