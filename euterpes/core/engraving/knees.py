"""Which stems of a beam go up and which go down, where the beam goes between its notes.

The stems of one beam point one way, unless the file turns some of them the other, or the notes
leap so far that the beam has room between them. The numbers are LilyPond 2.26's.
"""

from __future__ import annotations

from collections.abc import Sequence

LEAP = 6.74
"""How many staff spaces apart the notes over and under a beam are, at least, for it to go
between them by itself."""
LEAP_EACH = 0.81
"""How many more for each beam after the first."""


def beam_stems(
    places: Sequence[Sequence[int]], asked: Sequence[int], usual: bool, beams: int
) -> list[bool]:
    """Whether the stem of each note under a beam goes up.

    Args:
        places: The staff positions of each note or chord.
        asked: The side the file turns each stem to: 1 up, -1 down, 0 neither.
        usual: Whether they would all go up by the note farthest from the middle line.
        beams: How many beams the shortest of the notes has.
    """
    if not any(asked):
        return _over_a_leap(places, beams) or [usual] * len(places)
    height = sum(min(each) + max(each) for each in places)
    free = height < 0 if height else usual  # they go by the notes' middle, not by the farthest
    ups = [side > 0 if side else free for side in asked]
    under = [max(each) for each, up in zip(places, ups, strict=True) if up]
    over = [min(each) for each, up in zip(places, ups, strict=True) if not up]
    if under and over and max(under) >= min(over):
        return [2 * len(under) > len(ups)] * len(ups)  # no beam goes between these
    return ups


def beam_up(places: Sequence[Sequence[int]], usual: bool) -> bool:
    """Whether the stems under one beam go up in a file that places its own lines.

    By the note farthest from the middle line, as ever; where one is as far over it as another
    is under it, by the farthest note of each chord, taken together.
    """
    if max(map(max, places)) != -min(map(min, places)):
        return usual
    return sum(max(each, key=lambda place: (abs(place), place)) for each in places) < 0


def _over_a_leap(places: Sequence[Sequence[int]], beams: int) -> list[bool] | None:
    """The stems up to a beam in the widest gap between the notes, and those down to it."""
    spans = sorted((min(each), max(each)) for each in places)
    widest, middle, reached = 0, 0.0, spans[0][1]
    for low, high in spans[1:]:
        if low - reached > widest:
            widest, middle = low - reached, (low + reached) / 2
        reached = max(reached, high)
    if widest / 2 <= LEAP + LEAP_EACH * (beams - 1):
        return None
    return [max(each) < middle for each in places]
