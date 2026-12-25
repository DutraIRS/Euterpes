"""Tempo marks that a recognition engine reads as plain words.

A printed ``♩ = 120`` is a drawn note, an equals sign and a number. An engine reads the note as a
letter (``J``), drops the equals sign, or keeps it: ``J 120``, ``J = 120``, ``Moderato (J = 80)``.
:func:`metronome_words` takes such a text apart into the words, the beat that is counted and
how many of them there are in a minute.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from fractions import Fraction

SLOWEST, FASTEST = 30, 320
"""The beats a minute a tempo mark is taken to give: a bar number or a year is none."""

_QUARTER = Fraction(1, 4)
_EIGHTH = Fraction(1, 8)
_HALF = Fraction(1, 2)
_SIXTEENTH = Fraction(1, 16)

_DOTTED = "[Jj♩♪\U0001d15e\U0001d161]\\s*[.·]\\s*[=\\d]"
"""A drawn note, or the letter read for one, with a dot after it."""

_PATTERN = re.compile(
    r"""^\s*
    (?P<words>[^\W\d_]{3,}[^\d=()\[\]]*?)?      # Moderato, Allegro con brio
    [\s(\[]*
    (?P<unit>[^\w\s=()\[\]]|[A-Za-z]|[A-Za-z][.·]) # the drawn note, as the engine read it
    \s*[.·]?\s*
    [=≈:]?\s*
    (?:c(?:a)?\.\s*)?
    (?P<speed>\d{2,3})
    [\s)\].]*$""",
    re.VERBOSE,
)


@dataclass(frozen=True, slots=True)
class Metronome:
    """A tempo mark read from words.

    Attributes:
        words: What stands before the number, such as ``Moderato``; empty if nothing does.
        beat: The length counted, in whole notes.
        per_minute: How many of them there are in a minute.
    """

    words: str
    beat: Fraction
    per_minute: int


def metronome_words(text: str) -> Metronome | None:
    """The tempo a text gives, if it reads as a metronome mark."""
    found = _PATTERN.match(text.replace(" ", " "))
    if found is None:
        return None
    speed = int(found.group("speed"))
    if not SLOWEST <= speed <= FASTEST:
        return None
    unit = found.group("unit")
    equals = "=" in text or "≈" in text
    if unit[0].isalpha() and not equals and unit[0] not in "Jjd":
        return None  # a word or a letter, with a number after it: not a drawn note
    return Metronome((found.group("words") or "").strip(" -–—,"), _beat_of(unit, text), speed)


def _beat_of(unit: str, text: str) -> Fraction:
    """The note an engine's letter or symbol stands for, dotted if a dot follows it."""
    if unit[0] in "♪\U0001d160":
        beat = _EIGHTH
    elif unit[0] in "\U0001d15e" or unicodedata.name(unit[0], "") == "MUSICAL SYMBOL HALF NOTE":
        beat = _HALF
    elif unit[0] == "\U0001d161":
        beat = _SIXTEENTH
    else:
        beat = _QUARTER
    dotted = unit.endswith((".", "·")) or re.search(_DOTTED, text) is not None
    return beat * Fraction(3, 2) if dotted else beat
