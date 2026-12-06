"""The sustain pedal of a scanned page: *Ped.* where it goes down, the star where it comes up.

homr reads no pedal marks. The reader of words reads *Ped.* well enough (``Ped.``, ``Sed.``,
``Eed.``, ``Seo.``) and the release star as some sign it takes for a character (``*``, ``崇``),
so both are picked out of what it read under the staves. Each goes to the note nearest where it
takes effect: *Ped.* at its start, the star at its middle. A *Ped.* while the pedal is down, its
star missed or never printed, is a change: up and straight down again.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ElementTree

from euterpes.omr_words import PEDAL, Line, Staff, distance, write_direction

_STAR = re.compile(r"^[^\sA-Za-z0-9.,:;!?'’()\[\]\-–—=/&]{1,2}$")
"""The release star as the reader reads it: a sign or two outside the Latin alphabet."""

PEDAL_SCORE = 0.5
"""How sure the reader must be of a *Ped.*: the pattern itself is narrow."""

STAR_SCORE = 0.3
"""How sure it must be of a star, which is only looked for in a row of *Ped.* signs."""


def is_pedal(line: Line) -> bool:
    """Whether a line read is the sign that puts the pedal down."""
    return line.score >= PEDAL_SCORE and PEDAL.match(line.text.strip()) is not None


def is_star(line: Line) -> bool:
    """Whether a line read is the star that lets the pedal up."""
    return line.score >= STAR_SCORE and _STAR.match(line.text.strip()) is not None


def in_a_pedal_row(top: float, bottom: float, pedals: list[Line]) -> bool:
    """Whether a box stands level with a *Ped.* and about its height: where a star would be."""
    middle = (top + bottom) / 2
    return any(
        pedal.top <= middle <= pedal.bottom and 0.4 <= (bottom - top) / pedal.height <= 1.5
        for pedal in pedals
    )


def pedal_signs(lines: list[Line], staves: list[Staff]) -> list[Line]:
    """The *Ped.* signs of a page, and the stars level with them, each near a staff."""
    pedals = [line for line in lines if is_pedal(line)]
    stars = [
        line for line in lines if is_star(line) and in_a_pedal_row(line.top, line.bottom, pedals)
    ]
    return [
        line
        for line in pedals + stars
        if any(
            staff.left < line.right
            and line.left < staff.right
            and distance(line, staff) <= 2 * staff.height
            for staff in staves
        )
    ]


def place_pedal(
    signs: list[Line], staves: list[Staff], notes: list[tuple[float, float]]
) -> list[tuple[int, str]]:
    """Each pedal step with the note it is written at: ``start``, ``stop`` or ``change``.

    Args:
        signs: The *Ped.* signs and stars, from :func:`pedal_signs`.
        staves: The page's staves, in reading order.
        notes: Where each note or rest is, its middle, in the same pixels.

    The signs are taken in reading order, staff by staff and left to right, so the pedal held
    over a line's end is let up on the next. A star while the pedal is up is a misreading and
    is left out.
    """
    if not staves:
        return []
    placed: list[tuple[int, int, float, Line]] = []
    for sign in signs:
        index = min(range(len(staves)), key=lambda i: distance(sign, staves[i]))
        staff = staves[index]
        near = [
            i
            for i, (_x, y) in enumerate(notes)
            if staff.top - staff.height <= y <= staff.bottom + staff.height
        ]
        if not near:
            continue
        x = sign.left if is_pedal(sign) else (sign.left + sign.right) / 2
        note = min(near, key=lambda i: abs(notes[i][0] - x))
        placed.append((index, note, sign.left, sign))
    out: list[tuple[int, str]] = []
    down = False
    for _staff, note, _left, sign in sorted(placed, key=lambda each: (each[0], each[2])):
        if is_pedal(sign):
            out.append((note, "change" if down else "start"))
            down = True
        elif down:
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
