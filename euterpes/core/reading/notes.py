"""Notes and rests: the signs of a system joined into chords.

A chord is the note heads on one stem (or a lone head, or a rest) with its written value, its
dots and each head's accidental. Pitch and time come later: here a head only knows its staff
and its height on it.
"""

from __future__ import annotations

from bisect import bisect_right
from collections import Counter
from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from functools import lru_cache
from itertools import pairwise
from math import dist, inf

from euterpes.core.reading import names
from euterpes.core.reading.along import Along
from euterpes.core.reading.joined import Joined
from euterpes.core.reading.page import Box, Glyph, Page, once_a_page
from euterpes.core.reading.staves import (
    Boundary,
    Staff,
    System,
    Upright,
    nearest,
    thin_uprights,
)


@dataclass(frozen=True, slots=True)
class Head:
    """One note head of a chord.

    Attributes:
        glyph: The head's sign on the page.
        position: Its height on its staff: 0 on the middle line, 1 for each half space upward.
        alter: What an accidental before it asks (1 a sharp, -1 a flat, 0 a natural, 2, -2);
            None when it has none.
        dot: Where its dot stands: 1 half a space over it, -1 under it; 0 level with it, or none.
        over: What a small accidental set over the note asks, which is an editor's: it is for this
            note alone. None when there is none.
    """

    glyph: Glyph
    position: int
    alter: int | None = None
    dot: int = 0
    over: int | None = None


@lru_cache(maxsize=64)
def written_length(value: int, dots: int = 0) -> Fraction:
    """How long a note value lasts with its dots, a whole note being 1; ``value`` as in Chord."""
    base = Fraction(1, 2**value) if value >= 0 else Fraction(2**-value)
    return base * (2 - Fraction(1, 2**dots))


@dataclass(frozen=True, slots=True)
class Chord:
    """The heads on one stem, or a lone head, or a rest, with its written value.

    Attributes:
        x: Where it stands: the left edge of its leftmost head, or of the rest.
        staff: Which staff of its system it is on, from 0.
        heads: Its heads, the lowest first; none for a rest.
        rest: The rest's sign; None for notes.
        value: Its note value: 0 a whole note, 1 a half, 2 a quarter, 3 an eighth, and so on;
            -1 a double whole note.
        dots: How many dots lengthen it.
        stem: 1 when its stem goes up, -1 down, 0 when it has none.
        small: Whether it is set small: a grace note or a cue.
        group: Which beamed group it is in: chords joined by a beam share a number; -1 without.
        slashed: Whether a stroke crosses its flag: an acciaccatura.
        ratio: The tuplet it sits in, as (notes, in the time of); None when it is in none.
        opens: Whether it is the first of its tuplet.
        closes: Whether it is the last of its tuplet.
        around: The tuplet that its tuplet is a part of, as ``ratio``; None when of none.
        opens_around: Whether it is the first of that one.
        closes_around: Whether it is the last of that one.
        strokes: How many strokes slant across its stem: a note trembled on its own; for the
            notes of a two-note tremolo, how many beams join them.
        pair: 1 for the first and 2 for the second of two notes joined by tremolo beams, which
            sound for half of what each shows; 0 for neither.
        tip: How far down the page its stem's far end is, where its flag or its beam is; None
            without a stem.
    """

    x: float
    staff: int
    heads: tuple[Head, ...]
    rest: Glyph | None
    value: int
    dots: int
    stem: int
    small: bool = False
    group: int = -1
    slashed: bool = False
    ratio: tuple[int, int] | None = None
    opens: bool = False
    closes: bool = False
    around: tuple[int, int] | None = None
    opens_around: bool = False
    closes_around: bool = False
    strokes: int = 0
    pair: int = 0
    tip: float | None = None

    @property
    def sign(self) -> Glyph:
        """Its rest, or the first of its heads."""
        return self.rest if self.rest is not None else self.heads[0].glyph

    @property
    def middle(self) -> float:
        """Where the middle of its sign stands, across."""
        return self.x + self.sign.box.width / 2

    @property
    def stands_at(self) -> float:
        """Where the middle of its heads is, of those on the stem's own side; or of its rest."""
        if self.rest is not None:
            return self.middle
        aside = max if self.stem < 0 else min
        return aside(head.glyph.box.middle_x for head in self.heads)

    @property
    def written(self) -> Fraction:
        """How long it lasts as written, a whole note being 1: its value with its dots."""
        return written_length(self.value, self.dots)

    @property
    def length(self) -> Fraction:
        """How long it lasts: as written, halved in a two-note tremolo, shortened by its tuplet."""
        found = self.written / 2 if self.pair else self.written
        for ratio in (self.ratio, self.around):
            if ratio is not None:
                found *= Fraction(ratio[1], ratio[0])
        return found


@dataclass(frozen=True, slots=True)
class Found:
    """What a system's signs make.

    Attributes:
        chords: The chords and rests, from the left.
        loose: The accidentals no note takes: key signatures.
        repeat_dots: The dots that belong to repeat signs.
        usual: The size of the note heads most often seen, in points.
    """

    chords: tuple[Chord, ...]
    loose: tuple[Glyph, ...]
    repeat_dots: tuple[Glyph, ...]
    usual: float = 20.0
    from_before: frozenset[int] = frozenset()
    """The beamed groups that began on the line of music before."""
    to_next: frozenset[int] = frozenset()
    """The beamed groups that go on on the next line."""

    def nearest(
        self, x: float, reach: float, staff: int | None = None, after: float = -inf
    ) -> int | None:
        """The full-sized chord whose middle is nearest to ``x``, by index, within ``reach``.

        Of one staff only, if given, and from ``after`` on.
        """
        off = {
            number: abs(chord.middle - x)
            for number, chord in enumerate(self.chords)
            if not chord.small and staff in (None, chord.staff) and chord.x >= after
        }
        best = min(off, key=off.__getitem__, default=None)
        return best if best is not None and off[best] <= reach else None


@dataclass
class _Beam:
    left: float
    right: float
    left_y: float
    right_y: float


@dataclass
class _Work:
    """What the rules share while one system is read."""

    page: Page
    system: System
    space: float
    staff_of: dict[int, int]  # a glyph's index on the page -> its staff, for this system's glyphs
    usual: float

    @property
    def least(self) -> float:
        """The space of the smallest staff: the beams of a small one stand close together."""
        return self.system.least_space

    def staff(self, glyph_index: int) -> Staff:
        return self.system.staves[self.staff_of[glyph_index]]

    def glyph(self, glyph_index: int) -> Glyph:
        return self.page.glyphs[glyph_index]

    def small(self, glyph_index: int) -> bool:
        size = self.system.full_size(self.glyph(glyph_index).size, self.staff_of[glyph_index])
        return size <= 0.8 * self.usual


_LEDGER = 6.0
"""Spaces: the widest ledger line, that under two double whole notes side by side and a little
past both."""


@once_a_page
def _ledgers(page: Page, space: float) -> tuple[Box, ...]:
    """The strokes of a page that are level and short, as ledger lines are."""
    boxes = (stroke.box for stroke in page.strokes)
    return tuple(b for b in boxes if b.height < 0.5 * space and b.width <= _LEDGER * space)


def _on_the_staff(page: Page, staff: Staff, glyph: Glyph) -> bool:
    """Whether a head can be a note: far from the staff it needs ledger lines, out to its own.

    A head with none, such as the note of a metronome mark, is not a note.
    """
    position = staff.position(glyph.y)
    if abs(position) < 5.5:
        return True
    space = staff.space
    least = min(1.2 * space, glyph.box.width)  # a small head has a short ledger line
    edge, outward = (staff.lines[0], -space) if position > 0 else (staff.lines[4], space)
    last = int((abs(position) + 0.3) / 2) - 2
    middle = glyph.box.middle_x
    ledgers = [
        line.middle_y
        for line in _ledgers(page, space)
        if least <= line.width and line.left <= middle <= line.right
    ]
    return all(
        any(abs(y - edge - number * outward) <= 0.35 * space for y in ledgers)
        for number in (1, last)
    )


def staff_by_ledgers(page: Page, systems: Sequence[System], head: Glyph) -> _Place | None:
    """The system and the staff a head is on: the nearest, or the one whose ledger lines lead to it.

    A head midway between two staves is as near to one as to the other, and a high note of a
    line of music may stand nearer to the line above. Where neither staff has the ledger line the
    head needs, the nearest is given.
    """
    near = nearest(systems, head.box.left, head.y)
    if near is None:
        return None
    if _on_the_staff(page, systems[near[0]].staves[near[1]], head):
        return near
    above = head.y < systems[near[0]].staves[near[1]].top
    beyond = [
        (abs(staff.top - head.y), (number, n))
        for number, system in enumerate(systems)
        for n, staff in enumerate(system.staves)
        if (staff.bottom < head.y if above else staff.top > head.y)
        and staff.left <= head.box.left <= staff.right
    ]
    if beyond:
        number, n = min(beyond)[1]
        if _on_the_staff(page, systems[number].staves[n], head):
            return number, n
    return near


_Place = tuple[int, int]
"""A system of the page and a staff of it."""


@once_a_page
def read_chords(page: Page, systems: Sequence[System], index: int) -> Found:
    """The chords of one system of a page."""
    system = systems[index]
    staff_of = _own_glyphs(page, systems, index)
    heads = [
        gi
        for gi, staff in staff_of.items()
        if names.head(page.glyphs[gi].name) is not None
        and _on_the_staff(page, system.staves[staff], page.glyphs[gi])
    ]
    sizes = Counter(round(system.full_size(page.glyphs[gi].size, staff_of[gi]), 1) for gi in heads)
    usual = _usual_size(sizes, system.space)
    work = _Work(page, system, system.space, staff_of, usual)
    chords: list[_Draft] = []
    taken: set[int] = set()
    stemmed = _stemmed(work, heads, taken)
    groups = _groups(stemmed)
    from_before, to_next = _broken(work, stemmed, groups)
    _keep_in_time(work, stemmed, groups)
    _pairs(stemmed, groups)
    stemmed += _held(work, stemmed, groups)
    chords.extend(stemmed)
    whole = _stemless(work, [gi for gi in heads if gi not in taken])
    _stemless_tremolos(work, [draft for draft in whole if draft.value < 1])
    chords.extend(whole)
    chords.extend(_rests(work))
    repeat = _dots(work, chords)
    chords = [part for draft in chords for part in _parted_by_dots(work, draft)]
    loose = _accidentals(work, chords, heads)
    made = [
        _chord(work, part, group)
        for draft in chords
        for part, group in _by_staff(work, draft, groups.get(id(draft), -1))
    ]
    made.sort(key=lambda chord: (chord.x, chord.staff))
    return Found(
        tuple(_with_cues(system, made)),
        tuple(sorted(loose, key=lambda glyph: glyph.box.left)),
        tuple(sorted(repeat, key=lambda glyph: glyph.box.left)),
        usual,
        from_before,
        to_next,
    )


def _with_cues(system: System, chords: Sequence[Chord]) -> list[Chord]:
    """The chords of a system, those in small print that are played in time told from graces.

    A grace note leads to a note, or follows one. Small notes on a staff that has none in full
    size in that bar are a cue, which another player sounds, or a cadenza.
    """
    edges = [boundary.left for boundary in system.boundaries]
    bars: dict[tuple[int, int], list[Chord]] = {}
    for chord in chords:
        bars.setdefault((chord.staff, bisect_right(edges, chord.x)), []).append(chord)
    in_time = {bar for bar, mine in bars.items() if _is_cue(mine)}
    return [
        replace(c, small=False) if (c.staff, bisect_right(edges, c.x)) in in_time else c
        for c in chords
    ]


def _is_cue(chords: Sequence[Chord]) -> bool:
    """Whether the small notes of a staff in one bar are played in time."""
    small = [chord for chord in chords if chord.small]
    if any(chord.slashed for chord in small) or any(c.heads and not c.small for c in chords):
        return False
    return sum((chord.length for chord in small), Fraction(0)) >= Fraction(1, 4)


def _usual_size(sizes: Counter[float], space: float) -> float:
    """The size of a full note's sign, in points.

    A music font is as tall as the staff at its full size. Where no head is so, or the staff is
    set small, it is the size most of the heads have: a page may hold more small notes than
    full ones.
    """
    if not sizes:
        return 20.0
    whole = 4 * space * _POINTS
    full = [size for size in sizes if abs(size - whole) <= 0.05 * whole]
    return full[0] if full else sizes.most_common(1)[0][0]


_POINTS = 72 / 25.4
"""How many points there are in a millimetre."""


@dataclass
class _Draft:
    heads: list[int]
    rest: int | None
    value: int
    stem: int
    dots: dict[int, int]
    alter: dict[int, int]
    beams: set[int] = field(default_factory=set)
    slashed: bool = False
    left: float = 0.0
    strokes: int = 0
    levels: int = 0
    """How many beams stand on its stem, where a beam crosses it."""
    pair: int = 0
    upright: Upright | None = None
    """The stem it stands on."""
    in_time: bool = False
    """Whether it is known to be no grace note, though it may be set small."""
    over: dict[int, int] = field(default_factory=dict)
    """What the small accidental over a head asks (see ``Head.over``)."""
    leans: dict[int, int] = field(default_factory=dict)
    """Where the dot of each head stands (see ``Head.dot``)."""


def _x(draft: _Draft) -> float:
    return draft.upright.x if draft.upright else 0.0


def _neighbours(work: _Work, drafts: list[_Draft], beam: _Beam) -> tuple[_Draft, _Draft] | None:
    """The two notes a beam that touches no stem lies between, when it spans most of the way.

    No bar line stands between either and the beam: a thick line in a bar of its own is a rest
    of many bars.
    """
    middle = (beam.left_y + beam.right_y) / 2
    reach = 0.3 * work.space
    around = [
        draft
        for draft in drafts
        if draft.upright is not None
        and draft.value < 3
        and draft.upright.top - reach <= middle <= draft.upright.bottom + reach
    ]
    before = [draft for draft in around if _x(draft) < beam.left - 0.1]
    after = [draft for draft in around if _x(draft) > beam.right + 0.1]
    if not before or not after:
        return None
    left, right = max(before, key=_x), min(after, key=_x)
    lines = [line.left for line in work.system.boundaries]
    if any(_x(left) < x < beam.left or beam.right < x < _x(right) for x in lines):
        return None
    spans = beam.right - beam.left >= 0.4 * (_x(right) - _x(left))
    room = 1.1 * work.space  # what is left free beside each stem, however near the two are
    close = beam.left - _x(left) <= room and _x(right) - beam.right <= room
    return (left, right) if spans or close else None


def _twin_beams(
    work: _Work, drafts: list[_Draft], beams: Sequence[_Beam], touching: Collection[int]
) -> None:
    """Mark two notes with beams between them that touch neither stem as a tremolo of two.

    A beam that reaches no stem, between the stems of two neighbouring notes (halfway up
    them, for quarter notes), is the tremolo of those two. Its beams are the strokes.
    """
    between: dict[tuple[int, int], tuple[tuple[_Draft, _Draft], list[float]]] = {}
    for number, beam in enumerate(beams):
        found = None if number in touching else _neighbours(work, drafts, beam)
        if found is not None:
            key = (id(found[0]), id(found[1]))
            between.setdefault(key, (found, []))[1].append((beam.left_y + beam.right_y) / 2)
    for pair, heights in between.values():
        if any(draft.pair for draft in pair):
            continue
        heights.sort()
        gaps = sum(1 for low, high in pairwise(heights) if high - low > 0.45 * work.least)
        for place, draft in enumerate(pair, start=1):
            draft.pair = place
            draft.strokes = 1 + gaps


def _stemless_tremolos(work: _Work, drafts: Sequence[_Draft]) -> None:
    """Mark the whole notes that are trembled: strokes over one, or beams between two.

    A whole note has no stem for them to cross or to end at. The strokes of one stand over or
    under its middle; the beams of two lie between them, from close after the one to close
    before the other.
    """
    lines = _lines(work.page, work.system)
    free = [beam for n, beam in enumerate(lines.beams) if not lines.shared[n]]
    strokes: dict[int, list[float]] = {}
    beams: dict[tuple[int, int], list[float]] = {}
    for beam in free:
        middle, height = (beam.left + beam.right) / 2, (beam.left_y + beam.right_y) / 2
        near = [
            (min(abs(work.glyph(gi).y - height) for gi in draft.heads), n)
            for n, draft in enumerate(drafts)
            if abs(_middle(work, draft) - middle) <= 0.5 * work.space
        ]
        if near and min(near)[0] <= _STROKES * work.space:
            strokes.setdefault(min(near)[1], []).append(height)
        elif (pair := _whole_neighbours(work, drafts, beam)) is not None:
            beams.setdefault(pair, []).append(height)
    for n, heights in strokes.items():
        drafts[n].strokes = _rows(work, heights)
    for pair, heights in beams.items():
        if not any(drafts[n].pair or drafts[n].strokes for n in pair):
            for place, n in enumerate(pair, start=1):
                drafts[n].pair, drafts[n].strokes = place, _rows(work, heights)


_STROKES = 6.0
"""Spaces: how far from a whole note the strokes of its tremolo are at most, the last of them."""


def _middle(work: _Work, draft: _Draft) -> float:
    """Where the middle of a chord with no stem stands, across."""
    box = work.glyph(draft.heads[0]).box
    return box.middle_x


def _rows(work: _Work, heights: Sequence[float]) -> int:
    """How many beams or strokes stand one above another, by their heights."""
    return 1 + sum(1 for a, b in pairwise(sorted(heights)) if b - a > 0.45 * work.least)


def _whole_neighbours(work: _Work, drafts: Sequence[_Draft], beam: _Beam) -> tuple[int, int] | None:
    """The two whole notes whose tremolo a beam that touches no stem is, by their places."""
    height = (beam.left_y + beam.right_y) / 2
    ends: list[int] = []
    for edge, side in ((beam.left, 1), (beam.right, -1)):
        near = []
        for n, draft in enumerate(drafts):
            boxes = [work.glyph(gi).box for gi in draft.heads]
            facing = max(b.right for b in boxes) if side > 0 else min(b.left for b in boxes)
            gap = side * (edge - facing)
            off = min(abs(work.glyph(gi).y - height) for gi in draft.heads)
            if -0.1 * work.space <= gap <= 1.5 * work.space and off <= 4 * work.space:
                near.append((off, n))
        if not near:
            return None
        ends.append(min(near)[1])
    return (ends[0], ends[1]) if ends[0] != ends[1] else None


def _held(work: _Work, drafts: list[_Draft], groups: dict[int, int]) -> list[_Draft]:
    """The half notes on the stems of beamed notes, each made a note beside the beamed one.

    Half notes are not beamed. One on a beam with shorter notes is two notes in one place: a
    half note held by one voice, and the first of the notes another voice plays from it, with the
    value its beams show. Where the held note has a stem of its own, it is a note already.
    """

    def places(draft: _Draft) -> set[tuple[float, float]]:
        boxes = [work.glyph(gi) for gi in draft.heads]
        return {(round(glyph.box.left, 1), round(glyph.y, 1)) for glyph in boxes}

    shorter = {groups[id(draft)] for draft in drafts if id(draft) in groups and draft.value > 2}
    halves = [draft for draft in drafts if draft.value == 1]
    beamed = [draft for draft in halves if not draft.pair and groups.get(id(draft)) in shorter]
    single = [places(draft) for draft in halves if not any(draft is each for each in beamed)]
    held = []
    for draft in beamed:
        if not any(places(draft) <= there for there in single):
            held.append(replace(draft, beams=set(), dots=dict(draft.dots), alter={}, stem=0))
        draft.value = 2 + draft.levels
    return held


def _pairs(drafts: list[_Draft], groups: dict[int, int]) -> None:
    """Mark two hollow notes that a beam joins as the two notes of a tremolo.

    Half and whole notes are never beamed; a beam between two of them is the tremolo of two
    notes, each of which sounds for half of what it shows. Its beams are the strokes.
    """
    members: dict[int, list[_Draft]] = {}
    for draft in drafts:
        if id(draft) in groups and draft.value < 2:
            members.setdefault(groups[id(draft)], []).append(draft)
    for found in members.values():
        beamed = sum(1 for draft in drafts if groups.get(id(draft)) == groups[id(found[0])])
        if len(found) != 2 or beamed != 2:
            continue
        for place, draft in enumerate(sorted(found, key=lambda each: each.left), start=1):
            draft.pair = place
            draft.strokes = draft.levels


def _own_glyphs(page: Page, systems: Sequence[System], index: int) -> dict[int, int]:
    """The glyphs of this system, by their index on the page, each with its staff."""
    return {gi: at[1] for gi, at in enumerate(places_of(page, systems)) if at and at[0] == index}


@once_a_page
def places_of(page: Page, systems: Sequence[System]) -> tuple[_Place | None, ...]:
    """The system and the staff that each glyph of a page is on; None for one that is on none.

    An accidental stands at the height of its note, which in a flat is not the middle of its
    shape. The accidental and the dot of a head go with it to the staff its ledger lines lead to.
    """
    places: list[_Place | None] = []
    far: list[tuple[Glyph, _Place]] = []
    for glyph in page.glyphs:
        if names.rest(glyph.name) is not None:
            places.append(_place_of_rest(systems, glyph))
            continue
        if names.head(glyph.name) is None:
            signed = names.accidental(glyph.name) is not None
            height = glyph.y if signed else glyph.box.middle_y
            places.append(nearest(systems, glyph.box.left, height))
            continue
        place = staff_by_ledgers(page, systems, glyph)
        places.append(place)
        if place is not None and place != nearest(systems, glyph.box.left, glyph.y):
            far.append((glyph, place))
    for gi, glyph in enumerate(page.glyphs if far else ()):
        if names.is_dot(glyph.name) or names.accidental(glyph.name) is not None:
            places[gi] = next((to for head, to in far if _belongs(glyph, head)), places[gi])
    return tuple(places)


def _place_of_rest(systems: Sequence[System], rest: Glyph) -> _Place | None:
    """The system and the staff a rest is on: the nearest, or the other of two about as near.

    The rest of a third voice may stand far under its staff, midway to the next line of music. A
    rest is set by half spaces from its own staff, and falls between them on the other.
    """
    height = rest.box.middle_y
    near = nearest(systems, rest.box.left, height)
    if near is None:
        return None

    def off(place: _Place) -> float:
        staff = systems[place[0]].staves[place[1]]
        steps = 2 * (rest.y - staff.top) / staff.space
        return abs(steps - round(steps))

    staff = systems[near[0]].staves[near[1]]
    others = [
        (number, n)
        for number, system in enumerate(systems)
        for n, other in enumerate(system.staves)
        if number != near[0]
        and staff.distance(height) > staff.space
        and other.distance(height) - staff.distance(height) < staff.space
        and other.left <= rest.box.left <= other.right
    ]
    return min([near, *others], key=off)


def _belongs(sign: Glyph, head: Glyph) -> bool:
    """Whether an accidental or a dot, or the second of two, stands by a head, at its height."""
    wide = head.box.width
    level = abs(sign.box.middle_y - head.y) < 0.6 * head.box.height
    after = 2 * wide if names.is_dot(sign.name) else wide
    return level and head.box.left - 2 * wide < sign.box.left < head.box.right + after


@dataclass(frozen=True, slots=True)
class _Lines:
    """The beams and the stems of a page."""

    beams: tuple[_Beam, ...]
    crossing: dict[Upright, set[int]]
    """The stems from the left, each with the beams that cross it, by their number."""
    shared: Counter[int]
    """How many stems each beam crosses."""


@once_a_page
def _lines(page: Page, system: System) -> _Lines:
    """The beams and the stems of a page, as one of its systems sees them.

    A steep beam may pass close by the head of a note in its middle: a stem that meets a beam is
    one even when it is shorter than a stem is by itself. A bar line that a head stands close
    before is the stem of none.
    """
    space = system.space
    bars = [(line.left - 0.05, line.right + 0.05) for line in system.boundaries]
    top, bottom = system.staves[0].top - 0.2, system.staves[-1].bottom + 0.2
    beams = tuple(_beams(page, space, 0.3 * system.least_space))
    crossing: dict[Upright, set[int]] = {}
    for stem in sorted(thin_uprights(page, space), key=lambda stem: (stem.x, stem.top)):
        if stem.width >= 0.3 * space or stem.bottom - stem.top <= 0.4 * space:
            continue
        if any(left <= stem.x <= right for left, right in bars) and (
            top <= stem.top and stem.bottom <= bottom
        ):
            continue
        crossed = _crossing(stem, beams, space)
        if crossed or stem.bottom - stem.top > 1.2 * space:
            crossing[stem] = crossed
    shared = Counter(number for crossed in crossing.values() for number in crossed)
    return _Lines(beams, crossing, shared)


_SHORTEST_BEAM = 0.2
"""Spaces: a shape no wider is a stem or a bar line. The beams between two notes trembled
together, set close to one another, are hardly wider."""


def _beams(page: Page, space: float, least: float) -> list[_Beam]:
    found: list[_Beam] = []
    for stroke in page.strokes:
        corners = stroke.corners
        if stroke.shape != "polygon" or not stroke.filled or len(corners) != 4:
            continue
        xs = [point[0] for point in corners]
        if max(xs) - min(xs) <= _SHORTEST_BEAM * space:
            continue
        upright = sum(1 for n in range(4) if abs(corners[n][0] - corners[(n + 1) % 4][0]) <= 0.02)
        if upright < 2:
            found += _slanted(corners, space, least)
            continue
        left, right = min(xs), max(xs)
        left_ys = [y for x, y in corners if x - left <= 0.05]
        right_ys = [y for x, y in corners if right - x <= 0.05]
        thick = max(left_ys) - min(left_ys)
        if thick + stroke.width < least:
            continue  # as thin as a ledger line, which some engravers draw as a filled shape
        if max(xs) - min(xs) <= 0.5 * space and thick > 0.8 * space:
            continue  # an upright line
        found.append(_Beam(left, right, sum(left_ys) / len(left_ys), sum(right_ys) / len(right_ys)))
    return _whole_beams(found, space)


def _slanted(corners: Sequence[tuple[float, float]], space: float, least: float) -> Iterator[_Beam]:
    """A stroke across a stem set along the slant of its beam, with ends that are not upright."""
    sides = [(dist(corners[n], corners[(n + 1) % 4]), n) for n in range(4)]
    (thick, one), (_, other), (long, _), _ = sorted(sides)
    if (one - other) % 2 == 0 and thick >= least and 1.5 * thick <= long <= 2 * space:
        middles = [
            tuple((a + b) / 2 for a, b in zip(corners[n], corners[(n + 1) % 4], strict=True))
            for n in (one, other)
        ]
        (left, left_y), (right, right_y) = sorted(middles)
        if abs(right_y - left_y) < right - left:
            yield _Beam(left, right, left_y, right_y)


def _whole_beams(pieces: Sequence[_Beam], space: float) -> list[_Beam]:
    """The beams of a page, those put together that are drawn in pieces laid end to end."""
    whole: list[_Beam] = []
    for piece in sorted(pieces, key=lambda beam: beam.left):
        for number, beam in enumerate(whole):
            meets = abs(beam.right - piece.left) <= 0.02
            if meets and abs(beam.right_y - piece.left_y) <= 0.05 * space:
                whole[number] = _Beam(beam.left, piece.right, beam.left_y, piece.right_y)
                break
        else:
            whole.append(piece)
    return whole


def _stemmed(work: _Work, heads: list[int], taken: set[int]) -> list[_Draft]:
    lines = _lines(work.page, work.system)
    beams = lines.beams
    drafts: list[_Draft] = []
    beams_of = {stem: lines.crossing[stem] for stem in _within_reach(work, heads, lines)}
    owners: dict[int, Upright] = {}
    split: list[tuple[_Draft, int]] = []
    beside = Along(heads, lambda gi: _edges(work, gi))
    touching = {
        stem: [gi for gi in beside.near(stem.x, 0.25 * work.space) if _on_stem(work, gi, stem)]
        for stem in beams_of
    }
    near = _nearest_stems(work, touching)
    borne = {
        stem: [gi for gi in touching[stem] if not _past_the_beam(work, gi, stem, beams, crossing)]
        for stem, crossing in beams_of.items()
    }
    wanted = Counter(gi for found in borne.values() for gi in found)
    on_side = {
        (gi, stem)
        for stem, found in borne.items()
        for gi in found
        if _on_its_side(work, gi, stem, found)
    }
    sided = {gi for gi, _stem in on_side}
    for stem, crossing in beams_of.items():
        by_it = [
            gi
            for gi in borne[stem]
            if gi not in taken
            and _beside(work, gi, stem) <= near[gi] + 0.1 * work.space
            and (gi not in sided or (gi, stem) in on_side)
        ]
        order = {gi: (wanted[gi], _anothers(work, gi, stem, borne, beams_of)) for gi in by_it}
        by_it.sort(key=order.__getitem__)  # of a unison, the head no other stem can take
        around = beside.near(stem.x, 0.25 * work.space)
        clear = [gi for gi in around if not _past_the_beam(work, gi, stem, beams, crossing)]
        mine = _one_size(work, stem, _one_of_each_place(work, by_it, stem))
        if mine:
            owners.update({gi: stem for gi in mine})
        else:
            mine = _shared_heads(work, clear, stem, owners)
            mine = mine or _same_way(stem, crossing, owners, beams_of)
            for gi in mine:
                del owners[gi]  # a head is shared by two stems at most
        mine = _with_stems(work, mine)
        if not mine:
            continue
        others = [gi for gi in clear if gi not in mine]
        for gi in _shared_heads(work, others, stem, owners):
            if len(_one_of_each_place(work, [*mine, gi], stem)) > len(mine):
                mine.append(gi)  # the unison of a chord with the other voice's note
                del owners[gi]
        taken.update(mine)
        mine, hollow = _one_fill(work, mine)
        mean_y = sum(work.glyph(gi).y for gi in mine) / len(mine)
        direction = 1 if (stem.top + stem.bottom) / 2 < mean_y else -1
        if hollow:
            left = min(work.glyph(gi).box.left for gi in hollow)
            drafts.append(_Draft(hollow, None, 1, -direction, {}, {}, left=left))
            split.append((drafts[-1], len(drafts)))
        value = max(_stemmed_value(work, gi) for gi in mine)
        if not value:
            value = 2  # nothing but harmonics, whose heads do not tell: a quarter note or shorter
        crossing = _not_between(work, stem, beams, crossing, mine)
        crossing = crossing - _inner_beams(stem, beams_of)
        trembled = {
            number
            for number in crossing
            if lines.shared[number] == 1 and _centred(work, stem, beams[number])
        }
        crossing = set() if _flagged(work, stem) else crossing - trembled
        if value == 2:
            value = 2 + _beam_count(work, stem, _levels(work, stem, beams, crossing))
        small = work.small(mine[0])
        drafts.append(
            _Draft(
                mine,
                None,
                value,
                direction,
                {},
                {},
                crossing,
                small and _slashed(work, stem),
                min(work.glyph(gi).box.left for gi in mine),
                _levels(work, stem, beams, trembled),
                _levels(work, stem, beams, crossing),
                upright=stem,
            )
        )
    _twin_beams(work, drafts, beams, lines.shared)
    return _hollow_unisons(drafts, split)


def _within_reach(work: _Work, heads: list[int], lines: _Lines) -> list[Upright]:
    """The stems of the page that heads of this system may be on, and those drawn upon them."""
    ys = [work.glyph(gi).y for gi in heads]
    if not ys:
        return []
    top, bottom = min(ys) - work.space, max(ys) + work.space
    at_heads = [stem for stem in lines.crossing if stem.top <= bottom and stem.bottom >= top]
    top = min((stem.top for stem in at_heads), default=top)
    bottom = max((stem.bottom for stem in at_heads), default=bottom)
    return [stem for stem in lines.crossing if stem.top <= bottom and stem.bottom >= top]


def _hollow_unisons(drafts: list[_Draft], split: list[tuple[_Draft, int]]) -> list[_Draft]:
    """The chords, the hollow heads that another stem bears given back to the filled ones.

    A beamed chord's lowest note on the place of a half note of another voice has no head of
    its own there: the half note's hollow head stands for both. ``split`` holds the hollow heads
    parted from filled ones, each with the place of the chord they were parted from.
    """
    gone = set()
    for hollow, place in split:
        borne = any(
            set(hollow.heads) <= set(draft.heads) for draft in drafts if draft is not hollow
        )
        if borne:
            drafts[place].heads.extend(hollow.heads)
            gone.add(id(hollow))
    return [draft for draft in drafts if id(draft) not in gone]


def _anothers(
    work: _Work,
    gi: int,
    stem: Upright,
    borne: dict[Upright, list[int]],
    beams_of: dict[Upright, set[int]],
) -> bool:
    """Whether a head that two stems touch looks like the other's, by the beams on them.

    Of a half note and the first note of a beam on one spot, the hollow head is on the stem with
    no beam and the filled one on that of the beam.
    """
    hollow = names.head(work.glyph(gi).name) == 1
    if beams_of[stem]:
        return hollow
    return not hollow and any(gi in found and beams_of[other] for other, found in borne.items())


def _stemmed_value(work: _Work, gi: int) -> int:
    """The value a head on a stem shows by its shape: 1 a half note, 2 a quarter or shorter.

    0 is a whole note's, which has no stem, or a harmonic's, whose head shows no value.
    """
    return max(names.head(work.glyph(gi).name) or 0, 0)


def _with_stems(work: _Work, heads: list[int]) -> list[int]:
    """The heads without the whole notes: those of another voice, which a long stem may touch."""
    others = [
        gi for gi in heads if _stemmed_value(work, gi) or names.is_harmonic(work.glyph(gi).name)
    ]
    return others or heads


def _one_fill(work: _Work, heads: list[int]) -> tuple[list[int], list[int]]:
    """The heads that are filled, and the hollow ones beside them; all together when alike.

    No chord has filled heads and hollow ones: where both touch one line, two voices stand
    back to back, one with its stem up and the other with its stem down at the same place.
    A harmonic goes with either.
    """
    hollow = [gi for gi in heads if names.head(work.glyph(gi).name) == 1]
    filled = [gi for gi in heads if gi not in hollow]
    told = any(not names.is_harmonic(work.glyph(gi).name) for gi in filled)
    return (filled, hollow) if told and hollow else (heads, [])


def _one_size(work: _Work, stem: Upright, heads: list[int]) -> list[int]:
    """The heads, those of the size that stands closest to the stem when sizes are mixed.

    A grace note's stem stands beside the head of the note it leads to: the small heads are its
    own, the large head beside them belongs to the stem on its other side.
    """
    sizes = {round(work.glyph(gi).size) for gi in heads}
    if len(sizes) < 2 or max(sizes) < 1.15 * min(sizes):
        return heads

    def edge(gi: int) -> float:
        box = work.glyph(gi).box
        return min(abs(stem.x - box.left), abs(stem.x - box.right))

    near = min(heads, key=edge)
    size = round(work.glyph(near).size)
    return [gi for gi in heads if round(work.glyph(gi).size) == size]


def _one_of_each_place(work: _Work, heads: list[int], stem: Upright) -> list[int]:
    """The heads, each place once.

    An engraver draws a unison of two voices as two heads on one spot; each voice's stem takes
    one of them: the one whose edge it stands on, when one is hollow and a little wider.
    """
    found: list[int] = []
    for gi in sorted(heads, key=lambda each: round(_beside(work, each, stem), 2)):
        head = work.glyph(gi)
        if not any(
            abs(work.glyph(other).y - head.y) < 0.1
            and abs(work.glyph(other).box.left - head.box.left) < 0.3 * work.space
            for other in found
        ):
            found.append(gi)
    return sorted(found, key=heads.index)


def _in_small(work: _Work, gi: int, stem: Upright) -> bool:
    """Whether an up stem stands in a head where the right edge of a smaller head would be.

    A voice in small notes that shares a head with one in full size has its stem there.
    """
    head = work.glyph(gi)
    edge = _edges(work, gi)[2]
    ends = abs(stem.bottom - head.y) < 0.3 * work.space and stem.top < head.y
    return ends and abs(stem.x - edge) < 0.15 * work.space


SMALL = 0.7
"""A small note's size, of a full one's: three steps down of LilyPond's font sizes."""


def _shared_heads(
    work: _Work, heads: list[int], stem: Upright, owners: dict[int, Upright]
) -> list[int]:
    """The heads of another voice's stem that this stem, on the other side of them, also bears.

    Two voices on a unison share one head: the stem going up stands at its right edge, the stem
    going down at its left.
    """
    found = []
    touched = [
        gi
        for gi in heads
        if gi in owners and (_on_stem(work, gi, stem) or _in_small(work, gi, stem))
    ]
    for gi in touched:
        owner = owners[gi]
        ys = [work.glyph(other).y for other in touched if owners[other] is owner]
        theirs, strange = _one_fill(work, [gj for gj, bearer in owners.items() if bearer is owner])
        if gi in strange:
            continue  # a hollow head that the stem of filled ones only passes by
        up_here = _rises(stem, ys)
        their_ys = [work.glyph(other).y for other in theirs]
        up_there = _rises(owner, their_ys)
        box = work.glyph(gi).box
        side = 0.25 * work.space
        right_here = abs(stem.x - box.right) < side or _in_small(work, gi, stem)
        right_there = abs(owner.x - box.right) < side
        if right_here != up_here or right_there != up_there:
            continue  # an up stem stands at a head's right edge, a down stem at its left
        reach = 0.6 * work.space
        ends_here = _ends_at(stem, ys, reach, up=up_here)
        ends_there = _ends_at(owner, their_ys, reach, up=up_there)
        if (
            up_here != up_there
            and ends_here
            and ends_there
            and abs(owner.x - stem.x) > 0.3 * work.space
        ):
            found.append(gi)
    return found


def _rises(stem: Upright, ys: Sequence[float]) -> bool:
    """Whether a stem goes up from its heads: to the end where it is the farther from them."""
    return min(ys) - stem.top > stem.bottom - max(ys)


def _ends_at(stem: Upright, ys: Sequence[float], reach: float, *, up: bool) -> bool:
    """Whether a stem ends at the farthest of its heads, the lowest for a stem going up."""
    return abs(stem.bottom - max(ys)) <= reach if up else abs(stem.top - min(ys)) <= reach


def _same_way(
    stem: Upright,
    crossing: set[int],
    owners: dict[int, Upright],
    beams_of: dict[Upright, set[int]],
) -> list[int]:
    """The heads of a stem that this one is drawn upon, from the same end and not as long.

    Two voices on a unison with their stems the same way: a beam meets one of the two stems
    only, and the other is seen beside it as a stem that ends sooner.
    """
    for owner in {id(other): other for other in owners.values()}.values():
        ends = abs(owner.bottom - stem.bottom) < 0.05 or abs(owner.top - stem.top) < 0.05
        if abs(owner.x - stem.x) < 0.05 and ends and bool(crossing) != bool(beams_of[owner]):
            return [gi for gi, other in owners.items() if other is owner]
    return []


def _groups(drafts: list[_Draft]) -> dict[int, int]:
    """Number the beamed groups from the left: chords whose stems share a beam are one group."""
    joined = Joined(len(drafts))
    owner: dict[int, int] = {}
    for index, draft in enumerate(drafts):
        for beam in draft.beams:
            if beam in owner:
                joined.join(owner[beam], index)
            else:
                owner[beam] = index
    beamed = [found for found in joined.sets() if drafts[found[0]].beams]
    leftmost = sorted(beamed, key=lambda found: min(drafts[i].left for i in found))
    return {id(drafts[i]): number for number, found in enumerate(leftmost) for i in found}


_LEANS = 1.8
"""How far, in staff spaces, a grace note stands at most before a note that shares its beam."""


def _keep_in_time(work: _Work, drafts: list[_Draft], groups: dict[int, int]) -> None:
    """Tell the small notes of a voice in small print from grace notes.

    A grace note stands in a place of its own, before the notes it leads to. Small notes under
    a beam that has one of them in the place of a full-sized note are played in time with it.
    One that all but touches the full-sized note after it on its beam is its grace note.
    """
    full = [
        (groups.get(id(draft), -1), _column(work, draft))
        for draft in drafts
        if not work.small(draft.heads[0])
    ]
    met = {
        groups.get(id(draft), -1)
        for draft in drafts
        if any(abs(_column(work, draft) - left) < 0.3 * work.space for _, left in full)
    }
    for draft in drafts:
        group, at = groups.get(id(draft), -1), _column(work, draft)
        after = min((left for beam, left in full if beam == group and left > at), default=inf)
        draft.in_time = group in met - {-1} and after - at >= _LEANS * work.space


def _column(work: _Work, draft: _Draft) -> float:
    """Where a chord stands: the left of the heads on their own side of its stem.

    Of two heads a step apart one is set on the stem's other side, out of the chord's column.
    """
    lefts = [work.glyph(gi).box.left for gi in draft.heads]
    return max(lefts) if draft.stem < 0 else min(lefts)


def _broken(
    work: _Work, drafts: list[_Draft], groups: dict[int, int]
) -> tuple[frozenset[int], frozenset[int]]:
    """The groups whose beam comes from the line of music before, and those it leaves to the next.

    A beam ends on its outer stems. One cut by the end of a line runs on past its last stem to
    the end of the staff, and on the next line it stands out before its first.
    """
    beams = _lines(work.page, work.system).beams
    first: set[int] = set()
    last: set[int] = set()
    for number in set(groups.values()):
        mine = [draft for draft in drafts if groups.get(id(draft)) == number]
        stems = [_x(draft) for draft in mine]
        across = [beams[beam] for draft in mine for beam in draft.beams]
        if min(beam.left for beam in across) < min(stems) - 1.3 * work.space:
            first.add(number)
        if max(beam.right for beam in across) > max(stems) + 1.3 * work.space:
            last.add(number)
    return frozenset(first), frozenset(last)


def _beside(work: _Work, gi: int, stem: Upright) -> float:
    """How far a stem stands from the nearer edge of a head."""
    box = work.glyph(gi).box
    return min(abs(stem.x - box.left), abs(stem.x - box.right))


def _edges(work: _Work, gi: int) -> tuple[float, float, float]:
    """Where a stem may stand at a head: its edges, and that of a smaller head in its place."""
    box = work.glyph(gi).box
    return box.left, box.right, box.left + SMALL * box.width


def _nearest_stems(work: _Work, touching: Mapping[Upright, list[int]]) -> dict[int, float]:
    """For each head, how near the stem that stands closest to its edge comes.

    An engraver draws a stem on the edge of its heads. Where two voices nearly share a place,
    the other voice's stem stands beside the edge, not on it.
    """
    near: dict[int, float] = {}
    for stem, heads in touching.items():
        for gi in heads:
            near[gi] = min(near.get(gi, inf), _beside(work, gi, stem))
    return near


def _on_its_side(work: _Work, gi: int, stem: Upright, borne: list[int]) -> bool:
    """Whether a stem stands where a head's own does: at its right going up, at its left down.

    ``borne`` are the heads it touches.
    """
    head = work.glyph(gi)
    up = _rises(stem, [work.glyph(other).y for other in borne])
    edge = head.box.right if up else head.box.left
    return abs(stem.x - edge) < 0.25 * work.space


def _on_stem(work: _Work, gi: int, stem: Upright) -> bool:
    """Whether a stem stands at a head's edge, no further off than the head is high."""
    across = _beside(work, gi, stem) < 0.25 * work.space
    head = work.glyph(gi)
    reach = max(0.7 * work.space, head.box.height / 2)  # a slash is two spaces high
    return across and stem.top - reach <= head.y <= stem.bottom + reach


def _crossing(stem: Upright, beams: Sequence[_Beam], space: float) -> set[int]:
    """Which beams cross a stem, by their number in the list."""
    found: set[int] = set()
    for number, beam in enumerate(beams):
        if not beam.left - 0.15 <= stem.x <= beam.right + 0.15:
            continue
        middle = _height(stem, beam)
        if stem.top - 0.3 * space <= middle <= stem.bottom + 0.3 * space:
            found.add(number)
    return found


def _past_the_beam(
    work: _Work, gi: int, stem: Upright, beams: Sequence[_Beam], crossing: Collection[int]
) -> bool:
    """Whether a head stands at the end of a stem that its beam is at, on the beam or past it.

    It is another voice's: a stem's own heads are at its other end, clear of the beam.
    """
    y = work.glyph(gi).y
    heights = [_height(stem, beams[number]) for number in crossing]
    near = 0.5 * work.space
    low = [height for height in heights if stem.bottom - height < near]
    high = [height for height in heights if height - stem.top < near]
    if low and not high:
        return y > min(low) and y - stem.top > 2 * work.space
    return bool(high) and not low and y < max(high) and stem.bottom - y > 2 * work.space


def _flagged(work: _Work, stem: Upright) -> bool:
    """Whether a flag hangs at an end of a stem: a beam that crosses it is then no beam of its."""
    return any(
        abs(glyph.x - stem.x) < 0.4 * work.space
        and min(abs(glyph.y - stem.top), abs(glyph.y - stem.bottom)) < 0.5 * work.space
        for glyph, _ in _flags(work.page)
    )


@once_a_page
def _flags(page: Page) -> tuple[tuple[Glyph, int], ...]:
    """The flags of a page, each with the note value it shows."""
    signs = ((glyph, names.flag(glyph.name)) for glyph in page.glyphs)
    return tuple((glyph, flag[0]) for glyph, flag in signs if flag is not None)


def _inner_beams(stem: Upright, beams_of: dict[Upright, set[int]]) -> set[int]:
    """The beams that end a shorter stem drawn on this one, when this one goes on to its own.

    Two voices with their stems the same way stand in one place: the long stem crosses the beams
    of the short one.
    """
    mine = beams_of[stem]
    for other, theirs in beams_of.items():
        same = other is not stem and abs(other.x - stem.x) < 0.05
        overlap = min(other.bottom, stem.bottom) - max(other.top, stem.top) > 0
        if same and overlap and theirs and theirs < mine:
            return theirs
    return set()


def _not_between(
    work: _Work, stem: Upright, beams: Sequence[_Beam], crossing: set[int], heads: list[int]
) -> set[int]:
    """The beams of a stem, without those that cross it between two of its heads.

    A beam stands at a stem's end, clear of the heads. One that passes between the heads of a
    wide chord is that of another voice, whose notes stand among them.
    """
    heights = [work.glyph(gi).y for gi in heads]
    top, bottom = min(heights) + 0.5 * work.space, max(heights) - 0.5 * work.space
    return {number for number in crossing if not top < _height(stem, beams[number]) < bottom}


def _height(stem: Upright, beam: _Beam) -> float:
    """How high on the page a beam crosses a stem."""
    t = min(1.0, max(0.0, (stem.x - beam.left) / (beam.right - beam.left)))
    return beam.left_y * (1 - t) + beam.right_y * t


def _centred(work: _Work, stem: Upright, beam: _Beam) -> bool:
    """Whether a shape reaches out on both sides of a stem, as a stroke of a tremolo does."""
    return beam.left < stem.x - 0.3 * work.space and beam.right > stem.x + 0.3 * work.space


def _levels(work: _Work, stem: Upright, beams: Sequence[_Beam], crossing: set[int]) -> int:
    """How many beams stand one above another on a stem.

    An engraver may draw one beam as several shapes, one for each stretch between two stems,
    so shapes that cross the stem at the same height count once.
    """
    heights = sorted(_height(stem, beams[number]) for number in crossing)
    levels = 0
    last: float | None = None
    for height in heights:
        if last is None or height - last > 0.45 * work.least:
            levels += 1
        last = height
    return levels


def _on_the_stem(work: _Work, glyph: Glyph, stem: Upright) -> bool:
    return (
        abs(glyph.x - stem.x) < 0.4 * work.space
        and stem.top - work.space <= glyph.y <= stem.bottom + work.space
    )


def _beam_count(work: _Work, stem: Upright, beamed: int) -> int:
    """How many beams or flags a stem carries: the larger of the two counts."""
    count = beamed
    for glyph, value in _flags(work.page):
        if _on_the_stem(work, glyph, stem):
            count = max(count, value - 2)
    return count


def _slashed(work: _Work, stem: Upright) -> bool:
    """Whether a stroke crosses this stem's flag: an acciaccatura."""
    return any(
        names.grace_stroke(glyph.name) and _on_the_stem(work, glyph, stem)
        for glyph in work.page.glyphs
    )


def _stemless(work: _Work, heads: list[int]) -> list[_Draft]:
    drafts: list[_Draft] = []
    last_x = 0.0
    last_staff = -1
    for gi in sorted(heads, key=lambda each: (work.staff_of[each], work.glyph(each).box.left)):
        glyph = work.glyph(gi)
        near = (
            drafts
            and work.staff_of[gi] == last_staff
            and abs(glyph.box.left - last_x) < 1.3 * glyph.box.width
        )
        if near:
            drafts[-1].heads.append(gi)
            continue
        drafts.append(_Draft([gi], None, names.head(glyph.name) or 0, 0, {}, {}))
        last_x = glyph.box.left
        last_staff = work.staff_of[gi]
    return drafts


def _rests(work: _Work) -> list[_Draft]:
    found: list[_Draft] = []
    for gi in work.staff_of:
        value = names.rest(work.glyph(gi).name)
        if value is not None:
            found.append(_Draft([], gi, value, 0, {}, {}))
    return found


def _dots(work: _Work, drafts: list[_Draft]) -> list[Glyph]:
    """Give each dot to the head or rest it follows; the dots of repeat signs are returned."""
    repeat: list[Glyph] = []
    thick = [boundary for boundary in work.system.boundaries if boundary.thick]
    targets = [(gi, draft) for draft in drafts for gi in (draft.heads or [draft.rest or 0])]
    claimed: set[tuple[int, int]] = set()
    given: dict[int, list[int]] = {}
    dots = [gi for gi in work.staff_of if names.is_dot(work.glyph(gi).name)]
    for gi in sorted(dots, key=lambda each: _constraint(work, each, targets)):
        dot = work.glyph(gi)
        if _is_repeat_dot(work, gi, thick):
            repeat.append(dot)
            continue
        column = round(dot.box.left / (0.5 * work.space))
        best: tuple[tuple[bool, int, float], int, _Draft] | None = None
        for target, draft in targets:
            gap = _dot_gap(work, dot, work.glyph(target), draft.rest == target)
            if gap is None or _blocked(work, dot, target, draft, targets):
                continue
            if (target, column) in claimed:
                continue
            fit = round(
                abs(dot.box.middle_y - work.glyph(target).box.middle_y) / (0.3 * work.space)
            )
            rank = ((target, column) in claimed, fit, gap)
            if best is None or rank < best[0]:
                best = (rank, target, draft)
        if best is not None:
            claimed.add((best[1], column))
            given.setdefault(best[1], []).append(gi)
            best[2].dots[best[1]] = best[2].dots.get(best[1], 0) + 1
            over = work.glyph(best[1]).box.middle_y - dot.box.middle_y
            best[2].leans[best[1]] = round(2 * over / work.space)
    _complete_dots(work, drafts, given)
    _dots_of_the_other_voice(work, targets)
    _share_unison_dots(work, targets)
    return repeat


def _complete_dots(work: _Work, drafts: list[_Draft], given: dict[int, list[int]]) -> None:
    """Give the dots of two chords side by side to the one that they are enough for.

    Every note of a dotted chord has its dots. Where two voices strike together, dots that would
    leave notes of either without one are all of the other chord.
    """
    chords = [draft for draft in drafts if draft.heads]
    for one in chords:
        if not any(gi in given for gi in one.heads):
            continue
        for other in chords:
            if set(other.heads) & set(one.heads) or not _side_by_side(work, one, other):
                continue  # itself, or one that shares a head with it, and the head's dot
            if not any(_partly_dotted(draft, given) for draft in (one, other)):
                continue
            pool = [dot for gi in (*one.heads, *other.heads) for dot in given.get(gi, [])]
            shares = _shared_dots(work, pool, other.heads)
            if shares is None:
                continue
            for gi in one.heads:
                given.pop(gi, None)
                one.dots.pop(gi, None)
                one.leans.pop(gi, None)
            for gi, dots in shares.items():
                given[gi] = dots
                other.dots[gi] = len(dots)
                over = work.glyph(gi).box.middle_y - work.glyph(dots[0]).box.middle_y
                other.leans[gi] = round(2 * over / work.space)
            break


def _parted_by_dots(work: _Work, draft: _Draft) -> list[_Draft]:
    """Whole notes over one another as the notes of two voices, where only some are dotted.

    Every note of a dotted chord has its dots. Only next to each other notes may share one.
    """
    dotted = [gi for gi in draft.heads if draft.dots.get(gi)]
    plain = [gi for gi in draft.heads if gi not in dotted]
    near = 0.75 * work.space
    if draft.stem or not dotted or not plain:
        return [draft]
    if any(
        abs(work.glyph(one).box.middle_y - work.glyph(other).box.middle_y) < near
        for one in dotted
        for other in plain
    ):
        return [draft]
    kept = {gi: draft.dots[gi] for gi in dotted}
    leans = {gi: draft.leans[gi] for gi in dotted if gi in draft.leans}
    return [
        replace(draft, heads=dotted, dots=kept, leans=leans),
        replace(draft, heads=plain, dots={}, leans={}),
    ]


def _partly_dotted(draft: _Draft, given: dict[int, list[int]]) -> bool:
    """Whether some of a chord's heads have dots and others have fewer."""
    counts = {len(given.get(gi, [])) for gi in draft.heads}
    return len(counts) > 1


def _side_by_side(work: _Work, one: _Draft, other: _Draft) -> bool:
    """Whether two chords of a staff strike together, their heads in columns that touch."""
    if work.staff_of[one.heads[0]] != work.staff_of[other.heads[0]]:
        return False
    boxes = [[work.glyph(gi).box for gi in draft.heads] for draft in (one, other)]
    left, right = (min(box.left for box in each) for each in boxes)
    wide = max(box.width for each in boxes for box in each)
    return abs(left - right) <= 1.3 * wide


def _shared_dots(work: _Work, dots: list[int], heads: list[int]) -> dict[int, list[int]] | None:
    """Dots shared out to a chord's heads, one of each column to each; None if they do not fit.

    A dot is level with its head, or a step from it beside a head on a line.
    """
    columns: dict[int, list[int]] = {}
    for gi in dots:
        columns.setdefault(round(work.glyph(gi).box.left / (0.5 * work.space)), []).append(gi)
    order = sorted(heads, key=lambda gi: work.glyph(gi).box.middle_y)
    found: dict[int, list[int]] = {gi: [] for gi in order}
    for column in columns.values():
        if len(column) != len(order):
            return None
        column.sort(key=lambda gi: work.glyph(gi).box.middle_y)
        for head, dot in zip(order, column, strict=True):
            off = work.glyph(dot).box.middle_y - work.glyph(head).box.middle_y
            if abs(off) > 0.75 * work.space:
                return None
            found[head].append(dot)
    return found if columns else None


def _dots_of_the_other_voice(work: _Work, targets: list[tuple[int, _Draft]]) -> None:
    """Give a dot by a unison of two voices to the longer note when the shorter cannot have it.

    The dot stands beside both notes. Under a beam a dotted note goes with a shorter one that
    makes up its beat; where the beam has none, the dot is the other voice's.
    """
    for target, draft in targets:
        mates = [mate for _, mate in targets if mate.beams & draft.beams]
        if not draft.dots.get(target) or not mates or any(m.value > draft.value for m in mates):
            continue
        head = work.glyph(target).box
        for other, owner in targets:
            box = work.glyph(other).box
            same = abs(box.left - head.left) < 0.1 and abs(box.middle_y - head.middle_y) < 0.1
            if owner is not draft and same and 0 < owner.value < draft.value:
                owner.dots[other] = owner.dots.get(other, 0) + draft.dots.pop(target)
                break


def _touching(one: Box, other: Box, reach: float) -> bool:
    """Whether two boxes stand side by side with no more than ``reach`` between them."""
    return max(other.left - one.right, one.left - other.right) <= reach


def _share_unison_dots(work: _Work, targets: list[tuple[int, _Draft]]) -> None:
    """Give a head the dots of the head beside it on the same line, when both are beamed alike.

    Two voices in step under beams, sounding one pitch at one value, are drawn as two heads side
    by side on one line; their dots coincide, so one dot is printed for the two heads. (Heads of
    unbeamed voices may be a half note and a dotted one, and a dot belongs to one of them.) A beam
    with no shorter note to make up the beat has no dotted one.
    """
    for target, draft in targets:
        if draft.rest is not None or draft.dots.get(target, 0):
            continue
        mates = [m for _, m in targets if m is not draft and m.beams & draft.beams]
        if mates and not any(mate.value > draft.value for mate in mates):
            continue
        head = work.glyph(target)
        for other, owner in targets:
            beside = work.glyph(other)
            if (
                owner is not draft
                and owner.dots.get(other, 0)
                and owner.value == draft.value
                and owner.beams
                and draft.beams
                and abs(beside.box.middle_y - head.box.middle_y) < 0.2 * work.space
                and _touching(head.box, beside.box, 0.3 * work.space)
            ):
                draft.dots[target] = owner.dots[other]
                break


def _blocked(
    work: _Work, dot: Glyph, target: int, draft: _Draft, targets: list[tuple[int, _Draft]]
) -> bool:
    """Whether a head of another chord stands between the head and the dot, level with the dot.

    A dot is engraved right after its head, so a head in the way owns it instead. The heads of
    one chord are not in the way: its dots share a column after the chord. Nor is a head that
    has a dot of its own in the dot's column: two voices set their dots in one column.
    """
    head = work.glyph(target)
    mates = [
        work.glyph(gi)
        for gi in work.staff_of
        if names.is_dot(work.glyph(gi).name)
        and abs(work.glyph(gi).box.left - dot.box.left) < 0.3 * work.space
        and work.glyph(gi) is not dot
    ]
    return any(
        other_draft is not draft
        and head.box.left < work.glyph(other).box.left
        and work.glyph(other).box.right <= dot.box.left + 0.1
        and abs(dot.box.middle_y - work.glyph(other).box.middle_y) <= 0.6 * work.space
        and not any(
            abs(mate.box.middle_y - work.glyph(other).box.middle_y) <= 0.6 * work.space
            for mate in mates
        )
        for other, other_draft in targets
    )


def _constraint(work: _Work, gi: int, targets: list[tuple[int, _Draft]]) -> tuple[int, float]:
    """How few heads a dot may follow, then how far it is from the best: tightest fits first."""
    dot = work.glyph(gi)
    drops = [
        abs(dot.box.middle_y - work.glyph(target).box.middle_y)
        for target, draft in targets
        if _dot_gap(work, dot, work.glyph(target), draft.rest == target) is not None
        and not _blocked(work, dot, target, draft, targets)
    ]
    return len(drops), min(drops, default=0.0)


def _is_repeat_dot(work: _Work, gi: int, thick: list[Boundary]) -> bool:
    dot = work.glyph(gi)
    near = any(
        boundary.left - 1.5 * work.space <= dot.box.middle_x <= boundary.right + 1.5 * work.space
        for boundary in thick
    )
    return near and round(work.staff(gi).position(dot.box.middle_y)) in (1, -1)


def _dot_gap(work: _Work, dot: Glyph, target: Glyph, is_rest: bool) -> float | None:
    gap = dot.box.left - target.box.right
    if not -0.1 <= gap <= 2.4 * work.space:
        return None
    if is_rest:
        low, high = target.box.top - 0.5 * work.space, target.box.bottom + 0.5 * work.space
        return gap if low <= dot.box.middle_y <= high else None
    if abs(dot.box.middle_y - target.box.middle_y) <= 0.6 * work.space:
        return gap
    return None


def _accidentals(work: _Work, drafts: list[_Draft], heads: list[int]) -> list[Glyph]:
    """Give each accidental to the head it stands before; those no head takes are loose."""
    loose: list[Glyph] = []
    taken: list[tuple[Glyph, _Draft, int]] = []
    chord_of = {gi: draft for draft in drafts for gi in draft.heads}
    given = [work.glyph(gi) for gi in work.staff_of if names.is_parenthesis(work.glyph(gi).name)]
    own = sorted(
        (gi for gi in work.staff_of if names.accidental(work.glyph(gi).name) is not None),
        key=lambda each: work.glyph(each).box.left,
        reverse=True,
    )
    for gi in own:
        glyph = work.glyph(gi)
        if _led_by(glyph, [work.glyph(other) for other in own], work.space):
            loose.append(glyph)
            given.append(glyph)
            continue
        candidates = [
            head
            for head in heads
            if work.staff_of[head] == work.staff_of[gi]
            and abs(work.glyph(head).y - glyph.y) <= 0.3 * work.space
            and -0.3 * work.space <= work.glyph(head).box.left - glyph.box.right <= 6 * work.space
        ]
        # a small note's accidental is as small: a larger one before it is of the key signature
        candidates = [head for head in candidates if work.glyph(head).size > 0.8 * glyph.size]
        if not candidates:
            loose.append(glyph)
            continue
        head = min(
            candidates,
            key=lambda each: (each in chord_of[each].alter, work.glyph(each).box.left),
        )
        draft = chord_of[head]
        chord_x = _column_left(work, heads, head, glyph)
        free = _uncovered(glyph.box.right, chord_x, given)
        value = names.accidental(glyph.name)
        reach = 0.8 if _is_after_clef(work, gi) else 1.3
        if free <= reach * work.space and head not in draft.alter and value is not None:
            draft.alter[head] = value
            given.append(glyph)
            taken.append((glyph, draft, head))
        else:
            loose.append(glyph)
    loose = [glyph for glyph in loose if not _set_over(work, glyph, drafts)]
    ends = _key_ends(work, taken, loose)
    _share_alterations(work, drafts)
    return loose + ends


def _set_over(work: _Work, sign: Glyph, drafts: Sequence[_Draft]) -> bool:
    """Give an accidental set over a note, clear of the staff, to that note.

    So an editor of old music adds one the source does not have. It is small and right over the
    head; one by an ornament is the ornament's, and one beside a word is of a chord's name.
    """
    value, space, box = names.accidental(sign.name), work.space, sign.box
    if value is None or sign.size > 0.9 * work.usual:
        return False
    level = [w.box for w in work.page.words if w.box.top < box.middle_y < w.box.bottom]
    if any(-space < word.left - box.right < space or -space < box.left - word.right < space
           for word in level):  # fmt: skip
        return False
    if any(
        names.ornament(glyph.name)
        and abs(glyph.box.middle_x - box.middle_x) <= space
        and max(glyph.box.top - box.bottom, box.top - glyph.box.bottom) <= space
        for glyph in work.page.glyphs
    ):
        return False
    staff = nearest([work.system], box.middle_x, sign.y)
    for draft in drafts:
        if not draft.heads or staff is None or work.staff_of[draft.heads[0]] != staff[1]:
            continue
        top = min(draft.heads, key=lambda gi: work.glyph(gi).y)
        head = work.glyph(top).box
        clear = box.bottom <= min(head.top, work.staff(top).top)
        if clear and abs(head.middle_x - box.middle_x) <= 0.4 * space and top not in draft.alter:
            draft.over[top] = value
            return True
    return False


def _is_after_clef(work: _Work, sign: int) -> bool:
    """Whether an accidental stands where a key signature does, right after a clef.

    One of a single sharp or flat is told from the accidental of a first note on its line by the
    room after it alone.
    """
    box = work.glyph(sign).box
    return any(
        names.clef(work.glyph(gi).name) is not None
        and work.staff_of[gi] == work.staff_of[sign]
        and 0 <= box.left - work.glyph(gi).box.right <= 2 * work.space
        for gi in work.staff_of
    )


def _led_by(glyph: Glyph, others: Sequence[Glyph], space: float) -> bool:
    """Whether a natural stands right before a sharp or a flat, of which it is the first half.

    The two together take one of a double sharp's or a double flat's two away: one sign.
    """
    return names.accidental(glyph.name) == 0 and any(
        names.accidental(other.name) in (1, -1)
        and abs(other.y - glyph.y) <= 0.1 * space
        and abs(other.box.left - glyph.box.right) <= 0.5 * space
        for other in others
    )


def _uncovered(left: float, right: float, signs: Sequence[Glyph]) -> float:
    """How much of a stretch no sign stands over: accidentals of one column stand in rows."""
    free, edge = 0.0, left
    for sign in sorted(signs, key=lambda sign: sign.box.left):
        if edge < sign.box.left < right:
            free += sign.box.left - edge
        if sign.box.left < right:
            edge = max(edge, sign.box.right)
    return free + max(0.0, right - edge)


def _column_left(work: _Work, heads: list[int], head: int, sign: Glyph) -> float:
    """The left edge of the column a head stands in, right of an accidental before it.

    Two voices in one column may be set side by side; their accidentals stand before both. The
    grace notes before a note are in columns of their own, left of its accidental.
    """
    size = work.glyph(head).size
    lefts = sorted(
        (
            work.glyph(gi).box.left
            for gi in heads
            if work.staff_of[gi] == work.staff_of[head]
            and work.glyph(gi).size > 0.8 * size
            and sign.box.right - 0.3 * work.space <= work.glyph(gi).box.left
            and work.glyph(gi).box.left <= work.glyph(head).box.left
        ),
        reverse=True,
    )
    dots = [work.glyph(gi).box.left for gi in work.staff_of if names.is_dot(work.glyph(gi).name)]
    edge = lefts[0]
    for left in lefts:
        dotted = any(left < dot < edge for dot in dots)  # set aside past the dots of the other
        if edge - left > (2.8 if dotted else 1.7) * work.space:
            break
        edge = left
    return edge


def _share_alterations(work: _Work, drafts: list[_Draft]) -> None:
    """Give both heads of a unison the accidental printed once before the two."""
    altered = [(work.glyph(gi), value) for d in drafts for gi, value in d.alter.items()]
    for draft in drafts:
        for gi in draft.heads:
            head = work.glyph(gi)
            for other, value in altered:
                level = abs(other.y - head.y) < 0.1 * work.space
                if level and abs(other.box.left - head.box.left) < 0.3 * work.space:
                    draft.alter.setdefault(gi, value)


def _key_ends(
    work: _Work,
    taken: list[tuple[Glyph, _Draft, int]],
    loose: list[Glyph],
) -> list[Glyph]:
    """Free the last accidental of a key signature that a note on its line had taken.

    A key signature is a row of accidentals set side by side, touching. When three or more
    loose ones of one kind touch each other and the accidental after them, it ends that
    row: it is the key's, not the note's, even when the note after it stands on its line.
    """
    freed: list[Glyph] = []
    for glyph, draft, head in taken:
        if _row_length(work, glyph, loose) >= _KEY_ROW:
            del draft.alter[head]
            freed.append(glyph)
    return freed


_KEY_ROW = 3


def _row_length(work: _Work, glyph: Glyph, loose: list[Glyph]) -> int:
    """How many loose accidentals of `glyph`'s kind touch one another in a row ending at it."""
    reach = 0.35 * work.space
    length = 0
    end = glyph
    while True:
        before = [
            other
            for other in loose
            if other.name == glyph.name
            and -reach <= end.box.left - other.box.right <= reach
            and abs(other.y - end.y) <= 3 * work.space
        ]
        if not before:
            return length
        end = max(before, key=lambda each: each.box.right)
        length += 1
        loose = [other for other in loose if other is not end]


def _by_staff(work: _Work, draft: _Draft, group: int) -> list[tuple[_Draft, int]]:
    """The chord of a stem that crosses the staves of a system as a chord on each of them.

    Its heads are read by the lines of the staff each is on. The beam is that of the chord at the
    end of the stem; the others are played with it.
    """
    staves = {work.staff_of[gi] for gi in draft.heads}
    if len(staves) < 2:
        return [(draft, group)]
    end = min(staves) if draft.stem > 0 else max(staves)
    dots = max((draft.dots.get(gi, 0) for gi in draft.heads), default=0)
    parts = []
    for staff in sorted(staves):
        heads = [gi for gi in draft.heads if work.staff_of[gi] == staff]
        part = replace(draft, heads=heads, dots=dict.fromkeys(heads, dots))
        parts.append((part, group if staff == end else -1))
    return parts


def _chord(work: _Work, draft: _Draft, group: int = -1) -> Chord:
    if draft.rest is not None:
        glyph = work.glyph(draft.rest)
        return Chord(
            glyph.box.left,
            work.staff_of[draft.rest],
            (),
            glyph,
            draft.value,
            draft.dots.get(draft.rest, 0),
            0,
            work.small(draft.rest),
        )
    staff = work.staff(draft.heads[0])
    heads = sorted(
        (
            Head(
                work.glyph(gi),
                round(staff.position(work.glyph(gi).y)),
                draft.alter.get(gi),
                draft.leans.get(gi, 0),
                draft.over.get(gi),
            )
            for gi in draft.heads
        ),
        key=lambda head: head.position,
    )
    dots = max((draft.dots.get(gi, 0) for gi in draft.heads), default=0)
    stands = draft.upright
    return Chord(
        min(work.glyph(gi).box.left for gi in draft.heads),
        work.staff_of[draft.heads[0]],
        tuple(heads),
        None,
        draft.value,
        dots,
        draft.stem,
        work.small(draft.heads[0]) and not draft.in_time,
        group,
        draft.slashed,
        strokes=draft.strokes,
        pair=draft.pair,
        tip=(stands.top if draft.stem > 0 else stands.bottom) if stands and draft.stem else None,
    )
