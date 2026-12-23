"""The heads left over on a page, for the notes that found none.

A note is looked for where its pitch is written. One that homr took for quite another note, as
it does far under a staff, where its own scale ends, is not found there. But homr saw it at its
place along the line: where as many heads are left over on its staff right over or under it as
notes, they are theirs, whatever homr took them for.
"""

from __future__ import annotations

import copy
from collections import Counter
from collections.abc import Sequence
from typing import Any

from euterpes.omr_beams import Head
from euterpes.omr_heads import Place, centre, is_white
from euterpes.omr_lines import Lines
from euterpes.omr_steps import SQUARE

ACROSS = 1.2
"""How far along the line a head may be from where its note was seen, in staff spaces."""
REACH = 7.0
"""How far over or under its staff a head is looked for, in staff spaces."""


def with_heads_left_over(
    voice: Sequence[Any],
    chords: Sequence[Sequence[Any]],
    staves: Sequence[Lines],
    heads: tuple[Sequence[Head], Sequence[Head]],
    space: float,
) -> list[Any]:
    """The symbols of a part, the notes without a head seen at those left over, where they fit.

    Args:
        voice: The symbols, in homr's order, the other notes seen at their heads.
        chords: The same, those that begin together in one sequence.
        staves: The lines of the page's staves.
        heads: The filled heads of the page, and the white ones.
        space: The staff space.
    """
    printed = {centre(head) for each in heads for head in each}
    taken = {each.image_coordinates for each in voice}
    free = [
        (_staff_of(head, staves), is_long, centre(head))
        for is_long, each in enumerate(heads)
        for head in each
        if centre(head) not in taken
    ]
    moved: dict[int, Any] = {}
    for own in _voices(chords):
        on = Counter(
            _nearest(each.image_coordinates, staves)
            for notes in own
            for each in notes
            if each.image_coordinates in printed
        )
        staff = on.most_common(1)[0][0] if on else -1
        for notes in own:
            left = [each for each in notes if each.image_coordinates not in printed]
            if not left or staff < 0:
                continue
            x = left[0].image_coordinates[0]
            here = [
                place
                for at, is_long, place in free
                if at == staff
                and is_long == is_white(left[0])
                and abs(place[0] - x) <= ACROSS * space
            ]
            if len(here) == len(left):
                moved.update(_met(left, here))
                free = [each for each in free if each[2] not in here]
    return [moved.get(id(symbol), symbol) for symbol in voice]


def _voices(chords: Sequence[Sequence[Any]]) -> list[list[list[Any]]]:
    """The notes of each voice on each line of music, those that begin together in one list."""
    voices: list[list[list[Any]]] = []
    line: dict[str, list[list[Any]]] = {}
    for chord in chords:
        if chord[0].rhythm == "newline":
            line = {}
        here: dict[str, list[Any]] = {}
        for each in chord:
            if each.rhythm.startswith("note") and each.image_coordinates:
                here.setdefault(each.position, []).append(each)
        for position, notes in here.items():
            if position not in line:
                line[position] = []
                voices.append(line[position])
            line[position].append(notes)
    return voices


def _met(notes: Sequence[Any], places: Sequence[Place]) -> dict[int, Any]:
    """Each note at a place of its own, the higher ones over the lower."""
    met: dict[int, Any] = {}
    down = sorted(notes, key=lambda each: float(each.image_coordinates[1]))
    for note, place in zip(down, sorted(places, key=lambda each: each[1]), strict=True):
        met[id(note)] = copy.copy(note)
        met[id(note)].image_coordinates = place
    return met


def _staff_of(head: Head, staves: Sequence[Lines]) -> int:
    """The staff a head stands squarely on a line or a space of, the nearest one; -1 for none."""
    place = centre(head)
    at = _nearest(place, staves)
    if at < 0:
        return -1
    down = staves[at].down(*place)
    square = abs(down - round(down)) <= SQUARE and abs(down) <= 4 + 2 * REACH
    return at if square else -1


def _nearest(place: Place, staves: Sequence[Lines]) -> int:
    """The staff a place is on, or least far over or under; -1 where none is there."""
    x, _y = place
    over = [at for at, each in enumerate(staves) if each.staff.left <= x <= each.staff.right]
    return min(over, key=lambda at: abs(staves[at].down(*place)), default=-1)
