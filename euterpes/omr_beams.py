"""Which of a page's notes its beams join.

The recogniser says how long each note is, not how the page beams them: four eighths under one
beam come out as any four eighths, and are beamed again by the engraver's own rule. So the page
is looked at: each note's stem is found beside its head, and two neighbours are joined where a
beam runs from the end of one stem to the end of the other.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any
from xml.etree import ElementTree

BESIDE = 2.5
"""How far from where the recogniser saw a note, across, its head is looked for, in staff
spaces: it is often that far off along the line, and seldom up or down."""
LEVEL = 2.2
"""How far up or down from there, in staff spaces."""
STEM = 2.2
"""How long a stem is at least, in staff spaces."""
AT_THE_HEAD = 1.0
"""How far from a note's middle, up or down, its stem's own end may stand, in staff spaces."""
BEAM = 0.35
"""How thick a beam is at least, in staff spaces: a slur, a staff line and a ledger line are
thinner."""
_SHORT = ("eighth", "16th", "32nd", "64th")


@dataclass(frozen=True, slots=True)
class Stem:
    """A note's stem on the page: its column and the far end of it, up or down from the head."""

    x: int
    tip: int
    up: bool


def filled_heads(ink: Any, space: float) -> list[tuple[int, int, int, int]]:
    """The filled note heads of a page, each as its left, top, right and bottom.

    What a disc the size of a head fits into: stems, beams, staff lines and slurs do not.
    """
    import cv2
    import numpy

    size = (max(round(0.9 * space), 3), max(round(0.65 * space), 3))
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, size)
    solid = cv2.morphologyEx(ink.astype(numpy.uint8), cv2.MORPH_OPEN, disc)
    count, _, stats, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
    return [
        (int(x), int(y), int(x + wide), int(y + tall))
        for x, y, wide, tall in stats[1:count, :4]
        if 0.8 * space <= wide <= 2.0 * space and 0.6 * space <= tall <= 1.5 * space
    ]


def find_stem(ink: Any, head: tuple[int, int, int, int], space: float) -> Stem | None:
    """The stem at a head's side, or None where none is seen."""
    left, top_edge, right, bottom_edge = head
    y, near = (top_edge + bottom_edge) / 2, AT_THE_HEAD * space
    best: tuple[int, Stem] | None = None
    first, last = left - round(0.2 * space), right + round(0.2 * space)
    for column in range(max(first, 0), min(last, ink.shape[1])):
        run = _run_through(ink[:, column], int(y - near / 2), math.ceil(y + near / 2))
        if run is None:
            continue
        top, bottom = run
        length = bottom - top
        if length < STEM * space or min(abs(top - y), abs(bottom - y)) > near:
            continue
        stem = Stem(column, top, True) if y - top > bottom - y else Stem(column, bottom, False)
        if best is None or length > best[0]:
            best = (length, stem)
    return None if best is None else best[1]


def beamed(ink: Any, first: Stem, second: Stem, space: float) -> bool:
    """Whether a beam runs from the end of one stem to the end of the next."""
    if first.up is not second.up or second.x - first.x < space / 2:
        return False
    for share in (0.25, 0.5, 0.75):
        column = ink[:, round(first.x + (second.x - first.x) * share)]
        tip = first.tip + (second.tip - first.tip) * share
        inward = space if first.up else -space  # from the beam's outer edge towards the heads
        top, bottom = sorted((tip - 0.25 * inward, tip + 0.6 * inward))
        run = _run_through(column, int(top), math.ceil(bottom))
        if run is None or run[1] - run[0] < BEAM * space:
            return False
    return True


def _run_through(column: Any, top: int, bottom: int) -> tuple[int, int] | None:
    """The longest run of ink of a column that passes through the rows from top to bottom."""
    import numpy

    inked = numpy.flatnonzero(column)
    if not len(inked):
        return None
    breaks = numpy.flatnonzero(numpy.diff(inked) > 1) + 1
    best: tuple[int, int] | None = None
    for run in numpy.split(inked, breaks):
        start, end = int(run[0]), int(run[-1]) + 1
        if start <= bottom and end > top and (best is None or end - start > best[1] - best[0]):
            best = (start, end)
    return best


def write_beams(
    musicxml: ElementTree.Element,
    ink: Any,
    seen: list[tuple[ElementTree.Element, tuple[float, float]]],
    space: float,
) -> None:
    """Write the page's beams into a MusicXML score, as ``beam`` elements of its notes.

    A beam joins notes that follow each other in one voice of a measure, each shorter than a
    quarter. A note whose neighbours no beam reaches is written without one.

    Args:
        musicxml: The score the recogniser wrote for the page.
        ink: The page's own picture, True where it is inked.
        seen: The score's notes and rests, each with where on the picture it was seen.
        space: The staff space, in the picture's pixels.
    """
    where = {note: at for note, at in seen}
    heads = filled_heads(ink, space)
    for measure in musicxml.iter("measure"):
        for voice in _voices(measure):
            _join(voice, ink, _stems(voice, ink, where, heads, space), space)


def _voices(measure: ElementTree.Element) -> list[list[ElementTree.Element]]:
    """A measure's notes by voice and staff, in order, without chords' other notes and graces."""
    voices: dict[tuple[str, str], list[ElementTree.Element]] = {}
    for note in measure.findall("note"):
        if note.find("chord") is None and note.find("grace") is None:
            key = (note.findtext("voice") or "1", note.findtext("staff") or "1")
            voices.setdefault(key, []).append(note)
    return list(voices.values())


def _stems(
    voice: list[ElementTree.Element],
    ink: Any,
    where: dict[ElementTree.Element, tuple[float, float]],
    heads: list[tuple[int, int, int, int]],
    space: float,
) -> list[Stem | None]:
    """The stem of each note of a voice shorter than a quarter, None where none is seen.

    Each note takes the head nearest where it was seen that stands after the last one's: the
    notes of a voice follow each other along the line.
    """
    stems: list[Stem | None] = []
    past = -space
    for note in voice:
        stem = None
        at = where.get(note)
        if at is not None and note.find("rest") is None and note.findtext("type") in _SHORT:
            x, y = at
            near = [
                (
                    abs((left + right) / 2 - x) + abs((top + bottom) / 2 - y),
                    (left, top, right, bottom),
                )
                for left, top, right, bottom in heads
                if abs((left + right) / 2 - x) <= BESIDE * space
                and abs((top + bottom) / 2 - y) <= LEVEL * space
                and (left + right) / 2 > past + space / 2
            ]
            if near:
                head = min(near)[1]
                past = (head[0] + head[2]) / 2
                stem = find_stem(ink, head, space)
        stems.append(stem)
    return stems


def _join(
    voice: list[ElementTree.Element], ink: Any, stems: list[Stem | None], space: float
) -> None:
    group: list[ElementTree.Element] = []
    for index, note in enumerate(voice):
        group.append(note)
        here, after = stems[index], stems[index + 1] if index + 1 < len(voice) else None
        if here is not None and after is not None and beamed(ink, here, after, space):
            continue
        if len(group) > 1:
            _mark(group)
        group = []


def _mark(group: list[ElementTree.Element]) -> None:
    for index, note in enumerate(group):
        beam = ElementTree.Element("beam", number="1")
        beam.text = "begin" if index == 0 else "end" if index == len(group) - 1 else "continue"
        notations = note.find("notations")  # a beam goes before the notations in MusicXML
        at = list(note).index(notations) if notations is not None else len(note)
        note.insert(at, beam)
