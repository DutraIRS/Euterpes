"""The accents, hats, wedges and strokes over and under the notes of a scanned page, by shape.

homr names them with the notes they are of, and takes one for another or passes it over, a stroke
most often. On the page each is plain. A tenuto is a short level stroke, a staccatissimo a wedge
that is thin at one end, an accent an angle that points to the right, a strong accent one that
points up or down. Each stands straight over or under its note, past the end of the stem where
there is one on that side, and nearer to it than to any other.

A level stroke may be other things: a ledger line, one of the two of an equals sign, a dash
between syllables, a bit of a longer line that something else crosses.
"""

from __future__ import annotations

import math
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from typing import Any
from xml.etree import ElementTree

from euterpes.omr_beams import Head
from euterpes.omr_lines import Lines
from euterpes.omr_staccato import end_of_stem
from euterpes.omr_words import notations_of

# Lengths are in staff spaces: the distance between two lines of a staff.
SIZES = {
    "tenuto": ((0.9, 1.5), (0.06, 0.34)),
    "staccatissimo": ((0.26, 0.6), (0.9, 1.35)),
    "accent": ((1.2, 2.1), (0.6, 1.2)),
    "strong-accent": ((0.8, 1.25), (0.9, 1.35)),
}
"""How wide and how tall each is, by its name in MusicXML."""
SOLID = 0.6
"""How much of its box a stroke fills at least."""
FULL = 0.5
"""The same for a wedge: the hook at the end of a bracket is a bent line."""
THIN = 0.62
"""How wide the thin end of a wedge is at most, for its other end."""
TIP = 0.6
"""How wide an angle is at its tip at most, for its open end."""
OFF = 0.2
"""How far from the middle its tip is at most, for its width."""
STRAIGHT = 0.18
"""How far its sides are from straight ones at most, for its width."""
OPEN = 0.5
"""How much of the middle of its open end is ink at most."""
BESIDE = 0.2, 0.12
"""How far a stroke is from what stands beside it at least, and how far over or under its own
height that is looked for: a thin line that slopes goes on there."""
TWIN = (0.3, 1.15)
"""How far over or under a stroke another as wide stands that makes it an equals sign."""
LEDGER = 0.12
"""How far from where a ledger line would be a stroke between the staff and its note is at least."""
ASIDE = 0.4
"""How far to a side of its note's middle a sign stands at most."""
ASIDE_STEM = 0.8
"""The same for one past the end of a stem, which may stand over the stem."""
AWAY = (0.6, 5.5)
"""How far from the middle of its note's head it stands at least, and from what is nearest of the
note at most."""

Place = tuple[float, float]


@dataclass(frozen=True, slots=True)
class Articulation:
    """A sign on the picture: its name in MusicXML, and its box."""

    kind: str
    box: Head


def find_articulations(ink: Any, clear: Any, space: float) -> list[Articulation]:
    """The signs of a page.

    Args:
        ink: Which of the page's pixels are ink.
        clear: The same without the lines of its staves, 255 on 0.
        space: The staff space.
    """
    import cv2
    import numpy

    # where a line was taken away what it crossed is joined again, and with it what is close by
    count, labels, stats, _centres = cv2.connectedComponentsWithStats(numpy.where(ink, clear, 0))
    found = []
    for number in range(1, count):
        x, y, width, height, _area = (int(value) for value in stats[number])
        if not 0.7 * space <= max(width, height) <= 2.1 * space:
            continue
        kind = _kind(labels[y : y + height, x : x + width] == number, space)
        if kind is not None:
            found.append(Articulation(kind, (x, y, x + width, y + height)))
    strokes = [sign.box for sign in found if sign.kind == "tenuto"]
    return [
        sign for sign in found if sign.kind != "tenuto" or _is_alone(sign.box, strokes, ink, space)
    ]


def _kind(shape: Any, space: float) -> str | None:
    """What a shape is by its size and its outline; None for anything else."""
    import numpy

    height, width = shape.shape
    fits = [
        kind
        for kind, (wide, tall) in SIZES.items()
        if wide[0] * space <= width <= wide[1] * space
        and tall[0] * space <= height <= tall[1] * space
    ]
    if "tenuto" in fits and shape.mean() >= SOLID:
        return "tenuto"
    if "staccatissimo" in fits and _is_wedge(shape):
        return "staccatissimo"
    if "accent" in fits and _points_up(numpy.rot90(shape)):
        return "accent"
    if "strong-accent" in fits and (_points_up(shape) or _points_up(shape[::-1])):
        return "strong-accent"
    return None


def _is_wedge(shape: Any) -> bool:
    """Whether a full shape is far thinner at one end than at the other."""
    wide = _widths(shape)
    if shape.mean() < FULL:
        return False
    end = max(len(wide) // 4, 1)
    ends = wide[:end].mean(), wide[-end:].mean()
    return bool(min(ends) <= THIN * max(ends))


def _points_up(shape: Any) -> bool:
    """Whether a shape is an angle whose tip is at the top."""
    import numpy

    height, width = shape.shape
    wide = _widths(shape)
    end = max(height // 5, 1)
    tip, foot = shape[:end], shape[-end:]
    if wide[:end].max() > TIP * width:
        return False
    middle = numpy.nonzero(tip.any(0))[0].mean()
    if abs(middle - (width - 1) / 2) > OFF * width:
        return False
    rows = numpy.arange(height)
    slope, start = numpy.polyfit(rows[:-end], wide[:-end], 1)
    if abs(slope * rows + start - wide)[:-end].max() > STRAIGHT * width:
        return False
    inside = foot[:, round(0.4 * width) : max(round(0.6 * width), round(0.4 * width) + 1)]
    return bool(inside.mean() <= OPEN)


def _widths(shape: Any) -> Any:
    """How far each row of a shape goes from its first ink to its last."""
    return shape.shape[1] - shape[:, ::-1].argmax(1) - shape.argmax(1)


def _is_alone(box: Head, strokes: Sequence[Head], ink: Any, space: float) -> bool:
    """Whether a level stroke is no part of a longer line, nor of an equals sign."""
    left, top, right, bottom = box
    beside, over = round(BESIDE[0] * space), round(BESIDE[1] * space)
    rows = slice(max(top - over, 0), bottom + over)
    before = ink[rows, max(left - beside, 0) : max(left - 1, 0)]
    after = ink[rows, right + 1 : right + beside]
    x, y = _middle(box)
    twins = (
        abs(_middle(other)[0] - x) <= ASIDE * space
        and TWIN[0] * space <= abs(_middle(other)[1] - y) <= TWIN[1] * space
        for other in strokes
    )
    return not (before.any() or after.any() or any(twins))


def on_their_notes(
    signs: Sequence[Articulation],
    chords: Sequence[Sequence[Place]],
    staves: Sequence[Lines],
    ink: Any,
    space: float,
) -> list[tuple[int, Articulation]]:
    """Each sign with the number of the chord it is of, those of no chord left out.

    Args:
        signs: The signs of a page.
        chords: Where the head of each note of each chord is, its middle; a rest is one of none.
        staves: The lines of the page's staves.
        ink: Which of the page's pixels are ink.
        space: The staff space.
    """
    found = []
    for sign in signs:
        away, index = min(
            ((_away(sign.box, chord, ink, space), at) for at, chord in enumerate(chords) if chord),
            default=(math.inf, -1),
        )
        if away <= AWAY[1] and not _is_ledger(sign, chords[index], staves):
            found.append((index, sign))
    return found


def _is_ledger(sign: Articulation, chord: Sequence[Place], staves: Sequence[Lines]) -> bool:
    """Whether a stroke may be a ledger line of a chord, for it is between it and the staff."""
    x, y = _middle(sign.box)
    over = [each for each in staves if each.staff.left <= x <= each.staff.right]
    if sign.kind != "tenuto" or not over:
        return False
    staff = min(over, key=lambda each: abs(each.down(*chord[0])))
    lines = staff.down(x, y) / 2  # from the middle one
    beyond = any(staff.down(*head) / 2 / lines > 1 for head in chord) if lines else False
    return beyond and abs(lines) > 2 + LEDGER and abs(lines - round(lines)) <= LEDGER


def _away(box: Head, chord: Sequence[Place], ink: Any, space: float) -> float:
    """How far a sign is from what is nearest of a chord it may be of, over it or under it."""
    x, y = _middle(box)
    best = math.inf
    for (at, head), way in ((min(chord, key=_down), -1), (max(chord, key=_down), 1)):
        aside, off = abs(x - at) / space, way * (y - head) / space
        if off < AWAY[0] or aside > ASIDE_STEM:
            continue
        end = end_of_stem(at, head, way, ink, space)
        near = box[3] if way < 0 else box[1]
        if end is not None and way * (near - end) >= -0.3 * space:
            best = min(best, max(way * (near - end) / space, 0.0))
        elif end is None and aside <= ASIDE:
            best = min(best, off)
    return best


def _middle(box: Head) -> Place:
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def _down(place: Place) -> float:
    return place[1]


def write_articulations(
    chords: Sequence[Sequence[ElementTree.Element]], signs: Sequence[tuple[int, Articulation]]
) -> None:
    """Give the chords of a score the signs of the page, and take from them what is not there.

    Args:
        chords: The score's chords, in order, each its notes; a rest is one of none.
        signs: The page's signs, each with the number of its chord.
    """
    for kind in SIZES:
        there = {index for index, sign in signs if sign.kind == kind}
        take_unprinted(chords, kind, there)
        for index in sorted(there - _having(chords, kind)):
            notations = notations_of(chords[index][0])
            marks = notations.find("articulations")
            if marks is None:
                marks = ElementTree.SubElement(notations, "articulations")
            ElementTree.SubElement(marks, kind)
        if kind == "staccatissimo":  # homr's model has it for a dot where it is not sure
            for index in there:
                _take(chords[index], "staccato")


def take_unprinted(
    chords: Sequence[Sequence[ElementTree.Element]], kind: str, there: Collection[int]
) -> None:
    """Take from a score the signs of a kind that homr read and the page does not show.

    They stay where that is so of most of the kind: it is printed in another way then than is
    looked for.

    Args:
        chords: The score's chords, in order, each its notes; a rest is one of none.
        kind: The kind, as MusicXML names it.
        there: The numbers of the chords that have one on the page.
    """
    unprinted = _having(chords, kind) - set(there)
    if len(unprinted) <= len(there):
        for index in unprinted:
            _take(chords[index], kind)


def _having(chords: Sequence[Sequence[ElementTree.Element]], kind: str) -> set[int]:
    """The numbers of the chords that have a sign of a kind."""
    path = f"notations/articulations/{kind}"
    return {
        index
        for index, chord in enumerate(chords)
        if any(note.find(path) is not None for note in chord)
    }


def _take(chord: Sequence[ElementTree.Element], kind: str) -> None:
    """Take the signs of a kind from the notes of a chord."""
    for note in chord:
        for marks in note.findall("notations/articulations"):
            for mark in marks.findall(kind):
                marks.remove(mark)
