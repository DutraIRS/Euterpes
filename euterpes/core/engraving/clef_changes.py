"""Where a clef stands that changes inside a bar, as LilyPond sets it.

It goes with the notes it is for: a space before them, their accidentals and graces, however far
the notes before are. Where there is no room for that it stands halfway between the two.
"""

from __future__ import annotations

from collections.abc import Iterable

_BEFORE_NOTES = 1.0
"""The room between the clef and the first ink of its notes, in staff spaces."""
_AT_HEAD = 0.3
"""How far what stands before a head may reach over its left edge: a head on the other side."""


def clef_left(
    inks: Iterable[tuple[float, float]], begins: float, head: float, width: float
) -> float:
    """Where the ink of such a clef begins, from side to side.

    Args:
        inks: Where each sign near the staff begins and ends.
        begins: Where the room of the clef's own notes begins, their accidentals included.
        head: Where the heads of its notes begin.
        width: How wide the clef is.
    """
    first, ended = head, None
    for left, right in inks:
        if (left + right) / 2 < begins:
            ended = right if ended is None else max(ended, right)
        elif right <= head + _AT_HEAD:  # not a head or its ledger lines
            first = min(first, left)
    beside = _BEFORE_NOTES
    if ended is not None:
        beside = min(beside, (first - ended - width) / 2)
    return first - beside - width
