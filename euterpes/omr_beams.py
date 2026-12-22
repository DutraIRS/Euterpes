"""Which of a page's notes its beams join.

The recogniser says how long each note is, not how the page beams them: four eighths under one
beam come out as any four eighths, and are beamed again by the engraver's own rule. So the page
is looked at: each note's stem is found beside its head, and two neighbours are joined where a
beam runs from the end of one stem to the end of the other.
"""

from __future__ import annotations

import itertools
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
PALE = 0.1
"""The largest hole in a filled head, in square staff spaces: ink worn off its middle. The hole of
a white head is larger."""
WHITE = 0.75
"""The largest hole in a white head, a whole note's, in square staff spaces."""
ROUND = 0.86
"""How much of the box about it, at most, the hole in a head fills: what stems and bar lines close
off between two staff lines is square, and fills its corners."""
LOW = 0.6
"""How tall a hole is at most, in staff spaces, that is a head's whatever its corners: a small one
has none to tell."""
ON_IT = 0.5
"""How near a head's middle a note stands that is that head's own, in staff spaces."""
SINGLE, STACKED = 1.5, 4.5
"""How tall a head is at most, and the touching heads of a chord, in staff spaces."""
ONE_WIDE = 1.7
"""How wide one head is at most, in staff spaces: two side by side, a second, are wider."""
UNEVEN = 0.3
"""How far from a whole number of staff spaces the touching heads of a chord are tall, at most."""
_SHORT = ("eighth", "16th", "32nd", "64th")


Head = tuple[int, int, int, int]
"""A head on the picture: its left, top, right and bottom."""


@dataclass(frozen=True, slots=True)
class Stem:
    """A note's stem on the page: its column and the far end of it, up or down from the head."""

    x: int
    tip: int
    up: bool


def filled_heads(ink: Any, space: float, tallest: float = SINGLE) -> list[Head]:
    """The filled note heads of a page, each as its left, top, right and bottom.

    What a disc the size of a head fits into: stems, beams, staff lines and slurs do not. The heads
    of a chord that touch are one, as tall as they are, where ``tallest`` staff spaces allow it.
    """
    import cv2

    size = (max(round(0.9 * space), 3), max(round(0.65 * space), 3))
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, size)
    solid = cv2.morphologyEx(_filled(ink, PALE * space**2), cv2.MORPH_OPEN, disc)
    count, _, stats, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
    return [
        (int(x), int(y), int(x + wide), int(y + tall))
        for x, y, wide, tall in stats[1:count, :4]
        if 0.8 * space <= wide <= 2.0 * space and 0.6 * space <= tall <= tallest * space
    ]


def each_head(ink: Any, space: float) -> list[Head]:
    """The filled heads of a page one by one, those of a chord that touch as well.

    Heads touch in a chord of thirds, each a staff space under the last: so what is as tall as two
    or three heads, and as wide as one, is two or three.
    """
    out = []
    for head in filled_heads(ink, space, STACKED):
        left, top, right, bottom = head
        tall = (bottom - top) / space
        count = round(tall)
        if tall <= SINGLE:
            out.append(head)
        elif right - left <= ONE_WIDE * space and abs(tall - count) <= UNEVEN:
            rows = [top + round(at * (bottom - top) / count) for at in range(count + 1)]
            out += [(left, upper, right, lower) for upper, lower in itertools.pairwise(rows)]
    return out


def white_heads(ink: Any, space: float, filled: list[Head]) -> list[Head]:
    """The heads of half and whole notes, one by one: heads once the holes in them are filled.

    What else holds a hole as small is among them, as a letter or the loop of a clef does.
    ``filled`` are the page's filled heads, which these are not.
    """
    near = 0.6 * space
    known = [((left + right) / 2, (top + bottom) / 2) for left, top, right, bottom in filled]
    return [
        head
        for head in each_head(_filled(ink, WHITE * space**2, LOW * space), space)
        if not any(
            abs((head[0] + head[2]) / 2 - x) < near and abs((head[1] + head[3]) / 2 - y) < near
            for x, y in known
        )
    ]


def _filled(ink: Any, largest: float, low: float = math.inf) -> Any:
    """The ink with the holes in it no larger than ``largest`` pixels filled.

    Those taller than ``low`` pixels are filled only where they are round.
    """
    import cv2
    import numpy

    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        (~ink.astype(bool)).astype(numpy.uint8), connectivity=4
    )
    small = numpy.zeros(count, bool)
    _x, _y, wide, tall, area = stats[1:].T
    small[1:] = (area <= largest) & ((tall <= low) | (area <= ROUND * wide * tall))
    return (ink.astype(bool) | small[labels]).astype(numpy.uint8)


def find_stem(ink: Any, head: tuple[int, int, int, int], space: float) -> Stem | None:
    """The stem at a head's side, or None where none is seen.

    That of a chord's heads begins at the farthest of them: the lowest where it goes up.
    """
    left, _top, right, _bottom = head
    near = AT_THE_HEAD * space
    highest, lowest = _rows(head, space)
    best: tuple[int, Stem] | None = None
    first, last = left - round(0.2 * space), right + round(0.2 * space)
    for column in range(max(first, 0), min(last, ink.shape[1])):
        run = run_through(ink[:, column], int(highest - near / 2), math.ceil(lowest + near / 2))
        if run is None:
            continue
        top, bottom = run
        length = bottom - top
        up = highest - top > bottom - lowest
        if length < STEM * space or abs(bottom - lowest if up else top - highest) > near:
            continue
        stem = Stem(column, top if up else bottom, up)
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
        run = run_through(column, int(top), math.ceil(bottom))
        if run is None or run[1] - run[0] < BEAM * space:
            return False
    return True


def run_through(column: Any, top: int, bottom: int) -> tuple[int, int] | None:
    """The longest run of ink of a column that passes through the rows from top to bottom.

    The column's pixels are a byte each, 0 where it is blank: a page asks for tens of thousands of
    columns, and searching bytes is many times faster than counting in arrays as short.
    """
    pixels = column.tobytes()
    best: tuple[int, int] | None = None
    row, last = max(top, 0), min(bottom, len(pixels) - 1)
    while row <= last:
        if not pixels[row]:
            row += 1
            continue
        start, end = pixels.rfind(0, 0, row) + 1, pixels.find(0, row)
        end = len(pixels) if end < 0 else end
        if best is None or end - start > best[1] - best[0]:
            best = start, end
        row = end + 1
    return best


def beamed_together(
    notes: list[tuple[int, Head]], ink: Any, space: float
) -> dict[int, tuple[int, int]]:
    """Where in its beam each note stands, for notes that follow each other in a bar.

    Args:
        notes: Each note's key and its head, in order.
        ink: The page's own picture, True where it is inked.
        space: The staff space.

    Returns:
        By key, the note's place in its beam, from 0, and how many notes the beam joins. A group
        next to a note whose stem was not found is left out, as its size is not known.
    """
    stems = [find_stem(ink, head, space) for _key, head in notes]
    places: dict[int, tuple[int, int]] = {}
    start = 0
    for end in range(1, len(notes) + 1):
        before, after = stems[end - 1], stems[end] if end < len(notes) else None
        if before and after and beamed(ink, before, after, space):
            continue
        if end - start > 1 and all(stems[max(start - 1, 0) : end + 1]):
            for place, (key, _head) in enumerate(notes[start:end]):
                places[key] = (place, end - start)
        start = end
    return places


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
    heads = filled_heads(ink, space, STACKED)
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
    heads: list[Head],
    space: float,
) -> list[Stem | None]:
    """The stem of each note of a voice shorter than a quarter, None where none is seen.

    A note that shares the white head of a longer one has no filled head of its own: its stem is
    the one its neighbour's beam runs to.
    """
    seen = [
        where.get(note) if note.find("rest") is None and note.findtext("type") in _SHORT else None
        for note in voice
    ]
    stems = [head and find_stem(ink, head, space) for head in _own_heads(seen, heads, space)]
    for index in reversed(range(len(stems))):
        after = stems[index + 1] if index + 1 < len(stems) else None
        at = seen[index]
        if stems[index] is None and at is not None and after is not None:
            before = max((stem.x for stem in stems[:index] if stem is not None), default=-1)
            stems[index] = _joined_to(ink, at[0], after, before, space)
    return stems


def _joined_to(ink: Any, x: float, after: Stem, before: int, space: float) -> Stem | None:
    """The stem nearest a column that a beam joins to the stem after it, past the one before."""
    first = max(round(x - BESIDE * space), before + round(space / 2), 0)
    last = min(round(x + BESIDE * space), after.x - round(space / 2))
    for column in sorted(range(first, last), key=lambda column: abs(column - x)):
        run = run_through(ink[:, column], int(after.tip - space), math.ceil(after.tip + space))
        if run is None or run[1] - run[0] < STEM * space:
            continue
        stem = Stem(column, run[0] if after.up else run[1], after.up)
        if beamed(ink, stem, after, space):
            return stem
    return None


def _own_heads(
    seen: list[tuple[float, float] | None], heads: list[Head], space: float
) -> list[Head | None]:
    """The head of each note of a voice, by where it was seen.

    A note that stands on a head has it. Each other takes the nearest that stands after the last
    note's head and before the next one that is known: the notes of a voice follow each other
    along the line.
    """
    own: list[Head | None] = [None] * len(seen)
    past = -space
    for index, at in enumerate(seen):
        head = _nearest(at, heads, space, (ON_IT, ON_IT), (past + space / 2, math.inf))
        if head is not None:
            own[index], past = head, _middle(head)
    past = -space
    for index, at in enumerate(seen):
        if own[index] is None:
            known = (_middle(head) for head in own[index + 1 :] if head is not None)
            between = past + space / 2, next(known, math.inf) - space / 2
            own[index] = _nearest(at, heads, space, (BESIDE, LEVEL), between)
        if (head := own[index]) is not None:
            past = _middle(head)
    return own


def _middle(head: Head) -> float:
    return (head[0] + head[2]) / 2


def _rows(head: Head, space: float) -> tuple[float, float]:
    """The middles of the highest and the lowest of the heads a head is, which is mostly one."""
    half = min(head[3] - head[1], SINGLE * space) / 2
    return head[1] + half, head[3] - half


def _nearest(
    at: tuple[float, float] | None,
    heads: list[Head],
    space: float,
    reach: tuple[float, float],
    between: tuple[float, float],
) -> Head | None:
    """The head nearest a place, if one is within reach of it across and down.

    Args:
        at: The place.
        heads: The page's heads.
        space: The staff space.
        reach: How far off a head is taken, across and down, in staff spaces.
        between: The columns it stands between.
    """
    if at is None:
        return None
    near = []
    for head in heads:
        highest, lowest = _rows(head, space)
        across = abs(_middle(head) - at[0])
        down = max(highest - at[1], at[1] - lowest, 0.0)
        if (
            across <= reach[0] * space
            and down <= reach[1] * space
            and between[0] < _middle(head) < between[1]
        ):
            near.append((across + down, head))
    return min(near)[1] if near else None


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
