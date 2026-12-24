"""Where the rests of a staff stand, by the rules LilyPond sets them with.

Places are counted in half spaces above the middle line of the staff, as those of notes are.
"""

from __future__ import annotations

import math

WHOLE, BREVE = 0, -1
_VOICED = 4
"""Where the rests of an upper voice stand, and as far below the middle those of a lower one."""
_LEAST = 0.7
"""The least room, in spaces, between a rest and the ink of another voice's note."""
HEAD = 1.088
"""How far a note's head reaches over and under its place."""
_STAFF = 5
"""How far from the middle a rest still counts as in the staff: there it keeps to whole spaces."""
_INK = {
    -2: (1.0, -1.0),
    BREVE: (1.0, 0.0),
    WHOLE: (0.0, -0.624),
    1: (0.624, 0.0),
    2: (1.584, -1.28),
    3: (0.82, -1.04),
    4: (0.82, -2.04),
    5: (1.82, -2.04),
    6: (1.82, -3.04),
    7: (2.82, -3.04),
}
"""How far each rest reaches above and below where it is set in LilyPond's font, in spaces."""


def usual_place(log: int, side: int) -> int:
    """Where a rest is set that nothing is in the way of.

    Args:
        log: Its value: 0 a whole rest, 2 a crotchet's.
        side: 1 for an upper voice, -1 for a lower one, 0 for one that has the staff to itself.
    """
    if side:
        return _VOICED * side
    return hung(0, log)


def hung(place: float, log: int) -> int:
    """Where a rest set at a place is drawn: a whole rest hangs from the line over it."""
    return round(place) + (2 if log == WHOLE else 0)


def place_given(top: float, log: int) -> int:
    r"""The place a rest was set at that reaches so many spaces over the middle line.

    It is the place :func:`hung` is asked with, as ``\rest`` after a note gives it.
    """
    return round(2 * (top - _ink(log)[0])) - hung(0, log)


def _ink(log: int) -> tuple[float, float]:
    """How far a rest of a value reaches above and below where it is set."""
    return _INK[min(max(log, -2), 7)]


def clear_place(log: int, place: int, side: int, reach: tuple[float, float]) -> int:
    """Where a rest goes to be clear of the notes of other voices that begin with it.

    Args:
        log: Its value.
        place: Where it would stand without them.
        side: The way it goes: 1 up, -1 down.
        reach: How far down and up the notes and their stems go, in half spaces.
    """
    high, low = (place / 2 + ink for ink in _ink(log))
    overlap = reach[1] / 2 - low if side > 0 else high - reach[0] / 2
    move = math.ceil(round(2 * (overlap + _LEAST), 6))
    if move <= 0:
        return place
    if abs(place + side * move) <= _STAFF:
        move += move % 2
    return place + side * move
