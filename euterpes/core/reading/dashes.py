"""Dashed lines that a page draws dash by dash.

Many programs draw the line of an octave sign or of a "rit." with a dashed pen, and others draw
each dash as a line of its own. Read here, the second is the first.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator, Sequence
from itertools import pairwise

from euterpes.core.reading import names
from euterpes.core.reading.page import Glyph, Stroke

_FEWEST = 4
"""How many dashes a row of short lines has at least to be one line."""
_LONGEST = 5.0
"""The longest dash, in millimetres."""
_SAME = 0.1
"""How far the lengths of two dashes of a line, and the gaps between them, differ at most."""

_NEAR = 4.0
"""How far a ledger line is from its head or from the next ledger line at most, in millimetres."""

_Dash = tuple[float, float, int]
"""Where a dash begins and ends across the page, and the number of its stroke."""


def with_dashed_lines(strokes: Sequence[Stroke], glyphs: Sequence[Glyph]) -> list[Stroke]:
    """A page's strokes, each row of dashes made one dashed line.

    The ledger lines of a row of notes are as even as dashes: each has a head in its middle, or
    another right over or under it.
    """
    rows = _level(strokes)
    heads = [glyph.box for glyph in glyphs if names.head(glyph.name) is not None]
    lines = [((a + b) / 2, height) for (height, _), row in rows.items() for a, b, _ in row]
    joined: dict[int, Stroke] = {}
    gone: set[int] = set()
    for (height, width), row in rows.items():
        near = [box.middle_x for box in heads if abs(box.middle_y - height) <= _NEAR]
        near += [x for x, y in lines if y != height and abs(y - height) <= _NEAR]
        for run in _runs(row):
            centres = [(left + right) / 2 for left, right, _number in run]
            ledgers = sum(1 for x in centres if any(abs(x - other) <= 0.2 for other in near))
            if len(run) < _FEWEST or 2 * ledgers >= len(run):
                continue
            ends = ((run[0][0], height), (run[-1][1], height))
            joined[run[0][2]] = Stroke("ML", ends, width, dashed=True)
            gone |= {number for *_, number in run}
    return [
        joined.get(number, stroke)
        for number, stroke in enumerate(strokes)
        if number in joined or number not in gone
    ]


def _level(strokes: Sequence[Stroke]) -> dict[tuple[float, float], list[_Dash]]:
    """The short level lines of a page from the left, those as high and as thick together."""
    rows: dict[tuple[float, float], list[_Dash]] = defaultdict(list)
    for number, stroke in enumerate(strokes):
        if stroke.shape != "line" or stroke.dashed:
            continue
        (x0, y0), (x1, y1) = stroke.points[0], stroke.points[-1]
        if abs(y1 - y0) <= 0.01 and 0 < abs(x1 - x0) <= _LONGEST:
            rows[round(y0, 2), round(stroke.width, 2)].append((min(x0, x1), max(x0, x1), number))
    return {place: sorted(row) for place, row in rows.items() if len(row) >= _FEWEST}


def _runs(row: Sequence[_Dash]) -> Iterator[list[_Dash]]:
    """The runs of a row whose lines are as long and as far apart. The last may be cut short."""
    run = [row[0]]
    for before, dash in pairwise(row):
        length, gap = run[0][1] - run[0][0], dash[0] - before[1]
        even = len(run) < 2 or abs(gap - (run[1][0] - run[0][1])) <= _SAME
        whole = abs(before[1] - before[0] - length) <= _SAME
        if 0 < gap <= 1.5 * length and even and whole and dash[1] - dash[0] <= length + _SAME:
            run.append(dash)
            continue
        yield run
        run = [dash]
    yield run


__all__ = ["with_dashed_lines"]
