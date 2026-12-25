"""What was not read, put among the symbols of a page where it stands.

The recogniser gives the symbols of a part in a row, line of music after line, those that begin
together joined. What it passed over is seen on the page, on a staff and so far along it: so it
belongs to the hand whose notes are on that staff, between the symbols that stand before it and
after it, or together with those right over or under it.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from statistics import median
from typing import Any

from euterpes.omr_heads import line_of
from euterpes.omr_lines import Lines

Place = tuple[float, float]
Group = list[Any]
"""Symbols that begin together."""
Hand = tuple[int, int, str]
"""A part, a line of music, and which hand."""

SEEN = 0.3
"""What it counts against a printed bar line for each pixel it is from where one was read."""
TOGETHER = 0.8
"""How far to the side what begins together stands at most, in staff spaces."""
STEM = 0.9
"""How far to the side of the middle of a head its stem is at most, in staff spaces."""


AT_ITS_EDGE = 0.25
"""How far from the edge of a head its stem is at most, in staff spaces."""


class Music:
    """The symbols of a page's parts, by line of music and by what begins together.

    Attributes:
        parts: For each part its lines of music, each the groups on it from the left.
        notes: How many notes each hand has on each staff.
        staves: The lines of the page's staves.
        heads: The heads of the page, by their middles.
        space: The staff space.
    """

    def __init__(
        self,
        voices: Sequence[Sequence[Any]],
        staves: Sequence[Lines],
        heads: Mapping[Place, Any],
        bars: Sequence[Sequence[float]],
        space: float,
    ) -> None:
        """Part the symbols of each voice, in homr's order, the notes seen at their heads.

        ``bars`` are where the bar lines of each line of music are printed, from the left.
        """
        self.parts = [_lines_of_music(_together(voice)) for voice in voices]
        self.staves, self.heads, self.space = staves, heads, space
        self._bars = bars
        self.notes = self._on_staves()

    def voices(self) -> list[list[Any]]:
        """The symbols of each part as homr has them, all in a row."""
        return [
            [each for line in lines for group in line for each in _joined(group)]
            for lines in self.parts
        ]

    def groups(self) -> Iterator[tuple[tuple[int, int], Group]]:
        """Every group of the page, each with its part and its line of music."""
        for part, lines in enumerate(self.parts):
            for at, line in enumerate(lines):
                yield from (((part, at), group) for group in line)

    def hand_on(self, staff: int) -> Hand | None:
        """The hand that has most notes on a staff; None where nobody has any."""
        own = self.notes.get(staff)
        return own.most_common(1)[0][0] if own else None

    def places(self, part: int, line: int) -> list[float | None]:
        """Where along a line of music each of its groups is, a bar line where it is printed.

        homr sees a bar line a space off or farther, and none at the end of a line: they are
        those of the printed ones, one after the other, that are between the notes they were read
        between, or least far from there, and then those nearest to where homr saw them. One that
        is not to be found between its notes, as in old music with bar lines between the staves
        only, is nowhere.
        """
        groups = self.parts[part][line]
        places = [_place(group) for group in groups]
        notes = [self.across(group) for group in groups]
        for k, x in self._as_printed(groups, line).items():
            low, high = between(notes, k, k + 1)
            places[k] = x if x is not None and low <= x <= high else None
        return places

    def _as_printed(self, groups: Sequence[Group], line: int) -> dict[int, float | None]:
        """For each bar line among the groups on a line of music the printed one that it is.

        Where homr read more of them than are printed each is where it was seen.
        """
        bars = self._bars[line] if line < len(self._bars) else ()
        own = [k for k, group in enumerate(groups) if ends_a_bar(group)]
        seen = [_place(groups[k]) for k in own]
        if len(own) > len(bars):
            return dict(zip(own, seen, strict=True))
        notes = [self.across(group) for group in groups]
        beside = [between(notes, k, k + 1) for k in own]
        return dict(zip(own, _printed(seen, beside, bars), strict=True))

    def across(self, group: Group) -> float | None:
        """Where along the line the notes of a group are whose heads are known."""
        own = [each.image_coordinates[0] for each in group if each.image_coordinates in self.heads]
        return median(own) if own else None

    def put_in(self, new: Any, hand: Hand) -> int | None:
        """Put a symbol of a hand where it was seen; which group it is in then, None for nowhere.

        It begins with what stands over or under it. It is put nowhere where a bar line may be on
        either side of it, for it is not to be found on the page.
        """
        part, at, position = hand
        line, places, x = self.parts[part][at], self.places(part, at), new.image_coordinates[0]
        where = self.after(hand, x)
        near = [
            (abs(place - x), k)
            for k, place in enumerate(places)
            if place is not None and sounds(line[k]) and abs(place - x) <= TOGETHER * self.space
        ]
        if where is None:
            return None
        if near:
            where = min(near)[1]
            add(line[where], new, position)
        else:
            new.position = position
            line.insert(where, [new])
        return where

    def after(self, hand: Hand, x: float) -> int | None:
        """The number of the first group past a place on a line; None where a bar line may be it."""
        part, at, _position = hand
        line, places = self.parts[part][at], self.places(part, at)
        after = [k for k, place in enumerate(places) if place is not None and place > x]
        before = [k for k, place in enumerate(places) if place is not None and place < x]
        first = before[-1] + 1 if before else min(after, default=0)
        until = min(after, default=first)
        return None if any(ends_a_bar(group) for group in line[first:until]) else first

    def put_in_bar_lines(self) -> None:
        """Put in the printed bar lines that were passed over, between the notes beside them."""
        for lines in self.parts:
            for at, (line, bars) in enumerate(zip(lines, self._bars, strict=False)):
                read = self._as_printed(line, at).values()
                for x in bars if len(read) < len(bars) else ():
                    where = None if x in read else self._before_which(line, x)
                    if where is not None:
                        new = type(line[0][0])("barline")
                        new.image_coordinates = x, self._height(line)
                        line.insert(where, [new])

    def _before_which(self, line: Sequence[Group], x: float) -> int | None:
        """The number of the first group past a bar line that is to be put in; None for nowhere.

        Before the first note there is none, nor a second one between two notes. What stands
        right beside a head is no bar line, but its stem.
        """
        notes = [self.across(group) for group in line]
        before = [k for k, place in enumerate(notes) if place is not None and place < x]
        after = [k for k, place in enumerate(notes) if place is not None and place > x]
        first = before[-1] + 1 if before else len(line)
        until = after[0] if after else len(line) - (line[-1][0].rhythm == "newline")
        if first > until or any(ends_a_bar(group) for group in line[first:until]):
            return None
        middle = self._height(line)
        on = staff_at((x, middle), self.staves)
        if any(
            abs(place[0] - x) <= STEM * self.space and staff_at(place, self.staves) == on
            for place in self.heads
        ):
            return None
        places = [_place(group) for group in line[first:until]]
        past = [k for k, place in enumerate(places, first) if place is not None and place > x]
        return min(past, default=until)

    def _height(self, line: Sequence[Group]) -> float:
        """How far down the page the notes of a line of music stand."""
        places = [each.image_coordinates for group in line for each in group]
        return float(median(place[1] for place in places if place in self.heads))

    def _on_staves(self) -> dict[int, Counter[Hand]]:
        notes: dict[int, Counter[Hand]] = {}
        for hand, group in self.groups():
            for each in (each for each in group if each.image_coordinates in self.heads):
                staff = staff_at(each.image_coordinates, self.staves)
                notes.setdefault(staff, Counter())[*hand, each.position[:5]] += 1
        return notes


def without_stems(
    bars: Sequence[Sequence[float]],
    heads: Iterable[tuple[int, int, int, int]],
    lines: Sequence[tuple[float, float]],
    space: float,
) -> list[list[float]]:
    """Where the bar lines of each line of music are printed, but for the stems among them.

    The stem of a white note may run from the top line of a staff to the bottom one. It stands at
    the edge of the note's head, and no bar line is so near to a note.

    Args:
        bars: Where what looks like a bar line stands on each line of music.
        heads: The heads of the notes that were read.
        lines: The top and bottom of each line of music.
        space: The staff space.
    """
    edges: dict[int, list[float]] = defaultdict(list)
    for left, top, right, bottom in heads:
        edges[line_of((top + bottom) / 2, lines)] += [left, right]
    return [
        [x for x in own if all(abs(x - edge) > AT_ITS_EDGE * space for edge in edges[line])]
        for line, own in enumerate(bars)
    ]


def add(group: Group, new: Any, position: str) -> None:
    """Add a symbol to those it begins with, as a second voice where its hand has one of them."""
    taken = any(each.position == position for each in group)
    new.position = f"{position}2" if taken else position
    group.append(new)


def _together(voice: Sequence[Any]) -> list[Group]:
    """The symbols, those that begin together in one list."""
    groups: list[Group] = []
    joins = False
    for symbol in voice:
        if symbol.rhythm == "chord":
            joins = bool(groups)
        elif joins:
            groups[-1].append(symbol)
            joins = False
        else:
            groups.append([symbol])
    return groups


def _joined(group: Group) -> list[Any]:
    """Symbols that begin together as homr has them in a row."""
    return [each for symbol in group for each in (type(symbol)("chord"), symbol)][1:]


def _lines_of_music(groups: Sequence[Group]) -> list[list[Group]]:
    """The groups by line of music, each line with the sign that ends it."""
    lines: list[list[Group]] = [[]]
    for group in groups:
        lines[-1].append(group)
        if group[0].rhythm == "newline":
            lines.append([])
    return lines


def _printed(
    seen: Sequence[float | None], between: Sequence[tuple[float, float]], bars: Sequence[float]
) -> Sequence[float]:
    """The printed bar line of each that was read, the one nearest to its notes and its place."""
    best: list[tuple[float, tuple[float, ...]]] = [(0.0, ())] * (len(bars) + 1)
    for place, (low, high) in zip(seen, between, strict=True):
        last, best = best, [(math.inf, ())]
        for number, x in enumerate(bars):
            off, chosen = last[number]
            off += max(low - x, x - high, 0.0)
            off += SEEN * abs(place - x) if place is not None else 0.0
            best.append(min(best[-1], (off, (*chosen, x))))
    return best[-1][1]


def between(known: Sequence[float | None], first: int, end: int) -> tuple[float, float]:
    """From where to where on the line is what is not known, by all that is before and after."""
    return (
        max((x for x in known[:first] if x is not None), default=-math.inf),
        min((x for x in known[end:] if x is not None), default=math.inf),
    )


def _place(group: Group) -> float | None:
    """Where along the line some symbols that belong together were seen."""
    own = [each.image_coordinates[0] for each in group if each.image_coordinates]
    return median(own) if own else None


def ends_a_bar(group: Group) -> bool:
    """Whether a group is a bar line, or a sign of repetition that is one as well."""
    rhythm = group[0].rhythm
    return "barline" in rhythm or rhythm.startswith("repeat")


def sounds(group: Group) -> bool:
    """Whether there is a note or a rest in a group."""
    return any(each.rhythm.startswith(("note", "rest")) for each in group)


def staff_at(place: Place, staves: Sequence[Lines]) -> int:
    """The staff a place is on, or least far over or under; -1 where none is there."""
    x, _y = place
    over = [at for at, each in enumerate(staves) if each.staff.left <= x <= each.staff.right]
    return min(over, key=lambda at: abs(staves[at].down(*place)), default=-1)
