"""How far the letters of words reach over the line they stand on, and under it."""

from __future__ import annotations

from collections.abc import Iterator
from itertools import groupby
from unicodedata import combining

RISE, TAIL = 0.74, 0.2
"""How far letters reach over their line and hang under it, in times their size."""
SMALL_RISE = 0.48
"""...and those that are no higher than an x."""
_LOW = frozenset("acegmnopqrsuvwxyz.,:;-– ")
_HANGING = frozenset("gjpqyQ,;|\u01c0")
_BRACKETS, _BRACKET_TAIL = frozenset("()[]{}"), 0.12
"""Brackets hang too, but not as far."""


def rise_of(words: str, size: float) -> float:
    """How far the letters of some words reach over their line."""
    return (SMALL_RISE if _LOW.issuperset(words) else RISE) * size


def tail_of(words: str, size: float) -> float:
    """How far they hang under it."""
    if not _HANGING.isdisjoint(words):
        return TAIL * size
    return 0.0 if _BRACKETS.isdisjoint(words) else _BRACKET_TAIL * size


_NARROW = frozenset("fijlrtI.,:;!'’()[]|- ")
_WIDE = frozenset("mwMW")
_WIDTHS = {"narrow": 0.3, "small": 0.5, "capital": 0.7, "wide": 0.85}
"""About how wide letters are, in times their size."""
_LAST_LETTER = "\u2e7f"
"""After it come the signs of Chinese and Japanese, as wide as they are high."""


def _width_of(letter: str) -> float:
    if letter > _LAST_LETTER:
        return 1.0
    if combining(letter):  # a line under the letter before it
        return 0.0
    if letter in _NARROW:
        return _WIDTHS["narrow"]
    if letter in _WIDE:
        return _WIDTHS["wide"]
    return _WIDTHS["capital" if letter.isupper() else "small"]


def width_of(words: str, size: float) -> float:
    """About how wide some words are, by their letters, where no font is at hand to measure them."""
    return size * sum(map(_width_of, words))


def outline_of(
    words: str, size: float, width: float
) -> Iterator[tuple[float, float, float, float]]:
    """How far each stretch of some words, ``width`` wide in all, reaches over and under the line.

    A stretch is the letters side by side that reach as far as one another: where it begins and
    ends, how far it rises and how far it hangs. Nothing is where the words are parted.
    """
    share = width / (sum(map(_width_of, words)) or 1.0)
    at = 0.0
    for (rise, tail), letters in groupby(words, key=lambda letter: _reach_of(letter, size)):
        begun, at = at, at + share * sum(map(_width_of, letters))
        if rise or tail:
            yield begun, at, rise, tail


def _reach_of(letter: str, size: float) -> tuple[float, float]:
    return (0.0, 0.0) if letter.isspace() else (rise_of(letter, size), tail_of(letter, size))
