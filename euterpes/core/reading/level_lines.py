"""The long level lines of a page: those of the staves, and the strings of a tablature."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from itertools import pairwise

from euterpes.core.reading.page import Box, Page, Stroke, once_a_page

Level = tuple[float, float, float]
"""A long level line: its height, its left end and its right end."""

_RULE = 0.35
"""How thick, in millimetres, a filled box is at most that stands for a line."""
_LONG = 10.0
"""How long, in millimetres, the shortest line of a staff is."""
_MEET = 0.1
"""How far, in millimetres, the pieces of one line are at most from one another."""


def with_whole_lines(strokes: Sequence[Stroke]) -> list[Stroke]:
    """The strokes of a page with the long level lines that are drawn piece by piece made whole.

    A program may draw the lines of a staff bar by bar, each piece from where the last one ended,
    and LilyPond does where a staff is stopped and begun again. The ledger lines of a quick run of
    high notes may meet as well, and are as many lines all the same: none of them is long.
    """
    found: list[Stroke | None] = list(strokes)
    level: dict[tuple[int, int], list[int]] = {}
    for number, stroke in enumerate(strokes):
        if stroke.shape == "line" and not stroke.dashed and stroke.box.height - stroke.width < 0.05:
            height = round(stroke.box.middle_y / _MEET)
            level.setdefault((height, round(stroke.width / _MEET)), []).append(number)
    for numbers in level.values():
        for row in _rows(strokes, sorted(numbers, key=lambda number: strokes[number].box.left)):
            y = strokes[row[0]].corners[0][1]
            xs = [x for number in row for x, _y in strokes[number].corners]
            if len(row) > 1 and max(strokes[number].box.width for number in row) > _LONG:
                for number in row:
                    found[number] = None
                ends = (min(xs), y), (max(xs), y)
                found[row[0]] = replace(strokes[row[0]], codes="ML", points=ends)
    return [stroke for stroke in found if stroke is not None]


def _rows(strokes: Sequence[Stroke], numbers: Sequence[int]) -> list[list[int]]:
    """The level strokes at one height, from the left, that meet one another end to end."""
    rows: list[list[int]] = []
    end = 0.0
    for number in numbers:
        box = strokes[number].box
        if rows and box.left - end <= _MEET:
            rows[-1].append(number)
            end = max(end, box.right)
        else:
            rows.append([number])
            end = box.right
    return rows


@once_a_page
def level_lines(page: Page) -> tuple[tuple[Level, ...], ...]:
    """The long level lines of a page, those of one extent together."""
    groups: dict[tuple[int, int], list[Level]] = {}
    for stroke in page.strokes:
        if stroke.shape == "polygon" and stroke.filled and stroke.box.height <= _RULE:
            box = stroke.box  # TeX draws a line as a filled box
            (x0, y0), (x1, y1) = (box.left, box.middle_y), (box.right, box.middle_y)
        elif stroke.shape == "line":
            (x0, y0), (x1, y1) = stroke.corners
        else:
            continue
        if abs(y0 - y1) >= 0.05 or abs(x0 - x1) <= _LONG:
            continue
        left, right = min(x0, x1), max(x0, x1)
        groups.setdefault((round(left), round(right)), []).append(((y0 + y1) / 2, left, right))
    return tuple(tuple(sorted(lines)) for lines in groups.values())


def evenly_set(lines: Sequence[Level]) -> bool:
    """Whether lines stand under one another at one distance, no more than a staff's could be."""
    gaps = [after[0] - before[0] for before, after in pairwise(lines)]
    return max(gaps) < 4.0 and max(gaps) - min(gaps) < 0.08 * max(gaps)


def is_tablature(lines: Sequence[Level]) -> bool:
    """Whether the lines are the six strings of a guitar, with the frets as numbers on them."""
    return len(lines) == 6 and evenly_set(lines)


@once_a_page
def tablatures(page: Page) -> tuple[Box, ...]:
    """The bounds of each tablature of a page, from its first string to its last."""
    return tuple(
        Box(lines[index][1], lines[index][0], lines[index][2], lines[index + 5][0])
        for lines in level_lines(page)
        for index in range(len(lines) - 5)
        if is_tablature(lines[index : index + 6])
    )


def without_frets(page: Page) -> Page:
    """The page without what is written on its tablatures.

    Their numbers are no fingers and no words, and their rests are those of the staff over them,
    said again.
    """
    areas = [box.grown((box.bottom - box.top) / 8) for box in tablatures(page)]
    wider = [replace(box, bottom=box.bottom + (box.bottom - box.top) / 5) for box in areas]
    if not areas:
        return page

    def outside(box: Box, areas: Sequence[Box] = areas) -> bool:
        x, y = box.middle_x, box.middle_y
        return not any(a.left <= x <= a.right and a.top <= y <= a.bottom for a in areas)

    strokes = (s for s in page.strokes if s.shape != "curve" or outside(s.box, wider))
    return replace(
        page,
        glyphs=tuple(glyph for glyph in page.glyphs if outside(glyph.box)),
        words=tuple(word for word in page.words if outside(word.box)),
        strokes=tuple(strokes),
    )
