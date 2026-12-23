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
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from euterpes.omr_beams import Head, Stem, stem_of
from euterpes.omr_made_up import of_rhythm
from euterpes.omr_picture import runs_of

BESIDE = 0.25, 0.4, 0.55
"""Where the beams at a stem are counted, in staff spaces to each side of it: a beam is there at
every one of them, and what only stands near, an accidental or a finger, is not."""
THICK = 0.3, 0.7
"""How thick a beam is, in staff spaces."""
APART = 0.55, 1.0
"""How far each beam begins from where the one before it does, in staff spaces."""
AT_THE_END = 0.3
"""How far from the end of a stem the first beam starts at most, in staff spaces: the stroke of a
tremolo crosses the stem farther down."""
BARE = 0.18
"""How thick what stands beside a bare stem is at most, in staff spaces: a line of the staff."""
CLEAR = 0.6
"""How far from a chord's nearest head the last beam begins at least, in staff spaces."""
_PLAIN = re.compile(r"note_(\d+)(\.*)")


@dataclass(frozen=True, slots=True)
class Beams:
    """The beams seen at the end of a stem: so many, or at least so many if not ``all`` is seen."""

    count: int
    all: bool

    def may_be(self, count: int) -> bool:
        """Whether there may be so many."""
        return count == self.count if self.all else count >= self.count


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

    def beams_of(notes: Sequence[Any], up: bool | None) -> Beams | None:
        own = [heads[each.image_coordinates] for each in notes]
        stem = stem_of(ink, own, space, up)
        return None if stem is None else beams_at(ink, stem, own, space)

    for chord in chords:
        for notes, up in _each_with_its_stem(_stemmed(chord, heads), beams_of):
            beams = beams_of(notes, up) or Beams(0, all=False)
            for note in notes:
                known = note if beams.may_be(_beams_read(note)) else _as_short_as(note, beams)
                longer[id(note)] = known if up is None else _turned(known, up)
    return [longer.get(id(symbol), symbol) for symbol in voice]


def _each_with_its_stem(
    voices: list[list[Any]],
    beams_of: Callable[[Sequence[Any], bool | None], Beams | None],
) -> Iterator[tuple[list[Any], bool | None]]:
    """The voices of a chord, and the way each one's stem goes where two share a head.

    Such a head has a stem up and another one down, and homr does not say whose is which: each
    voice has the one with as many beams as it was read to be short. Where one is not seen, or
    the head was read twice, there is nothing to tell them by, and they are left out.
    """
    where = [{each.image_coordinates for each in notes} for notes in voices]
    for at, notes in enumerate(voices):
        other = next((k for k, own in enumerate(where) if k != at and own & where[at]), None)
        if other is None:
            yield notes, None
        elif at < other:
            ways = []
            for up in (True, False):
                seen = beams_of(notes, up), beams_of(voices[other], not up)
                read = _beams_read(notes[0]), _beams_read(voices[other][0])
                if seen[0] and seen[1]:
                    wrong = (not seen[0].may_be(read[0])) + (not seen[1].may_be(read[1]))
                    ways.append((wrong, not up))
            if ways:
                _wrong, down = min(ways)
                yield notes, not down
                yield voices[other], down


def _beams_read(note: Any) -> int:
    """How many beams or flags a note was read to have."""
    found = _PLAIN.fullmatch(note.rhythm)
    assert found is not None
    return max(int(found[1]).bit_length() - 3, 0)


def _turned(note: Any, up: bool) -> Any:
    """A note that says which way its stem goes, for its head has another one too."""
    note = copy.copy(note)
    note.turned = up
    return note


def beams_at(ink: Any, stem: Stem, heads: Sequence[Head], space: float) -> Beams:
    """How many beams a stem ends in: 0 where it ends bare.

    A note in the middle of a beam may have more on one side: those it shares with one neighbour.
    So where only one side is to be told, there are at least as many as there.
    """
    sides = [_on_a_side(ink, stem, heads, side, space) for side in (-1, 1)]
    return Beams(max(side.count for side in sides), all=all(side.all for side in sides))


def _on_a_side(ink: Any, stem: Stem, heads: Sequence[Head], side: int, space: float) -> Beams:
    """How many beams are on one side of a stem."""
    counts = []
    for beside in BESIDE:
        column = round(stem.x + side * beside * space)
        if not 0 <= column < ink.shape[1]:
            return Beams(0, all=False)
        counts.append(_under_the_end(ink[:, column], stem, heads, space))
    return Beams(min(each.count for each in counts), all=all(each.all for each in counts))


def _under_the_end(column: Any, stem: Stem, heads: Sequence[Head], space: float) -> Beams:
    """How many beams a column of the page crosses, from the end of a stem to its nearest head.

    Other ink that stands there, a flag or an accidental, may hide some.
    """
    if stem.up:
        start = round(stem.tip - AT_THE_END * space)
        rows = column[max(start, 0) : round(min(head[1] for head in heads))]
    else:
        end = round(stem.tip + AT_THE_END * space)
        rows = column[round(max(head[3] for head in heads)) : end][::-1]
    room = len(rows) - CLEAR * space
    if room < space:
        return Beams(0, all=False)
    last: float | None = None
    count, thin = 0, True
    for first, after in runs_of(rows):
        thick, begins = (after - first + 1) / space, first / space
        if thick < THICK[0]:
            thin = thin and (thick <= BARE or after > room)  # a line, and not a slender flag
            continue
        if first > room or (last is not None and begins - last > APART[1]):
            break  # past the last beam
        if last is None and first > 2 * AT_THE_END * space:
            return Beams(0, all=False)  # a flag, which hangs from the end, or an accidental
        if thick > THICK[1] or (last is not None and begins - last < APART[0]):
            return Beams(count, all=False)
        count, last = count + 1, begins
    return Beams(count, all=thin or count > 0)


def _stemmed(chord: Sequence[Any], heads: Mapping[tuple[float, float], Head]) -> list[list[Any]]:
    """The notes of a chord with black heads, no small ones, by voice."""
    voices: dict[str, list[Any]] = defaultdict(list)
    for each in chord:
        if _PLAIN.fullmatch(each.rhythm) and each.image_coordinates in heads:
            voices[each.position].append(each)
    return list(voices.values())


def _as_short_as(note: Any, beams: Beams) -> Any:
    """A note under so many beams, in the tuplet it is in and with its dots; never a white one."""
    value = 2 ** (2 + beams.count)
    found = _PLAIN.fullmatch(note.rhythm)
    assert found is not None
    number = int(found[1])
    plain = 2 ** (number.bit_length() - 1)  # of a triplet's 12, the 8 it is written as
    if plain <= 2:
        return note
    return of_rhythm(note, f"note_{number * value // plain}{found[2]}")
