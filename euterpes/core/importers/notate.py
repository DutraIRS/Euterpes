"""Writing lengths of time as notes: splitting at bar lines and into note values.

An imported note can last any length and cross bar lines. Notation needs plain or dotted note
values that stay inside their bar, tied together. These helpers do that cutting.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.duration import Duration

_LONGEST = -1  # a breve
_SHORTEST = 7  # a 128th


@dataclass(frozen=True, slots=True)
class Piece:
    """One notated piece of a longer length."""

    onset: Fraction
    duration: Duration

    @property
    def length(self) -> Fraction:
        """How long the piece lasts."""
        return self.duration.length


def note_values(length: Fraction) -> list[Duration]:
    """Plain or dotted note values that add up to ``length``, longest first.

    A length no note values can make exactly, such as a fifth of a crotchet, is rounded down to
    the nearest 128th; nothing longer than a breve is used for a single value.
    """
    values: list[Duration] = []
    left = length
    while left > 0:
        value = _largest_within(left)
        if value is None:
            break
        values.append(value)
        left -= value.length
    return values


def _largest_within(length: Fraction) -> Duration | None:
    for log2 in range(_LONGEST, _SHORTEST + 1):
        for dots in (2, 1, 0):
            candidate = Duration(log2, dots)
            if candidate.length <= length:
                return candidate
    return None


def silences(
    onset: Fraction,
    length: Fraction,
    bar_lines: Sequence[Fraction],
    long_rests: Collection[Fraction] = (),
) -> list[Piece]:
    """:func:`pieces` for rests and spacers, which must come to exactly the length asked for.

    A stretch no plain values make up, a fifth of a bar beside quintuplets, is one whole rest
    with a multiplier. So is one beside another voice's rest of several bars, that begins at one
    of ``long_rests``: they are drawn as one bar.
    """
    found: list[Piece] = []
    position = onset
    end = onset + length
    for line in [*(line for line in bar_lines if onset < line < end), end]:
        values = pieces(position, line - position, [])
        exact = sum((piece.length for piece in values), Fraction(0)) == line - position
        if not exact or (position in long_rests and len(values) > 1):
            values = [Piece(position, Duration(0, 0, line - position))]
        found += values
        position = line
    return found


def pieces(onset: Fraction, length: Fraction, bar_lines: Sequence[Fraction]) -> list[Piece]:
    """Cut a length into notated pieces that never cross a bar line.

    Args:
        onset: Where the length starts.
        length: How long it lasts.
        bar_lines: The positions of the bar lines, sorted.

    Returns:
        The pieces in order, to be tied together.
    """
    found: list[Piece] = []
    position = onset
    end = onset + length
    for line in [*(line for line in bar_lines if onset < line < end), end]:
        for value in note_values(line - position):
            found.append(Piece(position, value))
            position += value.length
        position = line
    return found
