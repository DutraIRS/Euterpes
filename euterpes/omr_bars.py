"""The bar lines of a scanned page: where each stands and what kind it is.

homr finds where the bars begin and end, and reads a repeat's dots, but a double bar line, two
thin strokes, it mostly takes for a plain one: on five pages of Hanon it found one of five.
So the bar lines are read here as ink, :func:`find_bar_lines`: a stroke of ink down the page
that runs the height of a staff with nothing attached to it, no head, no beam, no flag, is a
bar line and no stem; strokes near one another are one sign; a stroke much wider than the
others is thick; dots beside a sign make it a repeat. Each sign found at the end of one of
homr's measures is then written into its MusicXML, :func:`write_bar_lines`, where homr wrote
none, so that a repeat homr read is kept.

The strokes also say where each bar line stands on the line, which a scan's layout wants.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from statistics import median
from typing import Any
from xml.etree import ElementTree

import cv2
import numpy

from euterpes.omr_lines import Lines, lines_of
from euterpes.omr_picture import grey_picture, ink_of, opened, runs_of
from euterpes.omr_words import Staff

TALL = 0.9
"""How much of a staff's height, at least, a stroke runs to be a bar line and no piece of a
note, a flag or a sign."""
REACH = 0.25
"""How far, in staff spaces, a stroke's run may stop short of a staff's top or bottom line
and still run the height of the staff. The stem of a white note in the top space begins further
from the line, and where the ring of its head is thin nothing else tells it."""
ASIDE = 0.5
"""How wide, in staff spaces, a bar line is at most that steps aside on its way down: on a coarse
picture of a page a little askew its lower part stands a pixel beside the upper one."""
PART = 0.25
"""How much of a staff's height each part of such a bar line is at least."""
ATTACHED = 0.5
"""Ink reaching further than this, in staff spaces, beside a stroke on one of its rows is a
head, a flag or a beam that hangs on it: the stroke is a stem. The thin stroke of a final
bar line touching its thick one reaches less."""
CLEAR = 0.2
"""So near, in staff spaces, is ink that hangs on what steps aside on its way down: the digits of a
time signature over each other look like such a bar line, but for their curves."""
CROSSING = 6.0
"""Ink wider than this, in staff spaces, on a stroke's row is a staff line crossing it."""
HUNG = 0.3
"""How tall, in staff spaces, what hangs on a stroke is at least: a head, a beam. A staff line
broken in the scan, or a slur crossing a bar line, is thinner."""
SPREAD, ON = 0.42, 0.15
"""In a coarse scan a broken staff line may be as thick as that: what is no thicker than the one,
in staff spaces, and no further from a line than the other is a piece of it."""
BEGINS = 2.0
"""How far from a line's left end what joins its staves there reaches at most, bracket and all."""
UNBROKEN = 0.9
"""How much of a bar line's height is inked at least, where the scan broke it."""
TOGETHER = 1.2
"""Strokes nearer than this, in staff spaces, make one sign: a double bar, a final bar."""
THICK = 0.4
"""A stroke at least so wide, in staff spaces, is thick. On a coarse picture a thin one may be two
pixels wide, a third of a space."""
FINAL = 3.5
"""How many times as wide as the page's usual bar line the strokes of a sign are together at least,
where one of them is thick. Two thin ones are twice as wide, and a thin and a thick one five times:
in a coarse scan no single stroke tells."""
DOT = 1.3
"""How far from a sign, in staff spaces, its repeat dots stand at most."""
DOT_SIZE = (0.25, 0.85)
"""How wide and how tall a repeat's dot is, in staff spaces: it fills most of its space."""
LEVEL = 0.3
"""How far apart, in staff spaces, the strokes of one sign begin, and end, at most: the stem of a
white note right after a bar line may run a staff's height too, but not from its top line."""
WIDEST = 1.2
"""A stroke wider than this, in staff spaces, is no bar line but a filled shape. A final bar line's
two are one so wide where the picture is coarse."""

_STYLES = {
    "||": ("light-light", None),
    "|.": ("light-heavy", None),
    ":|.": ("light-heavy", "backward"),
    ":..:": ("heavy-heavy", "backward"),
    ".|:": ("heavy-light", "forward"),
}
"""What MusicXML says for a bar line's kind, in LilyPond's spelling: its style and its repeat."""


@dataclass(frozen=True, slots=True)
class BarLine:
    """A bar line found on a page, in its pixels, as LilyPond spells its kind.

    ``kind`` is ``|``, ``||``, ``|.``, ``:|.``, ``.|:``, ``:|.|:`` or ``:..:``.
    """

    left: float
    top: float
    right: float
    bottom: float
    kind: str

    @property
    def x(self) -> float:
        """Across the page, where the sign stands."""
        return (self.left + self.right) / 2


@dataclass(frozen=True, slots=True)
class _Stroke:
    """One stroke of ink down a page, in the pixels of the page.

    ``aside`` is how far its one half stands beside the other.
    """

    left: int
    right: int
    top: int
    bottom: int
    aside: int = 0

    @property
    def width(self) -> int:
        return self.right - self.left + 1 - self.aside


def find_bar_lines(page: Any, lines: list[list[Staff]], space: float) -> list[list[BarLine]]:
    """The bar lines of a page, line by line, left to right.

    Args:
        page: The page as a grey or colour picture.
        lines: The page's lines of music, top first, each its staves, in the picture's pixels.
        space: The distance between two lines of a staff, in pixels.
    """
    grey = grey_picture(page)
    ink = ink_of(grey)
    inked = ink > 0
    drawn = [lines_of(inked, line, space) for line in lines]
    strokes = [_strokes(inked, line, space) if line else [] for line in drawn]
    signs = [
        [
            (_as_tall(group, staves, space), staves)
            for group in _together(_without_stems(inked, found, line, space), space)
            for staves in [_there(line, group[0].left)]
        ]
        for found, line in zip(strokes, drawn, strict=True)
    ]
    thin = [sign[0].width for line in signs for sign, _staves in line if len(sign) == 1]
    usual = median(thin) if thin else math.inf
    return [[_sign(inked, *sign, usual, space) for sign in line] for line in signs]


def _there(line: Sequence[Lines], x: float) -> list[Staff]:
    """The staves of a line of music as high as they are at ``x``: on many a scan they slope."""
    return [replace(own.staff, top=own.height(x, -4), bottom=own.height(x, 4)) for own in line]


def _strokes(ink: Any, line: list[Lines], space: float) -> list[_Stroke]:
    """The strokes down the page on a line of music a staff tall, with nothing attached."""
    boxes = [own.staff for own in line]
    top = max(0, int(min(staff.top for staff in boxes) - space))
    bottom = min(ink.shape[0], int(max(staff.bottom for staff in boxes) + space) + 1)
    left = max(0, int(min(staff.left for staff in boxes) - space))
    right = min(ink.shape[1], int(max(staff.right for staff in boxes) + 2 * space) + 1)
    region = ink[top:bottom, left:right]
    # homr sees a line a little off here and there: a staff is no taller than its four spaces.
    height = max(3, int(TALL * min(4 * space, *(staff.height for staff in boxes))))
    whole, parts = (
        opened(region.astype(numpy.uint8), numpy.ones((rows, 1), numpy.uint8))
        for rows in (height, round(PART / TALL * height))
    )
    found: dict[_Stroke, list[Staff]] = {}
    for pieces, widest in ((whole, WIDEST * space), (parts, ASIDE * space)):
        for first, last in runs_of(pieces.any(axis=0)):
            is_new = all(each.right < first + left or each.left > last + left for each in found)
            if not is_new or last - first + 1 > widest:
                continue
            staves = _there(line, left + (first + last) / 2)
            inked = pieces[:, first : last + 1].sum(axis=1)
            rows = [
                (a + top, b + top)
                for a, b in runs_of(inked)
                if b - a + 1 < bottom - top  # what goes on over and under is the scan's dark edge
                and _spans_a_staff(a + top, b + top, staves, space)
            ]
            if rows:
                wide = last - first + 1
                aside = wide - int(numpy.percentile(inked[inked > 0], 25)) if pieces is parts else 0
                found[_Stroke(first + left, last + left, rows[0][0], rows[-1][1], aside)] = staves
    strokes = sorted(found, key=lambda each: each.left)
    return [each for each in strokes if not _attached(ink, each, strokes, found[each], space)]


def _spans_a_staff(top: int, bottom: int, line: list[Staff], space: float) -> bool:
    """Whether a run of ink from ``top`` to ``bottom`` runs the height of one of the staves."""
    reach = REACH * space
    return any(top <= staff.top + reach and bottom >= staff.bottom - reach for staff in line)


def _attached(
    ink: Any, stroke: _Stroke, strokes: Sequence[_Stroke], staves: Sequence[Staff], space: float
) -> bool:
    """Whether something hangs on a stroke.

    On some rows of it, the ink beside it reaches further than a speck between it and the next
    stroke, and less far than a staff line crossing it: a head, a flag, a beam. None of the
    ``strokes`` hangs on another.
    """
    reach = (CLEAR if stroke.aside else ATTACHED) * space
    rows = ink[stroke.top : stroke.bottom + 1]
    others = numpy.ones(rows.shape[1], bool)
    for each in strokes:
        if 0 < max(each.left - stroke.right, stroke.left - each.right) <= ATTACHED * space:
            others[each.left : each.right + 1] = False  # what crosses them goes on behind
    left = _reach(rows[:, : stroke.left][:, others[: stroke.left]][:, ::-1])  # the nearest first
    right = _reach(rows[:, stroke.right + 1 :][:, others[stroke.right + 1 :]])
    width = left + right + stroke.width
    beside = numpy.maximum(left, right)
    hung = (beside >= reach) & (width < CROSSING * space)
    return any(
        last - first + 1 >= HUNG * space
        and not _is_a_line(first + stroke.top, last + stroke.top, staves)
        for first, last in runs_of(hung)
    )


def _is_a_line(first: int, last: int, staves: Sequence[Staff]) -> bool:
    """Whether the ink from one row to another is no more than a piece of a staff's line."""
    return any(
        last - first + 1 <= SPREAD * staff.height / 4
        and any(
            abs((first + last) / 2 - staff.top - down * staff.height / 4) <= ON * staff.height / 4
            for down in range(5)
        )
        for staff in staves
    )


def _reach(rows: Any) -> Any:
    """How many columns are inked at the start of each row."""
    blank = numpy.pad(~rows, ((0, 0), (0, 1)), constant_values=True)
    return blank.argmax(axis=1)


def _together(strokes: list[_Stroke], space: float) -> list[list[_Stroke]]:
    """The strokes in groups that make one sign each: those nearer each other than a note."""
    groups: list[list[_Stroke]] = []
    for stroke in strokes:
        if groups and stroke.left - groups[-1][-1].right <= TOGETHER * space:
            groups[-1].append(stroke)
        else:
            groups.append([stroke])
    return groups


def _without_stems(
    ink: Any, strokes: list[_Stroke], line: list[Lines], space: float
) -> list[_Stroke]:
    """The strokes that run from the first staff to the last, where bar lines there do so.

    One that does not is a stem then. Two tell, as a system's bar lines are drawn alike; what
    joins the staves at the left does not, since a voice's bar lines are not the piano's under
    it. One that the scan broke runs on after the gap.
    """
    if len(line) < 2:
        return strokes
    reach = REACH * space
    whole = []
    for each in strokes:
        staves = _there(line, each.left)
        first, last = round(staves[0].top), round(staves[-1].bottom)
        if each.top <= staves[0].top + reach and each.bottom >= staves[-1].bottom - reach:
            whole.append(each)
        elif ink[first:last, each.left : each.right + 1].any(axis=1).mean() >= UNBROKEN:
            whole.append(replace(each, top=min(each.top, first), bottom=max(each.bottom, last)))
    begins = min(own.staff.left for own in line) + BEGINS * space
    return whole if sum(each.left > begins for each in whole) > 1 else strokes


def _as_tall(group: list[_Stroke], line: list[Staff], space: float) -> list[_Stroke]:
    """The strokes of a group as tall as the one that fits the staves best: the rest are stems."""

    def off(stroke: _Stroke) -> float:
        return min(abs(stroke.top - staff.top) for staff in line) + min(
            abs(stroke.bottom - staff.bottom) for staff in line
        )

    best = min(group, key=off)
    near = LEVEL * space
    return [
        each
        for each in group
        if abs(each.top - best.top) <= near and abs(each.bottom - best.bottom) <= near
    ]


def _sign(
    ink: Any, strokes: list[_Stroke], line: list[Staff], usual: float, space: float
) -> BarLine:
    """What a group of strokes is, with the dots beside it, by how wide a line ``usual``ly is."""
    left, right = strokes[0].left, strokes[-1].right
    top, bottom = min(stroke.top for stroke in strokes), max(stroke.bottom for stroke in strokes)
    widths = [stroke.width for stroke in strokes]
    is_thick = max(widths) >= THICK * space or sum(widths) >= FINAL * usual
    staves = [staff for staff in line if _spans_a_staff(top, bottom, [staff], space)]
    dots_left = _dots(ink, left - DOT * space, left, staves, space)
    dots_right = _dots(ink, right + 1, right + 1 + DOT * space, staves, space)
    if dots_left and dots_right:
        kind = ":|.|:" if len(strokes) == 3 else ":..:"  # both sides of the sign are alike
    elif dots_left:
        kind = ":|."
    elif dots_right:
        kind = ".|:"
    elif len(strokes) == 1:
        kind = "|." if widths[0] >= THICK * space else "|"
    else:
        kind = "|." if is_thick else "||"
    return BarLine(float(left), float(top), float(right + 1), float(bottom + 1), kind)


def _dots(ink: Any, left: float, right: float, staves: list[Staff], space: float) -> bool:
    """Whether a repeat's two dots stand between ``left`` and ``right`` on one of the staves.

    They stand in its second and third spaces, each a piece of ink of its own the size of a dot.
    """
    for staff in staves:
        x0, x1 = int(left - 1.5 * space), int(right + 1.5 * space)
        y0, y1 = int(staff.top - space), int(staff.bottom + space)
        if y0 < 0 or y1 > ink.shape[0]:
            continue
        x0 = max(x0, 0)
        crop = ink[y0:y1, x0:x1].astype(numpy.uint8)
        crop[crop.mean(axis=1) >= 0.7] = 0  # the staff lines, which a dot may touch
        _count, _labels, stats, _centroids = cv2.connectedComponentsWithStats(crop, connectivity=8)
        middles = (staff.top + 1.5 * space - y0, staff.top + 2.5 * space - y0)
        if all(
            any(_is_dot(box, left - x0, right - x0, middle, space) for box in stats[1:])
            for middle in middles
        ):
            return True
    return False


def _is_dot(box: Any, left: float, right: float, middle: float, space: float) -> bool:
    """Whether a piece of ink is a dot between two columns, at the middle of a staff's space."""
    x, y, width, height, area = (float(value) for value in box)
    return (
        DOT_SIZE[0] * space <= width <= DOT_SIZE[1] * space
        and DOT_SIZE[0] * space <= height <= DOT_SIZE[1] * space
        and 0.6 <= width / height <= 1.6  # round, no piece of a stem
        and area >= 0.5 * width * height  # filled: a round dot covers four fifths of its box
        and left <= x
        and x + width <= right
        and abs(y + height / 2 - middle) <= 0.4 * space
    )


def place_bar_lines(
    signs: list[list[BarLine]], lines: list[list[Staff]], measures: list[list[tuple[float, float]]]
) -> list[tuple[int, str]]:
    """Which sign ends each measure: the one standing between its notes and the next's.

    Args:
        signs: The page's bar lines, line by line, as :func:`find_bar_lines` gives them.
        lines: The page's lines of music, the same, each its staves.
        measures: Where each of homr's measures' notes are, in the same pixels, in the order
            of the measures.

    Returns:
        The measures that end at a sign other than a plain bar line, each with the sign's kind;
        -1 where one stands before the page's first.
    """
    tops = [min(staff.top for staff in line) for line in lines]
    bottoms = [max(staff.bottom for staff in line) for line in lines]
    edges = [(bottom + top) / 2 for bottom, top in zip(bottoms[:-1], tops[1:], strict=True)]
    at = [sum(1 for edge in edges if notes[0][1] >= edge) if notes else None for notes in measures]
    placed: list[tuple[int, str]] = []
    before = None  # the line of the last measure whose notes were seen
    for index, notes in enumerate(measures):
        line = at[index]
        if line is None or not notes:
            continue
        if line != before:
            before = line
            _begin_a_line(placed, index, signs[line], min(x for x, _y in notes))
        space = max(staff.height for staff in lines[line]) / 4
        start = max(x for x, _y in notes) + 0.5 * space
        following = index + 1 < len(measures) and at[index + 1] == line and measures[index + 1]
        if following:
            end = min(x for x, _y in measures[index + 1]) - 0.5 * space
        else:
            end = max(staff.right for staff in lines[line]) + 2 * space
        between = [sign for sign in signs[line] if start < sign.x < end]
        if between and between[0].kind != "|":
            placed.append((index, between[0].kind))
    return placed


def _begin_a_line(
    placed: list[tuple[int, str]], index: int, signs: list[BarLine], first: float
) -> None:
    """Place the repeat that begins after a line's clef and key, before its first note.

    Where one ended at the end of the line before, the two are one sign, broken by the line's end.
    LilyPond draws it with two thick strokes where nobody asks for another.
    """
    if not any(sign.kind == ".|:" and sign.x < first for sign in signs):
        return
    if placed and placed[-1] == (index - 1, ":|."):
        placed[-1] = index - 1, ":..:"
    else:
        placed.append((index - 1, ".|:"))


def write_bar_lines(
    placed: list[tuple[ElementTree.Element | None, str, ElementTree.Element | None]],
) -> None:
    """Write the kind of bar line each measure ends at into homr's MusicXML measures.

    Each measure is given with the one that follows it, if one does; None is one of the page
    before. A measure that homr gave a repeat keeps it. A repeat that begins after the bar line
    is written at the start of the measure that follows.
    """
    for measure, kind, following in placed:
        end = {":|.|:": ":|.", ".|:": "|"}.get(kind, kind)
        if measure is not None and end in _STYLES:
            _end_at(measure, _barline("right", *_STYLES[end]))
        if following is None or kind not in (".|:", ":|.|:", ":..:"):
            continue
        if following.find("barline[@location='left']") is None:
            following.insert(0, _barline("left", *_STYLES[".|:"]))


def beginning_at_the_left(build: Callable[[Any, Any], None]) -> Callable[[Any, Any], None]:
    """The writer of repeats in homr, ``build``, with a repeat's start at the left of its measure.

    homr has it at the right. There it is none, and the end of the repeat is not written.
    """

    def built(symbol: Any, barline: Any) -> None:
        if symbol.rhythm == "repeatStart":
            barline.set("location", "left")
        build(symbol, barline)

    return built


def _end_at(measure: ElementTree.Element, sign: ElementTree.Element) -> None:
    """End a measure at a sign, unless homr ended it at a repeat.

    That repeat is as thick as the sign on the page.
    """
    own = measure.find("barline[@location='right']")
    if own is not None and own.find("repeat") is not None:
        if sign.find("repeat") is not None:
            for style in own.findall("bar-style"):
                own.remove(style)
            own.insert(0, sign[0])
        return
    if own is not None:
        measure.remove(own)
        for held in own.findall("fermata"):
            sign.insert(1, held)
    measure.append(sign)


def _barline(location: str, style: str, repeat: str | None) -> ElementTree.Element:
    """A MusicXML bar line of a style, with a repeat's direction if it is one."""
    element = ElementTree.Element("barline", location=location)
    ElementTree.SubElement(element, "bar-style").text = style
    if repeat:
        ElementTree.SubElement(element, "repeat", direction=repeat)
    return element
