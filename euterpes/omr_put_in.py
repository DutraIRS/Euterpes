"""What was not read, put among the symbols of a page where it stands.

The recogniser gives the symbols of a part in a row, line of music after line, those that begin
together joined. What it passed over is seen on the page, on a staff and so far along it: so it
belongs to the hand whose notes are on that staff, between the symbols that stand before it and
after it, or together with those right over or under it.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Mapping, Sequence
from statistics import median
from typing import Any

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
        bars = self._bars[line] if line < len(self._bars) else ()
        places = [_place(group) for group in groups]
        own = [k for k, group in enumerate(groups) if ends_a_bar(group)]
        notes = [self.across(group) for group in groups]
        beside = [between(notes, k, k + 1) for k in own]
        seen = [places[k] for k in own]
        printed = _printed(seen, beside, bars) if len(own) <= len(bars) else seen
        for k, x, (low, high) in zip(own, printed, beside, strict=True):
            places[k] = x if x is not None and low <= x <= high else None
        return places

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

    def _on_staves(self) -> dict[int, Counter[Hand]]:
        notes: dict[int, Counter[Hand]] = {}
        for part, lines in enumerate(self.parts):
            for at, line in enumerate(lines):
                for each in (each for group in line for each in group):
                    if each.image_coordinates in self.heads:
                        staff = staff_at(each.image_coordinates, self.staves)
                        notes.setdefault(staff, Counter())[part, at, each.position[:5]] += 1
        return notes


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
