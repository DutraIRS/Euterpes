"""The long level lines of a page: those of the staves, and the strings of a tablature."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from itertools import pairwise

from euterpes.core.reading.page import Box, Page, once_a_page

Level = tuple[float, float, float]
"""A long level line: its height, its left end and its right end."""

_RULE = 0.35
"""How thick, in millimetres, a filled box is at most that stands for a line."""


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
        if abs(y0 - y1) >= 0.05 or abs(x0 - x1) <= 10.0:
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
