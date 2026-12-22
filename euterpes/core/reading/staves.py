"""Staves, systems and bar lines: the frame a page of music is read in.

This is geometry on a page's strokes alone. A staff is five level lines at one distance; a
system is the staves that sound together; a bar line is a thin upright that runs from the top
line of a staff to the bottom line of the same or a lower one. In editions of old music it may
stand between the staves alone, from the bottom line of one to the top line of the next.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

from euterpes.core.reading import names
from euterpes.core.reading.page import Page


@dataclass(frozen=True, slots=True)
class Staff:
    """Five lines across the page.

    Attributes:
        lines: Where the five lines stand, down the page, the top line first.
        left: Where the lines begin.
        right: Where they end.
        rhythm: Whether only the middle line is drawn, as for a drum: its notes have no pitch.
    """

    lines: tuple[float, float, float, float, float]
    left: float
    right: float
    rhythm: bool = False

    @property
    def space(self) -> float:
        """The distance between two lines."""
        return (self.lines[4] - self.lines[0]) / 4

    @property
    def top(self) -> float:
        """The top line's place."""
        return self.lines[0]

    @property
    def bottom(self) -> float:
        """The bottom line's place."""
        return self.lines[4]

    def position(self, y: float) -> float:
        """Where a height stands on the staff: 0 on the middle line, 1 for each half space up."""
        return (self.lines[2] - y) / (self.space / 2)

    def distance(self, y: float) -> float:
        """How far a height is from the staff: 0 between its outer lines."""
        return max(self.top - y, y - self.bottom, 0.0)


@dataclass(frozen=True, slots=True)
class Upright:
    """A thin upright stroke, or several that touch end to end: a stem or a bar line.

    Attributes:
        x: Where it stands.
        top: Its upper end.
        bottom: Its lower end.
        width: How thick it is, its pen included.
    """

    x: float
    top: float
    bottom: float
    width: float


@dataclass(frozen=True, slots=True)
class Boundary:
    """The bar lines that stand together at one place.

    One line, or the two or three of a double bar, a final bar or a repeat sign.

    Attributes:
        left: The first line's place.
        right: The last line's place.
        thick: Whether one of the lines is a thick one.
        count: How many lines.
        heavy: How many of them are thick ones.
        between: Whether the line stands between the staves only and leaves each of them open, so
            that notes may ring on over it.
    """

    left: float
    right: float
    thick: bool
    count: int
    heavy: int = 0
    between: bool = False


@dataclass(frozen=True, slots=True)
class System:
    """The staves that are read together, and where their bar lines stand.

    Attributes:
        staves: The staves, the top one first.
        boundaries: The bar lines, from the left. The line that only opens the system at its
            left edge is not among them.
    """

    staves: tuple[Staff, ...]
    boundaries: tuple[Boundary, ...]

    @property
    def left(self) -> float:
        """Where the leftmost staff begins."""
        return min(staff.left for staff in self.staves)

    @property
    def right(self) -> float:
        """Where the rightmost staff ends."""
        return max(staff.right for staff in self.staves)

    @property
    def space(self) -> float:
        """The first staff's distance between two lines."""
        return self.staves[0].space


def find_staves(page: Page) -> list[Staff]:
    """The staves of a page, the top one first."""
    staves: list[Staff] = []
    lone: list[tuple[float, float, float]] = []
    for lines in _level_lines(page):
        index = 0
        while index < len(lines):
            five = lines[index : index + 5]
            if _is_staff(five):
                ys = tuple(line[0] for line in five)
                staves.append(Staff(ys, five[0][1], five[0][2]))  # type: ignore[arg-type]
                index += 5
            else:
                lone.append(lines[index])
                index += 1
    staves += _rhythm_staves(page, lone, staves)
    return sorted(staves, key=lambda staff: staff.top)


def _is_staff(lines: Sequence[tuple[float, float, float]]) -> bool:
    """Whether the lines are five at one distance."""
    gaps = [after[0] - before[0] for before, after in pairwise(lines)]
    return len(gaps) == 4 and max(gaps) < 4.0 and max(gaps) - min(gaps) < 0.08 * max(gaps)


def _rhythm_staves(
    page: Page, lone: Sequence[tuple[float, float, float]], staves: Sequence[Staff]
) -> list[Staff]:
    """The staves of one line: a line as long as the page's staves, with bar lines of its own.

    The bar lines of a drum's line reach as far above it as below: as those of a full staff do
    from its middle line, or half as far (LilyPond 2.26). It is held as a full staff of which one
    line is drawn.
    """
    if not staves or not lone:
        return []
    half = 2 * staves[0].space
    ends = {(round(staff.left, 1), round(staff.right, 1)) for staff in staves}
    bars = chained(thin_uprights(page, staves[0].space))
    found = [
        Staff((y - half, y - half / 2, y, y + half / 2, y + half), left, right, rhythm=True)
        for y, left, right in lone
        if (round(left, 1), round(right, 1)) in ends
    ]
    return [
        staff
        for staff in found
        if any(
            staff.left < bar.x <= staff.right + 0.5 and _begins(bar, staff) and _ends(bar, staff)
            for bar in bars
        )
    ]


_RULE = 0.35
"""How thick, in millimetres, a filled box is at most that stands for a line."""


def _level_lines(page: Page) -> list[list[tuple[float, float, float]]]:
    """The long level lines of a page as (height, left, right), those of one extent together."""
    groups: dict[tuple[int, int], list[tuple[float, float, float]]] = {}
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
    return [sorted(lines) for lines in groups.values()]


def thin_uprights(page: Page, space: float) -> list[Upright]:
    """Every thin upright stroke of a page, each on its own: lines and narrow boxes."""
    found: list[Upright] = []
    for stroke in page.strokes:
        if stroke.shape in ("curve", "other"):
            continue
        corners = stroke.corners
        xs = [point[0] for point in corners]
        ys = [point[1] for point in corners]
        wide = max(xs) - min(xs) + stroke.width
        tall = max(ys) - min(ys)
        line = stroke.shape == "line" and max(xs) - min(xs) < 0.05
        box = (
            stroke.shape == "polygon"
            and len(corners) == 4
            and wide <= 0.75 * space
            and tall >= 3 * wide
        )
        if line or box:
            found.append(Upright((min(xs) + max(xs)) / 2, min(ys), max(ys), wide))
    return found


def chained(uprights: Sequence[Upright]) -> list[Upright]:
    """Uprights at one place that touch end to end, made one."""
    groups: dict[float, list[Upright]] = {}
    for upright in uprights:
        groups.setdefault(round(upright.x, 1), []).append(upright)
    made: list[Upright] = []
    for group in groups.values():
        group.sort(key=lambda each: each.top)
        current = group[0]
        for following in group[1:]:
            if following.top <= current.bottom + 0.3:
                current = Upright(
                    current.x,
                    current.top,
                    max(current.bottom, following.bottom),
                    max(current.width, following.width),
                )
            else:
                made.append(current)
                current = following
        made.append(current)
    return sorted(made, key=lambda each: (each.x, each.top))


def _reaches(staff: Staff, x: float) -> bool:
    return staff.left - 0.5 <= x <= staff.right + 0.5


def _begins(upright: Upright, staff: Staff) -> bool:
    """Whether an upright begins where a staff's bar lines do."""
    tops = (staff.lines[0], staff.lines[1]) if staff.rhythm else (staff.top,)
    return any(abs(upright.top - top) <= 0.2 for top in tops)


def _ends(upright: Upright, staff: Staff) -> bool:
    """Whether an upright ends where a staff's bar lines do."""
    bottoms = (staff.lines[3], staff.lines[4]) if staff.rhythm else (staff.bottom,)
    return any(abs(upright.bottom - bottom) <= 0.2 for bottom in bottoms)


def _covered(upright: Upright, staves: Sequence[Staff]) -> range | None:
    """The staves a bar line covers, from the one whose top it meets to the one whose bottom."""
    for upper_index, upper in enumerate(staves):
        if not _begins(upright, upper) or not _reaches(upper, upright.x):
            continue
        for lower_index in range(upper_index, len(staves)):
            lower = staves[lower_index]
            if _ends(upright, lower) and _reaches(lower, upright.x):
                return range(upper_index, lower_index + 1)
    return None


def _between(upright: Upright, staves: Sequence[Staff]) -> range | None:
    """The two staves a bar line stands between, touching the one's last line, the other's first."""
    for index, (upper, lower) in enumerate(pairwise(staves)):
        if (
            abs(upright.top - upper.bottom) <= 0.2
            and abs(upright.bottom - lower.top) <= 0.2
            and _reaches(upper, upright.x)
            and _reaches(lower, upright.x)
        ):
            return range(index, index + 2)
    return None


def _root(parents: list[int], index: int) -> int:
    while parents[index] != index:
        parents[index] = parents[parents[index]]
        index = parents[index]
    return index


def _join(parents: list[int], first: int, second: int) -> None:
    parents[_root(parents, second)] = _root(parents, first)


def find_systems(page: Page) -> list[System]:
    """The systems of a page, the top one first."""
    staves = find_staves(page)
    if not staves:
        return []
    space = staves[0].space
    lines = chained(thin_uprights(page, space))
    parents = list(range(len(staves)))
    covers: list[_Cover] = []
    for upright in lines:
        through = _covered(upright, staves)
        covered = through or _between(upright, staves)
        if covered is None:
            continue
        covers.append((upright, covered, through is None))
        reached = [index for index in covered if _reaches(staves[index], upright.x)]
        for index in reached[1:]:
            _join(parents, reached[0], index)
    _join_by_braces(page, staves, parents)
    members: dict[int, list[int]] = {}
    for index in range(len(staves)):
        members.setdefault(_root(parents, index), []).append(index)
    systems = [_system(staves, sorted(indexes), covers, space) for indexes in members.values()]
    return sorted(systems, key=lambda system: system.staves[0].top)


def braced(page: Page, staves: Sequence[Staff]) -> list[tuple[int, ...]]:
    """The staves each brace of a page joins, by their index in ``staves``, one tuple per brace.

    A brace stands just left of the staves it spans, its height covering their middle lines.
    """
    found: list[tuple[int, ...]] = []
    for glyph in page.glyphs:
        if not names.is_brace(glyph.name):
            continue
        reached = tuple(
            index
            for index, staff in enumerate(staves)
            if glyph.box.top <= staff.lines[2] <= glyph.box.bottom
            and 0 <= staff.left - glyph.box.right <= 4.0
        )
        if len(reached) > 1:
            found.append(reached)
    return found


def _join_by_braces(page: Page, staves: Sequence[Staff], parents: list[int]) -> None:
    for reached in braced(page, staves):
        for index in reached[1:]:
            _join(parents, reached[0], index)


_Cover = tuple[Upright, range, bool]
"""A bar line, the staves it joins, and whether it only stands between them."""


def _system(
    staves: Sequence[Staff], indexes: list[int], covers: list[_Cover], space: float
) -> System:
    own = {index for index in indexes}
    found: dict[float, float] = {}
    through: set[float] = set()
    for upright, covered, between in covers:
        if covered[0] in own:
            found.setdefault(round(upright.x, 2), upright.width)
            if not between:
                through.add(round(upright.x, 2))
    placed = [(x, found[x]) for x in sorted(found)]
    boundaries: list[Boundary] = []
    for x, width in placed:
        thick = width > 0.4 * space
        if boundaries and x - boundaries[-1].right < 1.5 * space:
            before = boundaries[-1]
            heavy = before.heavy + thick
            boundaries[-1] = Boundary(before.left, x, heavy > 0, before.count + 1, heavy)
        else:
            boundaries.append(Boundary(x, x, thick, 1, int(thick), x not in through))
    mine = tuple(staves[index] for index in indexes)
    left = min(staff.left for staff in mine)
    kept = tuple(boundary for boundary in boundaries if boundary.left > left + 1.0 * space)
    return System(mine, kept)


def nearest(systems: Sequence[System], x: float, y: float) -> tuple[int, int] | None:
    """Which system and which of its staves a point belongs to.

    The staff nearest in height among those that reach the point across; None when none does.
    """
    best: tuple[float, float, int, int] | None = None
    for system_index, system in enumerate(systems):
        for staff_index, staff in enumerate(system.staves):
            if not staff.left - 12 * staff.space <= x <= staff.right + 2 * staff.space:
                continue
            key = (staff.distance(y), staff.top, system_index, staff_index)
            if best is None or key < best:
                best = key
    return None if best is None else (best[2], best[3])
