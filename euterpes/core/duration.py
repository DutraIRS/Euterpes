"""Notated durations with exact arithmetic.

Lengths are fractions of a whole note: a crotchet (quarter note) is ``Fraction(1, 4)``.
Fractions keep triplets and dots exact, so positions never drift.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

_LONGEST_LOG2 = -2  # a longa
_SHORTEST_LOG2 = 7  # a 128th note
_MAX_DOTS = 3
_SIGNS = {
    -1: "\U0001d15c",
    0: "\U0001d15d",
    1: "\U0001d157\U0001d165",
    2: "\u2669",
    3: "\u266a",
    4: "\U0001d161",
    5: "\U0001d162",
    6: "\U0001d163",
    7: "\U0001d164",
}
"""The drawn notes a text font has, by note value."""


@dataclass(frozen=True, slots=True)
class Duration:
    """A notated duration: a note value, dots and an optional multiplier.

    Attributes:
        log2: The note value as a power of two: 0 is a whole note, 1 a half, 2 a quarter,
            3 an eighth. Negative values are longer: -1 is a breve, -2 a longa.
        dots: The number of augmentation dots.
        multiplier: The factor LilyPond writes as ``*3/2``. It changes the length, not the look;
            ``*0`` makes a moment that takes no time, as in ``s1*0``.
    """

    log2: int
    dots: int = 0
    multiplier: Fraction = Fraction(1)

    def __post_init__(self) -> None:
        if self.dots < 0:
            raise ValueError(f"dots cannot be negative, got {self.dots}")
        if self.multiplier < 0:
            raise ValueError(f"multiplier cannot be negative, got {self.multiplier}")

    @property
    def base(self) -> Fraction:
        """The length of the note value alone, without dots or multiplier."""
        if self.log2 >= 0:
            return Fraction(1, 2**self.log2)
        return Fraction(2**-self.log2)

    @property
    def length(self) -> Fraction:
        """The full length, with dots and multiplier."""
        dotted = self.base * (2 - Fraction(1, 2**self.dots))
        return dotted * self.multiplier

    @property
    def sign(self) -> str:
        """The note as a sign among words, as in ``\u2669. = 60``: a longa is a breve."""
        return _SIGNS[min(max(self.log2, -1), _SHORTEST_LOG2)] + "." * self.dots

    def tremolo_strokes(self, value: int) -> int:
        """How many strokes cross the stem of a note of this duration trembled in ``value``.

        ``value`` is the note value repeated, 32 for thirty-second notes. The note's own beams
        or flags count towards it; one to four strokes are drawn.
        """
        return min(max(value.bit_length() - 1 - max(self.log2, 2), 1), 4)

    def tremolo_value(self, strokes: int) -> int:
        """The note value that this many strokes tremble a note of this duration in."""
        return 1 << (strokes + max(self.log2, 2))

    @classmethod
    def from_length(cls, length: Fraction) -> Duration | None:
        """The plain or dotted duration that lasts exactly ``length``, or None if there is none.

        ``from_length(Fraction(3, 8))`` is a dotted quarter. A length such as 5/8 needs two
        tied notes and gives None.
        """
        for dots in range(_MAX_DOTS + 1):
            for log2 in range(_LONGEST_LOG2, _SHORTEST_LOG2 + 1):
                candidate = cls(log2, dots)
                if candidate.length == length:
                    return candidate
        return None


WHOLE = Duration(0)
HALF = Duration(1)
QUARTER = Duration(2)
EIGHTH = Duration(3)
SIXTEENTH = Duration(4)
