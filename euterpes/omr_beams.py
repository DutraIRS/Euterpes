"""Which of a page's notes its beams join.

The recogniser says how long each note is, not how the page beams them: four eighths under one
beam come out as any four eighths, and are beamed again by the engraver's own rule. So the page
is looked at: each note's stem is found beside its head, and two neighbours are joined where a
beam runs from the end of one stem to the end of the other.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any
from xml.etree import ElementTree

from euterpes.omr_picture import opened, runs_of

BESIDE = 2.5
"""How far from where the recogniser saw a note, across, its head is looked for, in staff
spaces: it is often that far off along the line, and seldom up or down."""
LEVEL = 2.2
"""How far up or down from there, in staff spaces."""
STEM = 2.2
"""How long a stem is at least, in staff spaces."""
ASIDE = 0.2
"""How far beside the heads it may stand, in staff spaces."""
LINE = 0.15
"""How thick it is about, in staff spaces: it is seen now at one side of its line, now at the
other."""
SIDE = 0.4
"""How far it may be from the edge of the head it stands at, in staff spaces."""
BARE = 0.3, 0.1
"""How far beside a stem the paper is bare, in staff spaces, and along how much of it at least, on
both sides: between its heads and its beams, however many. Where the heads of a chord touch, a
column through them is as long, and nowhere bare."""
LEAN = 0.06
"""How far aside a stem goes at most for its length: one ruled by hand on a plate leans a little."""
GOES_ON = 0.15
"""How much farther a leaning stem goes in the column beside at least, in staff spaces: the edge of
a slanted beam does not."""
HAIR = 0.25
"""How wide the white between two beams is at most that a stem ends at, in staff spaces: on old
plates those in the middle of a group go to the inner beam alone."""
BY_A_STEM = 0.25, 0.7, 1.2
"""Where a beam past the end of a stem is seen, in staff spaces to one side: at every one, for it
is as far away all along. That of another voice, right over or under it, is not."""
THICK = 0.75
"""How thick a beam is at most, in staff spaces."""
STEP = 0.35
"""How far one head of a chord is at least under the next, in staff spaces: they are a step apart
or more."""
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
STRAIGHT = 0.9
"""How tall for its height one side of a hole is, at least, that a stem or a bar line closes off,
though a head or a flag stands on the other: the hole in a head is round on both."""
LOW = 0.68
"""How tall a hole is at most, in staff spaces, that is a head's whatever its corners: a small one
has none to tell, and between two lines, however thick, a stem closes off a taller one."""
NARROW = 2.1
"""How tall for its width a hole is at most: one between two bars or in a sharp is narrower."""
HOLLOW = 0.1
"""How large the holes in the middle of a ring are together at least, in square staff spaces."""
MIDDLE = 0.4, 0.35
"""How far from the middle of a ring, along the line and down, that of a hole of it is at most."""
ON_IT = 0.5
"""How near a head's middle a note stands that is that head's own, in staff spaces."""
ANYWHERE = -math.inf, math.inf
"""The columns of a page a head is looked for between, where any will do."""
SINGLE, STACKED = 1.5, 4.5
"""How tall a head is at most, and the touching heads of a chord, in staff spaces."""
ONE_WIDE = 1.7
"""How wide one head is at most, in staff spaces: two side by side, a second, are wider."""
ABREAST = 2.0, 3.5
"""How wide those two are, one on each side of the stem, in staff spaces."""
OWN_SIDE = 0.42
"""How much of the width of the two is the one's alone."""
RING = 1.3, 1.2
"""How wide a ring is at least, and how tall at most, that is seen only once a filled head is taken
out, in staff spaces: what a flag or the strokes of a final bar line close off is narrower, and the
loop of a clef taller."""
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
    aside: int = 0
    """How many columns farther right its far end is, where it leans."""

    @property
    def end(self) -> int:
        """The column of its far end."""
        return self.x + self.aside


def filled_heads(
    ink: Any, space: float, tallest: float = SINGLE, widest: float = ABREAST[0]
) -> list[Head]:
    """The filled note heads of a page, each as its left, top, right and bottom.

    What a disc the size of a head fits into: stems, beams, staff lines and slurs do not. The heads
    of a chord that touch are one, as large as they are, where ``tallest`` and ``widest`` staff
    spaces allow it.
    """
    return _heads_of(_solid(ink, space), space, tallest, widest)


def _heads_of(solid: Any, space: float, tallest: float, widest: float) -> list[Head]:
    """The heads among what a disc the size of one fits into."""
    import cv2

    count, _, stats, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
    return [
        (int(x), int(y), int(x + wide), int(y + tall))
        for x, y, wide, tall in stats[1:count, :4]
        if 0.8 * space <= wide <= widest * space and 0.6 * space <= tall <= tallest * space
    ]


def _solid(ink: Any, space: float, holes: tuple[Any, Any, Any] | None = None) -> Any:
    """The ink that a disc the size of a head fits into; ``holes`` are its own, where known."""
    import cv2

    size = (max(round(0.9 * space), 3), max(round(0.65 * space), 3))
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, size)
    return opened(_filled(ink, PALE * space**2, holes=holes), disc)


def each_head(ink: Any, space: float, widest: float = ONE_WIDE) -> list[Head]:
    """The filled heads of a page one by one, those of a chord that touch as well.

    Heads touch in a chord of thirds, each a staff space under the last: so what is as tall as two
    or three heads, and as wide as one, is two or three. Two notes a step apart have their heads
    side by side: what is as wide as two is a column of heads on the left and one on the right.
    ``widest`` is how wide one is at most, in staff spaces, that is moved aside.
    """
    return _one_by_one(_solid(ink, space), space, widest)


def _one_by_one(solid: Any, space: float, widest: float) -> list[Head]:
    """The heads, told apart as :func:`each_head` says, in what a disc the size of one fits into."""
    out: list[Head] = []
    for head in _heads_of(solid, space, STACKED, ABREAST[1]):
        left, top, right, bottom = head
        wide = (right - left) / space
        if wide > ABREAST[0]:
            middle, own = (left + right) // 2, round(OWN_SIDE * (right - left))
            for start, end, inner in (
                (left, middle, slice(left, left + own)),
                (middle, right, slice(right - own, right)),
            ):
                rows = solid[top:bottom, inner].any(axis=1)
                for upper, lower in runs_of(rows):
                    out += _stacked((start, top + upper, end, top + lower + 1), space)
        elif bottom - top <= SINGLE * space:
            out.append(head)
        elif wide <= ONE_WIDE:
            out += _stacked(head, space)
        else:
            out += _moved_aside(solid, _stacked(head, space), space, widest)
    return out


def _moved_aside(solid: Any, heads: Sequence[Head], space: float, widest: float) -> list[Head]:
    """Heads over each other of which one is moved to the side, each as wide as its own middle.

    Two voices a third apart have theirs so. None where one is as wide as two.
    """
    out: list[Head] = []
    for left, top, right, bottom in heads:
        quarter = (bottom - top) // 4
        columns = solid[top + quarter : bottom - quarter, left:right].any(axis=0).nonzero()[0]
        own = (left + int(columns[0]), top, left + int(columns[-1]) + 1, bottom)
        if not 0.8 * space <= own[2] - own[0] <= widest * space:
            return []
        out.append(own)
    return out


def _stacked(head: Head, space: float) -> list[Head]:
    """The heads over each other in what is as wide as one; none where they come out uneven."""
    left, top, right, bottom = head
    tall = (bottom - top) / space
    count = max(round(tall), 1)
    if abs(tall - count) > UNEVEN:
        return []
    rows = [top + round(at * (bottom - top) / count) for at in range(count + 1)]
    return [(left, upper, right, lower) for upper, lower in itertools.pairwise(rows)]


def heads_told_apart(ink: Any, space: float) -> tuple[list[Head], list[Head]]:
    """The filled heads of a page and the white ones, one by one.

    Where ink has spread, half of a ring is as thick as a filled head, or its staff line is, which
    parts the hole in two. What has a hole in its middle is no filled head all the same. A ring
    beside a filled head, a step from it, touches it: it is seen once that one is taken out. A
    piece of a gap wider than a whole note, as a slur and a staff line leave, is no head.
    """
    holes = _holes(ink)  # looked for once: the bare paper is the same for all that follows
    _labels, stats, centres = holes
    solid = _solid(ink, space, holes)
    whole = _filled(ink, WHITE * space**2, space, holes)  # the holes of the white heads filled
    filled = _one_by_one(solid, space, ONE_WIDE)
    rings = each_head(whole, space, ABREAST[0])  # a whole note's too
    gaps = stats[(stats[:, 2] > ABREAST[0] * space) & (stats[:, 4] <= WHITE * space**2)]
    rings = [ring for ring in rings if not _is_in_one_of(ring, gaps)]
    small = (stats[:, 3] <= LOW * space) & (stats[:, 4] <= WHITE * space**2)
    holes, areas = centres[small], stats[small, 4]
    hollow = []
    for ring in rings:
        middle = (ring[0] + ring[2]) / 2, (ring[1] + ring[3]) / 2
        off = abs(holes - middle)
        inside = (off[:, 0] <= MIDDLE[0] * space) & (off[:, 1] <= MIDDLE[1] * space)
        if areas[inside].sum() >= HOLLOW * space**2:
            hollow.append(ring)
    filled = _apart_from(filled, hollow, space)
    rings = _apart_from(rings, filled, space)
    beside = _rings_beside(filled, whole, solid, stats[1:], space)
    return filled, rings + _apart_from(beside, [*filled, *rings], space)


def _rings_beside(
    filled: Sequence[Head], whole: Any, solid: Any, holes: Any, space: float
) -> list[Head]:
    """The white heads that touch filled ones, seen once those are taken out.

    They are taken out of the ink ``whole``, in which the holes of the white heads are filled,
    where a disc the size of a head fits (``solid``). Each closes its hole in, of the ``holes``
    in the ink: a gap that a beam and a staff line leave goes on past the sides of what looks
    like a head there.
    """
    alone = whole.copy()
    for left, top, right, bottom in filled:
        alone[top:bottom, left:right] &= 1 - solid[top:bottom, left:right]
    return [
        ring
        for ring in each_head(alone, space)
        if ring[2] - ring[0] >= RING[0] * space
        and ring[3] - ring[1] <= RING[1] * space
        and _closed_in(ring, holes) >= HOLLOW * space**2
    ]


def _is_in_one_of(ring: Head, gaps: Any) -> bool:
    """Whether the middle of a ring lies in the box about one of some gaps."""
    left, top, wide, tall, _area = gaps.T
    x, y = (ring[0] + ring[2]) / 2, (ring[1] + ring[3]) / 2
    return bool(((left < x) & (x < left + wide) & (top < y) & (y < top + tall)).any())


def _closed_in(ring: Head, holes: Any) -> float:
    """How large the holes in the ink are together that lie wholly within a head."""
    left, top, wide, tall, area = holes.T
    across = (left > ring[0]) & (left + wide < ring[2])
    down = (top >= ring[1]) & (top + tall <= ring[3])
    return float(area[across & down].sum())


def white_heads(ink: Any, space: float, filled: list[Head]) -> list[Head]:
    """The heads of half and whole notes, one by one: heads once the holes in them are filled.

    What else holds a hole as small is among them, as a letter or the loop of a clef does.
    ``filled`` are the page's filled heads, which these are not.
    """
    solid = _filled(ink, WHITE * space**2, space)
    return _apart_from(each_head(solid, space, ABREAST[0]), filled, space)  # a whole note's too


def _apart_from(heads: Sequence[Head], others: Sequence[Head], space: float) -> list[Head]:
    """The heads that are on none of some others."""
    near = 0.6 * space
    known = [((left + right) / 2, (top + bottom) / 2) for left, top, right, bottom in others]
    return [
        head
        for head in heads
        if not any(
            abs((head[0] + head[2]) / 2 - x) < near and abs((head[1] + head[3]) / 2 - y) < near
            for x, y in known
        )
    ]


def _filled(
    ink: Any, largest: float, space: float = math.inf, holes: tuple[Any, Any, Any] | None = None
) -> Any:
    """The ink with the holes in it no larger than ``largest`` pixels filled.

    Where the staff ``space`` is given, only those are that may be a head's: none much narrower
    than tall, and those too tall to lie between two lines are round. ``holes`` are the ink's
    own (:func:`_holes`), where they were looked for already.
    """
    import numpy

    labels, stats, _centres = holes or _holes(ink)
    across, down, wide, tall, area = stats.T
    low = tall <= LOW * space
    small = (area <= largest) & (low | (area <= ROUND * wide * tall))
    small &= (area <= PALE * space**2) | (tall <= NARROW * wide)
    small[0] = False
    for at in (small & ~low).nonzero()[0]:
        rows, sides = slice(down[at], down[at] + tall[at]), [across[at], across[at] + wide[at] - 1]
        small[at] = (labels[rows, sides] == at).mean(axis=0).max() < STRAIGHT
    return (ink.astype(bool) | small[labels]).astype(numpy.uint8)


def _holes(ink: Any) -> tuple[Any, Any, Any]:
    """The pieces of bare paper: the number of each pixel's, their boxes and areas, their middles.

    The first is no piece, but the ink.
    """
    import cv2
    import numpy

    bare = (~ink.astype(bool)).astype(numpy.uint8)
    _count, labels, stats, centres = cv2.connectedComponentsWithStats(bare, connectivity=4)
    return labels, stats, centres


def find_stem(ink: Any, head: Head, space: float) -> Stem | None:
    """The stem at a head's side, or None where none is seen."""
    return stem_of(ink, [head], space)


def stem_of(ink: Any, heads: Sequence[Head], space: float, up: bool | None = None) -> Stem | None:
    """The stem that the heads of a chord share, or None where none is seen.

    A head that two voices share has two: ``up`` says which to look for.

    It begins at the farthest of them, the lowest where it goes up, and goes on past the last.
    One that goes up stands on the right of a head, and one that goes down on the left: of two
    side by side, a second, it is between them either way.
    """
    near, aside = AT_THE_HEAD * space, ASIDE * space
    rows = [row for head in heads for row in _rows(head, space)]
    highest, lowest = min(rows), max(rows)
    best: tuple[float, Stem] | None = None
    first, last = min(head[0] for head in heads) - aside, max(head[2] for head in heads) + aside
    for column in range(max(round(first), 0), min(round(last), ink.shape[1])):
        run = run_through(ink[:, column], int(highest - near / 2), math.ceil(lowest + near / 2))
        if run is None:
            continue
        top, bottom = run
        goes_up = highest - top > bottom - lowest
        if up is not None and goes_up is not up:
            continue
        if abs(bottom - lowest if goes_up else top - highest) > near:
            continue
        stem = Stem(column, top if goes_up else bottom, goes_up)
        length = bottom - top - (lowest - highest)
        if length < STEM * space and not _leans(ink, stem, (highest, lowest), space):
            continue
        side = min(abs(column - (head[2] if goes_up else head[0])) for head in heads)
        if (
            side <= SIDE * space
            and (best is None or length > best[0])
            and _is_thin(ink, column, run, space)
        ):
            best = (length, stem)
    if best is None:
        return None
    stem = _to_its_end(ink, best[1], (highest, lowest), space)
    return _to_the_outer_beam(ink, stem, space)


def _leans(ink: Any, stem: Stem, heads: tuple[float, float], space: float) -> bool:
    """Whether a stem too short for one goes on in the columns beside, as long as one in the last.

    The curved stroke of a clef leans too, and is so long in none. The ``heads`` are the rows of
    the highest and the lowest it is at: it is told at a head by itself, for the edges of some that
    touch look like the beginning of the stem beside.
    """
    if heads[0] != heads[1] or abs(stem.tip - heads[0]) < space:
        return False
    end = _to_its_end(ink, stem, heads, space)
    inside = end.tip if stem.up else end.tip - 1
    run = run_through(ink[:, end.end], inside, inside)
    return run is not None and run[1] - run[0] >= STEM * space


def _to_its_end(ink: Any, stem: Stem, heads: tuple[float, float], space: float) -> Stem:
    """The stem as far as it goes on in the columns beside, all to one side: it may lean.

    It begins at the farther of the ``heads``, the rows of the highest and the lowest it is at.
    """
    start = heads[1] if stem.up else heads[0]
    sides: tuple[int, ...] = (-1, 1)
    while True:
        for side in sides:
            column, inside = stem.end + side, stem.tip if stem.up else stem.tip - 1
            if not 0 <= column < ink.shape[1]:
                continue
            run = run_through(ink[:, column], inside, inside)
            tip = stem.tip if run is None else run[0 if stem.up else 1]
            goes_on = abs(tip - stem.tip) >= GOES_ON * space
            if goes_on and abs(stem.aside + side) <= LEAN * abs(tip - start):
                stem, sides = Stem(stem.x, tip, stem.up, stem.aside + side), (side,)
                break
        else:
            return stem


def _to_the_outer_beam(ink: Any, stem: Stem, space: float) -> Stem:
    """The stem to the far edge of its outer beam, where it ends at the white under that one."""
    while True:
        past = [_beam_past(ink, stem, side, space) for side in (-1, 1)]
        farthest = max((each for each in past if each is not None), default=0)
        if not farthest:
            return stem
        stem = Stem(stem.x, stem.tip + (-farthest if stem.up else farthest), stem.up, stem.aside)


def _beam_past(ink: Any, stem: Stem, side: int, space: float) -> int | None:
    """How far past the end of a stem the next beam ends, on one side of it, if one is there.

    The stem ends at a beam, and past a hair of white there is another as thick.
    """
    reach = round(1.5 * space)
    top = max(stem.tip - reach, 0)
    thick, found = (BEAM * space, THICK * space), []
    for beside in BY_A_STEM:
        column = round(stem.end + side * beside * space)
        if not 0 <= column < ink.shape[1]:
            return None
        rows, tip = ink[top : stem.tip + reach, column], stem.tip - top
        if stem.up:
            rows, tip = rows[::-1], len(rows) - tip
        beams = [
            (first, last + 1)
            for first, last in runs_of(rows)
            if thick[0] <= last + 1 - first <= thick[1]
        ]
        ends = [
            after[1] - tip
            for before, after in itertools.pairwise(beams)
            if abs(before[1] - tip) <= HAIR * space and after[0] - before[1] <= HAIR * space
        ]
        if not ends:
            return None
        found.append(ends[0])
    return found[0]


def _is_thin(ink: Any, column: int, run: tuple[int, int], space: float) -> bool:
    """Whether a run of ink down a column is a line, and not the middle of heads that touch."""
    away = max(round(BARE[0] * space), 1)
    left, right = max(column - away, 0), min(column + away, ink.shape[1] - 1)
    bare = (ink[slice(*run), left] == 0) & (ink[slice(*run), right] == 0)
    return bool(bare.mean() >= BARE[1])


def is_at(stem: Stem, head: Head, space: float) -> bool:
    """Whether a stem stands right beside a head."""
    return min(abs(stem.x - head[0]), abs(stem.x - head[2])) <= SIDE * space


def are_one(
    heads: Sequence[Head], alone: Sequence[Stem | None], together: Stem | None, space: float
) -> bool:
    """Whether heads are on one stem, by the stem of all of them and those of some by themselves.

    It stands right beside each of them, and no two are at one height: a whole note beside a half
    note is another voice's. A head in the middle of a chord has no stem by itself, for the stem
    goes on past it both ways.
    """
    if together is None:
        return False
    beside = all(is_at(together, head, space) for head in heads)
    heights = sorted(_middle_row(head) for head in heads)
    apart = all(low - high >= STEP * space for high, low in itertools.pairwise(heights))
    return (
        beside
        and apart
        and all(
            stem is None or (stem.up == together.up and abs(stem.x - together.x) <= LINE * space)
            for stem in alone
        )
    )


def _middle_row(head: Head) -> float:
    return (head[1] + head[3]) / 2


def beamed(ink: Any, first: Stem, second: Stem, space: float) -> bool:
    """Whether a beam runs from the end of one stem to the end of the next."""
    width = second.end - first.end
    if first.up is not second.up or width < space / 2:
        return False
    for share in (0.25, 0.5, 0.75):
        column = ink[:, round(first.end + width * share)]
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
    notes: Sequence[tuple[int, Sequence[Head]]], ink: Any, space: float
) -> dict[int, tuple[int, int]]:
    """Where in its beam each note stands, for notes that follow each other in a bar.

    Args:
        notes: The key of each note or chord and its heads, in order.
        ink: The page's own picture, True where it is inked.
        space: The staff space.

    Returns:
        By key, the note's place in its beam, from 0, and how many notes the beam joins. A group
        next to a note whose stem was not found is left out, as its size is not known.
    """
    stems = [stem_of(ink, heads, space) for _key, heads in notes]
    places: dict[int, tuple[int, int]] = {}
    start = 0
    for end in range(1, len(notes) + 1):
        before, after = stems[end - 1], stems[end] if end < len(notes) else None
        if before and after and beamed(ink, before, after, space):
            continue
        if end - start > 1 and all(stems[max(start - 1, 0) : end + 1]):
            for place, (key, _heads) in enumerate(notes[start:end]):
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
    heads = each_head(ink, space)
    for measure in musicxml.iter("measure"):
        for voice in _voices(measure):
            stems = _stems(voice, ink, where, heads, space)
            _join([chord[0] for chord in voice], ink, stems, space)


def _voices(measure: ElementTree.Element) -> list[list[list[ElementTree.Element]]]:
    """A measure's notes by voice and staff, in order, those of a chord in one list, no graces."""
    voices: dict[tuple[str, str], list[list[ElementTree.Element]]] = {}
    chord: list[ElementTree.Element] = []
    for note in measure.findall("note"):
        if note.find("grace") is not None:
            continue
        if note.find("chord") is not None:
            chord.append(note)
            continue
        chord = [note]
        key = (note.findtext("voice") or "1", note.findtext("staff") or "1")
        voices.setdefault(key, []).append(chord)
    return list(voices.values())


def _stems(
    voice: list[list[ElementTree.Element]],
    ink: Any,
    where: dict[ElementTree.Element, tuple[float, float]],
    heads: list[Head],
    space: float,
) -> list[Stem | None]:
    """The stem of each chord of a voice shorter than a quarter, None where none is seen.

    A note that shares the white head of a longer one has no filled head of its own: its stem is
    the one its neighbour's beam runs to.
    """
    seen = [
        where.get(note) if note.find("rest") is None and note.findtext("type") in _SHORT else None
        for note, *_others in voice
    ]
    stems: list[Stem | None] = []
    for chord, at, head in zip(voice, seen, _own_heads(seen, heads, space), strict=True):
        others = [where.get(note) for note in chord[1:]] if at is not None else []
        own = [_nearest(each, heads, space, (ON_IT, ON_IT), ANYWHERE) for each in others]
        found = [each for each in (head, *own) if each is not None]
        up = {"up": True, "down": False}.get(chord[0].findtext("stem") or "")
        stems.append(stem_of(ink, found, space, up) if found else None)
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
    heads = _about(seen, heads, max(ON_IT, BESIDE, LEVEL) * space)
    own: list[Head | None] = [None] * len(seen)
    past = -space
    for index, at in enumerate(seen):
        head = _nearest(at, heads, space, (ON_IT, ON_IT), (past + space / 2, ANYWHERE[1]))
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


def _about(
    seen: Sequence[tuple[float, float] | None], heads: Iterable[Head], reach: float
) -> list[Head]:
    """The heads of a page about the notes of a voice: a page has hundreds, a voice a few."""
    places = [at for at in seen if at is not None]
    if not places:
        return []
    left, right = min(x for x, _y in places) - reach, max(x for x, _y in places) + reach
    top, bottom = min(y for _x, y in places) - reach, max(y for _x, y in places) + reach
    return [
        head
        for head in heads
        if head[2] >= left and head[0] <= right and head[3] >= top and head[1] <= bottom
    ]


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
