"""Which clef begins a line of music, by its shape on the page.

homr now and then reads a tenor clef for an alto, or a bass clef where a treble one is printed,
and every note of the line may follow. Printed, the three signs are not alike: a bass clef is
three staff spaces tall and a C clef four, the one as high as the staff's upper lines, the other
with its middle on the line it names, and a treble clef is taller than the staff. What is none
of these for certain, in an old print or half worn away, stays what homr read.
"""

from __future__ import annotations

import copy
from bisect import bisect_left
from collections.abc import Callable, Sequence
from functools import cache
from typing import Any

from euterpes.omr_accidentals import without_lines
from euterpes.omr_lines import Lines
from euterpes.omr_put_in import staff_at
from euterpes.omr_steps import CLEF, Reading, as_in_force, hand_of, step_of

BEFORE, BEYOND = 0.5, 6.0
"""From how far before a staff's left end to how far after it its clef stands, in staff spaces."""
NEAR = 2.5
"""How far after a staff's left end its clef begins at most: a note stands farther in."""
OVER = 3.5
"""How far over and under the staff a clef goes at most."""
WIDE = 1.6, 4.0
"""How wide a clef is."""
TALL = {"F": (2.8, 3.4), "C": (3.7, 4.4), "G": (5.8, 8.8)}
"""How tall each clef is; one between two of them is not told."""
OFF = 0.35
"""How far from where it belongs a clef's middle is at most, in steps."""
OF_A_G = -0.5, 1.5
"""How far under the middle line a treble clef's middle is, in steps: lower with an 8 under it."""

ASIDE = 1.5
"""How far to a side of its head homr sees a note, in staff spaces."""

Shown = tuple[str, Lines]
"""A clef as homr names it, and the staff that begins with it."""


def clefs_by_shape(
    ink: Any, staves: Sequence[Lines], sizes: Sequence[int]
) -> Callable[[Sequence[Any]], Callable[[int, str], Shown | None]]:
    """What tells, for a part, the clef printed before a line of one of its hands.

    A part has the same place in each line of music: the first says which, by where homr saw its
    clefs. None is told of a line with more staves than that one or fewer, and of a shape that is
    not told.

    Args:
        ink: The page's ink, true on false.
        staves: The lines of its staves, from the top down.
        sizes: How many staves each line of music has.
    """

    @cache
    def shape(at: int) -> str | None:
        clef = clef_on(ink, staves[at])
        return clef[0] if clef else None

    def of_part(voice: Sequence[Any]) -> Callable[[int, str], Shown | None]:
        places = places_of(voice, staves)

        def shown(line: int, hand: str) -> Shown | None:
            place = places.get(hand, -1)
            if line >= len(sizes) or sizes[line] != sizes[0] or not 0 <= place < sizes[0]:
                return None
            at = sum(sizes[:line]) + place
            name = shape(at)
            return (name, staves[at]) if name else None

        return shown

    return of_part


def places_of(voice: Sequence[Any], staves: Sequence[Lines]) -> dict[str, int]:
    """The staff that each hand of a part has in the first line of music, by its first clef."""
    places: dict[str, int] = {}
    for symbol in voice:
        if symbol.rhythm == "newline":
            break
        if CLEF.match(symbol.rhythm) and symbol.image_coordinates:
            places.setdefault(hand_of(symbol), staff_at(symbol.image_coordinates, staves))
    return places


def clef_on(ink: Any, staff: Lines) -> tuple[str, int] | None:
    """The clef that a staff begins with, and where it ends."""
    import cv2

    space, box = staff.space, staff.staff
    top, left = max(int(box.top - OVER * space), 0), max(int(box.left - BEFORE * space), 0)
    window = ink[top : int(box.bottom + OVER * space), left : int(box.left + BEYOND * space)]
    if not window.size:
        return None
    clear = without_lines(window.astype("uint8"), space)
    _count, _labels, stats, _centres = cv2.connectedComponentsWithStats(clear)
    shapes = [
        (x, y, wide, tall)
        for x, y, wide, tall, _area in stats[1:].tolist()
        if WIDE[0] <= wide / space <= WIDE[1]
        and tall / space >= TALL["F"][0]
        and left + x <= box.left + NEAR * space
    ]
    if not shapes:
        return None
    x, y, wide, tall = min(shapes)
    name = named(tall / space, staff.down(left + x + wide / 2, top + y + tall / 2))
    return (name, left + x + wide) if name else None


def named(tall: float, down: float) -> str | None:
    """The clef that is so tall, in staff spaces, its middle so many steps under the middle line."""
    kind = next((each for each, (low, high) in TALL.items() if low <= tall <= high), None)
    if kind == "G":
        return "clef_G2" if OF_A_G[0] <= down <= OF_A_G[1] else None
    if kind == "F":  # half a space under the line it names
        return "clef_F4" if abs(down + 1) <= OFF else None
    line = round(3 - down / 2)
    if kind == "C" and 1 <= line <= 5 and abs(down - 2 * (3 - line)) <= OFF:
        return f"clef_C{line}"
    return None


def with_clefs_as_printed(
    voice: Sequence[Any],
    shown: Callable[[int, str], Shown | None],
    heads: Sequence[tuple[float, float]],
) -> list[Any]:
    """The symbols homr read of a part, each line begun with the clef that is printed there.

    homr says a clef again only where it takes it for another, so a line may lack one that is
    printed: it is put in. The notes after a clef it had wrong may be right all the same, or be
    wrong with it. They are read by whichever of the two puts more of them at a printed head.

    Args:
        voice: The symbols, in homr's order.
        shown: The clef printed before a line, counted from 0, of a hand, with its staff.
        heads: The middles of the page's heads.
    """
    out: list[Any] = []
    read, true = Reading(), Reading()
    homrs: dict[str, Any] = {}  # the clef each hand has by homr, and by the page
    force: dict[str, Any] = {}
    line, begun = 0, set[str]()
    printed_at = sorted(heads)

    def begin(hand: str, printed: Shown, after: Sequence[Any]) -> None:
        """Have a line go on in the clef printed before it, written where another is in force."""
        name, staff = printed
        if not force[hand].rhythm.startswith(name):
            force[hand] = clef = copy.copy(force[hand])
            clef.rhythm = name
            clef.image_coordinates = staff.staff.left + 2 * staff.space, staff.height(0, 0)
            true.take(clef)
            out.append(clef)
        clefs = homrs[hand], force[hand]
        read.take(clefs[0] if _are_wrong_too(after, clefs, staff, printed_at) else clefs[1])

    for at, symbol in enumerate(voice):
        hand, after = hand_of(symbol), voice[at + 1 :]
        if CLEF.match(symbol.rhythm):
            homrs[hand] = force[hand] = symbol
            printed = shown(line, hand) if hand not in begun else None
            begun.add(hand)
            if printed and not symbol.rhythm.startswith(printed[0]):
                begin(hand, printed, after)
                continue
        read.take(symbol)
        true.take(symbol)
        out.append(as_in_force(symbol, hand, read, true))
        if symbol.rhythm == "newline":
            line, begun = line + 1, set()
            for each in homrs:
                if _begins_with_a_note(after, each) and (printed := shown(line, each)):
                    begin(each, printed, after)
                    begun.add(each)
        elif symbol.rhythm.startswith(("note", "rest")):
            begun.add(hand)
    return out


def _begins_with_a_note(line: Sequence[Any], hand: str) -> bool:
    """Whether a hand has a note or a rest in a line of music before any clef there."""
    for symbol in line:
        if symbol.rhythm == "newline":
            return False
        if hand_of(symbol) == hand and symbol.rhythm.startswith(("clef", "note", "rest")):
            return not symbol.rhythm.startswith("clef")
    return False


def _are_wrong_too(
    after: Sequence[Any],
    clefs: tuple[Any, Any],
    staff: Lines,
    heads: Sequence[tuple[float, float]],
) -> bool:
    """Whether the notes after a clef were read by it as homr had it, not by the one printed.

    Args:
        after: The symbols after it, of which those up to the hand's next clef are asked, on
            the same line.
        clefs: The clef as homr read it, and as it is printed.
        staff: The lines it stands on.
        heads: The middles of the page's heads, from the left.
    """
    hand, at_heads = hand_of(clefs[0]), []
    notes = []
    for symbol in after:
        own = hand_of(symbol) == hand
        if symbol.rhythm == "newline" or (own and CLEF.match(symbol.rhythm)):
            break
        step, seen = step_of(symbol.pitch), symbol.image_coordinates
        if own and step is not None and seen:
            notes.append((step, seen[0]))
    for clef in clefs:
        reading = Reading()
        reading.take(clef)
        middle = reading.middle[hand]
        at_heads.append(sum(_has_a_head(staff, x, middle - step, heads) for step, x in notes))
    return at_heads[0] > at_heads[1]


def _has_a_head(staff: Lines, x: float, down: int, heads: Sequence[tuple[float, float]]) -> bool:
    """Whether a head stands so many steps under the middle line, near a place along a staff."""
    first, last = (bisect_left(heads, (x + aside * staff.space,)) for aside in (-ASIDE, ASIDE))
    return any(abs(staff.down(*head) - down) <= 0.5 for head in heads[first:last])
