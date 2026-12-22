"""Which printed note head each note the recogniser read is.

homr says about where on the picture it saw a note: well enough up and down, but along the line up
to a staff space or so off, more and more over a beam and then back, and now and then a single
note several spaces off among others that are right. The notes of a line and the heads printed on
it come in one order, though, so the two are laid side by side as sequences: each column of notes
that begin together takes a column of heads near it, none is taken twice or out of turn, and the
whole of it is as near to where homr saw the notes as can be. Then, where as many notes as heads
are left between two that have found each other, those are each other's however far off. A note
with no head left for it, a white one or one whose head was missed, stays where homr saw it.
"""

from __future__ import annotations

import copy
import itertools
from collections.abc import Sequence
from typing import Any

from euterpes.omr_beams import Head

Place = tuple[float, float]

ALONE = 1.2
"""What it costs to leave a column of notes or of heads without the other."""
ALONG = 0.6
"""What a staff space along the line costs; up or down one costs 1."""
FAR = 2.2
"""How far off along the line a note is looked for, in staff spaces, before the gaps are filled."""
OFF = 1.6
"""How far up or down a note's head may be from where homr saw it, in staff spaces."""


def at_their_heads(
    voice: Sequence[Any],
    chords: Sequence[Sequence[Any]],
    lines: Sequence[tuple[float, float]],
    heads: Sequence[Head],
    space: float,
) -> list[Any]:
    """The symbols homr read of a part, each note that has a printed head seen at that head.

    Args:
        voice: The symbols, in homr's order.
        chords: The same, those that begin together in one sequence.
        lines: The top and bottom of each of the page's lines of music.
        heads: The filled heads of the page.
        space: The staff space.
    """
    columns: list[list[list[Any]]] = [[] for _ in lines]
    for chord in chords:
        notes = [
            each for each in chord if each.rhythm.startswith("note") and each.image_coordinates
        ]
        if notes:
            columns[line_of(notes[0].image_coordinates[1], lines)].append(notes)
    moved: dict[int, Any] = {}
    for (top, bottom), own in zip(lines, columns, strict=True):
        near = [head for head in heads if top - 7 * space < head[1] < bottom + 7 * space]
        places = [[each.image_coordinates for each in notes] for notes in own]
        for notes, found in zip(own, heads_of(places, near, space), strict=True):
            for note, head in zip(notes, found, strict=True):
                if head is not None:
                    moved[id(note)] = copy.copy(note)
                    moved[id(note)].image_coordinates = centre(head)
    return [moved.get(id(symbol), symbol) for symbol in voice]


def line_of(y: float, lines: Sequence[tuple[float, float]]) -> int:
    """Which of a page's lines of music, each its top and bottom, a height is in or nearest to."""
    return min(range(len(lines)), key=lambda at: max(lines[at][0] - y, y - lines[at][1]))


def centre(head: Head) -> Place:
    """The middle of a head: where a note put at it is seen."""
    return (head[0] + head[2]) / 2, (head[1] + head[3]) / 2


def heads_of(
    columns: Sequence[Sequence[Place]], heads: Sequence[Head], space: float
) -> list[list[Head | None]]:
    """The head of each note of a line of music, None where none is its.

    Args:
        columns: The notes that begin together, column after column, each where homr saw it.
        heads: The filled heads printed on the line, in any order.
        space: The staff space.
    """
    printed = _columns(heads, space)
    rows, across = len(columns), len(printed)
    cost = [[(row + column) * ALONE for column in range(across + 1)] for row in range(rows + 1)]
    taken = [[False] * (across + 1) for _ in range(rows + 1)]
    for row in range(1, rows + 1):
        for column in range(1, across + 1):
            apart = _apart(columns[row - 1], printed[column - 1], space)
            alone = min(cost[row - 1][column], cost[row][column - 1]) + ALONE
            both = cost[row - 1][column - 1] + apart if apart is not None else alone
            taken[row][column] = apart is not None and both <= alone
            cost[row][column] = min(both, alone)
    met: list[tuple[int, int]] = []
    row, column = rows, across
    while row and column:
        if taken[row][column]:
            row, column = row - 1, column - 1
            met.append((row, column))
        elif cost[row - 1][column] <= cost[row][column - 1]:
            row -= 1
        else:
            column -= 1
    met.reverse()
    found: list[list[Head | None]] = [[None] * len(notes) for notes in columns]
    for row, column in [*met, *_between(met, columns, printed, space)]:
        found[row] = [_nearest(note, printed[column], space) for note in columns[row]]
    return found


def _between(
    met: Sequence[tuple[int, int]],
    columns: Sequence[Sequence[Place]],
    printed: Sequence[Sequence[Head]],
    space: float,
) -> list[tuple[int, int]]:
    """The notes and heads left between two pairs that met, where they are as many and as high."""
    filled = []
    for (row, column), (next_row, next_column) in itertools.pairwise(met):
        left = list(zip(range(row + 1, next_row), range(column + 1, next_column), strict=False))
        if next_row - row == next_column - column and all(
            _nearest(note, printed[at], space) for each, at in left for note in columns[each]
        ):
            filled += left
    return filled


def _columns(heads: Sequence[Head], space: float) -> list[list[Head]]:
    """The heads that stand over each other, from the left."""
    columns: list[list[Head]] = []
    for head in sorted(heads, key=_middle):
        if columns and _middle(head) - _middle(columns[-1][0]) < 0.8 * space:
            columns[-1].append(head)
        else:
            columns.append([head])
    return columns


def _middle(head: Head) -> float:
    return (head[0] + head[2]) / 2


def _apart(notes: Sequence[Place], heads: Sequence[Head], space: float) -> float | None:
    """How ill a column of notes fits one of heads; None where it cannot be it."""
    along = abs(sum(x for x, _y in notes) / len(notes) - _middle(heads[0])) / space
    off = [min(abs((head[1] + head[3]) / 2 - y) for head in heads) / space for _x, y in notes]
    if along > FAR or min(off) > OFF:
        return None
    return ALONG * along + sum(min(each, OFF) for each in off) / len(off)


def _nearest(note: Place, heads: Sequence[Head], space: float) -> Head | None:
    head = min(heads, key=lambda each: abs((each[1] + each[3]) / 2 - note[1]))
    return head if abs((head[1] + head[3]) / 2 - note[1]) <= OFF * space else None
