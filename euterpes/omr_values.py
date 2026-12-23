"""How long a note is, by the beams at the end of its stem.

homr reads most lengths right, but it guesses how many beams a note is under, above all where
there are three, and gives a flag to a quarter in a bar that wants one. The page is plain about
both: the beams start at the stem, one under the other, and can be counted; and a black head
whose stem ends bare is a quarter.
"""

from __future__ import annotations

import copy
import re
from collections import defaultdict
from collections.abc import Iterator, Mapping, Sequence
from typing import Any

from euterpes.omr_beams import Head, Stem, stem_of
from euterpes.omr_picture import runs_of

BESIDE = 0.25, 0.4, 0.55
"""Where the beams at a stem are counted, in staff spaces to each side of it: a beam is there at
every one of them, and what only stands near, an accidental or a finger, is not."""
THICK = 0.3, 0.7
"""How thick a beam is, in staff spaces."""
APART = 0.55, 1.0
"""How far each beam is from the one before it, middle to middle, in staff spaces."""
AT_THE_END = 0.3
"""How far from the end of a stem the first beam starts at most, in staff spaces: the stroke of a
tremolo crosses the stem farther down."""
BARE = 0.18
"""How thick what stands beside a bare stem is at most, in staff spaces: a line of the staff."""
CLEAR = 0.6
"""How far from a chord's nearest head the beams end, in staff spaces."""
_PLAIN = re.compile(r"note_(\d+)(\.*)")


def with_lengths_as_beamed(
    voice: Sequence[Any],
    chords: Sequence[Sequence[Any]],
    heads: Mapping[tuple[float, float], Head],
    ink: Any,
    space: float,
) -> list[Any]:
    """The symbols of a part, each note under beams as short as they are many.

    Args:
        voice: The symbols, each note seen at its head.
        chords: The same, those that begin together in one sequence.
        heads: The filled heads of the page, by their middles.
        ink: The page's ink, true on false.
        space: The staff space.
    """
    longer: dict[int, Any] = {}
    for notes in _stemmed(chords, heads):
        own = [heads[each.image_coordinates] for each in notes]
        stem = stem_of(ink, own, space)
        if stem is None:
            continue
        beams = beams_at(ink, stem, own, space)
        if beams is not None:
            longer.update({id(note): _as_short_as(note, 2 ** (2 + beams)) for note in notes})
    return [longer.get(id(symbol), symbol) for symbol in voice]


def beams_at(ink: Any, stem: Stem, heads: Sequence[Head], space: float) -> int | None:
    """How many beams a stem ends in: 0 where it ends bare, None where that is not to be told.

    A note in the middle of a beam may have more on one side: those it shares with one neighbour.
    """
    sides = [_on_a_side(ink, stem, heads, side, space) for side in (-1, 1)]
    known = [count for count in sides if count is not None]
    return max(known) if len(known) == 2 or any(known) else None


def _on_a_side(ink: Any, stem: Stem, heads: Sequence[Head], side: int, space: float) -> int | None:
    """How many beams are on one side of a stem; None where other ink stands at its end."""
    counts = []
    for beside in BESIDE:
        column = round(stem.x + side * beside * space)
        if not 0 <= column < ink.shape[1]:
            return None
        counts.append(_under_the_end(ink[:, column], stem, heads, space))
    if None in counts:
        return None
    return min(count for count in counts if count is not None)


def _under_the_end(column: Any, stem: Stem, heads: Sequence[Head], space: float) -> int | None:
    """How many beams a column of the page crosses, from the end of a stem to its nearest head."""
    if stem.up:
        start = round(stem.tip - AT_THE_END * space)
        rows = column[max(start, 0) : round(min(head[1] for head in heads) - CLEAR * space)]
    else:
        end = round(stem.tip + AT_THE_END * space)
        rows = column[round(max(head[3] for head in heads) + CLEAR * space) : end][::-1]
    if len(rows) < space:
        return None
    last: float | None = None
    count, thin = 0, True
    for first, after in runs_of(rows):
        thick, middle = (after - first + 1) / space, (first + after) / 2 / space
        if thick < THICK[0]:
            thin = thin and thick <= BARE  # a line of the staff, and not a slender flag
            continue
        if last is not None and middle - last > APART[1]:
            break  # past the last beam
        if last is None and first > 2 * AT_THE_END * space:
            return None  # a flag, which hangs from the end, or an accidental
        if thick > THICK[1] or (last is not None and middle - last < APART[0]):
            return None
        count, last = count + 1, middle
    return count if count or thin else None


def _stemmed(
    chords: Sequence[Sequence[Any]], heads: Mapping[tuple[float, float], Head]
) -> Iterator[list[Any]]:
    """The notes of each voice that begin together and have black heads, no small ones."""
    for chord in chords:
        voices: dict[str, list[Any]] = defaultdict(list)
        for each in chord:
            if _PLAIN.fullmatch(each.rhythm) and each.image_coordinates in heads:
                voices[each.position].append(each)
        yield from voices.values()


def _as_short_as(note: Any, value: int) -> Any:
    """A note of another value, in the tuplet it is in and with its dots; the same if it has it."""
    found = _PLAIN.fullmatch(note.rhythm)
    assert found is not None
    number = int(found[1])
    plain = 2 ** (number.bit_length() - 1)  # of a triplet's 12, the 8 it is written as
    if plain == value or plain <= 2:
        return note
    note = copy.copy(note)
    note.rhythm = f"note_{number * value // plain}{found[2]}"
    return note
