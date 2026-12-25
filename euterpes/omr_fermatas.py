"""The fermatas of a page: arches with a dot in the middle, which nothing else on it is.

homr's model misses few of them, but writes one at many a turn, mordent or trill. So they are
looked for on the picture, and those of the model that are not there go. One may stand over a bar
line, where a piece of a study ends: homr has no place for that.
"""

from __future__ import annotations

import xml.etree.ElementTree as ElementTree
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from euterpes.core.musicxml_names import stand_on_side
from euterpes.omr_lines import Lines
from euterpes.omr_sides import say_where
from euterpes.omr_words import Staff, notations_of

# Lengths are in staff spaces: the distance between two lines of a staff.
_ARCH = ((1.6, 3.4), (0.8, 2.2))
"""How wide and how tall an arch is; a slur over two notes is as wide, but flatter."""
_DOT = (0.2, 0.8)
"""How wide and how tall its dot is."""
_ENDS = 0.2
"""How much of its width each end of an arch is, and its middle."""
_BENT = 0.25
"""How far its middle is over both of its ends at least, over its height: a piece of a slur goes up
or down all along."""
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

    _count, labels, boxes, _centres = cv2.connectedComponentsWithStats(clear)
    boxes = boxes[1:, :4]
    stats = boxes / space
    wide, high = stats[:, 2], stats[:, 3]
    (narrowest, widest), (flattest, tallest) = _ARCH
    arches = (wide >= narrowest) & (wide <= widest) & (high >= flattest) & (high <= tallest)
    round_ones = (wide >= _DOT[0]) & (wide <= _DOT[1]) & (high >= _DOT[0]) & (high <= _DOT[1])
    dots = stats[round_ones]
    across, down = dots[:, 0] + dots[:, 2] / 2, dots[:, 1] + dots[:, 3] / 2
    found = []
    for at in arches.nonzero()[0].tolist():
        left, top, width, height = stats[at]
        x, y = left + width / 2, top + height / 2
        inside = (abs(across - x) <= _ASIDE_DOT) & (abs(down - y) < height / 2)
        if inside.any():
            under = bool(down[inside][0] < y)
            column, row, across_it, down_it = boxes[at].tolist()
            shape = labels[row : row + down_it, column : column + across_it] == at + 1
            if _is_bent(shape[::-1] if under else shape):
                found.append(Fermata(float(x * space), float(y * space), under))
    return found


def _is_bent(shape: Any) -> bool:
    """Whether the middle of a piece of ink is over both of its ends."""
    height, width = shape.shape
    part = max(round(_ENDS * width), 1)
    begins = 0, (width - part) // 2, width - part
    first, middle, last = (shape[:, at : at + part].nonzero()[0].mean() for at in begins)
    return bool(min(first, last) - middle >= _BENT * height)


def write_fermatas(
    chords: Sequence[Sequence[tuple[ElementTree.Element, Place]]],
    signs: Sequence[Fermata],
    staves: Sequence[Staff],
    space: float,
    lines: Sequence[Lines] = (),
) -> list[Fermata]:
    """Write each fermata at the chord or rest it stands over or under, and at no other.

    Those that are left are of none. ``lines`` are the staves' own, to measure where it stands.
    """
    of_chords = [(sign, _held_by(sign, chords, staves, space)) for sign in signs]
    held = {id(chord): sign for sign, chord in of_chords if chord is not None}
    for chord in chords:
        for note, _where in chord:
            for notations in note.findall("notations"):
                for mark in notations.findall("fermata"):
                    notations.remove(mark)
        if id(chord) in held:
            mark = ElementTree.SubElement(notations_of(chord[0][0]), "fermata")
            sign = held[id(chord)]
            stand_on_side(mark, below=sign.under)
            say_where(mark, (sign.x, sign.y), chord, lines)
    return [sign for sign, chord in of_chords if chord is None]


def write_over_bar_lines(
    score: ElementTree.Element,
    chords: Sequence[Sequence[tuple[ElementTree.Element, Place]]],
    signs: Sequence[Fermata],
    staves: Sequence[Staff],
) -> None:
    """Write each fermata between the last chord of a measure and the next one's over the bar line.

    Args:
        score: The score the chords are of.
        chords: The page's chords and rests, each note with where it was seen.
        signs: The fermatas that are of none of them.
        staves: The page's staves, in the same pixels.
    """
    measures = {note: measure for measure in score.iter("measure") for note in measure}
    for sign in signs:
        staff = _staff_of(sign, staves)
        if staff is None:
            continue
        row = [(x, note) for ((note, (x, y)), *_) in chords if staff is _nearest(staves, y)]
        before = max(
            (each for each in row if each[0] < sign.x), key=lambda each: each[0], default=None
        )
        after = min(
            (each for each in row if each[0] > sign.x), key=lambda each: each[0], default=None
        )
        if before is None or (after is not None and measures[after[1]] is measures[before[1]]):
            continue
        _over_the_end(measures[before[1]], sign)


def _over_the_end(measure: ElementTree.Element, sign: Fermata) -> None:
    """Set a fermata over the bar line that a measure ends at."""
    end = measure.find("barline[@location='right']")
    if end is None:
        end = ElementTree.SubElement(measure, "barline", location="right")
    held = ElementTree.Element("fermata", type="inverted" if sign.under else "upright")
    end.insert(len(end.findall("bar-style")), held)


def _staff_of(sign: Fermata, staves: Sequence[Staff]) -> Staff | None:
    """The staff a fermata stands over, or under, if any: the nearest on that side."""
    beyond = [
        each for each in staves if (each.bottom < sign.y if sign.under else each.top > sign.y)
    ]
    return min(beyond, key=lambda each: abs(each.top - sign.y), default=None)


def _nearest(staves: Sequence[Staff], y: float) -> Staff:
    """The staff whose middle is nearest to a height."""
    return min(staves, key=lambda each: abs(each.top + each.bottom - 2 * y))


def _held_by(
    sign: Fermata,
    chords: Sequence[Sequence[tuple[ElementTree.Element, Place]]],
    staves: Sequence[Staff],
    space: float,
) -> Sequence[tuple[ElementTree.Element, Place]] | None:
    """The chord or rest a fermata is of: the nearest on the side its arch is open to.

    None is past the staff the sign stands over or under: that is the next line's.
    """
    staff, down = _staff_of(sign, staves), -1 if sign.under else 1
    near = [
        (away, at)
        for at, chord in enumerate(chords)
        for _note, (x, y) in chord
        if abs(x - sign.x) <= _ASIDE * space
        and 0 < (away := down * (y - sign.y)) <= _AWAY * space
        and (staff is None or down * (_nearest(staves, y).top - staff.top) <= 0)
    ]
    return chords[min(near)[1]] if near else None
