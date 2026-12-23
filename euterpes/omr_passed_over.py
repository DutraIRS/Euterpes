"""The notes of a page that were passed over.

The recogniser skips a note now and then: most of all where two voices are close together on a
staff, far over or under it, and where a line of music has very many. All after it in its bar
then begins too early, and its tuplet lacks a note. On the page it is plain: a black head as
large as the others, squarely on a line or in a space, with a stem. What else is as black and as
round, a letter, a digit, an accidental, is not all of that.

Where a note was read there that has no head, the head is its. Else a note is put in, as long as
the beams or the flags at its stem and the dots beside it say; one on the stem of a chord is of
that chord.
"""

from __future__ import annotations

import copy
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from statistics import median
from typing import Any

from euterpes.omr_beams import Head, Stem, are_one, stem_of
from euterpes.omr_heads import centre, is_white
from euterpes.omr_left_over import staff_of
from euterpes.omr_lines import Lines
from euterpes.omr_picture import runs_of
from euterpes.omr_put_in import Group, Hand, Music, Place
from euterpes.omr_steps import NOT_TOLD, step_of
from euterpes.omr_values import beams_at

ALIKE = 0.12
"""How much larger or smaller than the page's other heads one is at most, as a share."""
IN_REACH = 1.6
"""How far to the side of a head the other heads on its stem are at most, in staff spaces."""

A_STEP = 1
"""How many steps the head that a note takes is from its pitch at most."""

NOWHERE = 1.5, 1.0
"""How far from where a note was seen, across and up or down, there is no head if it was made up,
in staff spaces."""

FLAGS = 0.3, 0.4, 0.5
"""How far right of a stem its flags are counted, in staff spaces."""
THICK = 0.24
"""How thick a flag is there at least: a line of the staff is thinner."""
FROM_THE_HEAD = 0.3
"""How far from its head a stem has flags, in staff spaces."""

DOT = 0.2, 0.55
"""How wide and tall a dot is, in staff spaces."""
BESIDE = 1.2
"""How far right of a head, or of the dot before it, a dot begins at most, in staff spaces."""
LEVEL = 0.8
"""How far over or under the middle of its head a dot is at most: that of a note on a line is in
the space beside it."""


@dataclass(frozen=True, slots=True)
class _Page:
    """What the notes passed over are looked for on: the ink, true on false, and its dots."""

    ink: Any
    dots: Sequence[Head]
    space: float

    def stem(self, *heads: Head) -> Stem | None:
        """The stem that some heads share."""
        return stem_of(self.ink, heads, self.space)

    def rhythm(self, head: Head, stem: Stem) -> str:
        """How long a black note is, as the page's reader spells it: by its beams, flags, dots."""
        beams = beams_at(self.ink, stem, [head], self.space)
        many = beams.count if beams.all or beams.count else self._flags(head, stem)
        return f"note_{4 * 2**many}{'.' * self._dots_beside(head)}"

    def _flags(self, head: Head, stem: Stem) -> int:
        """How many flags hang from the end of a stem, on its right whichever way it goes."""
        near, end = FROM_THE_HEAD * self.space, FROM_THE_HEAD * self.space
        first, last = (
            (stem.tip - end, head[1] - near) if stem.up else (head[3] + near, stem.tip + end)
        )
        counts = []
        for beside in FLAGS:
            column = min(round(stem.x + beside * self.space), self.ink.shape[1] - 1)
            runs = runs_of(self.ink[max(round(first), 0) : max(round(last), 0), column])
            counts.append(sum(after - begins + 1 >= THICK * self.space for begins, after in runs))
        return int(median(counts))

    def _dots_beside(self, head: Head) -> int:
        """How many dots stand in a row right after a head."""
        edge, middle, found = head[2], centre(head)[1], 0
        for dot in self.dots:
            level = abs(centre(dot)[1] - middle) <= LEVEL * self.space
            if level and 0 < dot[0] - edge <= BESIDE * self.space:
                edge, found = dot[2], found + 1
        return found


def with_notes_passed_over(
    voices: Sequence[Sequence[Any]],
    staves: Sequence[Lines],
    heads: tuple[Sequence[Head], Sequence[Head]],
    bars: Sequence[Sequence[float]],
    ink: Any,
    space: float,
) -> list[list[Any]]:
    """The symbols of each part with the notes whose heads are on the page and that were not read.

    Args:
        voices: The symbols of each part, in homr's order, the notes seen at their heads.
        staves: The lines of the page's staves.
        heads: The filled heads of the page, and the white ones.
        bars: Where the bar lines of each line of music are printed, from the left.
        ink: The page's ink, true on false.
        space: The staff space.
    """
    voices = [[copy.copy(each) for each in voice] for voice in voices]
    of_page = {centre(head): head for own in heads for head in own}
    music = Music(voices, staves, of_page, bars, space)
    page = _Page(ink, _dots(ink, space), space)
    taken = {each.image_coordinates for voice in voices for each in voice}
    for head, stem, staff in _notes_left(heads[0], taken, staves, page):
        hand = music.hand_on(staff)
        if hand is None or _joins_a_chord(music, hand, head, of_page, page):
            continue
        if stem is not None and not _takes_a_head(music, hand, centre(head), staves[staff]):
            music.put_in(_note(music, hand, page.rhythm(head, stem), head), hand)
    for lines in music.parts:
        lines[:] = [_without_made_up(line, of_page, space) for line in lines]
    return music.voices()


def _without_made_up(line: list[Group], of_page: Mapping[Place, Head], space: float) -> list[Group]:
    """A line of music without the black notes that were read where the page has no head.

    Nor has it those that were read twice: one that has no head, beside the head of another note
    of its pitch. That says nothing of a hand most of whose notes are at no head: its heads are
    of another shape, or homr saw them all elsewhere. Nor of a white note, for a white head is
    harder to find.
    """
    black = [each for group in line for each in group if _is_black(each)]
    at_a_head = Counter(each.position[:5] for each in black if each.image_coordinates in of_page)
    of_hand = Counter(each.position[:5] for each in black)
    read = {(each.image_coordinates, each.pitch, each.position[:5]) for each in black}

    def is_made_up(note: Any) -> bool:
        x, y = note.image_coordinates
        around = [
            head
            for head in of_page
            if abs(head[0] - x) <= NOWHERE[0] * space and abs(head[1] - y) <= NOWHERE[1] * space
        ]
        twice = any((head, note.pitch, note.position[:5]) in read for head in around)
        return not around or ((x, y) not in of_page and twice)

    made_up = {
        id(each)
        for each in black
        if 2 * at_a_head[each.position[:5]] > of_hand[each.position[:5]] and is_made_up(each)
    }
    kept = [[each for each in group if id(each) not in made_up] for group in line]
    return [group for group in kept if group]


def _is_black(symbol: Any) -> bool:
    """Whether a symbol is a note of a known pitch and place with a black head, and no small one."""
    return bool(
        symbol.rhythm.startswith("note_")
        and "G" not in symbol.rhythm
        and not is_white(symbol)
        and symbol.image_coordinates
        and step_of(symbol.pitch) is not None
    )


def _notes_left(
    black: Sequence[Head], taken: set[Any], staves: Sequence[Lines], page: _Page
) -> Iterator[tuple[Head, Stem | None, int]]:
    """The heads like those of notes that no note has, with their stems and staves.

    How large a head is here the notes that were read tell. One without a stem of its own is a
    note's only if it is on that of a chord.
    """
    known = [_size(head, staves) for head in black if centre(head) in taken]
    if not known:
        return
    usual = [median(sizes) for sizes in zip(*known, strict=True)]
    left = [
        (head, page.stem(head), staff_of(head, staves))
        for head in sorted(black)
        if centre(head) not in taken
        and all(
            abs(size / own - 1) <= ALIKE
            for size, own in zip(_size(head, staves), usual, strict=True)
        )
    ]
    for by_itself in (True, False):  # a chord nobody read begins with a head at its stem's end
        for head, stem, staff in left:
            if staff >= 0 and (stem is not None) == by_itself:
                yield head, stem, staff


def _size(head: Head, staves: Sequence[Lines]) -> tuple[float, float]:
    """How wide and tall a head is, in the spaces of the staff it is on."""
    staff = staff_of(head, staves)
    space = staves[staff].space if staff >= 0 else staves[0].space
    return (head[2] - head[0]) / space, (head[3] - head[1]) / space


def _joins_a_chord(
    music: Music, hand: Hand, head: Head, of_page: Mapping[Any, Head], page: _Page
) -> bool:
    """Add a head to the chord whose stem it is on; whether there is one."""
    part, line, _position = hand
    for group in music.parts[part][line]:
        for at, each in enumerate(group):
            other = of_page.get(each.image_coordinates)
            if other is None:
                continue
            near = abs(centre(other)[0] - centre(head)[0]) <= IN_REACH * page.space
            alone = [page.stem(head), page.stem(other)] if near else []
            if near and are_one((head, other), alone, page.stem(head, other), page.space):
                new = _note(music, hand, each.rhythm, head)
                new.position = each.position
                group.insert(at + 1, new)
                return True
    return False


def _takes_a_head(music: Music, hand: Hand, place: Place, staff: Lines) -> bool:
    """Have a note without a head take one that is left over; whether there is such a note.

    homr read the notes in order, and where many are alike they may all be seen at the head of the
    one before, or after. So those between the note and the head move on by one, if each comes to
    a head as near to its own pitch as before.
    """
    line = _one_by_one(music, hand)
    middle = _middle_line(line, staff)
    before = [k for k, (each, x) in enumerate(line) if x is not None and x < place[0]]
    end = before[-1] + 1 if before else 0
    chains = []
    first = next((k for k in reversed(range(end)) if line[k][1] is None), None)
    if first is not None:
        chains.append(line[first:end])
    last = next((k for k in range(end, len(line)) if line[k][1] is None), None)
    if last is not None:
        chains.append(line[end : last + 1][::-1])
    for chain in sorted(chains, key=len):
        notes = [note for note, _x in chain]
        heads = [note.image_coordinates for note in notes[1:]]
        off = [_off(note, head, staff, middle) for note, head in zip(notes[1:], heads, strict=True)]
        moved = [
            _off(note, head, staff, middle)
            for note, head in zip(notes, [*heads, place], strict=True)
        ]
        if max(moved) <= A_STEP and sum(moved) <= sum(off):
            for note, head in zip(notes, [*heads, place], strict=True):
                note.image_coordinates = head
            return True
    return False


def _one_by_one(music: Music, hand: Hand) -> list[tuple[Any, float | None]]:
    """The black notes of a hand on a line of music that begin alone, and where the heads are."""
    part, at, position = hand
    line = []
    for group in music.parts[part][at]:
        own = [each for each in group if _is_black(each) and each.position[:5] == position]
        if len(own) == 1:
            line.append((own[0], music.across(own)))
    return line


def _middle_line(line: Sequence[tuple[Any, float | None]], staff: Lines) -> int:
    """The step on the middle line of a staff, as most of its notes at a head say."""
    said = Counter(
        (step_of(note.pitch) or 0) + round(staff.down(*note.image_coordinates))
        for note, x in line
        if x is not None
    )
    return said.most_common(1)[0][0] if said else 0


def _off(note: Any, head: Place, staff: Lines, middle: int) -> int:
    """How many steps a note's pitch is from the one that a head's place says."""
    return abs((step_of(note.pitch) or 0) + round(staff.down(*head)) - middle)


def _note(music: Music, hand: Hand, rhythm: str, head: Head) -> Any:
    """A note at a head; which one it is its place on the staff tells later."""
    part, line, position = hand
    kind = type(music.parts[part][line][0][0])
    new = kind(rhythm, "C4", NOT_TOLD, "_", "_", position)
    new.image_coordinates = centre(head)
    return new


def _dots(ink: Any, space: float) -> list[Head]:
    """What is as large as a dot on the page, from the left."""
    import cv2

    count, _labels, stats, _centres = cv2.connectedComponentsWithStats(ink.astype("uint8"))
    low, high = (side * space for side in DOT)
    return sorted(
        (x, y, x + width, y + height)
        for x, y, width, height, _area in stats[1:count].tolist()
        if low <= width <= high and low <= height <= high
    )
