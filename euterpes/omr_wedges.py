"""The hairpins of a scanned page: the wedges drawn for a crescendo or a diminuendo.

homr reads the notes, dynamics and signs of a picture, not its hairpins: two thin lines that
meet at one end and open at the other, under or over a staff or between a piano's two. This
module finds them on the page homr read, takes each from the note it begins at to the note it
ends at, and writes them into the MusicXML homr made, where the importer already looks for them.

It knows nothing of homr: it is given the page, its staves and where homr saw each note.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import zip_longest
from statistics import median
from typing import Any
from xml.etree import ElementTree

from euterpes.omr_beams import run_through
from euterpes.omr_lines import Lines, lines_of
from euterpes.omr_picture import grey_picture, ink_of
from euterpes.omr_words import (
    Box,
    Staff,
    Whose,
    onsets,
    write_articulation,
    write_direction,
)

# Lengths are in staff spaces: the distance between two lines of a staff.
SHORTEST = 2.0
"""How long each line of a hairpin is, at least, but where it is squeezed in."""
FLATTEST, STEEPEST = 0.006, 0.4
"""How steeply a hairpin's line slopes against the staff lines, at least and at most: one of the
two may lie flatter, not both. Steeper is a stem, a beam or a slur's end. One over three bars
opens as wide as one over two notes, and is as flat as that."""
SQUEEZED = 1.0
"""How long a hairpin's lines are at least where a dynamic follows at once, and leaves no room."""
STEEP = 0.75
"""How steeply they slope then: it opens as wide as any other."""
CLEAR = 0.3
"""How far from a staff a line's middle stands, at least, not to be one of its lines."""
OVERLAP = 0.7
"""How much of the shorter of a hairpin's two lines runs beside the other, at least."""
CLOSED = 0.45
"""How far apart a hairpin's lines are where they meet, at most."""
ACCENT = 2.7
"""How long an accent is at most: old prints draw it over two spaces long."""
ACCENT_OPEN = 1.15
"""How far an accent opens at most: a hairpin as short as an accent opens wider. The 46 accents on
nine pages of one old edition open 0.8 to 1 space; the only three diminuendos as short that were
found, all LilyPond's, 1.3."""
CENTRED = 0.8
"""How far from the middle of its note, across, an accent's stands at most."""
CUT_OPEN = 0.65
"""How far apart they are at most where the end of a line of music cuts a hairpin before they
meet, or the next line begins with the rest of it."""
OPEN = (0.7, 2.6)
"""How far apart a hairpin's lines are at its open end, at least and at most."""
LEVEL_ENDS = 1.2
"""How far apart, across, a hairpin's lines end at its open end, at most."""
MIRRORED = 0.45
"""How nearly a hairpin's lines mirror each other: by how much their slopes may differ in
size, as a share of the steeper one's."""
ASLANT = 0.11
"""How much their slopes may differ in any case: many a hairpin was engraved a little aslant."""
THIN = 0.4
"""How thick a hairpin's lines are at most: a slur leaving a beam makes a wedge with its edge."""
CUT = 1.5
"""How wide a gap a line may have and still be one: where a barline or a stem crosses it."""
ALONG = 0.15
"""How far off a line its other piece may stand and still be joined to it."""
BROKEN = 0.4
"""How wide a gap worn or badly inked print may leave in a line."""
STRAIGHT = 0.05
"""How far off a line its ink may be."""
DRAWN = 0.85
"""How much of a line is ink, at least."""
BENT = 0.02
"""How far a line may bow, as a share of its length: a slur bows more."""
LINE_END = 1.5
"""How near the end of its staff a hairpin reaches when the line's end cuts it."""
LINE_START = 15.0
"""How far from the beginning of its staff the rest of one begins at most: after the signs."""
CUT_ID, REST_ID = "cut-by-the-page", "rest-of-a-hairpin"
"""How a page's score names a hairpin the page's end cuts, and one that may be the rest of it."""


@dataclass(frozen=True, slots=True)
class Wedge:
    """A hairpin found on a page: the box around it, in the page's pixels."""

    left: float
    top: float
    right: float
    bottom: float
    crescendo: bool
    """Whether it opens to the right; a diminuendo closes."""

    @property
    def middle(self) -> float:
        """Where it stands, down the page."""
        return (self.top + self.bottom) / 2


@dataclass(frozen=True, slots=True)
class _Stroke:
    """A straight line drawn on the page, from its left end to its right."""

    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def slope(self) -> float:
        return (self.y1 - self.y0) / (self.x1 - self.x0)

    @property
    def length(self) -> float:
        return math.hypot(self.x1 - self.x0, self.y1 - self.y0)

    def y(self, x: float) -> float:
        """Where the line, drawn on, stands at ``x``."""
        return self.y0 + self.slope * (x - self.x0)


def find_wedges(page: Any, staves: list[Staff], space: float) -> list[Wedge]:
    """The hairpins drawn on a page.

    Args:
        page: The page as homr reads it: its pixels, in colour or grey.
        staves: Its staves, in the same pixels.
        space: The distance between two lines of a staff, in the same pixels.
    """
    import cv2  # it comes with homr, which is what reads the pages

    grey = grey_picture(page)
    found = cv2.createLineSegmentDetector().detect(grey)[0]
    lines = [] if found is None else [tuple(map(float, line)) for line in found.reshape(-1, 4)]
    ink = ink_of(grey) > 0
    wedges = wedges_among(lines, lines_of(ink, staves, space), space, ink)
    return [each for each in wedges if _two_lines(each, ink)]


def _two_lines(wedge: Wedge, ink: Any) -> bool:
    """Whether paper parts a wedge's lines where they stand apart: a slur's two edges hold ink."""
    parted = 0
    for part in (0.6, 0.7, 0.8, 0.9, 0.95):
        across = part if wedge.crescendo else 1 - part
        column = round(wedge.left + (wedge.right - wedge.left) * across)
        drawn = ink[max(0, round(wedge.top) - 2) : round(wedge.bottom) + 3, column]
        starts = int((drawn[1:] & ~drawn[:-1]).sum()) + int(drawn[:1].sum())
        parted += starts >= 2
    return parted >= 3


def wedges_among(
    lines: list[tuple[float, ...]], staves: Sequence[Lines], space: float, ink: Any = None
) -> list[Wedge]:
    """The hairpins among the straight lines found on a page, each ``(x0, y0, x1, y1)``.

    A hairpin is two lines clear of the staves, sloping about as much against the staff lines one
    way as the other, one over the other along most of their length, that meet at one end and
    stand half a space to two and a half apart at the other. The lines of a page photographed
    askew slope with its staves: they are measured against them. A line a barline or a stem cut
    in two is joined again first, and where the page's ``ink`` is given each is followed on it to
    its ends.
    """
    if not staves or space <= 0:
        return []
    strokes = [_rightwards(*line) for line in lines if abs(line[2] - line[0]) >= 1]
    upright = [
        ((x0 + x1) / 2, min(y0, y1), max(y0, y1))
        for x0, y0, x1, y1 in lines
        if abs(y1 - y0) >= space and abs(x1 - x0) <= 0.2 * abs(y1 - y0)
    ]
    skew = _skew(staves)
    sloping = [
        stroke
        for stroke in strokes
        if abs(stroke.slope - skew)
        <= (STEEP if stroke.length < 1.5 * SHORTEST * space else STEEPEST)
        and _clear(stroke, staves, space)
    ]
    if ink is not None:
        followed = [_followed(stroke, ink, space) for stroke in sloping]
        sloping = [stroke for stroke in followed if stroke is not None]
    joined = _joined(sloping, upright, space)
    long = [stroke for stroke in joined if stroke.length >= SQUEEZED * space]
    found = [
        wedge
        for upper in long
        for lower in long
        if upper is not lower and (wedge := _wedge(upper, lower, skew, space, staves)) is not None
    ]
    return _merged(found, space)


def _followed(stroke: _Stroke, ink: Any, space: float) -> _Stroke | None:
    """A line drawn on along its ink, both ways, to where it ends.

    The finder of lines gives one in pieces, or one edge of it. A line ends where it would bend,
    thicken or stop. None if it is no straight thin line from end to end: a slur's piece is none.
    """
    import numpy

    if stroke.length < space:
        return stroke
    line = _Stroke(
        *_end_of(stroke, round(stroke.x0), -1, ink, space),
        *_end_of(stroke, round(stroke.x1), 1, ink, space),
    )
    width, bow = line.x1 - line.x0, 0.0
    for _again in range(2):  # where the two lines have met, its end is not its own
        across, middles, thick = _ink_along(line, ink, space)
        if len(across) < space or median(thick) > THIN * space:
            return None
        alone = thick <= 1.3 * median(thick)
        across, middles = across[alone] - line.x0, middles[alone]
        bow = float(numpy.polyfit(across, middles, 2)[0]) * width**2 / 4
        slope, start = map(float, numpy.polyfit(across, middles, 1))
        line = _Stroke(line.x0, start, line.x1, start + slope * width)
    if len(thick) < DRAWN * width or abs(bow) > max(0.5, BENT * width):
        return None
    return line


def _ink_along(line: _Stroke, ink: Any, space: float) -> Any:
    """Where a line has ink, by column: each one's place across, its ink's middle, how thick."""
    import numpy

    reach, near = math.ceil(space), round(STRAIGHT * space) + 1
    across = numpy.arange(round(line.x0), round(line.x1) + 1)
    rows = numpy.rint(line.y0 + line.slope * (across - line.x0)).astype(int)
    down = rows + numpy.arange(-reach, reach + 1)[:, None]
    on_page = (down >= 0) & (down < ink.shape[0]) & (across < ink.shape[1])
    strip = ink[down.clip(0, ink.shape[0] - 1), across.clip(0, ink.shape[1] - 1)] & on_page
    out: list[tuple[float, float, float]] = []
    for at, column in enumerate(strip.T):
        run = run_through(column, reach - near, reach + near + 1)
        if run is not None and run[1] - run[0] <= 1.5 * THIN * space:
            middle = rows[at] - reach + (run[0] + run[1] - 1) / 2
            out.append((across[at], middle, run[1] - run[0]))
    return numpy.array(out, float).reshape(-1, 3).T


def _end_of(stroke: _Stroke, start: int, step: int, ink: Any, space: float) -> tuple[float, float]:
    """Where a line ends on its ink, followed from ``start`` a pixel at a time."""
    end, y = (float(start), stroke.y(start)), stroke.y(start)
    x, off = start, None  # the finder of lines gives an edge: the ink's middle is so far off it
    while abs(x - end[0]) <= BROKEN * space and 0 <= x < ink.shape[1]:
        above = max(0, round(y - space))
        column = ink[above : round(y + space), x]
        run = run_through(column, round(y) - above - 1, round(y) - above + 1)
        if run is not None and run[1] - run[0] <= 1.5 * THIN * space:
            middle = above + (run[0] + run[1] - 1) / 2
            if off is None:
                off = y = middle
                off -= stroke.y(x)
            y += 0.3 * (middle - y)
            if abs(y - off - stroke.y(x)) > ALONG * space + 0.02 * abs(x - start):
                break
            end = (float(x), y)
        x += step
        y += stroke.slope * step
    return end


def _rightwards(x0: float, y0: float, x1: float, y1: float) -> _Stroke:
    return _Stroke(x0, y0, x1, y1) if x0 <= x1 else _Stroke(x1, y1, x0, y0)


def _skew(staves: Sequence[Lines]) -> float:
    """How much the page's staves slope: a photograph is seldom square, nor is a scan."""
    slopes = [
        (staff.tops[-1] - staff.tops[0]) / (staff.middles[-1] - staff.middles[0])
        for staff in staves
        if len(staff.middles) > 1
    ]
    return median(slopes) if slopes else 0.0


def _clear(stroke: _Stroke, staves: Sequence[Lines], space: float) -> bool:
    """Whether a line stands clear of every staff: not one of its lines, nor drawn across it.

    A staff that slopes is followed: what stands under its higher end is clear of it, though not
    of the box the whole staff takes.
    """
    x, y = (stroke.x0 + stroke.x1) / 2, (stroke.y0 + stroke.y1) / 2
    return not any(
        staff.staff.left <= x <= staff.staff.right
        and abs(staff.down(x, y)) * staff.space / 2 <= 2 * staff.space + CLEAR * space
        for staff in staves
    )


def _joined(
    strokes: list[_Stroke], upright: list[tuple[float, float, float]], space: float
) -> list[_Stroke]:
    """The lines, with those a barline or a stem cut in two made one again.

    Args:
        strokes: The lines.
        upright: The upright lines found, barlines and stems, each ``(x, top, bottom)``.
        space: The distance between two lines of a staff.

    Two pieces are one line when both ends of the shorter lie on the longer, drawn on, and the
    second begins where the first ends, or a little after with an upright line across the gap.
    Two hairpins drawn tip to tip, ``><``, draw two lines, each with a gap in it, that nothing
    crosses: they stay four.
    """
    out: list[_Stroke] = []
    for stroke in sorted(strokes, key=lambda each: each.x0):
        for index, before in enumerate(out):
            longer, shorter = (
                (before, stroke) if before.length >= stroke.length else (stroke, before)
            )
            gap = stroke.x0 - before.x1
            if (
                -0.5 * space <= gap <= CUT * space
                and abs(longer.y(shorter.x0) - shorter.y0) <= ALONG * space
                and abs(longer.y(shorter.x1) - shorter.y1) <= ALONG * space
                and (gap <= 0.25 * space or _crossed(before, stroke, upright, space))
            ):
                if stroke.x1 > before.x1:
                    out[index] = _Stroke(before.x0, before.y0, stroke.x1, stroke.y1)
                break
        else:
            out.append(stroke)
    return out


def _crossed(
    before: _Stroke, after: _Stroke, upright: list[tuple[float, float, float]], space: float
) -> bool:
    """Whether an upright line crosses the gap between two pieces of a line."""
    y, near = before.y((before.x1 + after.x0) / 2), 0.15 * space
    return any(
        before.x1 - near <= x <= after.x0 + near and top - near <= y <= bottom + near
        for x, top, bottom in upright
    )


def _wedge(
    upper: _Stroke, lower: _Stroke, skew: float, space: float, staves: Sequence[Lines]
) -> Wedge | None:
    """The hairpin two lines draw, ``upper`` over ``lower``; ``None`` if they draw none."""
    rise, fall = upper.slope - skew, lower.slope - skew
    level, sloping = sorted((abs(rise), abs(fall)))
    if sloping < FLATTEST or (level > FLATTEST and (rise < 0) == (fall < 0)):
        return None
    left, right = max(upper.x0, lower.x0), min(upper.x1, lower.x1)
    if right - left < OVERLAP * min(upper.x1 - upper.x0, lower.x1 - lower.x0):
        return None
    at_left, at_right = lower.y(left) - upper.y(left), lower.y(right) - upper.y(right)
    narrow, wide = sorted((at_left, at_right))
    if not -0.2 * space <= narrow <= CUT_OPEN * space or not OPEN[0] <= wide / space <= OPEN[1]:
        return None
    if narrow > CLOSED * space:
        tip = left if at_left < at_right else right
        if 2 * narrow > wide or not _is_cut(tip, upper.y(tip), at_left < at_right, staves, space):
            return None
    if abs(rise + fall) > max(ASLANT, MIRRORED * sloping):
        return None
    ends = (upper.x1, lower.x1) if at_left < at_right else (upper.x0, lower.x0)
    if abs(ends[0] - ends[1]) > LEVEL_ENDS * space:
        return None
    ys = (upper.y(left), upper.y(right), lower.y(left), lower.y(right))
    wedge = Wedge(left, min(ys), right, max(ys), at_left < at_right)  # where both lines run
    if right - left < SHORTEST * space and wide <= ACCENT_OPEN * space:
        return None  # an accent's lines, or the bits of a sign
    return None if wedge.crescendo and _as_an_accent(wedge, space) else wedge


def _is_cut(tip: float, y: float, crescendo: bool, lines: Sequence[Lines], space: float) -> bool:
    """Whether a hairpin that does not close at ``tip`` may be cut there by the line's end.

    A diminuendo is cut at the end of its line, and the rest of a crescendo begins the next.
    """
    staves = [each.staff for each in lines]
    staff = min(staves, key=lambda each: max(each.top - y, y - each.bottom, 0.0))
    if crescendo:
        return tip <= staff.left + LINE_START * space
    return tip >= staff.right - LINE_END * space


def _as_an_accent(wedge: Wedge, space: float) -> bool:
    """Whether a wedge is as small as an accent: one that opens to the right is none, nor a sign."""
    length, opening = wedge.right - wedge.left, wedge.bottom - wedge.top
    return length <= ACCENT * space and opening <= ACCENT_OPEN * space


def _merged(found: list[Wedge], space: float) -> list[Wedge]:
    """The hairpins, each once: its lines' many pieces find it many times."""
    out: list[Wedge] = []
    for wedge in sorted(found, key=lambda each: (each.left, each.top)):
        for index, other in enumerate(out):
            overlap = min(other.right, wedge.right) - max(other.left, wedge.left)
            if (
                other.crescendo == wedge.crescendo
                and overlap > 0.5 * min(other.right - other.left, wedge.right - wedge.left)
                and abs(other.middle - wedge.middle) < space
            ):
                out[index] = Wedge(
                    min(other.left, wedge.left),
                    min(other.top, wedge.top),
                    max(other.right, wedge.right),
                    max(other.bottom, wedge.bottom),
                    wedge.crescendo,
                )
                break
        else:
            out.append(wedge)
    return out


def accents_among(
    wedges: list[Wedge], notes: list[tuple[float, float]], space: float
) -> dict[int, int]:
    """The wedges that are accents, by their numbers, each with the note it stands over or under.

    An accent is drawn as a diminuendo is, only short, narrow and centred on its note.

    Args:
        wedges: The wedges, from :func:`find_wedges`.
        notes: Where each note is, its middle, in the same pixels.
        space: The staff space.
    """
    accents = {}
    for number, wedge in enumerate(wedges):
        if wedge.crescendo or not _as_an_accent(wedge, space):
            continue
        middle = (wedge.left + wedge.right) / 2
        near = [
            (abs(y - wedge.middle), index)
            for index, (x, y) in enumerate(notes)
            if abs(x - middle) <= CENTRED * space
        ]
        if near:
            accents[number] = min(near)[1]
    return accents


def write_accents(notes: list[ElementTree.Element], musicxml: ElementTree.Element) -> None:
    """Write an accent on each note of a score, or on its chord's first, that has none."""
    write_articulation("accent", notes, musicxml, unless=("accent", "strong-accent"))


@dataclass(frozen=True, slots=True)
class Placed:
    """A hairpin at its notes.

    Attributes:
        start: The number of its first note.
        end: That of its last; None for one that begins at the last note of a page and goes on.
        crescendo: Whether it is one.
        above: Whether it stands over its staff.
        cut: Whether the end of the page cuts it.
        rest: Whether it may be the rest of one the page before ends with.
        under: How far its middle is under the top line of its staff, in staff spaces.
    """

    start: int
    end: int | None
    crescendo: bool
    above: bool
    cut: bool = False
    rest: bool = False
    under: float | None = None


def place_wedges(
    wedges: list[Wedge],
    systems: list[list[Staff]],
    notes: list[tuple[float, float]],
    whose: Whose | None = None,
) -> list[Placed]:
    """Each hairpin at its first and last notes.

    Args:
        wedges: The hairpins, from :func:`find_wedges`.
        systems: The page's staves, line by line, top to bottom.
        notes: Where each note or rest is, its middle, in the same pixels.
        whose: What tells the lines of music that what is in a box may belong to.

    A hairpin goes to the staff it stands nearest, the upper one when it stands between two, and
    begins at that staff's note nearest its start. It ends at the note just after it, where it
    stops; one the line's end cuts goes on at the next line's start, as a piece of its own or
    only to its first note. A hairpin whose staff has no note, or no note after its first, is
    left out.
    """
    staves = [staff for system in systems for staff in system]
    if not staves or not notes:
        return []
    space = median(staff.height for staff in staves) / 4
    on: dict[tuple[int, int], list[int]] = {}
    for index, (x, y) in enumerate(notes):
        on.setdefault(staff_beside(x, x, y, systems, below=1.0), []).append(index)
    for line in on.values():
        line.sort(key=lambda index: notes[index][0])
    placed = []
    for wedge in wedges:
        box = wedge.left, wedge.top, wedge.right, wedge.bottom
        placed.append((staff_of_mark(box, systems, whose), wedge))
    found = sorted(placed, key=lambda each: (each[0], each[1].left))
    joined: set[int] = set()
    out = []
    for number, (where, wedge) in enumerate(found):
        if number in joined or where not in on:
            continue
        start = min(on[where], key=lambda index: abs(notes[index][0] - wedge.left))
        end, cut = _end(number, start, found, systems, on, notes, joined, space)
        if end is not None or cut:
            staff = _staff(systems, where)
            above = wedge.middle < (staff.top + staff.bottom) / 2
            rest = where[0] == 0 and wedge.left <= notes[on[where][0]][0] + space
            under = (wedge.middle - staff.top) / space
            out.append(Placed(start, end, wedge.crescendo, above, cut, rest, under))
    return out


_Where = tuple[int, int]
"""A staff of a page: the number of its line, and its own on the line, from the top."""


def _end(
    number: int,
    start: int,
    found: list[tuple[_Where, Wedge]],
    systems: list[list[Staff]],
    on: dict[_Where, list[int]],
    notes: list[tuple[float, float]],
    joined: set[int],
    space: float,
) -> tuple[int | None, bool]:
    """The note the ``number``th hairpin found ends at, its first note being ``start``.

    It is the note just after the hairpin's end, where it stops. One the line's end cuts goes on
    at the next line's start: to the end of the piece drawn there, which is joined to it, or to
    the line's first note where none is. With it, whether the end of the page cuts it.
    """
    where, wedge = found[number]
    last, last_where, cut = wedge, where, False
    while last.right >= _staff(systems, last_where).right - LINE_END * space:
        following = (last_where[0] + 1, last_where[1])
        if following not in on:  # the page's last line: the hairpin ends at its last notes
            cut = last_where[0] == len(systems) - 1
            break
        piece = _first_on(found, following, joined)
        first_note = on[following][0]
        if piece is None or not _goes_on(found[piece][1], wedge, notes[first_note][0], space):
            return first_note, False
        joined.add(piece)
        last, last_where = found[piece][1], following
    after = [
        index
        for index in on[last_where]
        if last_where != where or notes[index][0] > notes[start][0]
    ]
    stop = last.right + 0.5 * space
    return min(after, key=lambda index: abs(notes[index][0] - stop), default=None), cut


def _staff(systems: Sequence[list[Staff]], where: _Where) -> Staff:
    return systems[where[0]][where[1]]


def staff_beside(
    left: float, right: float, y: float, systems: Sequence[list[Staff]], below: float
) -> tuple[int, int]:
    """The line and the staff on it that what spans ``left`` to ``right`` at ``y`` belongs to.

    It is the staff it stands nearest of those it runs along, or of all where it runs along
    none; what stands below a staff stands ``below`` times as near it, so what stands between
    two staves can go to the upper.
    """

    def distance(where: tuple[int, int]) -> float:
        staff = _staff(systems, where)
        return max(staff.top - y, (y - staff.bottom) * below, 0.0)

    every = [(line, number) for line, system in enumerate(systems) for number in range(len(system))]
    along = [
        where
        for where in every
        if _staff(systems, where).left <= right and left <= _staff(systems, where).right
    ]
    return min(along or every, key=distance)


def staff_of_mark(
    box: Box, systems: Sequence[list[Staff]], whose: Whose | None = None
) -> tuple[int, int]:
    """The line and the staff on it that a mark in a box between the staves belongs to.

    ``whose`` tells the lines of music that what is in a box may belong to.
    """
    left, top, right, bottom = box
    lines = whose(box) if whose else systems
    return staff_beside(left, right, (top + bottom) / 2, lines, below=0.8)


def _first_on(
    found: list[tuple[tuple[int, int], Wedge]], where: tuple[int, int], joined: set[int]
) -> int | None:
    """The first hairpin of a staff not yet joined to another, if it has one."""
    return next(
        (number for number, (at, _) in enumerate(found) if at == where and number not in joined),
        None,
    )


def _goes_on(piece: Wedge, wedge: Wedge, first_note: float, space: float) -> bool:
    """Whether a hairpin at a line's start goes on with one the line before ended on."""
    return piece.crescendo == wedge.crescendo and piece.left <= first_note + space


def write_wedges(
    placed: list[Placed], notes: Sequence[ElementTree.Element], musicxml: ElementTree.Element
) -> None:
    """Write each hairpin into a score: begun before its first note, stopped before its last.

    Both go on its first note's staff. A hairpin whose last note is on another staff is left out,
    as are all of them where the score has hairpins already: homr read them. One that goes on
    over the page is named for :func:`join_hairpins`.
    """
    if musicxml.find(".//wedge") is not None:
        return
    parents = {child: parent for parent in musicxml.iter() for child in parent}
    beginning = _beginning(musicxml)
    for each in placed:
        name = {"id": CUT_ID} if each.cut else {"id": REST_ID} if each.rest else {}
        start = notes[each.start]
        if each.end is not None:
            end = notes[each.end]
            if start.findtext("staff") != end.findtext("staff"):
                continue
            start, end = _in_one_voice(start, end, beginning)
            stop = ElementTree.Element("wedge", {"type": "stop", **name})
            write_direction(parents, end, stop, each.above)
        kind = "crescendo" if each.crescendo else "diminuendo"
        sign = ElementTree.Element("wedge", {"type": kind, **name})
        if each.under is not None:
            sign.set("default-y", f"{-10 * each.under:.1f}")
        write_direction(parents, start, sign, each.above)


def join_hairpins(pages: Sequence[ElementTree.Element]) -> bool:
    """Make one hairpin of the two pieces that the end of a page cuts it in; whether any was cut.

    One with no rest on the next page ends at the first note there, as one the end of a line cuts.
    """
    any_cut = False
    for page, following in zip_longest(pages, pages[1:]):
        later = [] if following is None else following.findall("part")
        for part, after in zip_longest(page.findall("part"), later):
            cut = [] if part is None else _named(part, CUT_ID)
            any_cut = any_cut or bool(cut)
            stopped = [
                direction.findtext("staff")
                for _measure, direction, wedge in cut
                if wedge.get("type") == "stop"
            ]
            for measure, direction, wedge in cut:
                if wedge.get("type") == "stop":
                    if after is not None:
                        measure.remove(direction)
                elif after is not None:
                    _go_on(direction, wedge, after)
                elif direction.findtext("staff") not in stopped:
                    measure.remove(direction)
    return any_cut


def _go_on(
    direction: ElementTree.Element, wedge: ElementTree.Element, after: ElementTree.Element
) -> None:
    """Have a hairpin cut by the end of a page go on in the next page's part of its staff."""
    staff = direction.findtext("staff")
    for measure, rest, other in _named(after, REST_ID):
        if (rest.findtext("staff"), other.get("type")) == (staff, wedge.get("type")):
            measure.remove(rest)
            return
    note = next((each for each in after.iter("note") if each.findtext("staff") == staff), None)
    if note is not None:
        parents = {child: parent for parent in after.iter() for child in parent}
        stop = ElementTree.Element("wedge", type="stop")
        write_direction(parents, note, stop, direction.get("placement") == "above")


_Named = list[tuple[ElementTree.Element, ElementTree.Element, ElementTree.Element]]


def _named(part: ElementTree.Element, name: str) -> _Named:
    """The wedges of a part of a name, each after its measure and its direction."""
    return [
        (measure, direction, wedge)
        for measure in part.iter("measure")
        for direction in measure.findall("direction")
        for wedge in direction.findall(f"direction-type/wedge[@id='{name}']")
    ]


_Beginning = dict[ElementTree.Element, list[ElementTree.Element]]
"""Each note or rest of a score, with those of its staff that begin when it does."""


def _beginning(musicxml: ElementTree.Element) -> _Beginning:
    together: _Beginning = {}
    for measure in musicxml.iter("measure"):
        at: dict[tuple[str | None, int], list[ElementTree.Element]] = {}
        for note, onset in onsets(measure):
            group = at.setdefault((note.findtext("staff"), onset), [])
            together[note] = group
            if note.find("chord") is None:
                group.append(note)
    return together


def _in_one_voice(
    start: ElementTree.Element, end: ElementTree.Element, beginning: _Beginning
) -> tuple[ElementTree.Element, ElementTree.Element]:
    """A hairpin's first and last notes, in one voice where a note there begins as one does.

    Two voices of a staff often begin a note together, one head for both, and a hairpin begun in
    one voice never ends in the other.
    """
    first, last = start.findtext("voice"), end.findtext("voice")
    if first != last:
        for note in beginning.get(start, []):
            if note.findtext("voice") == last:
                return note, end
        for note in beginning.get(end, []):
            if note.findtext("voice") == first:
                return start, note
    return start, end
