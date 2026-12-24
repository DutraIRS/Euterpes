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
from euterpes.omr_put_in import staff_at
from euterpes.omr_steps import SQUARE

ACROSS = 1.2
"""How far along the line a head may be from where its note was seen, in staff spaces."""
REACH = 10.0
"""How far over or under its staff a head is looked for, in staff spaces."""
OUTSIDE = 0.15
"""How far beside a head the short lines of the staff it is far from are looked for, in spaces."""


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
        (staff_of(head, staves, ink), is_long, centre(head))
        for is_long, each in enumerate(heads)
        for head in each
        if centre(head) not in taken and _is_music(head, staves, ink)
    ]
    moved: dict[int, Any] = {}
    for own in _voices(chords):
        on = Counter(
            staff_at(each.image_coordinates, staves)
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


def _is_music(head: Head, staves: Sequence[Lines], ink: Any) -> bool:
    """Whether what looks like a head stands at a staff, or short lines lead from one to it."""
    at = staff_of(head, staves, ink)
    return at >= 0 and _is_led_to(head, staves[at], ink)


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
