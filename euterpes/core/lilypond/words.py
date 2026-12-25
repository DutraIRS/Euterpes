r"""How the program writes LilyPond: note names with octaves, durations, keys and clefs.

The reader turns text into music; these functions turn music back into words of text, for
the edits made on the staff and for the scores the importers write.
"""

from __future__ import annotations

from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.lilypond.names import DUTCH, spell
from euterpes.core.model import Clef
from euterpes.core.pitch import Key, Pitch

PEDAL_FORMS_OF = {
    "down": r"\sustainOn",
    "up": r"\sustainOff",
    "sostenuto down": r"\sostenutoOn",
    "sostenuto up": r"\sostenutoOff",
    "una corda": r"\unaCorda",
    "tre corde": r"\treCorde",
}
"""The LilyPond command each single pedal move is written as."""

CLEF_WORDS = {
    Clef.TREBLE: "treble",
    Clef.BASS: "bass",
    Clef.ALTO: "alto",
    Clef.TENOR: "tenor",
    Clef.TREBLE_8VB: '"treble_8"',
    Clef.SOPRANO: "soprano",
    Clef.MEZZOSOPRANO: "mezzosoprano",
    Clef.BARITONE: "baritone",
}


def pitch_text(pitch: Pitch, marks: int, language: str = DUTCH) -> str:
    """A pitch's name in a language, with ``marks`` octave marks: ``cis''`` or ``bes,``."""
    return spell(pitch.step, pitch.alter, language) + ("'" * marks if marks > 0 else "," * -marks)


def tonic_of(key: Key) -> Pitch:
    """The tonic of a key, in the octave of middle C."""
    minor = key.mode in ("minor", "aeolian")
    fifths = key.fifths + (3 if minor else 0)
    step = (fifths * 4) % 7  # each fifth up is four steps up
    return Pitch(step, Key(fifths).alteration(step), 4)


def key_text(key: Key, language: str = DUTCH) -> str:
    r"""A key signature as LilyPond writes it: ``\key g \major``."""
    minor = key.mode in ("minor", "aeolian")
    tonic = tonic_of(key)
    return f"\\key {spell(tonic.step, tonic.alter, language)} \\{'minor' if minor else 'major'}"


def duration_text(duration: Duration) -> str:
    r"""A duration as LilyPond writes it: ``4``, ``8.``, ``\breve``, ``1*3/4``."""
    base = {-1: "\\breve", -2: "\\longa", -3: "\\maxima"}.get(
        duration.log2, str(2 ** max(duration.log2, 0))
    )
    text = base + "." * duration.dots
    multiplier = duration.multiplier
    if multiplier != 1:
        text += f"*{multiplier.numerator}" + (
            f"/{multiplier.denominator}" if multiplier.denominator > 1 else ""
        )
    return text


def as_duration(length: Fraction) -> Duration:
    """A plain or dotted note value for a length, or a whole note with a multiplier."""
    found = Duration.from_length(length)
    return found if found is not None else Duration(0, 0, length)
