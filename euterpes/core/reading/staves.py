"""Staves, systems and bar lines: the frame a page of music is read in.

This is geometry on a page's strokes alone. A staff is five level lines at one distance; a
system is the staves that sound together; a bar line is a thin upright that runs from the top
line of a staff to the bottom line of the same or a lower one. In editions of old music it may
stand between the staves alone, from the bottom line of one to the top line of the next.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from itertools import pairwise

from euterpes.core.reading import names
from euterpes.core.reading.joined import Joined
from euterpes.core.reading.level_lines import (
    Level,
    evenly_set,
    is_tablature,
    level_lines,
    tablatures,
)
from euterpes.core.reading.page import Box, Page, once_a_page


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
        """The distance between two lines of a staff, that of the full-size ones."""
        return full_space(self.staves)

    @property
    def least_space(self) -> float:
        """The distance between two lines of its smallest staff."""
        return min(staff.space for staff in self.staves)

    def full_size(self, size: float, staff: int) -> float:
        """How large a sign on a staff would be on one of the full size.

        A solo part over a piano's is often a smaller staff, with all its signs smaller.
        """
        own, full = self.staves[staff].space, self.space
        return size * full / own if own < 0.95 * full else size


def full_space(staves: Sequence[Staff]) -> float:
    """The distance between two lines of the largest staves, 0 without a staff."""
    return max((staff.space for staff in staves), default=0.0)


def find_staves(page: Page) -> list[Staff]:
    """The staves of a page, the top one first."""
    staves: list[Staff] = []
    lone: list[Level] = []
    for lines in level_lines(page):
        index = 0
        while index < len(lines):
            five = lines[index : index + 5]
            if is_tablature(lines[index : index + 6]):
                index += 6
            elif _is_staff(five):
                ys = tuple(line[0] for line in five)
                staves.append(Staff(ys, five[0][1], five[0][2]))  # type: ignore[arg-type]
                index += 5
            else:
                lone.append(lines[index])
                index += 1
    staves += _rhythm_staves(page, lone, staves)
    return sorted(staves, key=lambda staff: staff.top)


def _is_staff(lines: Sequence[Level]) -> bool:
    """Whether the lines are five at one distance."""
    return len(lines) == 5 and evenly_set(lines)


def _above_tablature(upright: Upright, staves: Sequence[Staff], strings: Sequence[Box]) -> Upright:
    """A bar line that ends with a tablature, as far as the staff over it."""
    for box in strings:
        over = [staff.bottom for staff in staves if upright.top < staff.bottom < box.top]
        if over and abs(upright.bottom - box.bottom) <= 0.2:
            return replace(upright, bottom=max(over))
    return upright


def _rhythm_staves(page: Page, lone: Sequence[Level], staves: Sequence[Staff]) -> list[Staff]:
    """The staves of one line: a line as long as the page's staves, with bar lines of its own.

    The bar lines of a drum's line reach as far above it as below: as those of a full staff do
    from its middle line, or half as far (LilyPond 2.26), or between. In a group they go on to
    its other staves. It is held as a full staff of which one line is drawn. On a page of such
    lines alone, as an exercise in rhythm is, the signs tell how large a full staff would be. A
    line of another length than the staves has notes on it.
    """
    space = full_space(staves) or _space_of_signs(page)
    if not space or not lone:
        return []
    half = 2 * space
    ends = {(round(staff.left, 1), round(staff.right, 1)) for staff in staves}
    bars = chained(thin_uprights(page, space))
    heads = [g.box for g in page.glyphs if names.head(g.name) is not None]
    found = [
        Staff((y - half, y - half / 2, y, y + half / 2, y + half), left, right, rhythm=True)
        for y, left, right in lone
        if not staves
        or (round(left, 1), round(right, 1)) in ends
        or any(left < h.left < right and abs(h.middle_y - y) <= 0.1 * space for h in heads)
    ]
    every = sorted([*staves, *found], key=lambda staff: staff.top)
    crossed = {
        every[index]
        for bar in bars
        for index in _covered(bar, every) or ()
        if every[index].left < bar.x
    }
    return [staff for staff in found if staff in crossed]


def _space_of_signs(page: Page) -> float:
    """The distance of two staff lines that note heads are made for; 0 on a page without any.

    A music font is as tall as a staff at its full size.
    """
    sizes = Counter(round(g.size, 1) for g in page.glyphs if names.head(g.name) is not None)
    return sizes.most_common(1)[0][0] * 25.4 / 72 / 4 if sizes else 0.0


@once_a_page
def thin_uprights(page: Page, space: float) -> tuple[Upright, ...]:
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
    return tuple(found)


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
    """Whether an upright begins where a staff's bar lines do: over one line, a space or two."""
    lowest = staff.lines[1] if staff.rhythm else staff.top
    return staff.top - upright.top <= 0.2 and upright.top - lowest <= 0.2


def _ends(upright: Upright, staff: Staff) -> bool:
    """Whether an upright ends where a staff's bar lines do: under one line, a space or two."""
    highest = staff.lines[3] if staff.rhythm else staff.bottom
    return highest - upright.bottom <= 0.2 and upright.bottom - staff.bottom <= 0.2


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


def find_systems(page: Page) -> list[System]:
    """The systems of a page, the top one first."""
    staves = find_staves(page)
    if not staves:
        return []
    space = full_space(staves)
    strings = tablatures(page)
    lines = [_above_tablature(e, staves, strings) for e in chained(thin_uprights(page, space))]
    joined = Joined(len(staves))
    covers: list[_Cover] = []
    for upright in lines:
        through = _covered(upright, staves)
        covered = through or _between(upright, staves)
        if covered is None:
            continue
        covers.append((upright, covered, through is None))
        reached = [index for index in covered if _reaches(staves[index], upright.x)]
        for index in reached[1:]:
            joined.join(reached[0], index)
    for first, *others in braced(page, staves):
        for index in others:
            joined.join(first, index)
    systems = [_system(staves, indexes, covers, space) for indexes in joined.sets()]
    return sorted(systems, key=lambda system: system.staves[0].top)


def music_edges(systems: Sequence[System]) -> tuple[float, float]:
    """Where the lines of music of a page begin and end, across."""
    return min(system.left for system in systems), max(system.right for system in systems)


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


def bracketed(page: Page, staves: Sequence[Staff]) -> list[tuple[int, ...]]:
    """The staves each bracket of a page joins, by their index in ``staves``.

    Its hooks differ from font to font; every one has a thick upright line, left of the thin
    one that begins the staves, that is as high as the staves it joins.
    """
    space = full_space(staves)
    found: list[tuple[int, ...]] = []
    for stroke in page.strokes:
        box = stroke.box
        if not 0.3 * space <= box.width <= space or box.height < 6 * space:
            continue
        reached = tuple(
            index
            for index, staff in enumerate(staves)
            if box.top <= staff.lines[2] <= box.bottom
            and 0.1 * space <= staff.left - box.right <= 3 * space
        )
        if len(reached) > 1 and reached not in found:
            found.append(reached)
    return found


_Cover = tuple[Upright, range, bool]
"""A bar line, the staves it joins, and whether it only stands between them."""


def _system(
    staves: Sequence[Staff], indexes: list[int], covers: list[_Cover], space: float
) -> System:
    boundaries: list[Boundary] = []
    for x, width, between in _in_one_place([each for each in covers if each[1][0] in set(indexes)]):
        thick = width > 0.4 * space
        if boundaries and x - boundaries[-1].right < 1.5 * space:
            before = boundaries[-1]
            heavy = before.heavy + thick
            boundaries[-1] = Boundary(before.left, x, heavy > 0, before.count + 1, heavy)
        else:
            boundaries.append(Boundary(x, x, thick, 1, int(thick), between))
    mine = tuple(staves[index] for index in indexes)
    left = min(staff.left for staff in mine)
    kept = tuple(boundary for boundary in boundaries if boundary.left > left + 1.0 * space)
    return System(mine, kept)


def _in_one_place(covers: Iterable[_Cover]) -> list[tuple[float, float, bool]]:
    """The bar lines of a system: the place of each, its width, and whether it is between staves.

    The line of each staff is one of its own on many pages, and thinner on a small staff: lines
    that touch side by side are one.
    """
    lines: list[tuple[float, float, bool]] = []
    for upright, _covered, between in sorted(covers, key=lambda cover: cover[0].x):
        x, width = round(upright.x, 2), upright.width
        if lines and x - lines[-1][0] < max(0.01, (width + lines[-1][1]) / 2 - 0.02):
            before = lines[-1]
            lines[-1] = before[0], max(width, before[1]), between and before[2]
        else:
            lines.append((x, width, between))
    return lines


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
