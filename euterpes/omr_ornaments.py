"""The turns, mordents and pralls of a page, which the recogniser has two words for at most.

homr's model tells a trill from a turn, seldom a mordent, and takes a prall for any of them; and
it writes every turn as the inverted one. The page itself is plain. A prall is a zigzag, a mordent
the same with a stroke through its middle, a turn an S lying on its side, and each looks the same
turned half round, which no letter as wide as they are does. So the signs are looked for on the
picture, and what the model said of their notes goes.
"""

from __future__ import annotations

import xml.etree.ElementTree as ElementTree
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from euterpes.core.musicxml_names import stand_on_side
from euterpes.omr_accidentals import without_lines
from euterpes.omr_lines import Lines
from euterpes.omr_picture import grey_picture, ink_of, opened
from euterpes.omr_sides import say_where
from euterpes.omr_tremolo import Seen
from euterpes.omr_words import notations_of

_WIDE = (1.2, 3.0)
"""The least and greatest width of the signs, in staff spaces."""
_LYING = 1.25
"""The least width of a sign over its height."""
_TURNED = 0.7
"""The least share of its ink a sign keeps in place turned half round."""
_SLACK = 0.12
"""How far the middle it turns about may be from the middle of its box, over its height."""
_PLAIN = 0.9
"""The least share of a zigzag's columns whose ink is in one piece."""
_CURLED = (0.2, 0.75)
"""The share of a turn's columns whose ink is in one piece: those between its two curls."""
_BENDS = (4, 7)
"""How often a zigzag goes from up to down or back, its ends counted."""
_BEND = 1 / 6
"""How far the ink must go up or down to have bent, over the sign's height."""
_THROUGH = 0.9
"""The least height of a mordent's stroke, over the sign's."""
_STROKE = 0.15
"""The most of its columns the stroke fills; the three legs of an ``m`` fill more."""
_SLOPE = 0.25
"""How far the middle of a turn falls or rises, over its height, at least."""
_SOLID = 0.4
"""The least share of a turn's very middle that is inked: a whole note, else like it, is hollow."""
_THIN = 0.22
"""How thick a slur is at its ends, in staff spaces, at most."""
_ASIDE = 1.2
"""How far left or right of the middle of its note a sign stands at most, in staff spaces."""
_AWAY = 10.0
"""How far above or below its note, at most: over the beam of a low note."""
_ABOVE = 2.5
"""How many times nearer a note over a sign must be than one under it to be the sign's.

These signs stand above their notes, but for the lower of two voices on one staff."""

NAMES = ("turn", "inverted-turn", "mordent", "inverted-mordent")
"""The signs as MusicXML names them; a prall is its ``inverted-mordent``."""


@dataclass(frozen=True, slots=True)
class Ornament:
    """A sign, by its name in MusicXML, and its middle on the picture."""

    name: str
    x: float
    y: float


def find_ornaments(page: Any, space: float) -> list[Ornament]:
    """The turns, mordents and pralls of a page's picture, given as one or as its file.

    A slur often ends in the sign over its last note. It is thin from top to bottom and the
    strokes of a zigzag are not, so they are looked for once more with the thin ink taken away.
    """
    import numpy

    clear = without_lines(ink_of(grey_picture(page)), space)
    found = _signs(clear, space)
    upright = numpy.ones((max(int(_THIN * space), 2), 1), numpy.uint8)
    for sign in _signs(opened(clear, upright), space):
        if all(abs(sign.x - other.x) + abs(sign.y - other.y) > space for other in found):
            found.append(sign)
    return found


def _signs(clear: Any, space: float) -> list[Ornament]:
    """The signs among the pieces of a picture's ink."""
    import cv2

    count, labels, stats, _centres = cv2.connectedComponentsWithStats(clear)
    found = []
    for number in range(1, count):
        x, y, width, height, _area = (int(value) for value in stats[number])
        if not (_WIDE[0] * space <= width <= _WIDE[1] * space and width >= _LYING * height):
            continue
        name = name_of(labels[y : y + height, x : x + width] == number)
        if name:
            found.append(Ornament(name, x + width / 2, y + height / 2))
    return found


def name_of(shape: Any) -> str:
    """Which sign a shape is, as MusicXML names it, or nothing."""
    import numpy

    if _kept_when_turned(shape) < _TURNED:
        return ""
    height, width = shape.shape
    begins = shape & ~numpy.vstack([numpy.zeros((1, width), bool), shape[:-1]])
    single = begins.sum(axis=0) == 1
    plain = float(single.mean())
    inked = numpy.maximum(shape.sum(axis=0), 1)
    middles = (shape * numpy.arange(height)[:, None]).sum(axis=0) / inked
    upright = single & (inked >= _THROUGH * height)
    if upright.mean() > _STROKE:
        return ""
    if plain >= _PLAIN and _BENDS[0] <= _bends(middles, _BEND * height) <= _BENDS[1]:
        through = upright[int(0.4 * width) : int(0.6 * width) + 1].any()
        return "mordent" if through else "inverted-mordent"
    rows, columns = slice(int(0.4 * height), int(0.6 * height) + 1), slice(int(0.45 * width), None)
    core = shape[rows, columns][:, : max(width // 10, 1)]
    if _CURLED[0] <= plain <= _CURLED[1] and core.mean() >= _SOLID:
        third = width // 3
        falls = float(middles[width - 1 - third] - middles[third]) / height
        if abs(falls) >= _SLOPE:
            return "turn" if falls > 0 else "inverted-turn"
    return ""


def _kept_when_turned(shape: Any) -> float:
    """The share of its ink a shape keeps in place turned half round, about its best middle.

    That is not quite the middle of its box where the tip of a slur is left on it.
    """
    import numpy

    slack = max(round(_SLACK * len(shape)), 1)
    wide = numpy.pad(shape, slack)
    turned = wide[::-1, ::-1]
    best = 0.0
    for down in range(-slack, slack + 1):
        for along in range(-slack, slack + 1):
            moved = numpy.roll(turned, (down, along), (0, 1))
            best = max(best, float((wide & moved).sum() / (wide | moved).sum()))
    return best


def _bends(middles: Any, least: float) -> int:
    """How many strokes up or down a line is made of, each of at least so much."""
    strokes, way, reached = 0, 0, float(middles[0])
    for middle in map(float, middles):
        gone = middle - reached
        if abs(gone) >= least and way * gone <= 0:
            strokes, way, reached = strokes + 1, 1 if gone > 0 else -1, middle
        elif way * gone > 0:
            reached = middle
    return strokes


def has_ornaments(score: ElementTree.Element) -> bool:
    """Whether the model named a turn or a mordent anywhere in a score."""
    return any(mark.tag in NAMES for mark in score.iter())


def write_ornaments(
    score: ElementTree.Element,
    signs: Sequence[Ornament],
    space: float,
    seen: Seen,
    lines: Sequence[Lines] = (),
) -> None:
    """Write each sign at its note, in the place of what the model named there.

    ``lines`` are those of the page's staves, to measure where each stands.
    """
    for note in score.iter("note"):
        _renamed(note)
    chords = _chords(score)
    notes = [
        (note, where)
        for note, where in seen(score)
        if note.find("pitch") is not None and note.find("grace") is None
    ]
    for sign in signs:
        near = [
            (_far(where, sign), at)
            for at, (_note, where) in enumerate(notes)
            if abs(where[0] - sign.x) <= _ASIDE * space and abs(where[1] - sign.y) <= _AWAY * space
        ]
        if near:
            note, where = notes[min(near)[1]]
            mark = _write(chords[id(note)], sign.name, below=sign.y > where[1])
            chord = [each for each in notes if each[0] in chords[id(note)]]
            say_where(mark, (sign.x, sign.y), chord, lines)


def _chords(score: ElementTree.Element) -> dict[int, list[ElementTree.Element]]:
    """The notes of the chord each note is in, the one it is written on first, by its identity."""
    found: dict[int, list[ElementTree.Element]] = {}
    for measure in score.iter("measure"):
        chord: list[ElementTree.Element] = []
        for note in measure.findall("note"):
            if note.find("chord") is None:
                chord = []
            chord.append(note)
            found[id(note)] = chord
    return found


def _far(where: tuple[float, float], sign: Ornament) -> float:
    down = where[1] - sign.y
    return down if down > 0 else -_ABOVE * down


def _renamed(note: ElementTree.Element) -> None:
    """Put right how homr writes a turn and a mordent.

    It has one word for both turns, which it writes as the rare one, and puts a mordent among
    the articulations, where MusicXML knows none.
    """
    for mark in note.findall("notations/ornaments/inverted-turn"):
        mark.tag = "turn"
    for marks in note.findall("notations/articulations"):
        for mark in marks.findall("mordent"):
            marks.remove(mark)
            _ornaments(note).append(mark)


def _write(chord: Sequence[ElementTree.Element], name: str, *, below: bool) -> ElementTree.Element:
    """Give a chord a sign, in the place of the one the model named, on whichever note it was."""
    for note in chord:
        for marks in note.findall("notations/ornaments"):
            for mark in [each for each in marks if each.tag in (*NAMES, "trill-mark")]:
                marks.remove(mark)
    mark = ElementTree.SubElement(_ornaments(chord[0]), name)
    stand_on_side(mark, below=below)
    return mark


def _ornaments(note: ElementTree.Element) -> ElementTree.Element:
    notations = notations_of(note)
    found = notations.find("ornaments")
    return ElementTree.SubElement(notations, "ornaments") if found is None else found
