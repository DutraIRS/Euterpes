"""Which key begins a line of music, by the sharps or flats printed after its clef.

homr now and then reads three flats where five are printed, or a key where none changes, and every
note of the line that the key alters is wrong with it. Printed, nothing on a page is as regular:
the signs of a key stand close behind the clef and behind each other, all of one kind, each on the
line or space that its place in the row has under that clef. A row with anything else in it, or
with a note right behind it that its last sign may belong to, stays what homr read.

In an old print the signs may run into each other, and none is told by itself. But a row of five
is much longer than one of three: where homr says that the key changes, the length of the row
says whether it does.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cache
from statistics import median
from typing import Any

from euterpes.omr_accidentals import Accidental, without_lines
from euterpes.omr_clef_shapes import clef_on, places_of
from euterpes.omr_lines import Lines
from euterpes.omr_steps import KEY, Reading, hand_of, step_of

Box = tuple[int, int, int, int]

FIRST, NEXT = 2.2, 1.0
"""How far behind the clef a key begins at most, and behind each of its signs the next one, in
staff spaces."""
OFF = 0.75
"""How far from its place a sign of a key is at most, in steps."""
ITS_HEAD, TOUCH = 0.9, 0.25
"""How far behind an accidental its head is at most, and how far it may reach over it, in staff
spaces."""
A_FLAT, A_SHARP = 0.93, 1.11
"""How much longer each sign makes a key, in staff spaces."""
CLEARLY = 0.5
"""By how much more, in staff spaces, a row has to be as long as one key than as another."""
LONG = 12.0
"""How far behind its clef a key may reach, in staff spaces: with seven signs, about eight."""
TALL = 1.0
"""How tall what may not be passed over is at least: a dot, or a speck, is none of a key."""
AROUND = 2.0
"""How far over and under the staff a sign of its key may stand, in staff spaces."""

_ON_G = {"#": (-4, -1, -5, -2, 1, -3, 0), "b": (0, -3, 1, -2, 2, -1, 3)}
"""Where the signs of a key stand under a treble clef, in steps under the middle line."""
_LOWER = {"clef_G2": 0, "clef_F4": 2, "clef_C3": 1}
"""How many steps lower they stand under another clef."""
_ON_C4 = {"#": (2, -2, 1, -3, 0, -4, -1), "b": (-1, -4, 0, -3, 1, -2, 2)}
"""Where they stand under a tenor clef, whose sharps go up first."""


@dataclass(frozen=True, slots=True)
class Row:
    """What stands behind a clef where a key does.

    Attributes:
        key: The key that is, in sharps, or in flats under 0; None where that is not certain.
        length: How long the row of signs is, in staff spaces.
    """

    key: int | None
    length: float


def keys_by_shape(
    ink: Any,
    staves: Sequence[Lines],
    sizes: Sequence[int],
    signs: Sequence[Accidental],
    heads: Sequence[Box],
) -> Callable[[Sequence[Any]], Callable[[int], Row | None]]:
    """What tells, for a part, what stands where the key does at the beginning of a line of music.

    No key is told where the part's staves do not say the same, or none of them says any; and
    nothing at all where none begins with a clef that is known.

    Args:
        ink: The page's ink, true on false.
        staves: The lines of its staves, from the top down.
        sizes: How many staves each line of music has.
        signs: The accidentals found on the page.
        heads: Its notes' heads.
    """

    @cache
    def row(at: int) -> Row | None:
        return _row_on(ink, staves[at], signs, heads)

    def of_part(voice: Sequence[Any]) -> Callable[[int], Row | None]:
        places = set(places_of(voice, staves).values())

        def shown(line: int) -> Row | None:
            if line >= len(sizes) or sizes[line] != sizes[0]:
                return None
            first = sum(sizes[:line])
            rows = [own for at in places if 0 <= at < sizes[0] and (own := row(first + at))]
            if not rows:
                return None
            told = {each.key for each in rows if each.key is not None}
            key = told.pop() if len(told) == 1 else None
            return Row(key, median(each.length for each in rows))

        return shown

    return of_part


def _row_on(
    ink: Any, staff: Lines, signs: Sequence[Accidental], heads: Sequence[Box]
) -> Row | None:
    """What stands behind the clef that a staff begins with; None where no clef is known there."""
    clef = clef_on(ink, staff)
    if clef is None:
        return None
    name, right = clef
    row = []
    for box in _ink_behind(ink, staff, right):
        sign = next((each for each in signs if _is_same(each.box, box)), None)
        row.append((box, sign.kind if sign else None, sign.y if sign else 0.0))
    long = length_of([box for box, _kind, _y in row], right, staff.space)
    return Row(key_of(name, right, row, staff, heads), long)


def _ink_behind(ink: Any, staff: Lines, right: float) -> list[Box]:
    """What stands on a staff behind its clef and is as tall as a sign of a key, from the left."""
    import cv2

    space, box = staff.space, staff.staff
    top, left = max(int(box.top - AROUND * space), 0), int(right)
    window = ink[top : int(box.bottom + AROUND * space), left : int(right + LONG * space)]
    if not window.size:
        return []
    clear = without_lines(window.astype("uint8"), space)
    _count, _labels, stats, _centres = cv2.connectedComponentsWithStats(clear)
    return sorted(
        (left + x, top + y, left + x + wide, top + y + tall)
        for x, y, wide, tall, _area in stats[1:].tolist()
        if tall >= TALL * space
    )


def length_of(boxes: Sequence[Box], right: float, space: float) -> float:
    """How long the row that begins behind a clef is, in staff spaces, up to its first gap."""
    begin, edge, reach = None, right, FIRST
    for box in boxes:
        if box[0] > edge + reach * space:
            break
        begin = box[0] if begin is None else begin
        edge, reach = max(edge, box[2]), NEXT
    return 0.0 if begin is None else (edge - begin) / space


def _is_same(one: Box, other: Box) -> bool:
    return all(abs(a - b) <= 2 for a, b in zip(one, other, strict=True))


def key_of(
    clef: str,
    right: float,
    row: Sequence[tuple[Box, str | None, float]],
    staff: Lines,
    heads: Sequence[Box] = (),
) -> int | None:
    """The key whose signs stand in a row behind a clef; None where that is not certain.

    Args:
        clef: The clef, as homr names it.
        right: Where it ends.
        row: What stands behind it, from the left: its box, its kind if it is an accidental, and
            the height that alters.
        staff: The lines it stands on.
        heads: The page's notes' heads.
    """
    kind, count, edge, reach = "", 0, right, FIRST
    for box, is_a, y in row:
        if box[0] > edge + reach * staff.space:
            break
        places = _places(clef, is_a or "")
        if (kind and is_a != kind) or count >= len(places):
            return None
        if abs(staff.down((box[0] + box[2]) / 2, y) - places[count]) > OFF:
            return None
        if _is_of_a_head(box, y, heads, staff.space):
            return None
        kind, count, edge, reach = is_a or "", count + 1, box[2], NEXT
    return -count if kind == "b" else count


def _places(clef: str, kind: str) -> tuple[int, ...]:
    """Where the signs of a key stand under a clef, in their order; none where that is not known."""
    if clef == "clef_C4":
        return _ON_C4.get(kind, ())
    if clef not in _LOWER:
        return ()
    return tuple(down + _LOWER[clef] for down in _ON_G.get(kind, ()))


def _is_of_a_head(box: Box, y: float, heads: Sequence[Box], space: float) -> bool:
    """Whether a head stands so close behind a sign, as high, that the sign may be its own."""
    return any(
        -TOUCH * space <= head[0] - box[2] <= ITS_HEAD * space
        and abs((head[1] + head[3]) / 2 - y) <= space / 2
        for head in heads
    )


def with_keys_as_printed(voice: Sequence[Any], shown: Callable[[int], Row | None]) -> list[Any]:
    """The symbols homr read of a part, each line begun with the key that is printed there.

    homr says a key again only where it takes it for another. One that it has wrong is set right,
    or taken out where the key does not change, and one that a line lacks is put in behind its
    clef; a note that is altered as homr's key has it is altered as the printed one has.

    Args:
        voice: The symbols, in homr's order.
        shown: What stands where the key does in a line, counted from 0.
    """
    out: list[Any] = []
    read, true = Reading(), Reading()
    line, printed, begun, is_known = 0, shown(0), False, False
    for symbol in voice:
        is_key = KEY.match(symbol.rhythm)
        read.take(symbol)
        if is_key and not begun:
            begun = True
            key = _settled(int(is_key[1]), true.key if is_known else None, printed)
            if is_known and key == true.key:
                continue
            symbol = _of_key(symbol, key, symbol.image_coordinates)
        elif not begun and not symbol.rhythm.startswith(("clef", "chord", "newline")):
            begun = True
            if printed and printed.key not in (None, true.key):
                out.append(_of_key(symbol, printed.key))
                true.take(out[-1])
                is_known = True
        is_known |= bool(is_key)
        true.take(symbol)
        out.append(_as_altered(symbol, read, true))
        if symbol.rhythm == "newline":
            line, begun = line + 1, False
            printed = shown(line)
    return out


def _settled(read: int, force: int | None, printed: Row | None) -> int:
    """The key a line begins with where homr read one: by its signs, or by how long they are.

    Args:
        read: The key as homr read it.
        force: The key before it, if there is one.
        printed: What stands there on the page.
    """
    if printed is not None and printed.key is not None:
        return printed.key
    if printed is None or force is None:
        return read
    off, off_before = (abs(printed.length - _length_of_key(key)) for key in (read, force))
    return force if off_before + CLEARLY < off else read


def _length_of_key(key: int) -> float:
    return -key * A_FLAT if key < 0 else key * A_SHARP


def _of_key(symbol: Any, key: int | None, place: Any = None) -> Any:
    """A key signature, in place of a symbol; where on the picture, if homr saw one there."""
    sign = copy.copy(symbol)
    sign.rhythm = f"keySignature_{key}"
    sign.pitch = sign.lift = sign.articulation = sign.slur = sign.position = "."
    sign.image_coordinates = place
    return sign


def _as_altered(symbol: Any, read: Reading, true: Reading) -> Any:
    """A note, altered by the key that is printed where homr altered it by the key it read."""
    step = step_of(symbol.pitch)
    if step is None:
        return symbol
    hand = hand_of(symbol)
    plain, printed = read.lift(hand, step), true.lift(hand, step)
    read.said[hand, step] = symbol.lift
    if symbol.lift == plain != printed:
        symbol = copy.copy(symbol)
        symbol.lift = printed
    true.said[hand, step] = symbol.lift
    return symbol
