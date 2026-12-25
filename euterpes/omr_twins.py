"""The place of a note on the page, carried from the mended reading to homr's own.

homr tells well which notes a bar has and only roughly where along the line it saw each: often
nearer to the next head than to its own. The mending finds each note its printed head, with all
the notes of the line to go by. A bar that stays as homr read it (:mod:`euterpes.omr_guard`) has
the same notes, and what is written at them, the words sung, the curves and the fingerings, goes
by where they stand. So each symbol is told apart before anything is mended, and homr's own
takes the place that its mended twin was given.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from typing import Any

_NAME = "read_as"
"""What a symbol is told apart by: a copy of it has the same."""


def tell_apart(staffs: Iterable[Sequence[Any]]) -> None:
    """Give each symbol homr read a number of its own, that its copies keep."""
    symbols = (symbol for voice in staffs for symbol in voice)
    for number, symbol in enumerate(symbols):
        setattr(symbol, _NAME, number)


def set_at_their_twins(as_read: Iterable[Sequence[Any]], mended: Iterable[Sequence[Any]]) -> None:
    """Have each note and rest of ``as_read`` stand where the mending found it, in place.

    One the mending took out stays where homr saw it. Of several made from one, a note put in
    beside it among them, the one that stands nearest to where homr saw it is its twin.
    """
    found: dict[int, list[tuple[float, float]]] = {}
    for voice in mended:
        for symbol in voice:
            if (number := getattr(symbol, _NAME, None)) is not None and symbol.image_coordinates:
                found.setdefault(number, []).append(symbol.image_coordinates)
    for voice in as_read:
        for symbol in voice:
            seen, places = symbol.image_coordinates, found.get(getattr(symbol, _NAME, -1))
            if seen and places and symbol.rhythm.startswith(("note", "rest")):
                symbol.image_coordinates = min(places, key=lambda at: math.dist(at, seen))
