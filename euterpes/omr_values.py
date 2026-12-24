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
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from statistics import median
from typing import Any

from euterpes.omr_beams import BEAM, Head, Stem, is_at, stem_of
from euterpes.omr_made_up import of_rhythm
from euterpes.omr_picture import runs_of

BESIDE = 0.25, 0.4, 0.55
"""Where the beams at a stem are counted, in staff spaces to each side of it: a beam is there at
every one of them, and what only stands near, an accidental or a finger, is not."""
THICK = BEAM, 0.7
"""How thick a beam is, in staff spaces."""
ACROSS = 1.5
"""How far left of a stem its beam still is, in staff spaces, and nothing else that stands there."""
APART = 0.55, 1.0
"""How far each beam begins from where the one before it does, in staff spaces."""
AT_THE_END = 0.3
"""How far from the end of a stem the first beam starts at most, in staff spaces: the stroke of a
tremolo crosses the stem farther down."""
BARE = 0.18
"""How thick what stands beside a bare stem is at most, in staff spaces: a line of the staff."""
CLEAR = 0.6
"""How far from a chord's nearest head the last beam begins at least, in staff spaces."""

FLAGS = 0.3, 0.4, 0.5
"""How far right of a stem its flags are counted, in staff spaces."""
FLAG = 0.24
"""How thick a flag is there at least: a line of the staff is thinner."""
FROM_THE_HEAD = 0.3
"""How far from its head a stem has flags, in staff spaces."""
DOTTED = 0.2, 2.6
"""From how far to how far right of its head the dots of a note stand, in staff spaces: past the
heads that are set aside beside it."""
DOT_ASIDE = 0.8
"""How far over or under the middle of its head they go at most."""
DOT = 0.28
"""How tall a dot is at least, in staff spaces: a line of the staff is thinner."""
MOST = 5
"""The most beams or flags a note has here: those of a 128th. More of anything are none."""
_PLAIN = re.compile(r"note_(\d+)(\.*)")
_WHOLE = re.compile(r"note_[01]\b")


@dataclass(frozen=True, slots=True)
class Beams:
    """The beams seen at the end of a stem: so many, or at least so many if not ``all`` is seen."""

    count: int
    all: bool

    def may_be(self, count: int) -> bool:
        """Whether there may be so many."""
        return count == self.count if self.all else count >= self.count


def with_heads_as_printed(
    voice: Sequence[Any],
    filled: Mapping[tuple[float, float], Head],
    hollow: Mapping[tuple[float, float], Head],
    ink: Any,
    space: float,
) -> list[Any]:
    """The symbols of a part, no filled head a whole note, and none dotted without a dot by it.

    Args:
        voice: The symbols, each note seen at its head.
        filled: The filled heads of the page, by their middles.
        hollow: The others, by the same.
        ink: The page's ink, true on false.
        space: The staff space.
    """
    out, heads = [], [*filled.values(), *hollow.values()]
    for symbol in voice:
        place = symbol.image_coordinates
        head = filled.get(place) or hollow.get(place)
        if head is not None and is_plain(symbol):
            rhythm = symbol.rhythm
            if place in filled:
                rhythm = _WHOLE.sub("note_4", rhythm)
            if rhythm.endswith(".") and not _may_be_dotted(ink, head, heads, space):
                rhythm = rhythm.rstrip(".")
            if rhythm != symbol.rhythm:
                symbol = of_rhythm(symbol, rhythm)
        out.append(symbol)
    return out


def _may_be_dotted(ink: Any, head: Head, others: Iterable[Head], space: float) -> bool:
    """Whether anything as tall as a dot at least stands where those of a head do, no head."""
    middle, (first, last) = (head[1] + head[3]) / 2, DOTTED
    top, left = max(round(middle - DOT_ASIDE * space), 0), round(head[2] + first * space)
    window = ink[
        top : round(middle + DOT_ASIDE * space) + 1, left : round(head[2] + last * space)
    ].copy()
    for x, y, right, bottom in others:
        if x < left + window.shape[1] and left < right:
            window[max(y - top, 0) : max(bottom - top, 0), max(x - left, 0) : right - left] = False
    return any(
        after - begins + 1 >= DOT * space
        for column in window.T
        for begins, after in runs_of(column)
    )


def with_lengths_as_beamed(
    voice: Sequence[Any],
    chords: Sequence[Sequence[Any]],
    heads: Mapping[tuple[float, float], Head],
    ink: Any,
    space: float,
) -> list[Any]:
    """The symbols of a part, each note under beams as short as they are many.

    One whose stem goes up has no more flags than are seen: what else stands beside a stem only
    adds to them. Those of a stem that goes down run together.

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

    def seen_at(notes: Sequence[Any], up: bool | None, others: Sequence[Head]) -> Beams:
        own = [heads[each.image_coordinates] for each in notes]
        stem = _own_stem(ink, own, others, up, space)
        if stem is None:
            return Beams(0, all=False)
        beams = beams_at(ink, stem, own, space)
        if beams.count or beams.all or not stem.up:
            return beams
        left = ink[:, max(round(stem.x - BESIDE[0] * space), 0)]
        if _under_the_end(left, stem, own, space) != Beams(0, all=True):
            return beams  # a flag hangs on the right alone
        count = flags_at(ink, stem, min(own, key=lambda head: head[1]), space)
        return Beams(count, all=True) if 0 < count < beams_read(notes[0]) else beams

    for chord in chords:
        read = _stemmed(chord, heads)
        voices = [own for notes in read for own in _by_their_stems(notes, read, heads, ink, space)]
        for notes, up in _each_with_its_stem(voices, beams_of):
            beams = seen_at(notes, up, _others_on_its_staff(notes, read, heads))
            for note in notes:
                known = note if beams.may_be(beams_read(note)) else _as_short_as(note, beams)
                longer[id(note)] = known if up is None else _turned(known, up)
    return [longer.get(id(symbol), symbol) for symbol in voice]


def _each_with_its_stem(
    voices: list[list[Any]],
    beams_of: Callable[[Sequence[Any], bool | None], Beams | None],
) -> Iterator[tuple[list[Any], bool | None]]:
    """The voices of a chord, and the way each one's stem goes where two share a head.

    Such a head has a stem up and another one down, and homr does not say whose is which: each
    voice has the one with as many beams as it was read to be short, and where both are alike the
    second voice has that down. Where one is not seen, or the head was read twice, there is
    nothing to tell them by, and they are left out.
    """
    where = [{each.image_coordinates for each in notes} for notes in voices]
    for at, notes in enumerate(voices):
        other = next((k for k, own in enumerate(where) if k != at and own & where[at]), None)
        if other is None:
            yield notes, None
        elif at < other:
            ways, is_second = [], notes[0].position.endswith("2")
            for up in (True, False):
                seen = beams_of(notes, up), beams_of(voices[other], not up)
                read = beams_read(notes[0]), beams_read(voices[other][0])
                if seen[0] and seen[1]:
                    wrong = (not seen[0].may_be(read[0])) + (not seen[1].may_be(read[1]))
                    ways.append((wrong, up == is_second, not up))
            if ways:
                *_wrong, down = min(ways)
                yield notes, not down
                yield voices[other], down


def _by_their_stems(
    notes: list[Any],
    voices: Sequence[Sequence[Any]],
    heads: Mapping[tuple[float, float], Head],
    ink: Any,
    space: float,
) -> list[list[Any]]:
    """The notes that homr has in one voice of a chord, one by one where no stem is at them all.

    A head that has one of its own the other way is on that, however near this one is.
    """
    own = [heads[each.image_coordinates] for each in notes]
    every = [*own, *_others_on_its_staff(notes, voices, heads)]
    stem = stem_of(ink, own, space)
    if len(own) < 2 or (
        stem is not None
        and all(is_at(stem, head, space) for head in own)
        and not any(_other_stem(ink, [head], stem, every, space) for head in own)
    ):
        return [notes]
    return [[each] for each in notes]


def _others_on_its_staff(
    notes: Sequence[Any], voices: Sequence[Sequence[Any]], heads: Mapping[tuple[float, float], Head]
) -> list[Head]:
    """The other heads of a chord on a staff."""
    own = {each.image_coordinates for each in notes}
    return [
        heads[each.image_coordinates]
        for voice in voices
        if voice[0].position[:5] == notes[0].position[:5]
        for each in voice
        if each.image_coordinates not in own
    ]


def _own_stem(
    ink: Any, own: Sequence[Head], others: Sequence[Head], up: bool | None, space: float
) -> Stem | None:
    """The stem of some heads of a chord, told from that of its ``others``.

    Where one voice's lowest head is right over another's highest, its stem seems to start at
    that one: it is then the stem of both, unless the other head has one that goes the other way.
    """
    stem = stem_of(ink, own, space, up)
    if stem is None:
        return stem_of(ink, [*own, *others], space, up) if others else None
    past = [
        head
        for head in others
        if is_at(stem, head, space)
        and (stem.tip < head[1] < own[0][1] if stem.up else own[0][3] < head[3] < stem.tip)
    ]
    if up is None and past:
        return _other_stem(ink, own, stem, [*own, *others], space) or stem
    return stem


def _other_stem(
    ink: Any, own: Sequence[Head], stem: Stem, every: Sequence[Head], space: float
) -> Stem | None:
    """The stem of some heads that goes the other way than one beside them.

    It goes past every head of the chord: heads that touch are as dark from one to the next.
    """
    other = stem_of(ink, own, space, not stem.up)
    if other is None:
        return None
    past = (head[1] - other.tip if other.up else other.tip - head[3] for head in every)
    return other if min(past) > space else None


def is_plain(symbol: Any) -> bool:
    """Whether a symbol is a note, and no small one."""
    return _PLAIN.fullmatch(symbol.rhythm) is not None


def beams_read(note: Any) -> int:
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
    count = max(side.count for side in sides)
    if count > MOST:
        return Beams(0, all=False)
    return Beams(count, all=all(side.all for side in sides))


def flags_at(ink: Any, stem: Stem, head: Head, space: float) -> int:
    """How many flags hang from the end of a stem, on its right whichever way it goes.

    What goes on at its height on the left is none: the short lines under a staff cross the stem.
    """
    near, end = FROM_THE_HEAD * space, FROM_THE_HEAD * space
    first, last = (stem.tip - end, head[1] - near) if stem.up else (head[3] + near, stem.tip + end)
    counts = []
    rows = slice(max(round(first), 0), max(round(last), 0))
    for beside in FLAGS:
        column = min(round(stem.end + beside * space), ink.shape[1] - 1)
        left = ink[rows, max(round(stem.end - beside * space), 0)]
        counts.append(
            sum(
                after - begins + 1 >= FLAG * space and not left[begins : after + 1].all()
                for begins, after in runs_of(ink[rows, column])
            )
        )
    count = int(median(counts))
    return count if count <= MOST else 0


def _on_a_side(ink: Any, stem: Stem, heads: Sequence[Head], side: int, space: float) -> Beams:
    """How many beams are on one side of a stem.

    What stands on its left, and goes no farther than a finger's number or an accidental, is no
    beam; nor is it a flag, which hangs on its right.
    """
    if side < 0 and not _goes_on(ink, stem, heads, space):
        return Beams(0, all=True)
    counts = []
    for beside in BESIDE:
        column = round(stem.end + side * beside * space)
        if not 0 <= column < ink.shape[1]:
            return Beams(0, all=False)
        counts.append(_under_the_end(ink[:, column], stem, heads, space))
    return Beams(min(each.count for each in counts), all=all(each.all for each in counts))


def _goes_on(ink: Any, stem: Stem, heads: Sequence[Head], space: float) -> bool:
    """Whether anything as thick as a beam is so far left of a stem that it may be its beam."""
    column = round(stem.end - ACROSS * space)
    if column < 0:
        return False
    past = 2 * ACROSS * space  # as far as the steepest beam goes up or down on its way there
    first, last = stem.tip - past, float(min(head[1] for head in heads))
    if not stem.up:
        first, last = float(max(head[3] for head in heads)), stem.tip + past
    runs = runs_of(ink[max(round(first), 0) : max(round(last), 0), column])
    return any(after - begins + 1 >= THICK[0] * space for begins, after in runs)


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
