"""How far the letters of words reach over the line they stand on, and under it."""

from __future__ import annotations

RISE, TAIL = 0.74, 0.2
"""How far letters reach over their line and hang under it, in times their size."""
SMALL_RISE = 0.48
"""...and those that are no higher than an x."""
_LOW = frozenset("acegmnopqrsuvwxyz.,:;-– ")
_HANGING = frozenset("gjpqyQ,;")


def rise_of(words: str, size: float) -> float:
    """How far the letters of some words reach over their line."""
    return (SMALL_RISE if _LOW.issuperset(words) else RISE) * size


def tail_of(words: str, size: float) -> float:
    """How far they hang under it."""
    return 0.0 if _HANGING.isdisjoint(words) else TAIL * size
