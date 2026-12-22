"""Ties and slurs: the curves of a page joined to the notes they join."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from euterpes.core.reading.notes import Chord, Found
from euterpes.core.reading.page import Box, Page
from euterpes.core.reading.staves import System, nearest

_CURVE_CODES = ("MCCCLCCC", "MCCCCCC")


@dataclass(frozen=True, slots=True)
class Arc:
    """A slur's or a tie's curve.

    Attributes:
        left: Its left end, as (x, y).
        right: Its right end.
        up: Whether it bends upward (its middle is higher on the page than its ends).
    """

    left: tuple[float, float]
    right: tuple[float, float]
    up: bool


@dataclass(frozen=True, slots=True)
class Joins:
    """What the curves of a system join.

    Attributes:
        ties: The heads a tie begins at, each as (index of its chord in ``found.chords``,
            index of the head in that chord).
        slur_starts: For the chords a slur begins at, how many: (index of the chord, count).
        slur_stops: The same for the chords a slur ends at.
    """

    ties: frozenset[tuple[int, int]]
    slur_starts: tuple[tuple[int, int], ...]
    slur_stops: tuple[tuple[int, int], ...]


def arcs(page: Page) -> list[Arc]:
    """The slurs' and ties' curves of a page."""
    found: list[Arc] = []
    for stroke in page.strokes:
        if stroke.shape != "curve" or not stroke.filled or stroke.codes not in _CURVE_CODES:
            continue
        first, last = stroke.points[0], stroke.points[3]
        left, right = (first, last) if first[0] <= last[0] else (last, first)
        if right[0] - left[0] < 0.5:
            continue
        controls = (stroke.points[1][1] + stroke.points[2][1]) / 2
        found.append(Arc(left, right, controls < (left[1] + right[1]) / 2))
    return found


def read_joins(page: Page, systems: Sequence[System], index: int, found: Found) -> Joins:
    """The ties and slurs of one system."""
    system = systems[index]
    space = system.space
    chords = found.chords
    if not chords:
        return Joins(frozenset(), (), ())
    first_x = min(chord.x for chord in chords)
    last_x = max(chord.x for chord in chords)
    ties: set[tuple[int, int]] = set()
    starts: Counter[int] = Counter()
    stops: Counter[int] = Counter()
    for arc in arcs(page):
        place = nearest(systems, arc.left[0], (arc.left[1] + arc.right[1]) / 2)
        if place is None or place[0] != index:
            continue
        staff = place[1]
        on_staff = [(n, chord) for n, chord in enumerate(chords) if chord.staff == staff]
        level = abs(arc.left[1] - arc.right[1]) <= 0.15 * space
        tie = _tie(arc, on_staff, space, last_x) if level else None
        if tie is not None:
            ties.add(tie)
            continue
        if level and arc.left[0] < first_x - 0.5 * space:
            continue  # the other half of a tie across a line, or one with nothing to tie to
        _slur(arc, on_staff, space, (first_x, last_x), starts, stops)
    return Joins(frozenset(ties), tuple(sorted(starts.items())), tuple(sorted(stops.items())))


def _tie_start(arc: Arc, on_staff: list[tuple[int, Chord]], space: float) -> tuple[int, int] | None:
    """The head a tie's left end rests against, or None."""
    best: tuple[float, int, int] | None = None
    for number, chord in on_staff:
        for head_number, head in enumerate(chord.heads):
            box = head.glyph.box
            if not box.right - 0.9 * space <= arc.left[0] <= box.right + 1.5 * space:
                continue
            gap = abs(head.glyph.y - arc.left[1])
            if gap <= 1.4 * space and (best is None or gap < best[0]):
                best = (gap, number, head_number)
    return None if best is None else (best[1], best[2])


def _tie(
    arc: Arc, on_staff: list[tuple[int, Chord]], space: float, last_x: float
) -> tuple[int, int] | None:
    start = _tie_start(arc, on_staff, space)
    if start is None:
        return None
    number, head_number = start
    chord = dict(on_staff)[number]
    position = chord.heads[head_number].position
    if _centred(arc.left[0], chord.heads[head_number].glyph.box, space):
        return None  # starts in the middle of its head: a slur between two like notes
    for _, other in on_staff:
        if other.x <= chord.x:
            continue
        for head in other.heads:
            if head.position != position:
                continue
            reach = head.glyph.box.left
            if reach - 1.5 * space <= arc.right[0] <= reach + 0.9 * space:
                between = [
                    c
                    for _n, c in on_staff
                    if chord.x < c.x < other.x and any(h.position == position for h in c.heads)
                ]
                return (number, head_number) if not between else None
    if arc.right[0] > last_x + space:
        return number, head_number
    return None


def _centred(x: float, head: Box, space: float) -> bool:
    """Whether ``x`` is at the middle of a head: where a slur's end is set, a tie's is not."""
    return abs(x - (head.left + head.right) / 2) <= 0.08 * space


def _chord_at(on_staff: list[tuple[int, Chord]], space: float, x: float, y: float) -> int | None:
    best: tuple[float, int] | None = None
    for number, chord in on_staff:
        width = chord.heads[0].glyph.box.width if chord.heads else chord.rest.box.width  # type: ignore[union-attr]
        if abs(chord.x + width / 2 - x) > 1.5 * space:
            continue
        ys = [head.glyph.y for head in chord.heads] or [chord.rest.box.middle_y]  # type: ignore[union-attr]
        gap = min(abs(each - y) for each in ys)
        if best is None or gap < best[0]:
            best = (gap, number)
    return None if best is None else best[1]


def _slur(
    arc: Arc,
    on_staff: list[tuple[int, Chord]],
    space: float,
    edges: tuple[float, float],
    starts: Counter[int],
    stops: Counter[int],
) -> None:
    if arc.right[0] - arc.left[0] < 1.5 * space:
        return
    first_x, last_x = edges
    left = _chord_at(on_staff, space, *arc.left)
    right = _chord_at(on_staff, space, *arc.right)
    by_number = dict(on_staff)
    if left is not None and right is not None and left != right:
        after = [n for n, c in on_staff if c.x > by_number[left].x]
        if by_number[left].small and after and right == after[0]:
            return  # a grace note's own slur: the program draws it itself
        starts[left] += 1
        stops[right] += 1
    elif left is not None and right is None and arc.right[0] > last_x + space:
        starts[left] += 1
    elif right is not None and left is None and arc.left[0] < first_x - 0.5 * space:
        stops[right] += 1
