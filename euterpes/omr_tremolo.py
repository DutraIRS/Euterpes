"""The slashes through a stem, a note repeated, which the recogniser does not read.

A slashed dotted quarter is three eighths; homr reads the dotted quarter alone, so it would be
held where it is to be struck again and again. A slash is a short thick stroke that stands out
on both sides of a stem, higher on the right: a note head or a flag stands out on one side, a
beam goes on to the next stem, and a staff or ledger line is thin.
"""

from __future__ import annotations

import xml.etree.ElementTree as ElementTree
from collections.abc import Callable
from dataclasses import dataclass
from math import inf
from typing import Any

from euterpes.omr_clefs import grey_picture

_BESIDE = 0.45
"""Where a slash is looked for, in staff spaces either side of its stem."""
_PAST = 1.2
"""How far from its stem nothing of a slash is left, in staff spaces."""
_STROKES = 4
_THINNEST = 0.36
"""The least thickness of a slash, in staff spaces: a coarse scan's staff lines reach 0.3."""

Seen = Callable[[ElementTree.Element], list[tuple[ElementTree.Element, tuple[float, float]]]]
"""The notes of a score homr wrote, each with where on the picture it saw it."""


@dataclass(frozen=True, slots=True)
class Slashed:
    """A slashed stem: where it stands, how far it reaches, and how many slashes cross it."""

    x: float
    top: float
    bottom: float
    strokes: int


def find_slashed(page: Any, space: float) -> list[Slashed]:
    """The slashed stems of a page's picture, given as one or as its file."""
    import cv2

    grey = grey_picture(page)
    ink = cv2.threshold(grey, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    stems = _uprights(ink, 2 * space, space)
    short = _uprights(ink, space, space)
    found = []
    for x, top, bottom in stems:
        if any(  # a second upright beside it: an accidental, whose bars look like slashes
            0.3 * space <= abs(other - x) <= space and begins < bottom and top < ends
            for other, begins, ends in short
        ):
            continue
        strokes = _strokes(ink, x, (top, bottom), space)
        if 0 < strokes <= _STROKES:
            found.append(Slashed(x, float(top), float(bottom), strokes))
    return found


def _uprights(ink: Any, least: float, space: float) -> list[tuple[float, int, int]]:
    """The thin upright strokes at least ``least`` long: each its column, top and bottom."""
    import cv2
    import numpy

    tall = numpy.ones((max(int(least), 2), 1), numpy.uint8)
    upright = cv2.morphologyEx(ink, cv2.MORPH_OPEN, tall)
    _count, _labels, stats, _centres = cv2.connectedComponentsWithStats(upright)
    return [
        (float(x + width / 2), int(y), int(y + height))
        for x, y, width, height, _area in stats[1:]
        if width <= 0.35 * space and height <= 9 * space  # no brace or line through staves
    ]


def _strokes(ink: Any, x: float, reach: tuple[int, int], space: float) -> int:
    """How many slashes cross the stem at ``x``."""
    columns = [round(x + side * space) for side in (-_PAST, -_BESIDE, _BESIDE, _PAST)]
    if columns[0] < 0 or columns[-1] >= ink.shape[1]:
        return 0
    far_left, left, right, far_right = (ink[reach[0] : reach[1], column] > 0 for column in columns)
    higher = _runs(right, space)
    # Whatever is thick there carries on, a double beam or a note head; staff lines are thin.
    beyond = [_runs(far, space, inf) for far in (far_left, far_right)]
    count = 0
    for top, bottom in _runs(left, space):
        for other in higher:
            rise = (top + bottom - sum(other)) / 2
            if 0.1 * space <= rise <= 0.7 * space and not (
                _overlaps(beyond[0], (top, bottom)) or _overlaps(beyond[1], other)
            ):
                count += 1
                break
    return count


def _overlaps(runs: list[tuple[int, int]], run: tuple[int, int]) -> bool:
    return any(top < run[1] and run[0] < bottom for top, bottom in runs)


def _runs(column: Any, space: float, thickest: float = 0.75) -> list[tuple[int, int]]:
    """The stretches of ink down a column that are as thick as a slash, or up to ``thickest``."""
    runs, start = [], None
    for row, inked in enumerate([*column, False]):
        if inked and start is None:
            start = row
        elif not inked and start is not None:
            if _THINNEST * space <= row - start <= thickest * space:
                runs.append((start, row))
            start = None
    return runs


def write_tremolos(
    score: ElementTree.Element, slashed: list[Slashed], space: float, seen: Seen
) -> None:
    """Write each slashed stem as a one-note tremolo of the note or chord it belongs to."""
    notes = [(note, where) for note, where in seen(score) if note.find("pitch") is not None]
    groups = _chords(score)
    for stem in slashed:
        near = [
            (abs(x - stem.x), at)
            for at, (_note, (x, y)) in enumerate(notes)
            if abs(x - stem.x) <= space and stem.top - space <= y <= stem.bottom + space
        ]
        if near:
            for member in groups[id(notes[min(near)[1]][0])]:
                _mark(member, stem.strokes)


def _chords(score: ElementTree.Element) -> dict[int, list[ElementTree.Element]]:
    """The notes written with each note: itself, and the others of its chord."""
    groups: dict[int, list[ElementTree.Element]] = {}
    for measure in score.iter("measure"):
        chord: list[ElementTree.Element] = []
        for note in measure.findall("note"):
            if note.find("chord") is None:
                chord = []
            chord.append(note)
            groups[id(note)] = chord
    return groups


def _mark(note: ElementTree.Element, strokes: int) -> None:
    """Give a note its slashes, in place of the two-note tremolo homr may have guessed."""
    if note.find("grace") is not None:  # an acciaccatura's one slash is no repeat
        return
    for ornaments in note.findall("notations/ornaments"):
        for guess in ornaments.findall("tremolo"):
            ornaments.remove(guess)
    notations = note.find("notations")
    if notations is None:
        notations = ElementTree.SubElement(note, "notations")
    ornaments = ElementTree.SubElement(notations, "ornaments")
    ElementTree.SubElement(ornaments, "tremolo", type="single").text = str(strokes)
