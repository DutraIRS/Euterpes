"""The breath marks of a page: a comma over the staff, which the recogniser passes by.

A comma is a small piece of ink of its own at the top of a staff: a round head with a tail that
thins and turns left under it. What else stands there is a dot (round), a digit (wider, or
heavy at its foot), an accent (flat) or part of something larger.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any
from xml.etree import ElementTree

from euterpes.omr_words import Line, Staff

TALL = (0.8, 1.8)
"""How tall a comma is, in staff spaces, at least and at most."""
WIDE = (0.3, 0.9)
"""How wide."""
OVER = 5.0
"""How far above the top line its middle stands at most, in staff spaces: over the beams there."""
UNDER = 0.5
"""How far below it."""
CLEAR = 0.4
"""How much room a comma has to itself on every side, in staff spaces."""
TURN = 0.27
"""How far left the lower half of a comma goes on its way down, as a share of its width."""
END = 0.12
"""How much of its height the middle of its tail is taken over, at both ends of that half."""


def find_breaths(
    ink: Any, staves: list[Staff], words: list[Line]
) -> list[tuple[float, float, int]]:
    """Each breath mark of a page: its middle, across and down, and the staff it is over.

    Args:
        ink: The page, True where it is inked, its staff lines rubbed out.
        staves: Its staves, in the same pixels.
        words: The words read on the page: a comma among them is punctuation.
    """
    import cv2
    import numpy

    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        ink.astype(numpy.uint8), connectivity=8
    )
    marks = []
    for index in range(1, count):
        x, y, wide, tall = (int(value) for value in stats[index, :4])
        across, down = x + wide / 2, y + tall / 2
        for number, staff in enumerate(staves):
            space = staff.height / 4
            if (
                staff.left <= across <= staff.right
                and staff.top - OVER * space <= down <= staff.top + UNDER * space
                and TALL[0] * space <= tall <= TALL[1] * space
                and WIDE[0] * space <= wide <= WIDE[1] * space
                and not any(w.left < across < w.right and w.top < down < w.bottom for w in words)
                and _alone(labels, index, (x, y, wide, tall), int(CLEAR * space))
                and _is_comma(labels[y : y + tall, x : x + wide] == index)
            ):
                marks.append((across, down, number))
    return marks


def _alone(labels: Any, index: int, box: tuple[int, int, int, int], room: int) -> bool:
    """Whether no other ink stands near a piece: half a hollow head has its other half by it."""
    x, y, wide, tall = box
    around = labels[max(y - room, 0) : y + tall + room, max(x - room, 0) : x + wide + room]
    return bool(((around == 0) | (around == index)).all())


def _is_comma(shape: Any) -> bool:
    """Whether a piece of ink is shaped as a comma: its head above, its tail turning left."""
    import numpy

    tall, wide = shape.shape
    if not 1.3 <= tall / wide <= 2.8:
        return False
    widths = shape.sum(axis=1)
    head, tail = shape[: tall // 2], shape[2 * tall // 3 :]
    if not head.any() or not tail.any():
        return False
    solid = shape[: int(0.45 * tall)].mean()
    right_edge = numpy.nonzero(shape[: tall // 2].any(axis=0))[0].max()
    few, half = max(round(END * tall), 1), tall // 2
    begins, ends = (
        numpy.nonzero(shape[rows])[1].mean()
        for rows in (slice(half, half + few), slice(-few, None))
    )
    return bool(
        head.sum() >= 1.35 * shape[tall // 2 :].sum()
        and solid >= 0.48
        and numpy.argmax(widths) < 0.55 * tall
        and widths[2 * tall // 3 :].max() <= 0.7 * widths.max()
        and begins - ends >= TURN * wide
        and right_edge >= 0.7 * (wide - 1)
    )


def write_breaths(
    musicxml: ElementTree.Element,
    marks: list[tuple[float, float, int]],
    staves: list[Staff],
    seen: list[tuple[ElementTree.Element, tuple[float, float]]],
) -> None:
    """Write each breath mark on the note it follows in a MusicXML score.

    That is the last note before it along its line, of the staff it stands over; of one that stands
    before the first note there, the last note of the line before.

    Args:
        musicxml: The score the recogniser wrote for the page.
        marks: The marks, from :func:`find_breaths`.
        staves: The page's staves, in the same pixels.
        seen: The score's notes and rests, each with where on the picture it was seen.
    """
    notes = [(note, where) for note, where in seen if _is_sung(note)]
    for x, _y, number in marks:
        note = _note_before(x, staves[number], notes, musicxml)
        if note is None:
            continue
        notations = note.find("notations")
        if notations is None:
            notations = ElementTree.SubElement(note, "notations")
        articulations = notations.find("articulations")
        if articulations is None:
            articulations = ElementTree.SubElement(notations, "articulations")
        if articulations.find("breath-mark") is None:
            ElementTree.SubElement(articulations, "breath-mark")


def _is_sung(note: ElementTree.Element) -> bool:
    """Whether a breath may follow a note: no rest, no small note, and of a chord the first."""
    return all(note.find(tag) is None for tag in ("rest", "chord", "grace"))


def _note_before(
    x: float,
    staff: Staff,
    notes: Sequence[tuple[ElementTree.Element, tuple[float, float]]],
    score: ElementTree.Element,
) -> ElementTree.Element | None:
    """The last note before a column on a staff, or else the last of the line before."""
    top, bottom = staff.top - staff.height, staff.bottom + staff.height
    line = [(at_x, note) for note, (at_x, at_y) in notes if top <= at_y <= bottom]
    before = [each for each in line if each[0] < x]
    if before:
        return max(before, key=lambda each: each[0])[1]
    if not line:
        return None
    first = min(line, key=lambda each: each[0])[1]
    for part in score.iter("part"):
        earlier = None
        for note in part.iter("note"):
            if note is first:
                return earlier
            if _is_sung(note) and note.findtext("staff") == first.findtext("staff"):
                earlier = note
    return None
