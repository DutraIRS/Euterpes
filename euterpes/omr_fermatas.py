"""The fermatas of a page: arches with a dot in the middle, which nothing else on it is.

homr's model misses few of them, but writes one at many a turn, mordent or trill. So they are
looked for on the picture, and those of the model that are not there go.
"""

from __future__ import annotations

import xml.etree.ElementTree as ElementTree
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from euterpes.omr_words import notations_of

# Lengths are in staff spaces: the distance between two lines of a staff.
_ARCH = ((1.6, 3.4), (0.8, 2.2))
"""How wide and how tall an arch is; a slur over two notes is as wide, but flatter."""
_DOT = (0.2, 0.65)
"""How wide and how tall its dot is."""
_ASIDE_DOT = 0.3
"""How far to a side of the arch's middle its dot stands at most."""
_ASIDE = 1.2
"""How far to a side of its note's middle a fermata stands at most."""
_AWAY = 12.0
"""How far over or under it: over the beam and the slur of a low note."""

Place = tuple[float, float]


@dataclass(frozen=True, slots=True)
class Fermata:
    """A fermata, by the middle of its arch on the picture and whether it hangs under its note."""

    x: float
    y: float
    under: bool = False


def find_fermatas(clear: Any, space: float) -> list[Fermata]:
    """The fermatas among the pieces of a page's ink, its staff lines taken away."""
    import cv2

    stats = cv2.connectedComponentsWithStats(clear)[2][1:] / space
    wide, high = stats[:, 2], stats[:, 3]
    (narrowest, widest), (flattest, tallest) = _ARCH
    arches = stats[(wide >= narrowest) & (wide <= widest) & (high >= flattest) & (high <= tallest)]
    round_ones = (wide >= _DOT[0]) & (wide <= _DOT[1]) & (high >= _DOT[0]) & (high <= _DOT[1])
    dots = stats[round_ones]
    across, down = dots[:, 0] + dots[:, 2] / 2, dots[:, 1] + dots[:, 3] / 2
    found = []
    for left, top, width, height in arches[:, :4]:
        x, y = left + width / 2, top + height / 2
        inside = (abs(across - x) <= _ASIDE_DOT) & (abs(down - y) < height / 2)
        if inside.any():
            under = bool(down[inside][0] < y)
            found.append(Fermata(float(x * space), float(y * space), under))
    return found


def write_fermatas(
    chords: Sequence[Sequence[tuple[ElementTree.Element, Place]]],
    signs: Sequence[Fermata],
    space: float,
) -> None:
    """Write each fermata at the chord or rest it stands over or under, and at no other."""
    held = {id(chord) for sign in signs if (chord := _held_by(sign, chords, space)) is not None}
    for chord in chords:
        for note, _where in chord:
            for notations in note.findall("notations"):
                for mark in notations.findall("fermata"):
                    notations.remove(mark)
        if id(chord) in held:
            ElementTree.SubElement(notations_of(chord[0][0]), "fermata")


def _held_by(
    sign: Fermata, chords: Sequence[Sequence[tuple[ElementTree.Element, Place]]], space: float
) -> Sequence[tuple[ElementTree.Element, Place]] | None:
    """The chord or rest a fermata is of: the nearest on the side its arch is open to."""
    near = [
        (away, at)
        for at, chord in enumerate(chords)
        for _note, (x, y) in chord
        if abs(x - sign.x) <= _ASIDE * space
        and 0 < (away := sign.y - y if sign.under else y - sign.y) <= _AWAY * space
    ]
    return chords[min(near)[1]] if near else None
