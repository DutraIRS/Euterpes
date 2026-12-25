"""The heads left over on a page, for the notes that found none.

A note is looked for where its pitch is written. One that homr took for quite another note, as
it does far under a staff, where its own scale ends, is not found there. But homr saw it at its
place along the line: where as many heads are left over on its staff right over or under it as
notes, they are theirs, whatever homr took them for. So are some of the heads of a chord. And
where homr saw a note far from its place, the one head left over in its bar is its own.
"""

from __future__ import annotations

import copy
import math
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence, Set
from dataclasses import dataclass, field
from itertools import combinations
from typing import Any

from euterpes.omr_beams import Head, are_one, stem_of
from euterpes.omr_clefs import is_of_a_clef
from euterpes.omr_heads import Place, centre, is_white
from euterpes.omr_lines import Lines
from euterpes.omr_put_in import ends_a_bar, staff_at
from euterpes.omr_steps import SQUARE

ACROSS = 1.2
"""How far along the line a head may be from where its note was seen, in staff spaces."""
TOGETHER = 2.5
"""How far apart along the line the heads of notes that begin together are at most, in staff
spaces: a second sets one of them aside."""
REACH = 14.0
"""How far over or under its staff a head is looked for, in staff spaces."""
OUTSIDE = 0.15
"""How far beside a head the short lines of the staff it is far from are looked for, in spaces."""
BEGINS = 1.0
"""How far from the beginning of a staff the middle of a head is at least, in staff spaces: what the
line there and the clef close off is nearer."""
CLEF = 4.5
"""How far from the beginning of a staff the pieces of its clef that look like heads are at most, in
staff spaces, where the bracket before it may have passed for the beginning of its lines."""


def with_heads_left_over(
    voice: Sequence[Any],
    chords: Sequence[Sequence[Any]],
    staves: Sequence[Lines],
    heads: tuple[Sequence[Head], Sequence[Head]],
    ink: Any,
    space: float,
) -> list[Any]:
    """The symbols of a part, the notes without a head seen at those left over, where they fit.

    Args:
        voice: The symbols, in homr's order, the other notes seen at their heads.
        chords: The same, those that begin together in one sequence.
        staves: The lines of the page's staves.
        heads: The filled heads of the page, and the white ones.
        ink: The page's ink, true on false. A head far from a staff has the short lines to it.
        space: The staff space.
    """
    printed = {centre(head) for each in heads for head in each}
    taken = {each.image_coordinates for each in voice}
    free = [
        (staff_of(head, staves, ink), is_long, head)
        for is_long, each in enumerate(heads)
        for head in each
        if centre(head) not in taken and is_music(head, staves, ink)
    ]
    moved: dict[int, Any] = {}
    for own in _voices(chords):
        staff = _staff_under(own, printed, staves)
        for notes in own.columns():
            left = [each for each in notes if each.image_coordinates not in printed]
            if not left:
                continue
            across = [each.image_coordinates[0] for each in left]
            here = [
                head
                for at, is_long, head in free
                if at == staff
                and is_long == is_white(left[0])
                and min(abs(centre(head)[0] - x) for x in across) <= ACROSS * space
            ]
            if len(here) > len(left) and _are_a_chord(here, ink, space):
                here = _nearest(left, here)
            if len(here) == len(left):
                moved.update(_met(left, [centre(head) for head in here]))
                free = [each for each in free if each[2] not in here]
        for before, notes, after in _alone_in_their_bars(own, printed, moved):
            here = [
                head
                for at, is_long, head in free
                if (at, is_long) == (staff, is_white(notes[0])) and before < centre(head)[0] < after
            ]
            across = [centre(head)[0] for head in here]
            if len(here) == len(notes) and max(across) - min(across) <= TOGETHER * space:
                moved.update(_met(notes, [centre(head) for head in here]))
    return [moved.get(id(symbol), symbol) for symbol in voice]


@dataclass(slots=True)
class _Voice:
    """The notes of a voice on a line of music, those that begin together in one list.

    Attributes:
        bars: They, bar by bar.
        ends: Where homr saw the bar line after each bar but the last; None for nowhere.
    """

    bars: list[list[list[Any]]] = field(default_factory=lambda: [[]])
    ends: list[float | None] = field(default_factory=list)

    def columns(self) -> list[list[Any]]:
        """The notes, not parted into bars."""
        return [notes for bar in self.bars for notes in bar]


def _voices(chords: Sequence[Sequence[Any]]) -> list[_Voice]:
    """Each voice on each line of music."""
    voices: list[_Voice] = []
    line: dict[str, _Voice] = defaultdict(_Voice)
    ends: list[float | None] = []
    for chord in chords:
        if chord[0].rhythm == "newline":
            voices += line.values()
            line, ends = defaultdict(_Voice), []
        elif ends_a_bar([*chord]):
            place = chord[0].image_coordinates
            ends.append(place[0] if place else None)
        here: dict[str, list[Any]] = {}
        for each in chord:
            if each.rhythm.startswith("note") and each.image_coordinates:
                here.setdefault(each.position, []).append(each)
        for position, notes in here.items():
            own = line[position]
            own.bars += [[] for _ in range(len(ends) + 1 - len(own.bars))]
            own.ends = ends
            own.bars[-1].append(notes)
    return [*voices, *line.values()]


def _staff_under(voice: _Voice, printed: Set[Place], staves: Sequence[Lines]) -> int:
    """The staff that most notes of a voice stand on whose heads were found; -1 where none was."""
    places = [each.image_coordinates for notes in voice.columns() for each in notes]
    on = Counter(staff_at(place, staves) for place in places if place in printed)
    return on.most_common(1)[0][0] if on else -1


def _alone_in_their_bars(
    voice: _Voice, printed: Set[Place], moved: Mapping[int, Any]
) -> Iterator[tuple[float, list[Any], float]]:
    """The notes without a head that are alone in this in their bar, and what they are between.

    That is the notes before and after them that have theirs, or else the bar lines.
    """
    for number, bar in enumerate(voice.bars):
        places = [[moved.get(id(each), each).image_coordinates for each in notes] for notes in bar]
        seen = [[x for x, y in own if (x, y) in printed] for own in places]
        lost = [k for k, own in enumerate(seen) if len(own) < len(places[k])]
        if len(lost) != 1 or seen[lost[0]]:
            continue
        first = voice.ends[number - 1] if number else None
        last = voice.ends[number] if number < len(voice.ends) else None
        before = [x for own in seen[: lost[0]] for x in own] or [first]
        after = [x for own in seen[lost[0] + 1 :] for x in own] or [last]
        yield (
            max((x for x in before if x is not None), default=-math.inf),
            bar[lost[0]],
            min((x for x in after if x is not None), default=math.inf),
        )


def _are_a_chord(heads: Sequence[Head], ink: Any, space: float) -> bool:
    """Whether heads are all on one stem."""
    alone = [stem_of(ink, [head], space) for head in heads]
    return are_one(heads, alone, stem_of(ink, heads, space), space)


def _nearest(notes: Sequence[Any], heads: Sequence[Head]) -> list[Head]:
    """As many heads as there are notes, those that are nearest to them up and down the page."""
    seen = sorted(float(each.image_coordinates[1]) for each in notes)

    def off(way: Iterable[Head]) -> float:
        return sum(abs(centre(head)[1] - y) for head, y in zip(way, seen, strict=True))

    return list(min(combinations(sorted(heads, key=lambda head: head[1]), len(seen)), key=off))


def _met(notes: Sequence[Any], places: Sequence[Place]) -> dict[int, Any]:
    """Each note at a place of its own, the higher ones over the lower."""
    met: dict[int, Any] = {}
    down = sorted(notes, key=lambda each: float(each.image_coordinates[1]))
    for note, place in zip(down, sorted(places, key=lambda each: each[1]), strict=True):
        met[id(note)] = copy.copy(note)
        met[id(note)].image_coordinates = place
    return met


def staff_of(head: Head, staves: Sequence[Lines], ink: Any = None) -> int:
    """The staff a head stands squarely on a line or a space of, the nearest one; -1 for none.

    With the page's ``ink``, true on false, one between two staves is on the one that short lines
    lead from to it, though the other be nearer.
    """
    place = centre(head)
    at = staff_at(place, staves)
    if at < 0:
        return -1
    if ink is not None and not _is_led_to(head, staves[at], ink):
        others = (n for n in (at - 1, at + 1) if 0 <= n < len(staves) and _spans(staves[n], place))
        at = next((n for n in others if _is_led_to(head, staves[n], ink)), at)
    down = staves[at].down(*place)
    square = abs(down - round(down)) <= SQUARE and abs(down) <= 4 + 2 * REACH
    return at if square else -1


def _spans(staff: Lines, place: Place) -> bool:
    """Whether a staff goes on over or under a place."""
    return staff.staff.left <= place[0] <= staff.staff.right


def is_music(head: Head, staves: Sequence[Lines], ink: Any) -> bool:
    """Whether what looks like a head stands at a staff, or short lines lead from one to it.

    A piece of the clef that a staff begins with is none, nor is what stands right at its beginning.
    """
    at = staff_of(head, staves, ink)
    if at < 0 or not _is_led_to(head, staves[at], ink):
        return False
    return is_past_the_clef(head, staves[at : at + 1], ink)


def is_past_the_clef(sign: Head, staves: Sequence[Lines], ink: Any) -> bool:
    """Whether what looks like a sign is no piece of the clef that its staff begins with."""
    at = staff_at(centre(sign), staves)
    if at < 0:
        return True
    x = (centre(sign)[0] - staves[at].staff.left) / staves[at].space
    return x >= CLEF or (x >= BEGINS and not is_of_a_clef(sign, staves[at], ink))


def _is_led_to(head: Head, staff: Lines, ink: Any) -> bool:
    """Whether every short line that a note so far from a staff has is there beside its head."""
    x, y = centre(head)
    down = staff.down(x, y)
    if abs(down) > 4 + 2 * REACH:
        return False
    out = OUTSIDE * staff.space
    columns = [round(at) for at in (head[0] - out, head[2] + out) if 0 <= round(at) < ink.shape[1]]
    for step in range(6, round(abs(down)) + 1, 2):
        row = round(staff.height(x, step if down > 0 else -step))
        if not any(ink[max(row - 1, 0) : row + 3, column].any() for column in columns):
            return False
    return True
