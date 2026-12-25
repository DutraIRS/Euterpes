"""The endings of a repeat on a scanned page: the brackets over the music with ``1.`` and ``2.``.

homr reads few of them, and takes other lines over the music for some. A bracket is a thin level
line over the top staff of a line of music. It begins over a bar line, with an upright that turns
down to the music, and its number stands under that corner. The first ends at the sign that ends
the repeat and the next begins there. Where a line of the page cuts a bracket in two, it goes on
over the next with neither corner nor number.

So they are looked for on the page, :func:`find_endings`, and those found take the place of what
homr wrote, :func:`write_endings`.
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from typing import Any
from xml.etree import ElementTree

from euterpes.core.repeats import volta_label, volta_numbers
from euterpes.omr_bars import BarLine
from euterpes.omr_beams import run_through
from euterpes.omr_made_up import without
from euterpes.omr_picture import ink_of, opened
from euterpes.omr_words import Line, Staff

# Lengths are in staff spaces: the distance between two lines of a staff.
LEAST = 3.0
"""How long a bracket is at least."""
RUN = 1.5
"""How long a piece of its line is, at least: letters and heads have no level edge so long."""
THIN = 0.3
"""How thick its line is at most: a beam is thicker."""
LEVEL = 0.025
"""How steeply its line slopes at most, as a page a little askew does: a triplet's bracket follows
its notes."""
WORN = 0.6
"""How wide a gap may be in its line, where the print is worn or a stem crosses it."""
HOOK = (0.6, 5.0)
"""How long the upright at its end is, at least and at most."""
HIGH = 14.0
"""How far over its staff it stands at most."""
CLEAR = 0.5
"""How far over its staff it stands at least."""
AT = 1.2
"""How far from its bar line it begins or ends at most."""
BEGINS = 12.0
"""How far from the beginning of a staff its first note stands at most: a bracket over the whole
line begins there, after the clef and what is by it."""
UNDER = 3.0
"""How far under the line, and from its corner, the number begins at most."""
NUMBER = re.compile(r"[1-9][.,]?(?:\s*[-–—,.]\s*[1-9][.,]?)*")


@dataclass(frozen=True, slots=True)
class Ending:
    """An ending's bracket over one line of music, in the page's pixels.

    Attributes:
        line: Which of the page's lines of music it stands over, from 0.
        left: Its left end.
        right: Its right end.
        label: Its number as printed, such as ``1.``; empty for one that goes on from the line of
            music before.
        closed: Whether an upright ends it at the right.
    """

    line: int
    left: float
    right: float
    label: str
    closed: bool


@dataclass(frozen=True, slots=True)
class _Bracket:
    """A thin level line over a staff, and at which of its ends an upright turns down."""

    left: float
    right: float
    y: float
    opened: bool
    closed: bool


def find_endings(
    page: Any,
    lines: Sequence[Sequence[Staff]],
    bars: Sequence[Sequence[BarLine]],
    words: Sequence[Line],
    space: float,
) -> list[Ending]:
    """The endings on a page, from the top and the left.

    Args:
        page: The page's picture, in grey.
        lines: Its lines of music, each its staves, top first.
        bars: The bar lines of each.
        words: The words read on it.
        space: The staff space.
    """
    ink = ink_of(page)
    found: list[Ending] = []
    over = 0.0
    for index, (line, signs) in enumerate(zip(lines, bars, strict=False)):
        brackets = list(_brackets(ink, line[0], over, space))
        cut = bool(found) and _runs_off(found[-1], lines[index - 1][0], index - 1, space)
        found += _endings(index, line[0], signs, brackets, words, space, cut)
        over = max(staff.bottom for staff in line) + CLEAR * space
    return _numbered(_of_repeats(found, lines, bars, space), lines, space)


def _runs_off(ending: Ending, staff: Staff, line: int, space: float) -> bool:
    """Whether an ending goes on past the end of its line of music."""
    return ending.line == line and not ending.closed and ending.right > staff.right - AT * space


def _endings(
    line: int,
    staff: Staff,
    signs: Sequence[BarLine],
    brackets: Sequence[_Bracket],
    words: Sequence[Line],
    space: float,
    cut: bool,
) -> list[Ending]:
    """Which brackets over a line of music are endings.

    One begins over a bar line, or before the first note. ``cut`` says that one goes on from the
    line of music before.
    """
    found: list[Ending] = []
    for bracket in brackets:
        first = bracket.left < staff.left + BEGINS * space
        if not bracket.opened:
            if cut and first and not found:
                found.append(Ending(line, bracket.left, bracket.right, "", bracket.closed))
            continue
        if not first and not any(abs(sign.x - bracket.left) <= AT * space for sign in signs):
            continue
        label = _number(words, bracket, space) or "?"
        found.append(Ending(line, bracket.left, bracket.right, label, bracket.closed))
    return found


def _of_repeats(
    endings: Sequence[Ending],
    lines: Sequence[Sequence[Staff]],
    bars: Sequence[Sequence[BarLine]],
    space: float,
) -> list[Ending]:
    """The endings that stand where music is repeated, and those that follow on one another there.

    Other lines over the music begin at a bar line too. The repeat may be on the page before, over
    a page's first bars, or on the next, where one runs off the page's last line: then its number
    has to be read.
    """
    rows: list[list[Ending]] = []
    for ending in endings:
        before = rows[-1][-1] if rows else None
        if before and _follows(before, ending, lines, space):
            rows[-1].append(ending)
        else:
            rows.append([ending])
    kept = []
    for row in rows:
        ends = [(each.line, x) for each in row for x in (each.left, each.right)]
        repeats = any(
            sign.kind.startswith(":") and abs(sign.x - x) <= AT * space
            for line, x in ends
            for sign in bars[line]
        )
        first, last = row[0], row[-1]
        begun = first.line == 0 and first.left < lines[0][0].left + BEGINS * space
        begun = begun and max(volta_numbers(first.label), default=1) > 1
        goes_on = bool(volta_numbers(last.label)) and last.line == len(lines) - 1
        goes_on = goes_on and _runs_off(last, lines[-1][0], last.line, space)
        if repeats or begun or goes_on:
            kept += row
    return kept


def _follows(
    before: Ending, ending: Ending, lines: Sequence[Sequence[Staff]], space: float
) -> bool:
    """Whether an ending begins where another ends, on its line of music or the next."""
    if before.line == ending.line:
        return abs(before.right - ending.left) <= AT * space
    staves = lines[before.line][0], lines[ending.line][0]
    return (
        ending.line == before.line + 1
        and before.right > staves[0].right - AT * space
        and ending.left < staves[1].left + BEGINS * space
    )


def _number(words: Sequence[Line], bracket: _Bracket, space: float) -> str:
    """The number printed under a bracket's corner; empty where none was read."""
    near = [
        word
        for word in words
        if -0.3 * space < word.left - bracket.left < UNDER * space
        and -0.3 * space < word.top - bracket.y < UNDER * space
        and NUMBER.fullmatch(word.text.strip())
    ]
    return min(near, key=lambda word: word.top).text.strip().replace("-", "–") if near else ""


def without_numbers(
    digits: Sequence[Line],
    words: Sequence[Line],
    endings: Sequence[Ending],
    lines: Sequence[Sequence[Staff]],
) -> list[Line]:
    """The digits read on a page but for the numbers of its endings, which are no fingerings.

    The number is the highest by its bracket's corner, read as a word or as a digit: a finger
    over the first note stands under it.
    """
    numbers = set()
    for ending in endings:
        staff = lines[ending.line][0]
        space = staff.height / 4
        near = [
            (word.top, word.left)
            for word in (*words, *digits)
            if -0.3 * space < word.left - ending.left < UNDER * space
            and staff.top - HIGH * space < word.top < staff.top
            and NUMBER.fullmatch(word.text.strip())
        ]
        if ending.label and near:
            numbers.add(min(near))
    return [digit for digit in digits if (digit.top, digit.left) not in numbers]


def _numbered(
    endings: Sequence[Ending], lines: Sequence[Sequence[Staff]], space: float
) -> list[Ending]:
    """The endings, those whose number was not read numbered by the ones beside them."""
    numbered: list[Ending] = []
    for at, ending in enumerate(endings):
        label, before = ending.label, numbered[-1] if numbered else None
        if label == "?":
            taken = [0]
            if before and _follows(before, ending, lines, space):
                taken = next(volta_numbers(each.label) for each in numbered[::-1] if each.label)
            behind = endings[at + 1] if at + 1 < len(endings) else None
            follows = behind and _follows(ending, behind, lines, space)
            after = volta_numbers(behind.label) if behind and follows else []
            first = taken[-1] + 1
            label = volta_label(range(first, max(first + 1, after[0] if after else 0)))
        numbered.append(replace(ending, label=label))
    return numbered


def _brackets(ink: Any, staff: Staff, over: float, space: float) -> Iterator[_Bracket]:
    """The thin level lines between a staff and what is over it, from the left."""
    import cv2
    import numpy

    top = max(round(over), round(staff.top - HIGH * space), 0)
    left = max(round(staff.left - space), 0)
    band = ink[top : round(staff.top - CLEAR * space), left : round(staff.right + 2 * space)]
    if not band.size:
        return
    level = opened(band, numpy.ones((1, round(RUN * space)), "uint8"))
    count, _labels, boxes, _centres = cv2.connectedComponentsWithStats(level, connectivity=8)
    pieces = []
    for x, y, width, height, area in sorted(map(tuple, boxes[1:count].tolist())):
        if area > THIN * space * width or height > THIN * space + LEVEL * width:
            continue
        ends = [_turns_down(ink, left + end, top + y, height, space) for end in (x, x + width - 1)]
        pieces.append(_Bracket(left + x, left + x + width - 1, top + y + height / 2, *ends))
    for bracket in _joined(pieces, space):
        if bracket.right - bracket.left >= LEAST * space:
            yield bracket


def _joined(pieces: Sequence[_Bracket], space: float) -> list[_Bracket]:
    """The lines whose pieces these are: worn print, or a stem that crosses, parts a line."""
    whole: list[_Bracket] = []
    for piece in pieces:
        for at, before in enumerate(whole):
            parted = 0 < piece.left - before.right <= WORN * space
            parted = parted and abs(piece.y - before.y) <= THIN * space
            if parted and not before.closed and not piece.opened:
                whole[at] = replace(before, right=piece.right, closed=piece.closed)
                break
        else:
            whole.append(piece)
    return whole


def _turns_down(ink: Any, x: int, y: int, height: int, space: float) -> bool:
    """Whether an upright hangs on the end of a line, and does not stand on it."""
    near = max(1, round(0.25 * space))
    for column in range(max(x - near, 0), min(x + near + 1, ink.shape[1])):
        run = run_through(ink[:, column], y, y + height)
        if run is None or y - run[0] > near:
            continue
        if HOOK[0] * space <= run[1] - y <= HOOK[1] * space:
            return True
    return False


def without_endings_read(voice: Sequence[Any]) -> list[Any]:
    """The symbols of one part without the endings homr read.

    One after a page's last bar line makes a bar of nothing in that part alone.
    """
    read = {at for at, symbol in enumerate(voice) if symbol.rhythm.startswith("volta")}
    return without(voice, read)


def write_endings(
    score: ElementTree.Element,
    endings: Sequence[Ending],
    lines: Sequence[Sequence[Staff]],
    places: Callable[[ElementTree.Element], Sequence[tuple[float, float]]],
) -> None:
    """Put the endings of a page in the place of those homr wrote.

    A part of which a bar was not read has them where they are not: the parts with most bars tell.

    Args:
        score: What homr wrote of the page.
        endings: Those found on it, from the top and the left.
        lines: Its lines of music, each its staves, in the same pixels.
        places: Where the notes and rests of a measure were seen.
    """
    parts = [part.findall("measure") for part in score.findall("part")]
    for measure in itertools.chain(*parts):
        _without_endings(measure)
    most = max(map(len, parts), default=0)
    for measures in (each for each in parts if len(each) == most):
        at = [_middle(places(measure), lines) for measure in measures]
        spans: list[tuple[Ending, list[int]]] = []
        for ending in endings:
            under = [
                index
                for index, place in enumerate(at)
                if place and place[0] == ending.line and ending.left < place[1] < ending.right
            ]
            if ending.label:
                spans.append((ending, under))
            elif spans and under:  # it goes on from the line of music before
                spans[-1] = replace(spans[-1][0], closed=ending.closed), [*spans[-1][1], *under]
        for ending, under in spans:
            if under:
                _write(measures[under[0]], measures[under[-1]], ending)


def _middle(
    places: Sequence[tuple[float, float]], lines: Sequence[Sequence[Staff]]
) -> tuple[int, float] | None:
    """Which line of music a measure is on, and where the middle of its notes stands along it."""
    if not places or not lines:
        return None
    y = places[0][1]
    line = min(
        range(len(lines)),
        key=lambda each: max(lines[each][0].top - y, y - lines[each][-1].bottom),
    )
    across = [x for x, _y in places]
    return line, (min(across) + max(across)) / 2


def _without_endings(measure: ElementTree.Element) -> None:
    for barline in measure.findall("barline"):
        for ending in barline.findall("ending"):
            barline.remove(ending)
            if not len(barline):
                measure.remove(barline)


def _write(first: ElementTree.Element, last: ElementTree.Element, ending: Ending) -> None:
    """Write an ending over a part's measures, from the first to the last."""
    numbers = ",".join(map(str, volta_numbers(ending.label)))
    kinds = (first, "left", "start"), (last, "right", "stop" if ending.closed else "discontinue")
    for measure, location, kind in kinds:
        barline = measure.find(f"barline[@location='{location}']")
        if barline is None:
            barline = ElementTree.Element("barline", location=location)
            measure.insert(0 if location == "left" else len(measure), barline)
        sign = ElementTree.Element("ending", number=numbers, type=kind)
        if kind == "start":
            sign.text = ending.label
        repeat = barline.find("repeat")
        barline.insert(len(barline) if repeat is None else list(barline).index(repeat), sign)
