"""The notes of a page that were passed over.

The recogniser skips a note now and then: most of all where two voices are close together on a
staff, far over or under it, and where a line of music has very many. All after it in its bar
then begins too early, and its tuplet lacks a note. On the page it is plain: a head as large as
the others, squarely on a line or in a space, with a stem. What else is as black or as white and
as round, a letter, a digit, an accidental, is not all of that.

Where a note was read there that has no head, the head is its. Else a note is put in, as long as
the beams or the flags at its stem and the dots beside it say; one on the stem of a chord is of
that chord.
"""

from __future__ import annotations

import copy
import re
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from statistics import median
from typing import Any

from euterpes.omr_beams import Head, Stem, are_one, stem_of
from euterpes.omr_heads import centre, is_white
from euterpes.omr_left_over import is_music, staff_of
from euterpes.omr_lines import Lines
from euterpes.omr_made_up import of_rhythm
from euterpes.omr_picture import opened
from euterpes.omr_put_in import Group, Hand, Music, Place, add
from euterpes.omr_steps import NO_PITCH, NOT_TOLD, step_of
from euterpes.omr_unisons import with_a_head_each
from euterpes.omr_values import beams_at, beams_read, flags_at

ALIKE = 0.12
"""How much larger or smaller than the page's other heads one is at most, as a share."""
IN_REACH = 1.6
"""How far to the side of a head the other heads on its stem are at most, in staff spaces."""

HALF = 2.2
"""How long the stem of a half note is at least, in staff spaces: one that goes away from the staff
is two and a half, and the line beside another ring, that of a letter or of a sign, is shorter."""

AT_ITS_STEM = 0.25
"""How far from the edge of a ring the stem is at most that it is at, in staff spaces."""
A_STEP = 1
"""How many steps the head that a note takes is from its pitch at most."""

NOWHERE = 1.5, 1.0
"""How far from where a note was seen, across and up or down, there is no head but other notes' if
it was made up, in staff spaces."""
THICK = 0.45
"""How thick ink is at least that is of a head, in staff spaces: no stem, line or slur."""
MUCH = 1.2
"""How much of such ink there is at least at a head that was not told, in square staff spaces."""

DOT = 0.2, 0.55
"""How wide and tall a dot is, in staff spaces."""
BESIDE = 0.7
"""How far right of a head, or of the dot before it, a dot begins at most, in staff spaces: those of
a repeat sign after the bar's last note are farther."""
AS_NEAR = 0.25
"""How much farther than another a head is at most that is about as near to a dot, in staff
spaces."""
LEVEL = 0.8
"""How far over or under the middle of its head a dot is at most: that of a note on a line is in
the space beside it."""


@dataclass(frozen=True, slots=True)
class _Page:
    """What the notes passed over are looked for on: the ink, true on false, its dots and heads."""

    ink: Any
    dots: Sequence[Head]
    heads: Sequence[Head]
    space: float

    def has_more(self, place: Place) -> bool:
        """Whether about a place there is as much ink as a head has, without the heads known."""
        import numpy

        (x, y), (wide, tall) = place, (side * self.space for side in NOWHERE)
        left, top = max(round(x - wide), 0), max(round(y - tall), 0)
        window = self.ink[top : round(y + tall), left : round(x + wide)].astype(numpy.uint8)
        for box in self.heads:
            first, high, last, low = (max(at, 0) for at in numpy.subtract(box, [left, top] * 2))
            window[high:low, first:last] = 0
        side = max(round(THICK * self.space), 1)
        thick = opened(window, numpy.ones((side, side), numpy.uint8))
        return bool(thick.sum() >= MUCH * self.space**2)

    def stem(self, *heads: Head) -> Stem | None:
        """The stem that some heads share."""
        return stem_of(self.ink, heads, self.space)

    def rhythm(self, head: Head, stem: Stem | None) -> str:
        """How long a note is, as the page's reader spells it: by its beams, flags and dots.

        Without a ``stem`` that says how long it is a half note.
        """
        length = 2 if stem is None else self.length(head, stem)
        return f"note_{length}{'.' * self.dots_beside(head)}"

    def stems_both_ways(self, head: Head) -> list[Stem]:
        """The stem up from a head and the one down, those of them that are there."""
        stems = (stem_of(self.ink, [head], self.space, up) for up in (True, False))
        return [stem for stem in stems if stem is not None]

    def goes_past(self, stem: Stem, own: Head, others: Iterable[Head]) -> bool:
        """Whether a stem goes on past every other head on its way from its own.

        Heads that touch are as dark from one to the next.
        """
        return not any(
            self.space > (head[1] - stem.tip if stem.up else stem.tip - head[3])
            for head in others
            if head[0] <= stem.x <= head[2]
            and (stem.tip < head[3] < own[3] if stem.up else own[1] < head[1] < stem.tip)
        )

    def is_at_the_stem_of(self, head: Head, ring: Head) -> bool:
        """Whether the stem of a head goes by a ring."""
        (x, y), (own, level) = centre(ring), centre(head)
        if abs(own - x) > 2 * self.space:  # too far for its stem to be at both
            return False
        near = AT_ITS_STEM * self.space
        return any(
            ring[0] - near <= stem.x <= ring[2] + near
            and self.space / 2
            < (y - level if stem.tip > level else level - y)
            <= abs(stem.tip - level)
            for stem in self.stems_both_ways(head)
        )

    def length(self, head: Head, stem: Stem) -> int:
        """Which part of a whole note a black one is, by the beams or the flags at its stem."""
        beams = beams_at(self.ink, stem, [head], self.space)
        many = beams.count
        if not beams.all and not many:
            many = flags_at(self.ink, stem, head, self.space)
        return 4 << many

    def dots_beside(self, head: Head) -> int:
        """How many dots stand in a row right after a head, none nearer to one over or under it.

        One between two heads is the lower one's: a note on a line has its dot over the line.
        """
        edge, (x, y), found = head[2], centre(head), 0
        column = [each[1::2] for each in self.heads if abs(centre(each)[0] - x) < self.space]
        for dot in self.dots:
            level = centre(dot)[1]
            if 0 < dot[0] - edge <= BESIDE * self.space and abs(level - y) <= LEVEL * self.space:
                off = {side: abs(sum(side) / 2 - level) for side in column}
                near = min(off.values()) + AS_NEAR * self.space
                if head[1::2] == max(side for side in column if off[side] <= near):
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

    Two that were read at one head are parted first, for one of them may be the other head's.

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
    _to_their_staves(music, ink)
    page = _Page(ink, _dots(ink, space), [*of_page.values()], space)
    for part in music.parts:
        taken = {each.image_coordinates for voice in voices for each in voice}
        with_a_head_each([group for line in part for group in line], heads, taken, ink, space)
    music.put_in_bar_lines()
    read = [each for voice in voices for each in voice if each.image_coordinates in of_page]
    left = [(each, False) for each in _notes_left(heads[0], read, staves, page)]
    left += [(each, True) for each in _halves_left(heads, read, staves, page)]
    for (head, stem, staff), white in left:
        hand = music.hand_on(staff)
        if hand is None or _joins_a_chord(music, hand, head, white, of_page, page) or stem is None:
            continue
        if _takes_a_head(music, hand, centre(head), white, staves[staff]):
            continue
        if not white or not _lacks_a_head(music, hand, of_page):
            rhythm = page.rhythm(head, None if white else stem)
            music.put_in(_note(music, hand, rhythm, head), hand)
    noted = {each.image_coordinates for _of, group in music.groups() for each in group}
    of_notes = {at: head for at, head in of_page.items() if at in noted}
    for _of, group in music.groups():
        _with_both_voices(group, of_notes, page)
        _with_their_dots(group, of_page, page)
    for lines in music.parts:
        lines[:] = [_without_flags_as_notes(line, heads[0], of_page, page) for line in lines]
    read = [each for _of, group in music.groups() for each in group]
    own = {centre(head) for head in heads[0]} & {each.image_coordinates for each in read}
    for lines in music.parts:
        lines[:] = [_without_made_up(line, own, of_page, page) for line in lines]
    return music.voices()


def _to_their_staves(music: Music, ink: Any) -> None:
    """Give each note that was read in the other hand to the one on whose staff its head stands."""
    for hand, group in music.groups():
        for note in [each for each in group if each.image_coordinates in music.heads]:
            head = music.heads[note.image_coordinates]
            own = music.hand_on(staff_of(head, music.staves, ink))
            if own and own[:2] == hand and own[2] != note.position[:5]:
                group.remove(note)
                add(group, note, own[2])


def _with_both_voices(group: Group, of_notes: Mapping[Place, Head], page: _Page) -> None:
    """Add the second note of each head with a stem up and one down that only one was read at.

    Each is as long as what is at its own stem says. Of two that are not as long as each other
    the dots are the longer one's. The heads are those ``of_notes``, for a piece of a beam between
    two stems may look like one.
    """
    at = Counter(each.image_coordinates for each in group)
    for note in [each for each in group if _is_black(each) and at[each.image_coordinates] == 1]:
        head = of_notes.get(note.image_coordinates)
        if head is None:
            continue
        both = page.stems_both_ways(head)
        stems = [stem for stem in both if page.goes_past(stem, head, of_notes.values())]
        if len(stems) < 2:
            continue
        lengths = [page.length(head, stem) for stem in stems]
        dots, longest = "." * page.dots_beside(head), min(lengths)
        own, other = (f"note_{each}{dots if each == longest else ''}" for each in lengths)
        if lengths[1] == 4 * 2 ** beams_read(note):
            own, other = other, own
        group[group.index(note)] = of_rhythm(note, own)
        new, hand = of_rhythm(note, other), note.position[:5]
        new.position = hand if note.position != hand else f"{hand}2"
        group.append(new)


def _with_their_dots(group: Group, of_page: Mapping[Place, Head], page: _Page) -> None:
    """Give each note with a dot beside its head as many as there are.

    Of two notes at one head they are the longer one's. One that was read with dots and has none
    keeps them: a note's dots may be faint, but not one of two.
    """
    for place in {each.image_coordinates for each in group} & of_page.keys():
        long = {
            int(each.rhythm.rstrip(".").removeprefix("note_")): each
            for each in group
            if each.image_coordinates == place and re.fullmatch(r"note_\d+\.*", each.rhythm)
        }
        seen = page.dots_beside(of_page[place])
        if long and 0 < seen != max(each.rhythm.count(".") for each in long.values()):
            note = long[min(long)]
            group[group.index(note)] = of_rhythm(note, note.rhythm.rstrip(".") + "." * seen)


def _without_flags_as_notes(
    line: list[Group], black: Sequence[Head], of_page: Mapping[Place, Head], page: _Page
) -> list[Group]:
    """A line of music without the white notes read at what two flags and their stem close off.

    homr gives them no pitch, for they stand on no line and in no space.
    """

    def is_of_flags(note: Any) -> bool:
        of_none = is_white(note) and note.pitch in NO_PITCH
        ring = of_page.get(note.image_coordinates) if of_none else None
        return ring is not None and any(page.is_at_the_stem_of(head, ring) for head in black)

    kept = [[each for each in group if not is_of_flags(each)] for group in line]
    return [group for group in kept if group]


def _without_made_up(
    line: list[Group], own: set[Place], of_page: Mapping[Place, Head], page: _Page
) -> list[Group]:
    """A line of music without the black notes that were read where the page has no head for them.

    There is none but those that are other notes' ``own``, and no ink that may be one. Nor has it
    those that were read twice: one that has no head, beside the head of another note of its
    pitch. That says nothing of a hand most of whose notes are at no head: its heads are
    of another shape, or homr saw them all elsewhere. Nor of a white note, for a white head is
    harder to find.
    """
    black = [each for group in line for each in group if _is_black(each)]
    at_a_head = Counter(each.position[:5] for each in black if each.image_coordinates in of_page)
    of_hand = Counter(each.position[:5] for each in black)
    read = {(each.image_coordinates, each.pitch, each.position[:5]) for each in black}

    def is_made_up(note: Any) -> bool:
        x, y = note.image_coordinates
        wide, tall = (side * page.space for side in NOWHERE)
        around = {at for at in of_page if abs(at[0] - x) <= wide and abs(at[1] - y) <= tall}
        twice = any((head, note.pitch, note.position[:5]) in read for head in around)
        return (x, y) not in of_page and (twice or (around <= own and not page.has_more((x, y))))

    made_up = {
        id(each)
        for each in black
        if 2 * at_a_head[each.position[:5]] > of_hand[each.position[:5]] and is_made_up(each)
    }
    kept = [[each for each in group if id(each) not in made_up] for group in line]
    return [group for group in kept if group]


def _is_plain(symbol: Any) -> bool:
    """Whether a symbol is a note of a known pitch and place, and no small one."""
    return bool(
        symbol.rhythm.startswith("note_")
        and "G" not in symbol.rhythm
        and symbol.image_coordinates
        and step_of(symbol.pitch) is not None
    )


def _is_black(symbol: Any) -> bool:
    """Whether a symbol is such a note with a black head."""
    return _is_plain(symbol) and not is_white(symbol)


def _halves_left(
    heads: tuple[Sequence[Head], Sequence[Head]],
    read: Sequence[Any],
    staves: Sequence[Lines],
    page: _Page,
) -> Iterator[tuple[Head, Stem | None, int]]:
    """The white heads that no note has, like those of the half notes that were read.

    A stem that bears a filled head bears no white one: a ring at it is what beams or flags close
    off.
    """
    black, white = heads
    halves = [each for each in read if each.rhythm.startswith("note_2") and is_white(each)]
    taken = {each.image_coordinates for each in read}
    like = {each.image_coordinates for each in halves}
    left = [head for head in white if centre(head) in like or centre(head) not in taken]
    for head, stem, staff in _notes_left(left, halves, staves, page):
        y = centre(head)[1]
        if stem is None or (
            abs(stem.tip - y) >= HALF * page.space
            and not any(page.is_at_the_stem_of(each, head) for each in black)
        ):
            yield head, stem, staff


def _lacks_a_head(music: Music, hand: Hand, of_page: Mapping[Place, Head]) -> bool:
    """Whether a white note of a hand on its line of music was seen at no head: any may be its."""
    part, line, position = hand
    return any(
        is_white(each) and each.position[:5] == position and each.image_coordinates not in of_page
        for group in music.parts[part][line]
        for each in group
        if each.rhythm.startswith("note") and "G" not in each.rhythm
    )


def _notes_left(
    heads: Sequence[Head], read: Sequence[Any], staves: Sequence[Lines], page: _Page
) -> Iterator[tuple[Head, Stem | None, int]]:
    """The heads like those of notes that no note has, with their stems and staves.

    How large a head is here the notes that were read tell. One without a stem of its own is a
    note's only if it is on that of a chord.
    """
    taken = {each.image_coordinates for each in read}
    known = [_size(head, staves) for head in heads if centre(head) in taken]
    if not known:
        return
    usual = [median(sizes) for sizes in zip(*known, strict=True)]
    left = [
        (head, page.stem(head), staff_of(head, staves, page.ink))
        for head in sorted(heads)
        if centre(head) not in taken
        and is_music(head, staves, page.ink)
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
    music: Music, hand: Hand, head: Head, white: bool, of_page: Mapping[Any, Head], page: _Page
) -> bool:
    """Add a head to the chord of its kind whose stem it is on; whether there is one."""
    part, line, _position = hand
    for group in music.parts[part][line]:
        for at, each in enumerate(group):
            other = of_page.get(each.image_coordinates)
            if other is None or is_white(each) != white:
                continue
            near = abs(centre(other)[0] - centre(head)[0]) <= IN_REACH * page.space
            alone = [page.stem(head), page.stem(other)] if near else []
            if near and are_one((head, other), alone, page.stem(head, other), page.space):
                new = _note(music, hand, each.rhythm, head)
                new.position = each.position
                group.insert(at + 1, new)
                return True
    return False


def _takes_a_head(music: Music, hand: Hand, place: Place, white: bool, staff: Lines) -> bool:
    """Have a note without a head take one of its kind that is left over; whether there is one.

    homr read the notes in order, and where many are alike they may all be seen at the head of the
    one before, or after. So those between the note and the head move on by one, if each comes to
    a head as near to its own pitch as before.
    """
    line = _one_by_one(music, hand, white)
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


def _one_by_one(music: Music, hand: Hand, white: bool) -> list[tuple[Any, float | None]]:
    """The notes of a hand with one kind of head that begin alone on a line of music.

    Each with where its head is on the line.
    """
    part, at, position = hand
    line = []
    for group in music.parts[part][at]:
        own = [
            each
            for each in group
            if _is_plain(each) and is_white(each) == white and each.position[:5] == position
        ]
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
