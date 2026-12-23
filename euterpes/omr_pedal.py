"""The sustain pedal of a scanned page: *Ped.* where it goes down, the star where it comes up.

homr reads no pedal marks. The reader of words reads *Ped.* well enough (``Ped.``, ``Sed.``,
``Eed.``, ``Seo.``), but often passes it by when it looks for the words of a page, so it is given
the ink of that size to read as well (:func:`large_as_ped`). The release star it passes by too, or
takes for some character (``*``, ``崇``): a star is told by its petals (:func:`find_stars`), and by
such a character only in a row of *Ped.* signs. Each goes to the note nearest where it takes
effect: the star at its middle, *Ped.* at its start or its middle as the page has it. A *Ped.*
while the pedal is down, its star missed or never printed, is a change: up and straight down again.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ElementTree
from typing import Any

from euterpes.omr_fingers import Box
from euterpes.omr_words import PEDAL, Line, Staff, distance, write_direction

_STAR = re.compile(r"^[^\sA-Za-z0-9.,:;!?'’()\[\]\-–—=/&]{1,2}$")
"""The release star as the reader reads it: a sign or two outside the Latin alphabet."""

PEDAL_SCORE = 0.5
"""How sure the reader must be of a *Ped.*: the pattern itself is narrow."""

STAR_SCORE = 0.3
"""How sure it must be of a star, which is only looked for in a row of *Ped.* signs."""

_LOW = 4.0
"""How far from its staff a sign is at most, in the staff's heights: under the lowest notes there
are, and their beams."""

# Lengths are in staff spaces: the distance between two lines of a staff.
_WIDE = (2.4, 4.4)
"""How wide a *Ped.* is."""
_TALL = (1.5, 2.8)
"""How tall it is."""
_ACROSS = (1.1, 2.3)
"""How wide a star is, and how tall."""
_PETALS = (6, 12)
"""How many petals it has."""
_RIM = 0.65
"""How far out from its middle, over the whole way, its petals are apart from one another."""
_EVEN = 1.5
"""How far it is from one petal to the next at most, over how far it is on the whole."""
_BETWEEN = 0.7
"""How much ink there is between its petals at most, over that at them."""
_LARGE = 64
"""How many pixels wide and tall a shape is made before its petals are counted: in a small scan
they are a pixel or two apart."""
_START, _MIDDLE = 0.0, 0.5
"""Where in a sign its note is, over the sign's width."""
_TURNS = 72
"""In how many directions from its middle its ink is counted."""


def is_pedal(line: Line) -> bool:
    """Whether a line read is the sign that puts the pedal down."""
    return line.score >= PEDAL_SCORE and PEDAL.match(line.text.strip()) is not None


def is_star(line: Line) -> bool:
    """Whether a line read is the star that lets the pedal up."""
    return line.score >= STAR_SCORE and _STAR.match(line.text.strip()) is not None


def large_as_ped(clear: Any, space: float) -> list[Box]:
    """The boxes of ink as large as a *Ped.*, for the reader of words to read.

    Args:
        clear: The page's ink without its lines, 255 on 0.
        space: The staff space.
    """
    return [
        box
        for box, _shape in _pieces(clear)
        if _WIDE[0] * space <= box[2] - box[0] <= _WIDE[1] * space
        and _TALL[0] * space <= box[3] - box[1] <= _TALL[1] * space
    ]


def find_stars(clear: Any, space: float) -> list[Line]:
    """The release stars of a page, each as a line that says ``*``.

    Args:
        clear: The page's ink without its lines, 255 on 0.
        space: The staff space.
    """
    return [
        Line("*", *box, 1.0)
        for box, shape in _pieces(clear)
        if all(_ACROSS[0] * space <= side <= _ACROSS[1] * space for side in shape.shape)
        and _has_petals(shape)
    ]


def _pieces(clear: Any) -> list[tuple[Box, Any]]:
    """Each piece of ink: its box, and which pixels of the box are its own."""
    import cv2

    count, labels, stats, _centres = cv2.connectedComponentsWithStats(clear)
    found: list[tuple[Box, Any]] = []
    for number in range(1, count):
        x, y, width, height = (int(value) for value in stats[number][:4])
        right, bottom = x + width, y + height
        found.append(((x, y, right, bottom), labels[y:bottom, x:right] == number))
    return found


def _has_petals(shape: Any) -> bool:
    """Whether the ink at the rim of a shape comes and goes as evenly as a star's petals do."""
    import cv2
    import numpy

    large = cv2.resize(shape.astype("uint8") * 255, (_LARGE, _LARGE)) > 127
    ys, xs = ((2 * at + 1) / _LARGE - 1 for at in large.nonzero())
    rim = numpy.hypot(xs, ys) >= _RIM
    turns = numpy.arctan2(ys[rim], xs[rim]) / (2 * numpy.pi) * _TURNS
    ink = numpy.bincount(turns.round().astype(int) % _TURNS, minlength=_TURNS)
    inked = ink > ink.mean()
    if ink[~inked].mean() > _BETWEEN * ink[inked].mean():
        return False
    begun = (inked & ~numpy.roll(inked, 1)).nonzero()[0]
    if not _PETALS[0] <= len(begun) <= _PETALS[1]:
        return False
    apart = numpy.diff([*begun, begun[0] + _TURNS]) * len(begun) / _TURNS
    return bool(apart.max() <= _EVEN)


def in_a_pedal_row(top: float, bottom: float, pedals: list[Line]) -> bool:
    """Whether a box stands level with a *Ped.* and about its height: where a star would be."""
    middle = (top + bottom) / 2
    return any(
        pedal.top <= middle <= pedal.bottom and 0.4 <= (bottom - top) / pedal.height <= 1.5
        for pedal in pedals
    )


def pedal_signs(lines: list[Line], stars: list[Line], staves: list[Staff]) -> list[Line]:
    """The *Ped.* signs of a page and its stars, each near a staff.

    Args:
        lines: What was read on the page: a sign level with a *Ped.* is a star as well.
        stars: The stars told by their petals.
        staves: The page's staves.
    """
    pedals = [line for line in lines if is_pedal(line)]
    level = [
        line for line in lines if is_star(line) and in_a_pedal_row(line.top, line.bottom, pedals)
    ]
    return [
        line
        for line in pedals + level + stars
        if any(
            staff.left < line.right
            and line.left < staff.right
            and distance(line, staff) <= _LOW * staff.height
            for staff in staves
        )
    ]


def with_a_pedal_down(signs: list[Line], before: list[Line]) -> list[Line]:
    """The signs of a page, or none where no *Ped.* is there or on the page before.

    A star lets up a pedal: with none down, it is some other ink as round and as jagged as one.
    """
    return signs if any(is_pedal(sign) for sign in [*signs, *before]) else []


def _nearest(
    sign: Line, near: list[int], at: float, notes: list[tuple[float, float]]
) -> tuple[float, int]:
    """How far the nearest of some notes is from a place in a sign, and which note it is."""
    x = sign.left + at * (sign.right - sign.left)
    return min((abs(notes[i][0] - x), i) for i in near)


def _where_its_note_is(
    pedals: list[tuple[Line, list[int]]], notes: list[tuple[float, float]]
) -> float:
    """Whether the page's *Ped.* signs begin at their notes or stand in the middle under them."""

    def astray(at: float) -> float:
        return sum(_nearest(*each, at, notes)[0] for each in pedals)

    return min((_START, _MIDDLE), key=astray)


def place_pedal(
    signs: list[Line], staves: list[Staff], notes: list[tuple[float, float]]
) -> list[tuple[int, str]]:
    """Each pedal step with the note it is written at: ``start``, ``stop`` or ``change``.

    Args:
        signs: The *Ped.* signs and stars, from :func:`pedal_signs`.
        staves: The page's staves, in reading order.
        notes: Where each note or rest is, its middle, in the same pixels.

    One engraver begins *Ped.* at its note, another has it in the middle under the note: the page's
    signs are all taken the way that brings them nearer to notes.

    A sign is printed under its staff, however near the next line of music is.

    The signs are taken in reading order, staff by staff and left to right, so the pedal held
    over a line's end is let up on the next, and one held over a page's end by the first star of the
    next page. A star while the pedal is up is a misreading and is left out.
    """
    if not staves:
        return []
    beside: list[tuple[int, Line, list[int]]] = []
    for sign in signs:
        over = [i for i, staff in enumerate(staves) if staff.bottom <= (sign.top + sign.bottom) / 2]
        index = min(over or range(len(staves)), key=lambda i: distance(sign, staves[i]))
        staff = staves[index]
        near = [
            i
            for i, (_x, y) in enumerate(notes)
            if staff.top - staff.height <= y <= max(staff.bottom + staff.height, sign.top)
        ]
        if near:
            beside.append((index, sign, near))
    pedals = [(sign, near) for _index, sign, near in beside if is_pedal(sign)]
    at = _where_its_note_is(pedals, notes)
    placed = [
        (index, _nearest(sign, near, at if is_pedal(sign) else _MIDDLE, notes)[1], sign.left, sign)
        for index, sign, near in beside
    ]
    out: list[tuple[int, str]] = []
    down: bool | None = None  # at the start of a page it is not known: the page before may say
    for _staff, note, _left, sign in sorted(placed, key=lambda each: (each[0], each[2])):
        if is_pedal(sign):
            out.append((note, "change" if down else "start"))
            down = True
        elif down is not False:
            out.append((note, "stop"))
            down = False
    return out


def write_pedal(
    placed: list[tuple[ElementTree.Element, str]], musicxml: ElementTree.Element
) -> None:
    """Write each pedal step just before its note in a MusicXML score, below the staff.

    A score that has pedal marks already is left as it is: they were read, not guessed.
    """
    if musicxml.find(".//direction-type/pedal") is not None:
        return
    parents = {child: parent for parent in musicxml.iter() for child in parent}
    for note, kind in placed:
        write_direction(parents, note, ElementTree.Element("pedal", type=kind, line="no"), False)
