"""The hairpins of a scanned page: the wedges drawn for a crescendo or a diminuendo.

homr reads the notes, dynamics and signs of a picture, not its hairpins: two thin lines that
meet at one end and open at the other, under or over a staff or between a piano's two. This
module finds them on the page homr read, takes each from the note it begins at to the note it
ends at, and writes them into the MusicXML homr made, where the importer already looks for them.

It knows nothing of homr: it is given the page, its staves and where homr saw each note.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import median
from typing import Any
from xml.etree import ElementTree

from euterpes.omr_beams import run_through
from euterpes.omr_words import Staff, notations_of, onsets, write_direction

# Lengths are in staff spaces: the distance between two lines of a staff.
SHORTEST = 2.0
"""How long each line of a hairpin is, at least."""
FLATTEST, STEEPEST = 0.012, 0.4
"""How steeply a hairpin's line slopes against the staff lines, at least and at most: flatter
is a staff line, a ledger line or a lyric's line; steeper a stem, a beam or a slur's end."""
CLEAR = 0.3
"""How far from a staff a line's middle stands, at least, not to be one of its lines."""
OVERLAP = 0.7
"""How much of the shorter of a hairpin's two lines runs beside the other, at least."""
CLOSED = 0.45
"""How far apart a hairpin's lines are where they meet, at most."""
ACCENT = 2.7
"""How long an accent is at most: old prints draw it over two spaces long."""
ACCENT_OPEN = 1.3
"""How far an accent opens at most: a hairpin as short as an accent opens wider."""
CENTRED = 0.8
"""How far from the middle of its note, across, an accent's stands at most."""
OPEN = (0.5, 2.6)
"""How far apart a hairpin's lines are at its open end, at least and at most."""
MIRRORED = 0.45
"""How nearly a hairpin's lines mirror each other: by how much their slopes may differ in
size, as a share of the steeper one's."""
THIN = 0.4
"""How thick a hairpin's lines are at most: a slur leaving a beam makes a wedge with its edge."""
CUT = 1.5
"""How wide a gap a line may have and still be one: where a barline or a stem crosses it."""
ALONG = 0.15
"""How far off a line its other piece may stand and still be joined to it."""
LINE_END = 1.5
"""How near the end of its staff a hairpin reaches when the line's end cuts it."""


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

    grey = page if page.ndim == 2 else cv2.cvtColor(page, cv2.COLOR_BGR2GRAY)
    found = cv2.createLineSegmentDetector().detect(grey)[0]
    lines = [] if found is None else [tuple(map(float, line)) for line in found.reshape(-1, 4)]
    ink = cv2.threshold(grey, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1] > 0
    return [each for each in wedges_among(lines, staves, space) if _thin(each, ink, space)]


def _thin(wedge: Wedge, ink: Any, space: float) -> bool:
    """Whether both lines of a wedge are thin along most of their length."""
    for edge in (wedge.top, wedge.bottom):
        thick = []
        for part in range(1, 10):
            open_to = part / 10 if wedge.crescendo else 1 - part / 10  # 0 where the lines meet
            row = wedge.middle + (edge - wedge.middle) * open_to
            column = ink[:, round(wedge.left + (wedge.right - wedge.left) * part / 10)]
            run = run_through(column, int(row - 0.3 * space), math.ceil(row + 0.3 * space))
            if run is not None:
                thick.append(run[1] - run[0])
        if thick and median(thick) > THIN * space:
            return False
    return True


def wedges_among(lines: list[tuple[float, ...]], staves: list[Staff], space: float) -> list[Wedge]:
    """The hairpins among the straight lines found on a page, each ``(x0, y0, x1, y1)``.

    A hairpin is two lines clear of the staves, sloping about as much against the staff lines one
    way as the other, one over the other along most of their length, that meet at one end and
    stand half a space to two and a half apart at the other. The lines of a page photographed
    askew slope with its staves: they are measured against them. A line a barline or a stem cut
    in two is joined again first.
    """
    if not staves or space <= 0:
        return []
    strokes = [_rightwards(*line) for line in lines if abs(line[2] - line[0]) >= 1]
    upright = [
        ((x0 + x1) / 2, min(y0, y1), max(y0, y1))
        for x0, y0, x1, y1 in lines
        if abs(y1 - y0) >= space and abs(x1 - x0) <= 0.2 * abs(y1 - y0)
    ]
    skew = _skew(strokes, staves, space)
    sloping = [
        stroke
        for stroke in strokes
        if FLATTEST <= abs(stroke.slope - skew) <= STEEPEST and _clear(stroke, staves, space)
    ]
    joined = _joined(sloping, upright, space)
    long = [stroke for stroke in joined if stroke.length >= SHORTEST * space]
    found = [
        wedge
        for upper in long
        for lower in long
        if upper is not lower and (wedge := _wedge(upper, lower, skew, space)) is not None
    ]
    return _merged(found, space)


def _rightwards(x0: float, y0: float, x1: float, y1: float) -> _Stroke:
    return _Stroke(x0, y0, x1, y1) if x0 <= x1 else _Stroke(x1, y1, x0, y0)


def _skew(strokes: list[_Stroke], staves: list[Staff], space: float) -> float:
    """How much the page's staff lines slope: a photograph is seldom square."""
    along = [
        stroke.slope
        for stroke in strokes
        if stroke.length >= 6 * space
        and abs(stroke.slope) < 0.1
        and any(
            staff.left <= (stroke.x0 + stroke.x1) / 2 <= staff.right
            and staff.top <= (stroke.y0 + stroke.y1) / 2 <= staff.bottom
            for staff in staves
        )
    ]
    return median(along) if along else 0.0


def _clear(stroke: _Stroke, staves: list[Staff], space: float) -> bool:
    """Whether a line stands clear of every staff: not one of its lines, nor drawn across it."""
    x, y = (stroke.x0 + stroke.x1) / 2, (stroke.y0 + stroke.y1) / 2
    return not any(
        staff.left <= x <= staff.right
        and staff.top - CLEAR * space <= y <= staff.bottom + CLEAR * space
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


def _wedge(upper: _Stroke, lower: _Stroke, skew: float, space: float) -> Wedge | None:
    """The hairpin two lines draw, ``upper`` over ``lower``; ``None`` if they draw none."""
    rise, fall = upper.slope - skew, lower.slope - skew
    if not (rise < 0 < fall or fall < 0 < rise):
        return None
    left, right = max(upper.x0, lower.x0), min(upper.x1, lower.x1)
    if right - left < OVERLAP * min(upper.x1 - upper.x0, lower.x1 - lower.x0):
        return None
    at_left, at_right = lower.y(left) - upper.y(left), lower.y(right) - upper.y(right)
    narrow, wide = sorted((at_left, at_right))
    if not -0.2 * space <= narrow <= CLOSED * space or not OPEN[0] <= wide / space <= OPEN[1]:
        return None
    if abs(rise + fall) > MIRRORED * max(abs(rise), abs(fall)):
        return None
    ys = (upper.y(left), upper.y(right), lower.y(left), lower.y(right))
    return Wedge(left, min(ys), right, max(ys), at_left < at_right)  # where both lines run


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
        if wedge.crescendo or wedge.right - wedge.left > ACCENT * space:
            continue
        if wedge.bottom - wedge.top > ACCENT_OPEN * space:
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
    chords: dict[ElementTree.Element, list[ElementTree.Element]] = {}
    for measure in musicxml.iter("measure"):
        chord: list[ElementTree.Element] = []
        for note in measure.findall("note"):
            chord = [*chord, note] if note.find("chord") is not None else [note]
            chords.update((each, chord) for each in chord)
    for note in notes:
        chord = chords.get(note, [note])
        kinds = ("accent", "strong-accent")
        if any(n.find(f"notations/articulations/{k}") is not None for n in chord for k in kinds):
            continue
        notations = notations_of(chord[0])
        articulations = notations.find("articulations")
        if articulations is None:
            articulations = ElementTree.SubElement(notations, "articulations")
        ElementTree.SubElement(articulations, "accent")


def place_wedges(
    wedges: list[Wedge], systems: list[list[Staff]], notes: list[tuple[float, float]]
) -> list[tuple[int, int, bool, bool]]:
    """Each hairpin's first and last notes, whether it is a crescendo, whether it stands above.

    Args:
        wedges: The hairpins, from :func:`find_wedges`.
        systems: The page's staves, line by line, top to bottom.
        notes: Where each note or rest is, its middle, in the same pixels.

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
        on.setdefault(_staff_at(x, x, y, systems, below=1.0), []).append(index)
    for line in on.values():
        line.sort(key=lambda index: notes[index][0])
    found = sorted(
        (
            (_staff_at(wedge.left, wedge.right, wedge.middle, systems, below=0.8), wedge)
            for wedge in wedges
        ),
        key=lambda each: (each[0], each[1].left),
    )
    joined: set[int] = set()
    out = []
    for number, (where, wedge) in enumerate(found):
        if number in joined or where not in on:
            continue
        start = min(on[where], key=lambda index: abs(notes[index][0] - wedge.left))
        end = _end(number, start, found, systems, on, notes, joined, space)
        if end is not None:
            staff = _staff(systems, where)
            out.append((start, end, wedge.crescendo, wedge.middle < (staff.top + staff.bottom) / 2))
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
) -> int | None:
    """The note the ``number``th hairpin found ends at, its first note being ``start``.

    It is the note just after the hairpin's end, where it stops. One the line's end cuts goes on
    at the next line's start: to the end of the piece drawn there, which is joined to it, or to
    the line's first note where none is.
    """
    where, wedge = found[number]
    last, last_where = wedge, where
    while last.right >= _staff(systems, last_where).right - LINE_END * space:
        following = (last_where[0] + 1, last_where[1])
        if following not in on:  # the page's last line: the hairpin ends at its last notes
            break
        piece = _first_on(found, following, joined)
        first_note = on[following][0]
        if piece is None or not _goes_on(found[piece][1], wedge, notes[first_note][0], space):
            return first_note
        joined.add(piece)
        last, last_where = found[piece][1], following
    after = [
        index
        for index in on[last_where]
        if last_where != where or notes[index][0] > notes[start][0]
    ]
    stop = last.right + 0.5 * space
    return min(after, key=lambda index: abs(notes[index][0] - stop), default=None)


def _staff(systems: list[list[Staff]], where: _Where) -> Staff:
    return systems[where[0]][where[1]]


def _staff_at(
    left: float, right: float, y: float, systems: list[list[Staff]], below: float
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
    placed: list[tuple[ElementTree.Element, ElementTree.Element, bool, bool]],
    musicxml: ElementTree.Element,
) -> None:
    """Write each hairpin into a score: begun before its first note, stopped before its last.

    Both go on its first note's staff. A hairpin whose last note is on another staff is left out,
    as are all of them where the score has hairpins already: homr read them.
    """
    if musicxml.find(".//wedge") is not None:
        return
    parents = {child: parent for parent in musicxml.iter() for child in parent}
    beginning = _beginning(musicxml)
    for start, end, crescendo, above in placed:
        if start.findtext("staff") != end.findtext("staff"):
            continue
        start, end = _in_one_voice(start, end, beginning)
        kind = "crescendo" if crescendo else "diminuendo"
        write_direction(parents, start, ElementTree.Element("wedge", type=kind), above)
        write_direction(parents, end, ElementTree.Element("wedge", type="stop"), above)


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
