"""How editions of old music are printed: bar lines between the staves, a preface before them.

Such an edition leaves the staves open: its bar lines stand between them, from the last line of
one to the first of the next. homr reads each staff alone and sees none. They are found here as
ink, :func:`find_between`, and put among the symbols homr read, :func:`with_bars_between`.

Before the first line of music it may show how the old source began: a short staff with the old
clef and first note, then the bracket of the music itself, and after it the lowest and highest
note of each voice. The short staff is no part of the music: :func:`without_preface` takes it off
the staves before homr reads them, and :func:`from_the_clef` the two notes.
"""

from __future__ import annotations

import itertools
from collections.abc import Sequence
from typing import Any

import cv2
import numpy

from euterpes.omr_heads import line_of
from euterpes.omr_words import Staff

LEAN = 0.15
"""How far a bar line between two staves may lean from top to foot, in staff spaces."""
WHOLE = 0.97
"""How much of the gap between the staves it fills at least."""
WIDE = 0.9
"""How wide it is at most, in staff spaces, with what it leans."""
EDGE = 0.3
"""How near it comes to the staves, and how far beyond their lines it may reach, in spaces."""
APART = 2.0
"""How far apart two staves are at least, in staff spaces, for a line between them to be seen."""
PREFACE = (3.0, 0.4)
"""How long a preface is: this many staff spaces at least, this share of the line at most."""
BROKEN = 0.15
"""How wide the staff lines are broken off after it at least, in staff spaces."""
BRACKET = 3.0
"""How far beyond that they begin again at most, the bracket between, in staff spaces."""
FEW = 8
"""How many symbols, at most, stand before a staff's clef: a range of two notes."""


def find_between(page: Any, lines: Sequence[Sequence[Staff]], space: float) -> list[list[float]]:
    """Where bar lines stand between the staves only, on each of a page's lines of music.

    Such a line touches both staves and enters neither, in at least half of the gaps of the line
    of music. A bar line through the staves enters both, a stem from staff to staff one. Where
    most of a page's lines enter the staves its bar lines go through them, and the others are
    such ones printed faintly: none stand between the staves only.

    Args:
        page: The page as a grey picture.
        lines: The page's lines of music, each its staves from the top, in the picture's pixels.
        space: The staff space.
    """
    _level, ink = cv2.threshold(page, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    out, through, open_ones = [], 0, 0
    for line in lines:
        pairs = [_in_the_gap(ink > 0, *pair, space) for pair in itertools.pairwise(line)]
        gaps = [between for between, _entering in pairs]
        open_ones += sum(map(len, gaps))
        through += sum(entering for _between, entering in pairs)
        places: list[list[float]] = []
        for x in sorted(x for gap in gaps for x in gap):
            if places and x - places[-1][-1] <= space / 2:
                places[-1].append(x)
            else:
                places.append([x])
        out.append([sum(each) / len(each) for each in places if 2 * len(each) >= len(gaps)])
    return out if open_ones > through else [[] for _line in lines]


def _in_the_gap(ink: Any, upper: Staff, lower: Staff, space: float) -> tuple[list[float], int]:
    """The lines from one staff to the next that enter neither, and how many enter both.

    The line that all music begins its staves with is not counted.
    """
    if lower.top - upper.bottom < APART * space:
        return [], 0
    left = max(int(max(upper.left, lower.left)), 0)
    right = int(min(upper.right, lower.right) + space) + 1
    lean = numpy.ones((1, max(round(LEAN * space), 1)), numpy.uint8)

    def inked(top: float, bottom: float) -> Any:
        """How much of the rows from ``top`` to ``bottom`` is ink, column by column."""
        rows = ink[max(int(top), 0) : max(int(bottom), 1), left:right]
        return cv2.dilate(rows.astype(numpy.uint8), lean).mean(axis=0)

    edge = EDGE * space
    across = inked(upper.bottom + edge, lower.top - edge) >= WHOLE
    above = inked(upper.bottom - 3 * edge, upper.bottom - edge)
    below = inked(lower.top + edge, lower.top + 3 * edge)
    between, through = [], 0
    for first, last in _runs(across):
        if last - first + 1 > WIDE * space:
            continue
        ends = [side[first : last + 1] for side in (above, below)]
        if numpy.maximum(*ends).min() < 0.5:
            between.append(left + (first + last) / 2)
        elif first > space and all(end.max() >= 0.5 for end in ends):
            through += 1
    return between, through


def _runs(flags: Any) -> list[tuple[int, int]]:
    """The runs of true values in a row of flags, each its first and last index."""
    padded = numpy.concatenate(([False], flags.astype(bool), [False]))
    edges = numpy.flatnonzero(padded[1:] != padded[:-1])
    return [(int(start), int(end) - 1) for start, end in zip(edges[::2], edges[1::2], strict=True)]


def with_bars_between(
    voice: Sequence[Any],
    lines: Sequence[tuple[float, float]],
    places: Sequence[Sequence[float]],
) -> list[Any]:
    """The symbols homr read of a part, its bars parted where lines stand between the staves.

    On a line of music that has such bar lines, those homr made up elsewhere are left out.

    Args:
        voice: The symbols, in homr's order.
        lines: The top and bottom of each of the page's lines of music.
        places: Where the bar lines between the staves stand on each.
    """
    if not any(places):
        return list(voice)
    out: list[Any] = []
    before: tuple[int, float] | None = None
    end = 0  # where the notes last seen end among the symbols written
    joined = False
    for symbol in voice:
        seen = symbol.image_coordinates if symbol.rhythm.startswith(("note", "rest")) else None
        if seen and not joined:
            now = line_of(seen[1], lines), seen[0]
            if before is not None:
                _part(out, end, _bars_from(before, now, places))
            before = now
        out.append(symbol)
        joined = symbol.rhythm == "chord"
        if seen or joined:
            end = len(out)
    return out


def _bars_from(
    before: tuple[int, float], now: tuple[int, float], places: Sequence[Sequence[float]]
) -> bool | None:
    """Whether a bar line stands from one note to the next; None where the staves are not open."""
    if not places[before[0]]:
        return None
    after = now[1] if now[0] == before[0] else float("inf")
    return any(before[1] < x < after for x in places[before[0]])


def _part(out: list[Any], end: int, bar: bool | None) -> None:
    """Have a bar line among the symbols from ``end`` on, or none, as the page has it."""
    plain = [at for at in range(end, len(out)) if out[at].rhythm == "barline"]
    signs = any("barline" in each.rhythm or each.rhythm.startswith("repeat") for each in out[end:])
    if bar and not signs:
        out.insert(end, type(out[end - 1])("barline"))
    elif bar is False:
        for at in reversed(plain):
            del out[at]


def without_preface(page: Any, system: Any) -> None:
    """Take the short staff before a page's first line of music off its staves.

    It ends where the lines of every staff break off at once, and the bracket of the music
    stands before they begin again. ``page`` is a grey picture, and ``system`` homr's first line
    of music on it, whose staves are cut where they are.
    """
    staffs = system.staffs
    left = min(staff.min_x for staff in staffs)
    right = max(staff.max_x for staff in staffs)
    space = float(numpy.median([(p.y[4] - p.y[0]) / 4 for staff in staffs for p in staff.grid]))
    first, last = int(left + PREFACE[0] * space), int(left + PREFACE[1] * (right - left))
    if len(staffs) < 2 or last <= first:
        return
    _level, ink = cv2.threshold(page, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    columns = numpy.arange(first, last)
    inked = numpy.zeros(len(columns), bool)
    for staff in staffs:
        at = [point.x for point in staff.grid]
        for line in range(len(staff.grid[0].y)):
            rows = numpy.interp(columns, at, [point.y[line] for point in staff.grid])
            for off in (-1, 0, 1):
                near = numpy.clip(numpy.rint(rows).astype(int) + off, 0, len(ink) - 1)
                inked |= ink[near, columns] > 0
    breaks = [run for run in _runs(~inked) if run[1] - run[0] + 1 >= BROKEN * space]
    if not breaks:
        return
    begin = first + max(end for start, end in breaks if start - breaks[0][0] <= BRACKET * space)
    for staff in staffs:
        kept = [point for point in staff.grid if point.x > begin]
        if kept and len(kept) < len(staff.grid):
            staff.grid, staff.min_x = kept, kept[0].x


def from_the_clef(voice: Sequence[Any]) -> list[Any]:
    """The symbols homr read of a part from its first clef on: no note stands before that.

    The two notes there are the lowest and the highest that the voice sings.
    """
    clef = next((at for at, each in enumerate(voice) if each.rhythm.startswith("clef")), 0)
    range_only = all(each.rhythm.startswith(("note", "chord")) for each in voice[:clef])
    return list(voice[clef:] if clef <= FEW and range_only else voice)
