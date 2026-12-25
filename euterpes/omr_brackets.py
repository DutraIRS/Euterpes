"""The brackets of tuplets on a scanned page: which notes a figure is for, where no beam says it.

A thin line goes out from either side of the figure, level or as its notes go up or down, and at
each end a short upright turns to the notes. Nothing else on a page looks so: the line of an
ending has its number under its corner, and a slur is bent and has no corners.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Any

from euterpes.omr_words import Line

# Lengths are in staff spaces: the distance between two lines of a staff.
THIN = 0.3
"""How thick the line is at most: a beam is thicker."""
MIDDLE = 0.5
"""How far from the middle of its bracket a figure stands at most."""
HIGH, LONG = 6.0, 30.0
"""How far over and under its figure, and to a side of it, a bracket may go."""
AWAY = 1.5
"""How far from the figure's side its line begins at most."""
LEVEL = 0.8
"""How far over or under the figure's middle it begins at most."""
LEAST = 0.4
"""How long the line on each side is at least."""
CROSSED = 1.3
"""How far the line may be followed through what crosses it, a stem or a finger's digit."""
CORNER = 0.25
"""How far from its end the upright stands at most, whose edge may be worn."""
HOOK = (0.35, 2.2)
"""How long the upright at its end is, at least and at most."""


@dataclass(frozen=True, slots=True)
class Bracket:
    """The bracket of a tuplet on the picture.

    Attributes:
        left: Its left end.
        right: Its right end.
        turned: Which way the uprights at its ends turn, to its notes: 1 down the page, -1 up.
        heights: How far down the page its line is at its left end and at its right one.
    """

    left: float
    right: float
    turned: int
    heights: tuple[float, float]


def bracket_of(ink: Any, figure: Line, space: float) -> Bracket | None:
    """The bracket that a figure stands in; None where there is none.

    Args:
        ink: Which of the page's pixels are ink.
        figure: The figure as it was read.
        space: The staff space.
    """
    middle = round((figure.top + figure.bottom) / 2)
    top, high, wide = max(middle - round(HIGH * space), 0), round(2 * HIGH * space), LONG * space
    ends = []
    for edge, way in ((figure.left, -1), (figure.right, 1)):
        first = round(edge)
        across = ink[top : top + high, max(first - round(wide), 0) : first + 1][:, ::-1]
        if way > 0:
            across = ink[top : top + high, max(first, 0) : first + round(wide)]
        columns = [column.tobytes() for column in across.T.astype("uint8")]
        end = _end(columns, middle - top, space)
        if end is None:
            return None
        ends.append((first + way * end[0], top + end[1], end[2]))
    (left, high_left, turned), (right, high_right, other) = ends
    aside = abs((left + right) / 2 - (figure.left + figure.right) / 2)
    if turned != other or aside > MIDDLE * space:
        return None
    return Bracket(left, right, turned, (high_left, high_right))


def _end(columns: Sequence[bytes], middle: int, space: float) -> tuple[int, float, int] | None:
    """Where the line on one side of a figure ends, across and down; which way its upright turns.

    ``columns`` are those of the picture from the figure outward, a byte for each pixel.
    """
    followed: set[tuple[int, int]] = set()
    level = round(LEVEL * space)
    for x in range(min(round(AWAY * space), len(columns))):
        for run in _runs(columns[x], max(middle - level, 0), middle + level):
            if run[1] - run[0] <= THIN * space and (x, run[0]) not in followed:
                end = _followed(columns, x, run, space, followed)
                if end is not None:
                    return end
    return None


def _followed(
    columns: Sequence[bytes],
    first: int,
    begins: tuple[int, int],
    space: float,
    followed: set[tuple[int, int]],
) -> tuple[int, float, int] | None:
    """Where a thin line that begins at a run of ink ends, if there is an upright at its end.

    What it passes is added to ``followed``.
    """
    row = _middle(begins)
    line, runs = [(first, row)], [(first, *begins)]
    for x in range(first + 1, len(columns)):
        run = _run_at(columns[x], row)
        if run is None:
            break
        followed.add((x, run[0]))
        runs.append((x, *run))
        if run[1] - run[0] <= THIN * space:
            line.append((x, _middle(run)))
        elif x - line[-1][0] > CROSSED * space:
            return None
        x0, y0 = line[max(-len(line), -round(2 * space))]
        across = line[-1][0] - x0
        slope = (line[-1][1] - y0) / across if across > space / 2 else 0.0
        row = line[-1][1] + slope * (x + 1 - line[-1][0])
    if len(runs) < LEAST * space:
        return None
    end = runs[-1][0]
    corner = [run for run in runs if end - run[0] <= CORNER * space]
    up = (row - min(top for _x, top, _bottom in corner)) / space
    down = (max(bottom for _x, _top, bottom in corner) - row) / space
    for there, back, turned in ((down, up, 1), (up, down, -1)):
        if HOOK[0] <= there <= HOOK[1] and back <= THIN:
            return end, line[-1][1], turned
    return None


def _middle(run: tuple[int, int]) -> float:
    return (run[0] + run[1] - 1) / 2


def _runs(column: bytes, first: int, last: int) -> Iterator[tuple[int, int]]:
    """The runs of ink of a column that touch some rows, from the top."""
    row = first
    while (row := column.find(1, row, last + 1)) >= 0:
        yield (run := _run(column, row))
        row = run[1]


def _run_at(column: bytes, row: float) -> tuple[int, int] | None:
    """The run of ink of a column at a row, or right beside it."""
    for y in (round(row), round(row) - 1, round(row) + 1):
        if 0 <= y < len(column) and column[y]:
            return _run(column, y)
    return None


def _run(column: bytes, row: int) -> tuple[int, int]:
    """The run of ink of a column that a row is in."""
    end = column.find(0, row)
    return column.rfind(0, 0, row) + 1, end if end >= 0 else len(column)
