"""The clefs of a page: the small 8 under one, and whether one was printed at all.

A tenor's or a guitar's staff prints the treble clef with an 8 below it: its notes sound, and
are written in MusicXML and LilyPond, an octave under where they stand. homr reads a plain
treble clef, so every note of such a staff would come out an octave high.

It reads a clef at the start of every line, even where the edge of the paper has cut it off.
"""

from __future__ import annotations

import xml.etree.ElementTree as ElementTree
from collections.abc import Callable, Sequence
from functools import cache
from typing import Any

from euterpes.omr_accidentals import without_lines
from euterpes.omr_lines import Lines
from euterpes.omr_picture import grey_picture, ink_of
from euterpes.omr_put_in import staff_at
from euterpes.omr_words import Staff

REACH = 6.0
"""How far from a staff's left end its clef's 8 may stand, in staff spaces."""

SEEN_AT = 40.0
"""The staff space a window is enlarged to before it is made black and white, in pixels: at a
page's own size the two holes of a small 8 blur shut."""

WIDE = 1.85
"""How wide a line's first clef is at least, in staff spaces: a note without a flag is narrower."""
TALL = {"G": 5.5, "F": 2.4, "C": 2.4}
"""How tall each kind of clef is at least."""
BEFORE = 0.6
"""How far from where a staff begins the bar line there goes at most, in staff spaces."""
BESIDE = 3.0
"""How far along the line from where a clef was read its ink is at most."""


def clefs_printed(ink: Any, staves: Sequence[Lines], space: float) -> Callable[[Any], bool]:
    """What says whether ink as large as a clef is printed on the staff where homr read one.

    Args:
        ink: The page's ink, true on false.
        staves: The lines of its staves.
        space: The staff space.
    """

    @cache
    def pieces() -> list[tuple[float, float, float, float]]:
        import cv2

        clear = without_lines(ink.astype("uint8"), space)
        for each in staves:  # what is left of the lines ties a clef to the bar line before it
            staff, size = each.staff, each.space
            rows = slice(max(round(staff.top - TALL["G"] * size), 0), round(staff.bottom + size))
            columns = max(round(staff.left - size), 0), round(staff.left + BEFORE * size)
            clear[rows, slice(*columns)] = 0
        _count, _labels, stats, centres = cv2.connectedComponentsWithStats(clear)
        return [
            (float(x), float(y), float(stat[2]), float(stat[3]))
            for stat, (x, y) in zip(stats[1:], centres[1:], strict=True)
        ]

    def is_printed(clef: Any) -> bool:
        at = staff_at(clef.image_coordinates, staves) if clef.image_coordinates else -1
        if at < 0:
            return True
        staff, tall = staves[at], TALL[clef.rhythm[len("clef_")]]
        return any(
            width >= WIDE * staff.space
            and height >= tall * staff.space
            and abs(x - clef.image_coordinates[0]) <= BESIDE * staff.space
            and abs(staff.down(x, y)) <= 4
            for x, y, width, height in pieces()
        )

    return is_printed


def is_of_a_clef(head: tuple[int, int, int, int], staff: Lines, ink: Any) -> bool:
    """Whether what looks like a head is where a piece of ink on a staff is as large as a clef.

    Args:
        head: Around it: its left, top, right and bottom.
        staff: The lines of its staff.
        ink: The page's ink, true on false.
    """
    import cv2

    space = staff.space
    left, right = max(int(head[0] - 3 * space), 0), int(head[2] + 3 * space)
    top, bottom = max(int(staff.staff.top - 3 * space), 0), int(staff.staff.bottom + 3 * space)
    clear = without_lines(ink[top:bottom, left:right].astype("uint8"), space)
    _count, _labels, stats, _centres = cv2.connectedComponentsWithStats(clear)
    return any(
        (wide >= WIDE * space and tall >= min(TALL.values()) * space)
        and (x < head[2] - left and head[0] - left < x + wide)
        and (y < head[3] - top and head[1] - top < y + tall)
        for x, y, wide, tall, _area in stats[1:].tolist()
    )


def eights_below(page: Any, lines: list[list[Staff]], space: float) -> list[list[bool]]:
    """For each staff of each line of a page, whether an 8 stands under its clef.

    ``page`` is the page's picture, or its file, and ``lines`` its staves, in the same pixels.
    An 8 is the one glyph of its size there with two holes.
    """
    grey = grey_picture(page)
    return [[_eight_under(grey, staff, space) for staff in line] for line in lines]


def _eight_under(grey: Any, staff: Staff, space: float) -> bool:
    import cv2

    left, top = max(int(staff.left - space), 0), int(staff.bottom + 0.5 * space)
    window = grey[top : int(staff.bottom + 4 * space), left : int(staff.left + REACH * space)]
    if not window.size:
        return False
    scale = max(SEEN_AT / space, 1.0)
    window = cv2.resize(window, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    window = ink_of(window)
    space *= scale
    contours, tree = cv2.findContours(window, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if tree is None:
        return False
    holes: dict[int, list[tuple[int, int, int, int]]] = {}
    for contour, (_next, _previous, _child, parent) in zip(contours, tree[0], strict=True):
        if parent >= 0:
            x, y, width, height = cv2.boundingRect(contour)
            holes.setdefault(parent, []).append((x, y, width, height))
    return any(
        _of_an_eight(sorted(each, key=lambda hole: hole[1]), space) for each in holes.values()
    )


def _of_an_eight(holes: list[tuple[int, int, int, int]], space: float) -> bool:
    """Whether the holes in a piece of ink are an 8's: two, the one right over the other.

    Only the holes are measured: the tail of the clef may hang on the 8.
    """
    if len(holes) != 2:
        return False
    (_left, top, width, height), (_under, low, broad, tall) = holes
    return (
        low >= top + height
        and 0.45 <= (low + tall - top) / space <= 1.5
        and max(width, broad) / space <= 1.0
    )


def lower_an_octave(score: ElementTree.Element, eights: list[list[bool]]) -> None:
    """Write the treble clefs that carry an 8, and their notes an octave lower, into homr's score.

    The page's staves are matched to the score's in order, top first. A staff position counts
    when most of the page's lines show its 8; lines of differing staff counts say nothing.
    """
    staves = staves_of_score(score)
    full = [line for line in eights if len(line) == len(staves)]
    for index, (part, number) in enumerate(staves):
        if full and 2 * sum(line[index] for line in full) > len(full):
            _lower(part, number)


def staves_of_score(score: ElementTree.Element) -> list[tuple[ElementTree.Element, str]]:
    """A score's staves, top first: each its part and its number within the part."""
    return [
        (part, str(number))
        for part in score.findall("part")
        for number in range(1, _staff_count(part) + 1)
    ]


def _staff_count(part: ElementTree.Element) -> int:
    return max((int(element.text or 1) for element in part.iter("staves")), default=1)


def _lower(part: ElementTree.Element, staff: str) -> None:
    """Lower an octave the notes of a part's staff that stand under a treble clef."""
    treble = False
    for element in (child for measure in part.findall("measure") for child in measure):
        if element.tag == "attributes":
            for clef in element.findall("clef"):
                if clef.get("number", "1") == staff:
                    treble = _mark(clef)
        elif element.tag == "note" and treble and element.findtext("staff", "1") == staff:
            octave = element.find("pitch/octave")
            if octave is not None and octave.text:
                octave.text = str(int(octave.text) - 1)


def _mark(clef: ElementTree.Element) -> bool:
    """Give a treble clef its 8, and say whether it is one whose notes are to be lowered."""
    if clef.findtext("sign", "G") != "G" or clef.find("clef-octave-change") is not None:
        return False
    ElementTree.SubElement(clef, "clef-octave-change").text = "-1"
    return True
