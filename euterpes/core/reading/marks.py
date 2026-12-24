"""Marks: articulations, dynamics, hairpins, fingerings, pedal signs and octave signs.

Each is found from the signs and strokes of one system and given to the chord it stands at.
"""

from __future__ import annotations

import math
import re
from collections.abc import Collection, Iterable, Iterator, Sequence
from dataclasses import dataclass, field

from euterpes.core.importers.partwise import MARKS
from euterpes.core.reading import names
from euterpes.core.reading.along import Along
from euterpes.core.reading.endings import Ending, read_endings
from euterpes.core.reading.notes import Chord, Found, places_of
from euterpes.core.reading.outlines import Outlines
from euterpes.core.reading.over_bars import OverBar, read_over_bars
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word, once_a_page
from euterpes.core.reading.staves import System, nearest, thin_uprights
from euterpes.core.reading.trills import TrillLines, read_trill_lines
from euterpes.core.reading.words import font_of

DYNAMICS = frozenset(
    {
        "pppp",
        "ppp",
        "pp",
        "p",
        "mp",
        "mf",
        "f",
        "ff",
        "fff",
        "ffff",
        "fp",
        "sf",
        "sfz",
        "sfp",
        "fz",
        "rf",
        "rfz",
        "sffz",
        "ffz",
        "fffz",
        "sffp",
        "sfpp",
        "pf",
    }
)
"""The dynamics read: a group of letters that spells none of these is dropped."""

_OCTAVE_WORDS = {
    "8": 1,
    "8va": 1,
    "8vb": 1,
    "8ba": 1,
    "15": 2,
    "15ma": 2,
    "15mb": 2,
}


@dataclass(frozen=True, slots=True)
class OctaveSign:
    """An octave sign over or under a stretch of a staff.

    Attributes:
        staff: Which staff of the system, from 0.
        left: Where the stretch begins.
        right: Where it ends.
        octaves: How many octaves the notes sound above where they are drawn (negative: below);
            0 for a sign that goes on from the line before.
        open: Whether it runs on into the next line.
    """

    staff: int
    left: float
    right: float
    octaves: int
    open: bool = False


@dataclass(frozen=True, slots=True)
class Marks:
    """The marks of one system. A chord is named by its index in ``found.chords``.

    Attributes:
        scripts: (chord, a name of ``partwise.MARKS``).
        scripts_below: Those of them that stand under their chord.
        dynamics: (chord, the dynamic).
        hairpins: (chord, ``crescendo``, ``diminuendo`` or ``stop``); ``crescendo text`` and
            ``diminuendo text`` for one set as words and dashes.
        fingers: (chord, index of the head in the chord, the finger, whether it is set below).
        more_fingers: (chord, a finger, whether it is set below): those beyond one for each head,
            and those that change finger on one key, such as ``3-5``; the nearest first.
        pedals: (chord, ``start``, ``stop`` or ``change``).
        octaves: The octave signs.
        taken: The words of the page that are octave signs or hairpins, and so no words.
        dynamic_places: Where each dynamic stands: (chord, its left end, its right, its height).
        dynamics_above: The chords whose dynamic stands over their staff.
        hairpins_above: The chords whose hairpin does.
        dynamic_spots: By chord, how far the middle of its dynamic is right of its own, and the
            line its letters stand on under the staff's top line, in staff spaces.
        hairpin_spots: By chord, how far its hairpin's middle is under the staff's top line.
        unfinished: The staves where a hairpin goes on into the next line of music.
        endings: The brackets over a repeat's endings.
        over_bars: The marks over the bar lines.
        trills: The ends of the trill lines.
        spots: Where the scripts and the fingers stand: (chord, the script or the finger, how far
            the middle of its ink is right of the middle of the nearest head and how far under
            the staff's top line, in staff spaces), the fingers of a chord from the top.
        arpeggios: (chord, ``up`` or ``down`` where the wavy line has an arrow, whether it runs
            on through another staff), of the chords whose line says one or the other.
    """

    scripts: tuple[tuple[int, str], ...]
    dynamics: tuple[tuple[int, str], ...]
    hairpins: tuple[tuple[int, str], ...]
    fingers: tuple[tuple[int, int, int, bool], ...]
    pedals: tuple[tuple[int, str], ...]
    octaves: tuple[OctaveSign, ...]
    taken: tuple[Word, ...] = ()
    more_fingers: tuple[tuple[int, str, bool], ...] = ()
    unfinished: frozenset[int] = frozenset()
    dynamic_places: tuple[tuple[int, float, float, float], ...] = ()
    dynamics_above: frozenset[int] = frozenset()
    hairpins_above: frozenset[int] = frozenset()
    dynamic_spots: tuple[tuple[int, float, float], ...] = ()
    hairpin_spots: tuple[tuple[int, float], ...] = ()
    endings: tuple[Ending, ...] = ()
    over_bars: tuple[OverBar, ...] = ()
    trills: TrillLines = field(default_factory=TrillLines)
    scripts_below: frozenset[tuple[int, str]] = frozenset()
    spots: tuple[tuple[int, str, float, float], ...] = ()
    arpeggios: tuple[tuple[int, str, bool], ...] = ()


def _span(chord: Chord) -> tuple[float, float]:
    """A chord's top and its bottom: the smallest and the largest height of its heads."""
    if chord.rest is not None:
        return chord.rest.box.top, chord.rest.box.bottom
    ys = [head.glyph.y for head in chord.heads]
    return min(ys), max(ys)


def _gap(chord: Chord, y: float) -> float:
    top, bottom = _span(chord)
    return min(abs(y - top), abs(y - bottom))


def _is_under(chord: Chord, box: Box) -> bool:
    """Whether a sign stands nearer the foot of a chord than its top."""
    top, bottom = _span(chord)
    return box.middle_y > (top + bottom) / 2


def _staff_above(system: System, y: float) -> int:
    """The last staff whose bottom line is above ``y``; the first when none is."""
    found = 0
    for number, staff in enumerate(system.staves):
        if staff.bottom < y:
            found = number
    return found


def _marked_staff(mine: _Mine, y: float, box: Box) -> int:
    """The staff that a dynamic or a hairpin at a height is for: the one above it.

    Words sung stand under their staff, and what is under them is over the next staff. So is
    one that stands close over the next staff's music, and well clear of what is above it.
    """
    staff, staves = _staff_above(mine.system, y), mine.system.staves
    if staff + 1 == len(staves):
        return staff
    if y > staves[staff].bottom and _hangs_over(mine, box, staff + 1):
        return staff + 1
    lyrics = [
        word.box.middle_y
        for word in mine.page.words
        if font_of(word) in mine.sung
        and staves[staff].bottom < word.box.middle_y < staves[staff + 1].top
    ]
    return staff + 1 if len(lyrics) > 1 and min(lyrics) < y else staff


_CLOSE_OVER = 1.2
"""Spaces: how far a mark stands from the music it is set at, at most."""
_CLEARER = 1.0
"""Spaces: how much farther it is then from the music at its other side."""


def _hangs_over(mine: _Mine, box: Box, staff: int) -> bool:
    """Whether a mark between two staves is set at the music of the lower one, ``staff``.

    It stands close over it, and farther from the music above or from a mark it stands under.
    """
    space, staves = mine.space, mine.system.staves
    low, high = staves[staff].top, staves[staff - 1].bottom
    aside = 0.7 * space
    for ink in _inks(mine.page, mine.systems, space).between(box.left - aside, box.right + aside):
        if ink.system != mine.index:
            continue
        if ink.staff == staff:
            low = min(low, ink.top)
        elif ink.staff == staff - 1:
            high = max(high, ink.bottom)
    for glyph in mine.page.glyphs:  # a finger or a sign at the music above
        sign = glyph.box
        if high < sign.bottom <= box.top and sign.left < box.right and box.left < sign.right:
            high = sign.bottom
    over, under = box.top - high, low - box.bottom
    return -0.5 * space <= under <= _CLOSE_OVER * space and over - under >= _CLEARER * space


def read_marks(
    page: Page,
    systems: Sequence[System],
    index: int,
    found: Found,
    running: Collection[int] = (),
    sung: Collection[tuple[str, float]] = (),
    outlines: Outlines | None = None,
    trilled: Collection[int] = (),
) -> Marks:
    """The marks of one system.

    ``running`` are the staves a hairpin comes into it on, ``trilled`` those a trill line does,
    and ``sung`` the fonts of the lyrics.
    ``outlines`` tell the owners of the page's marks; they are found when not given.
    """
    system = systems[index]
    outlines = outlines or Outlines(page, systems)
    mine = _Mine(page, systems, index, found, outlines, frozenset(sung))
    worded, hairpin_words = _text_hairpins(mine)
    hairpins, unfinished = _hairpins(mine, running)
    for chord, kind, y in worded:
        if kind != "stop" or chord not in hairpins:
            hairpins[chord] = kind, y
    first = min((chord.x for chord in found.chords), default=system.right)
    endings = read_endings(page, systems, index, first)
    over_bars = read_over_bars(page, systems, index, first, outlines)
    over = {mark.ink for mark in over_bars}
    fingers, more_fingers, stand = _fingers(mine, [each.box for each in endings if each.box])
    caught, caught_words = _sostenuto(mine)
    dynamics = _dynamics(mine)
    rolled = _arpeggios(mine, _inks(page, systems, mine.space))
    scripts = [*_scripts(mine, over), *((chord, "arpeggio", None) for chord in rolled)]
    trills = {glyph: chord for chord, name, glyph in scripts if name == "trill" and glyph}
    where = systems, index, outlines
    trill_lines = read_trill_lines(page, where, found.chords, trills, trilled)
    lined = {(chord, "trill") for chord, end in trill_lines.ends if end == "start"}
    return Marks(
        tuple(sorted(each[:2] for each in scripts if each[:2] not in lined)),
        tuple((chord, text) for chord, text, *_place in dynamics),
        tuple(sorted((chord, kind) for chord, (kind, _y) in hairpins.items())),
        tuple(fingers),
        tuple(sorted([*_pedals(mine, caught_words), *caught])),
        tuple(_octaves(mine, system)),
        (
            *_octave_sources(mine),
            *hairpin_words,
            *caught_words,
            *(word for ending in endings for word in ending.ink),
            *(word for mark in over_bars for word in mark.words),
        ),
        tuple(more_fingers),
        unfinished,
        tuple((chord, left, right, y) for chord, _text, left, right, y in dynamics),
        mine.over_their_staff((chord, y) for chord, *_place, y in dynamics),
        mine.over_their_staff((chord, y) for chord, (_kind, y) in hairpins.items()),
        tuple(
            (n, ((left + right) / 2 - found.chords[n].middle) / mine.space, mine.under_top(n, y))
            for n, _text, left, right, y in dynamics
        ),
        tuple((n, mine.under_top(n, y)) for n, (kind, y) in hairpins.items() if kind != "stop"),
        tuple(endings),
        over_bars,
        trill_lines,
        frozenset(
            (chord, name)
            for chord, name, glyph in scripts
            if glyph is not None and _is_under(found.chords[chord], glyph.box)
        ),
        tuple(_spots(mine, [*((n, name, g.box) for n, name, g in scripts if g), *stand])),
        tuple((chord, *said) for chord, said in sorted(rolled.items()) if any(said)),
    )


@dataclass(frozen=True, slots=True)
class _Mine:
    """What the rules share while one system's marks are read."""

    page: Page
    systems: Sequence[System]
    index: int
    found: Found
    outlines: Outlines
    sung: frozenset[tuple[str, float]] = frozenset()

    @property
    def system(self) -> System:
        return self.systems[self.index]

    @property
    def space(self) -> float:
        return self.system.space

    def place(self, x: float, y: float) -> int | None:
        """The staff of this system a point belongs to; None when it is another system's."""
        found = nearest(self.systems, x, y)
        if found is None or found[0] != self.index:
            return None
        return found[1]

    def staff_near(self, y: float) -> int:
        staves = self.system.staves
        return min(range(len(staves)), key=lambda n: staves[n].distance(y))

    def full_size(self, glyph: Glyph) -> float:
        """How large a sign would be if the staff nearest to it were of the full size."""
        return self.system.full_size(glyph.size, self.staff_near(glyph.y))

    def over_their_staff(self, places: Iterable[tuple[int, float]]) -> frozenset[int]:
        """The chords whose mark, given with how high on the page it is, stands over their staff."""
        chords, staves = self.found.chords, self.system.staves
        return frozenset(n for n, y in places if y < staves[chords[n].staff].top)

    def under_top(self, chord: int, y: float) -> float:
        """How far a height is under the top line of a chord's staff, in staff spaces."""
        return (y - self.system.staves[self.found.chords[chord].staff].top) / self.space

    def owns(self, box: Box) -> bool:
        """Whether a sign or a word between two lines of music is of this one."""
        return self.outlines.owner(box) == self.index

    def place_of_octave(self, left: float, right: float, y: float) -> int | None:
        """The staff of this system an octave sign from ``left`` to ``right`` belongs to.

        It is that of the note nearest to it among those it reaches over: far above a high note,
        the sign may stand nearer to the line of music before, and so may the note. The hook
        that ends its line turns to its notes.
        """
        turn = self._hook(right, y) or self._hook_further(right, y)
        places = places_of(self.page, self.systems)
        heads = [
            (abs(glyph.y - y), place)
            for glyph, place in zip(self.page.glyphs, places, strict=True)
            if place is not None
            and left <= glyph.box.middle_x <= right
            and names.head(glyph.name) is not None
            and (glyph.y - y) * turn >= 0
        ]
        if not heads:
            return self.place((left + right) / 2, y)
        system, staff = min(heads)[1]
        return staff if system == self.index else None

    def _hook(self, right: float, y: float) -> int:
        """Which way the hook at the end of an octave sign's line turns: 1 down, -1 up, 0 none."""
        for x, one, other in _uprights(self):
            if abs(x - right) <= 0.2 and min(abs(one - y), abs(other - y)) <= 0.2:
                return 1 if (one + other) / 2 > y else -1
        return 0

    def _hook_further(self, right: float, y: float) -> int:
        """The same for a sign that goes on over the end of a line of music, where it has no hook.

        It goes on at the start of the next line, over its first staff or under its last. With
        nothing there it is over the last line of the page, and goes on overleaf.
        """
        if not any(abs(right - system.right) <= 2 * self.space for system in self.systems):
            return 0
        below = [system for system in self.systems if system.staves[0].top > y]
        if not below:
            return 0
        after = below[1].staves[0].top if len(below) > 1 else math.inf
        for left, end, height in _dashed_levels(self):
            begins = left <= below[0].left + 20 * self.space
            if begins and below[0].staves[0].top < height < after:
                return self._hook(end, height) or self._hook_further(end, height)
        return 1 if len(below) == 1 else 0


@dataclass(frozen=True, slots=True)
class _Ink:
    """A note or a rest of the page with its stem: where it stands and the staff it is on."""

    middle: float
    y: float
    top: float
    bottom: float
    system: int
    staff: int


@once_a_page
def _inks(page: Page, systems: Sequence[System], space: float) -> Along[_Ink]:
    """Every note head and rest of the page, of whichever system, each with the stem it is on.

    They are found by their middles.
    """
    stems = Along(
        (stem for stem in thin_uprights(page, space) if stem.bottom - stem.top <= 12 * space),
        lambda stem: (stem.x,),
    )
    found: list[_Ink] = []
    for glyph, place in zip(page.glyphs, places_of(page, systems), strict=True):
        head = names.head(glyph.name) is not None
        if place is None or (not head and names.rest(glyph.name) is None):
            continue
        box = glyph.box
        top, bottom = box.top, box.bottom
        beside = [stem for x in (box.left, box.right) for stem in stems.near(x, 0.2 * space)]
        for stem in beside if head else ():
            if stem.top <= box.bottom and stem.bottom >= box.top:
                top, bottom = min(top, stem.top), max(bottom, stem.bottom)
        found.append(_Ink(box.middle_x, glyph.y, top, bottom, *place))
    return Along(found, lambda ink: (ink.middle,))


def _signed_staff(mine: _Mine, inks: Along[_Ink], box: Box) -> int | None:
    """The staff of this system whose note a sign is set at; None when it is another system's.

    A sign hugs its note, the end of its stem or the edge of its staff. So it belongs to the
    staff whose lines are nearest, unless a note right over or under it on another staff is
    nearer still: a note on ledger lines has its sign nearer to another staff than to its own.
    A staff with no note there takes the sign only when it is nearer by more than a space, and a
    note beside the sign, as each of two is that a fermata stands between, by as much as it is
    off to the side. Signs and numbers of fingers one over the other are at one note: that of
    the one of them that stands nearest to any.
    """
    if not mine.owns(box):
        return None
    ends = [_end_of_column(mine.page, box, way, mine.space) for way in (-1, 1)]
    return _hugged_staff(mine, inks, box, *ends)


def _hugged_staff(mine: _Mine, inks: Along[_Ink], box: Box, *ends: Box) -> int:
    """The staff of this system that a sign known to be of the system is of.

    ``ends`` are the last signs of its column, which may stand nearer to the note.
    """
    found = [near for each in (box, *ends) if (near := _hugged(mine, inks, each)) is not None]
    hugged = min(found, default=None)
    if hugged is None or hugged[1] != mine.index:
        return mine.staff_near(box.middle_y)
    return hugged[2]


_MIDWAY = 2.2
"""How far a sign between the staves of a piano is from the notes of both, in staff spaces."""


def _is_midway(mine: _Mine, inks: Along[_Ink], box: Box, staff: int) -> bool:
    """Whether a sign over a staff is on the line of the dynamics, midway to the staff before.

    It hugs no note, and so is of both hands as the dynamics there are. One that stands on the
    number of a finger, or on another sign, is of the note these are at.
    """
    space, y = mine.space, box.middle_y
    foot = _end_of_column(mine.page, box, 1, space).middle_y
    lower, upper = mine.system.staves[staff], mine.system.staves[staff - 1]
    if min(lower.top - foot, y - upper.bottom) <= _MIDWAY * space:
        return False
    beside = inks.near(box.middle_x, 1.6 * space)
    return all(max(ink.top - foot, y - ink.bottom) > _MIDWAY * space for ink in beside)


def _end_of_column(page: Page, box: Box, way: int, space: float) -> Box:
    """The last of the signs and the numbers of fingers set one over the other with a sign.

    ``way`` is 1 for those under it and -1 for those over it; a sign that has none is the last.
    """
    for glyph in page.glyphs:
        other = glyph.box
        gap = other.top - box.bottom if way > 0 else box.top - other.bottom
        if (
            (names.script(glyph.name) in MARKS or names.digit(glyph.name) is not None)
            and abs(other.middle_x - box.middle_x) <= space
            and -0.2 * space <= gap <= 0.8 * space
            and way * (other.middle_y - box.middle_y) > 0
        ):
            return _end_of_column(page, other, way, space)
    return box


def _hugged(mine: _Mine, inks: Along[_Ink], box: Box) -> tuple[float, int, int] | None:
    """How far a sign stands off the note it hugs, with that note's system and staff."""
    best: tuple[float, int, int] | None = None
    place = nearest(mine.systems, box.middle_x, box.middle_y)
    if place is not None:
        best = (mine.systems[place[0]].staves[place[1]].distance(box.middle_y) + mine.space, *place)
    for ink in inks.near(box.middle_x, 3.0 * mine.space):
        aside = max(0.0, abs(ink.middle - box.middle_x) - 1.6 * mine.space)
        lines = mine.systems[ink.system].staves[ink.staff]
        y = box.middle_y
        off = min(max(ink.top - y, y - ink.bottom, 0.0), lines.distance(y)) + aside
        if best is None or off < best[0]:
            best = (off, ink.system, ink.staff)
    return best


_PAUSES = frozenset({"breathe", "caesura"})
"""Signs that stand after the note they follow."""
_PLACES = frozenset({"segno", "coda"})
"""Signs that mark a place in the music, at a bar line as often as at a note."""


def _after(chords: Sequence[tuple[int, Chord]], x: float) -> int | None:
    """The chord that follows a place on a staff; the last one when none does."""
    following = [(chord.x, number) for number, chord in chords if chord.x >= x]
    if following:
        return min(following)[1]
    return max(((chord.x, number) for number, chord in chords), default=(0.0, None))[1]


def _scripts(mine: _Mine, over: Collection[Box]) -> list[tuple[int, str, Glyph | None]]:
    """The articulations and ornaments, each at its chord, but the signs ``over`` a bar line.

    A second sign of one kind at one place is another voice's, when a chord of that voice is
    there to take it.
    """
    found: list[tuple[int, str, Glyph | None]] = []
    taken: set[tuple[int, str]] = set()

    def put(chord: int, name: str, glyph: Glyph) -> None:
        found.append((chord, name, glyph))
        taken.add((chord, name))

    chords = mine.found.chords
    inks = _inks(mine.page, mine.systems, mine.space)
    for glyph in mine.page.glyphs:
        name = names.script(glyph.name)
        if name is None or name not in MARKS or glyph.box in over:
            continue
        if name in _PAUSES:
            staff = mine.place(glyph.box.middle_x, glyph.box.middle_y)
            before = [n for n, c in enumerate(chords) if c.staff == staff and c.x < glyph.box.left]
            if before and (before[-1], name) not in taken:  # two voices breathe: one over the other
                put(before[-1], name, glyph)
            continue
        staff = _signed_staff(mine, inks, glyph.box)
        if staff and _is_midway(mine, inks, glyph.box, staff):
            middle = glyph.box.middle_x
            above = (c for c in chords if c.staff == staff - 1 and c.rest is None)
            staff -= any(abs(c.middle - middle) <= 1.2 * mine.space for c in above)
        on_staff = [(n, c) for n, c in enumerate(chords) if c.staff == staff]
        # A head shoved aside by a second or an accidental stands off the sign's middle, and a
        # sign set among words farther.
        for reach in (1.2, 1.6, 3.0):
            near = [
                (_gap(c, glyph.box.middle_y), n)
                for n, c in on_staff
                if abs(c.middle - glyph.box.middle_x) <= reach * mine.space
            ]
            if near:
                free = [each for each in near if (each[1], name) not in taken]
                put(min(free or near)[1], name, glyph)
                break
        else:
            if name in _PLACES and (chord := _after(on_staff, glyph.box.middle_x)) is not None:
                put(chord, name, glyph)
    found.extend((chord, "glissando", None) for chord in _glissandos(mine))
    return found


def _glissandos(mine: _Mine) -> set[int]:
    """The chords a slanted line leads from, right beside a head, to a head of the next chord."""
    space = mine.space
    heads = [
        (head.glyph.box, number)
        for number, chord in enumerate(mine.found.chords)
        if not chord.small
        for head in chord.heads
    ]
    found: set[int] = set()
    for (x0, y0), (x1, y1) in _slides(mine):
        begins = [n for b, n in heads if 0 <= x0 - b.right <= space and _level(b, y0, space)]
        ends = [n for b, n in heads if 0 <= b.left - x1 <= space and _level(b, y1, space)]
        chords = mine.found.chords
        found.update(a for a in begins if any(chords[a].staff == chords[b].staff for b in ends))
    return found


def _level(head: Box, y: float, space: float) -> bool:
    return head.top - 0.2 * space <= y <= head.bottom + 0.2 * space


def _slides(mine: _Mine) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """The slanted lines of the page from their left end, a zigzag's short strokes joined."""
    ends = ((chain[0], chain[-1]) for chain in _chains(mine))
    return [(a, b) for a, b in ends if b[0] - a[0] > 0.5 * mine.space and a[1] != b[1]]


_TURNS = 5
"""How many points a zigzag has at least."""


def _chains(mine: _Mine) -> list[list[tuple[float, float]]]:
    """The thin lines of the page, those that begin where another ends as one: their points."""
    joined: dict[tuple[float, float], list[tuple[float, float]]] = {}
    for stroke in mine.page.strokes:
        if stroke.shape == "line" and not stroke.dashed and stroke.width < 0.3 * mine.space:
            first, second = ((round(x, 2), round(y, 2)) for x, y in _ends(stroke))
            joined.setdefault(first, []).append(second)
            joined.setdefault(second, []).append(first)
    found = []
    for start in sorted(point for point, others in joined.items() if len(others) == 1):
        chain = [start, joined[start][0]]
        while len(joined[chain[-1]]) == 2:
            chain.append(next((p for p in joined[chain[-1]] if p != chain[-2]), start))
        found.append(chain)
    return found


def _runs_along(mine: _Mine, inks: Along[_Ink], stack: Sequence[Box]) -> bool:
    """Whether an arpeggio's line belongs to this system: the one whose heads it runs along.

    One over a low staff may stand nearer to the system above. When it runs along no head, or
    along heads of two systems, the nearest staff says.
    """
    space = mine.space
    top, bottom = min(b.top for b in stack), max(b.bottom for b in stack)
    right = max(b.right for b in stack)
    owners = {
        ink.system
        for ink in inks.between(right, right + 4.5 * space)
        if top - 0.5 * space <= ink.y <= bottom + 0.5 * space
    }
    if len(owners) == 1:
        return mine.index in owners
    return mine.place(stack[0].middle_x, (top + bottom) / 2) is not None


_ARROWS = {"scripts.arpeggio.arrow.1": "up", "scripts.arpeggio.arrow.M1": "down"}


def _arpeggios(mine: _Mine, inks: Along[_Ink]) -> dict[int, tuple[str, bool]]:
    """The chords an arpeggio's wavy line stands before, with its arrow and whether it is joined.

    The line is a stack of one sign above another, with an arrow at one end, or a zigzag; a
    stack is one arpeggio, and it belongs to the chord just right of it whose heads it runs along.
    """
    space = mine.space
    signs = [g for g in mine.page.glyphs if g.name.startswith("scripts.arpeggio")]
    pieces = sorted((g.box for g in signs), key=lambda b: (round(b.middle_x), b.top))
    arrows = {g.box: _ARROWS[g.name] for g in signs if g.name in _ARROWS}
    stacks: list[list[Box]] = []
    for box in pieces:
        for stack in stacks:
            last = stack[-1]
            beside = abs(box.middle_x - last.middle_x) <= 0.5 * space
            if beside and abs(box.top - last.bottom) <= 0.5 * space:
                stack.append(box)
                break
        else:
            stacks.append([box])
    zigzags = (Box.around(chain) for chain in _chains(mine) if len(chain) >= _TURNS)
    stacks += [[box] for box in zigzags if box.width <= space and box.height >= 1.5 * space]
    found: dict[int, tuple[str, bool]] = {}
    for stack in stacks:
        top, bottom = min(b.top for b in stack), max(b.bottom for b in stack)
        right = max(b.right for b in stack)
        if not _runs_along(mine, inks, stack):
            continue
        near = [
            (chord.staff, chord.x - right, n)
            for n, chord in enumerate(mine.found.chords)
            if chord.rest is None
            and not chord.small
            and -0.5 * space <= chord.x - right <= 4 * space
            and any(top - space <= head.glyph.y <= bottom + space for head in chord.heads)
        ]
        staves = {each[0] for each in near}
        arrow = next((arrows[box] for box in stack if box in arrows), "")
        for staff in staves:  # one drawn through two staves is of both
            found[min(each for each in near if each[0] == staff)[2]] = arrow, len(staves) > 1
    return found


def _dynamic_groups(mine: _Mine) -> list[tuple[Box, float, str]]:
    """The dynamics' letters grouped: (bounds, height, text) of each that spells one."""
    letters = sorted(
        (
            g
            for g in mine.page.glyphs
            if names.dynamic_letter(g.name) is not None
            and mine.full_size(g) > 0.7 * mine.found.usual
            and mine.owns(g.box)
        ),
        key=lambda g: g.box.left,
    )
    space = mine.space
    groups: list[list[int]] = []
    for number, glyph in enumerate(letters):
        # Letters of staves one above the other interleave by their left edges: look back.
        for group in reversed(groups):
            before = letters[group[-1]]
            spelled = "".join(letters[n].name for n in group) + glyph.name
            if (
                abs(glyph.y - before.y) <= 0.3 * space
                and glyph.box.left - before.box.right <= 0.5 * space
                and any(word.startswith(spelled) for word in DYNAMICS)
            ):
                group.append(number)
                break
        else:
            groups.append([number])
    found: list[tuple[Box, float, str]] = []
    for group in groups:
        members = [letters[n] for n in group]
        text = "".join(g.name for g in members)
        if text in DYNAMICS:
            found.append((Box.of(g.box for g in members), members[0].y, text))
    return found


def _chord_near(mine: _Mine, x: float, y: float, box: Box, reach: float) -> int | None:
    """The chord at a place of a mark, of the mark's staff or of the nearest with one there."""
    staff = _marked_staff(mine, y, box)
    staves = sorted(
        range(len(mine.system.staves)),
        key=lambda n: (n != staff, mine.system.staves[n].distance(y)),
    )
    near = (mine.found.nearest(x, reach, each) for each in staves)
    return next((each for each in near if each is not None), None)


def _dynamic_chord(mine: _Mine, box: Box, y: float) -> int | None:
    """The chord a dynamic stands at: of the staff over it, or of the next nearest with one there.

    A dynamic is centred on its note: in a line with no bar line to tell its bar, one well aside
    from the note of the staff over it, and right at another staff's, is said when that one begins.
    One right under or over a grace note, with no other note near, is the grace note's.
    """
    space, middle = mine.space, box.middle_x
    chord = _chord_near(mine, middle, y, box, 3 * space)
    off = abs(mine.found.chords[chord].middle - middle) if chord is not None else 3 * space
    if off > 1.5 * space and not mine.system.boundaries:
        exact = _chord_near(mine, middle, y, box, 0.5 * space)
        if exact is not None:
            return exact
    graces = [
        (abs(each.middle - middle), number)
        for number, each in enumerate(mine.found.chords)
        if each.small and abs(each.middle - middle) <= 0.6 * space < off - space
    ]
    if graces:
        return min(graces)[1]
    return _last_before(mine, box, y) if chord is None else chord


def _last_before(mine: _Mine, box: Box, y: float) -> int | None:
    """The last chord before a mark set aside from every note, of its staff and in its bar."""
    staff = _marked_staff(mine, y, box)
    start = max((b.right for b in mine.system.boundaries if b.right <= box.left), default=0.0)
    before = [
        (chord.x, number)
        for number, chord in enumerate(mine.found.chords)
        if chord.staff == staff and start <= chord.x <= box.left
    ]
    return max(before)[1] if before else None


def _dynamics(mine: _Mine) -> list[tuple[int, str, float, float, float]]:
    """The dynamics, each with its chord, its left end, its right and its height."""
    found: list[tuple[int, str, float, float, float]] = []
    for box, y, text in _dynamic_groups(mine):
        chord = _dynamic_chord(mine, box, y)
        if chord is not None:
            found.append((chord, text, box.left, box.right, y))
    return sorted(found)


def _ends(stroke: Stroke) -> tuple[tuple[float, float], tuple[float, float]]:
    first, second = stroke.corners[:2]
    return first, second


def _slanted(mine: _Mine) -> list[Stroke]:
    space = mine.space
    found: list[Stroke] = []
    for stroke in mine.page.strokes:
        if stroke.shape != "line" or stroke.dashed or stroke.width >= 0.3 * space:
            continue
        (x0, y0), (x1, y1) = _ends(stroke)
        if abs(y1 - y0) <= 0.02 or abs(x1 - x0) <= 0.5 * space:
            continue
        if nearest(mine.systems, (x0 + x1) / 2, (y0 + y1) / 2) is not None:
            found.append(stroke)
    return found


@dataclass(frozen=True, slots=True)
class _Wedge:
    """A hairpin, or the part of one that a line of music holds: two lines that open or close."""

    left: float
    right: float
    y: float
    opens: bool
    whole: bool
    """Whether its lines meet. Those of a part before or after the line's end do not."""
    system: int
    wide: float = 0.0
    """How far apart its lines are where they are farthest."""

    @property
    def box(self) -> Box:
        """Its bounds."""
        return Box(self.left, self.y - self.wide / 2, self.right, self.y + self.wide / 2)


def _wedges(mine: _Mine) -> list[_Wedge]:
    """The hairpins of the page, from the left."""
    space = mine.space
    strokes = _slanted(mine)
    lines = [sorted(_ends(stroke)) for stroke in strokes]
    found: list[_Wedge] = []
    used: set[int] = set()
    for i, first in enumerate(lines):
        for j in range(i + 1, len(lines)):
            second = lines[j]
            level = all(abs(a[0] - b[0]) <= 0.1 for a, b in zip(first, second, strict=True))
            if i in used or j in used or not level:
                continue
            begins, ends = (b[1] - a[1] for a, b in zip(first, second, strict=True))
            wide, narrow = max(abs(begins), abs(ends)), min(abs(begins), abs(ends))
            tapers = wide - narrow > 0.1 * space and (begins * ends > 0 or narrow <= 0.05)
            if not tapers or not 0.4 * space <= wide <= 3 * space:
                continue
            y = (first[0][1] + second[0][1]) / 2
            place = mine.outlines.owner(strokes[i].box)
            if abs(y - (first[1][1] + second[1][1]) / 2) <= 0.3 * space and place is not None:
                used.update((i, j))
                opens, whole = abs(ends) > abs(begins), narrow <= 0.05
                found.append(_Wedge(first[0][0], first[1][0], y, opens, whole, place, wide))
    return sorted(found, key=lambda wedge: wedge.left)


def _hairpins(
    mine: _Mine, running: Collection[int]
) -> tuple[dict[int, tuple[str, float]], frozenset[int]]:
    """The hairpins by chord, and the staves where one goes on into the next line of music.

    Each is what it does at its chord (:attr:`Marks.hairpins`) and how high on the page it stands.
    ``running`` are the staves where one came in from the line before.
    """
    found: dict[int, tuple[str, float]] = {}
    unfinished: set[int] = set()
    left_over = set(running)
    wedges = _wedges(mine)
    own = [wedge for wedge in wedges if wedge.system == mine.index]
    for number, wedge in enumerate(own):
        start = _wedge_start(mine, wedge, own[:number])
        if start is None:
            continue
        staff = mine.found.chords[start].staff
        resumes = _begins_line(mine, wedge) and staff in left_over
        left_over.discard(staff)
        if wedge.whole or not wedge.opens:
            if not resumes:
                found[start] = "crescendo" if wedge.opens else "diminuendo", wedge.y
        elif not resumes:
            continue
        if _goes_on(mine, wedge, wedges):
            unfinished.add(staff)
            continue
        stop = _wedge_stop(mine, wedge, start)
        if stop is not None and stop not in found:
            found[stop] = "stop", wedge.y
    return found, frozenset(unfinished)


def _begins_line(mine: _Mine, wedge: _Wedge) -> bool:
    """Whether a hairpin stands before or at the first note of the line of music."""
    first = min((chord.x for chord in mine.found.chords), default=0.0)
    return wedge.left <= first + mine.space


def _goes_on(mine: _Mine, wedge: _Wedge, wedges: Sequence[_Wedge]) -> bool:
    """Whether a hairpin goes on in the next line of music.

    The lines of a closing one have not met at the end of the line. Those of an opening one say
    nothing, but the next line then begins with a part whose lines are apart from the start.
    """
    if wedge.right < mine.system.right - 3 * mine.space:
        return False
    if not wedge.opens:
        return not wedge.whole
    height = mine.system.staves[0].top
    return any(
        part.opens
        and not part.whole
        and part.system == mine.index + 1
        and abs((part.y - mine.systems[part.system].staves[0].top) - (wedge.y - height))
        <= 6 * mine.space
        for part in wedges
    )


def _wedge_start(mine: _Mine, wedge: _Wedge, before: Sequence[_Wedge]) -> int | None:
    """The chord a hairpin begins at.

    One that follows straight on another begins at the note after the last that one covers. One
    that a dynamic pushes aside begins at the dynamic's note: at a note of its own it would begin
    at that note's edge.
    """
    space = mine.space
    start = _chord_near(mine, wedge.left, wedge.y, wedge.box, 4 * space)
    if start is None:
        return None
    chord = mine.found.chords[start]
    if chord.x - wedge.left > 0.3 * space:
        for box, y, _text in _dynamic_groups(mine):
            if 0 <= wedge.left - box.right <= 1.5 * space and abs(y - wedge.y) <= 1.5 * space:
                pushed = _dynamic_chord(mine, box, y)
                return start if pushed is None else pushed
    edge = 2 * chord.middle - chord.x
    follows = any(
        abs(each.y - wedge.y) <= 0.5 * space
        and 0 <= wedge.left - each.right <= 0.6 * space
        and each.right >= edge - 0.1 * space
        for each in before
    )
    return _next_chord(mine, start) or start if follows else start


def _wedge_stop(mine: _Mine, wedge: _Wedge, start: int) -> int | None:
    """The chord a hairpin ends at, or whose dynamic it leads to.

    One that ends at the first note of a bar is drawn up to the bar line, past the last note
    before it.
    """
    stop = _dynamic_after(mine, wedge.right, wedge.y)
    if stop is None:
        staff = mine.found.chords[start].staff
        stop = mine.found.nearest(wedge.right, 4 * mine.space, staff)
        if stop is not None and _to_the_bar_line(mine, wedge, mine.found.chords[stop]):
            stop = _next_chord(mine, stop) or stop
    if stop is None or stop == start:
        stop = _next_chord(mine, start)
    return None if stop is None else _of_the_same_voice(mine.found, start, stop)


def _to_the_bar_line(mine: _Mine, wedge: _Wedge, last: Chord) -> bool:
    """Whether a hairpin goes on past a note to the bar line after it."""
    edge = 2 * last.middle - last.x
    return wedge.right > edge + 0.4 * mine.space and any(
        -0.5 * mine.space <= line.left - wedge.right <= 1.5 * mine.space
        for line in mine.system.boundaries
    )


def _next_chord(mine: _Mine, number: int) -> int | None:
    """The first chord of its staff right of a chord."""
    chord = mine.found.chords[number]
    later = [
        n
        for n, c in enumerate(mine.found.chords)
        if c.staff == chord.staff and not c.small and c.x > chord.x
    ]
    return later[0] if later else None


_TEXT_HAIRPINS = {
    "cresc": "crescendo text",
    "crescendo": "crescendo text",
    "dim": "diminuendo text",
    "dimin": "diminuendo text",
    "diminuendo": "diminuendo text",
    "decresc": "diminuendo text",
    "decrescendo": "diminuendo text",
}
"""The words that open a crescendo or decrescendo set as words and a dashed line."""


def _text_hairpins(mine: _Mine) -> tuple[list[tuple[int, str, float]], list[Word]]:
    """The hairpins set as ``cresc.`` or ``dim.`` with dashes after it, and those words.

    Each hairpin is its chord, what it does there and how high on the page it stands.

    The dashes tell it from the same word standing alone, which is a remark and no hairpin; the
    dashes end over the note where the hairpin stops.
    """
    lines = _dashed_levels(mine)
    space = mine.space
    chords = mine.found.chords
    found: list[tuple[int, str, float]] = []
    words: list[Word] = []
    for word in mine.page.words:
        kind = _TEXT_HAIRPINS.get(word.text.lower().rstrip("."))
        if kind is None or not mine.owns(word.box):
            continue
        box = word.box
        staff = mine.staff_near(box.middle_y)
        line = next(
            (
                end
                for left, end, y in lines
                if box.right - 0.5 * space <= left <= box.right + 3 * space
                and abs(y - box.middle_y) <= space
            ),
            None,
        )
        start = mine.found.nearest(box.left, 4 * space, staff)
        if line is None or start is None:
            continue
        found.append((start, kind, box.middle_y))
        words.append(word)
        stop = next(
            (
                n
                for n, chord in enumerate(chords)
                if chord.staff == staff and not chord.small and chord.middle >= line - 0.5 * space
            ),
            None,
        )
        if stop is not None and stop != start:
            found.append((stop, "stop", box.middle_y))
    return found, words


def _of_the_same_voice(found: Found, start: int, stop: int) -> int:
    """The chord a hairpin ends at: of two in one place, the one with its first note's stem."""
    end = found.chords[stop]
    beside = [
        number
        for number, chord in enumerate(found.chords)
        if chord.staff == end.staff and chord.x == end.x and not chord.small
    ]
    side = found.chords[start].stem
    return next((n for n in beside if found.chords[n].stem == side), stop)


def _dynamic_after(mine: _Mine, x: float, y: float) -> int | None:
    """The chord of a dynamic that stands just after a hairpin's end: the hairpin leads to it."""
    space = mine.space
    for box, level, _text in _dynamic_groups(mine):
        if -0.5 * space <= box.left - x <= 1.2 * space and abs(level - y) <= 2 * space:
            return _dynamic_chord(mine, box, level)
    return None


_FINGER_ROW = re.compile(r"[0-5](?:-[0-5])*")
"""A line of fingering: a finger, or several that change on one key: ``3-5``."""


def _finger_letter(glyph: Glyph) -> str | None:
    """The letter a small glyph is in a line of fingering; None for any other sign.

    A space set in a music font is a glyph with no name.
    """
    digit = names.digit(glyph.name)
    if digit is not None:
        return str(digit)
    return {"hyphen": "-", "period": ".", "": " "}.get(glyph.name)


def _apart(runs: list[list[tuple[str, Glyph]]]) -> Iterator[list[tuple[str, Glyph]]]:
    """The runs, one of digits with nothing between them split into fingers of their own."""
    for run in runs:
        if all(letter.isdigit() for letter, _ in run):
            yield from ([one] for one in run)
        else:
            yield run


def _finger_rows(mine: _Mine, others: Sequence[Box] = ()) -> list[tuple[str, Box]]:
    """The lines of small digits of this music: a finger each, or a change with its dashes.

    Letters set as one text stand against one another. A digit with a full stop after it is the
    number of an ending, and one that an octave sign is written with is no finger; nor is one in a
    circle, the number of a string, nor one of ``others``, the numbers in the brackets of endings.
    """
    usual, space = mine.found.usual, mine.space
    small = [
        (letter, glyph)
        for glyph in mine.page.glyphs
        if (letter := _finger_letter(glyph)) is not None and mine.full_size(glyph) <= 0.75 * usual
    ]
    small.sort(key=lambda pair: (round(pair[1].y, 1), pair[1].box.left))
    runs: list[list[tuple[str, Glyph]]] = []
    for letter, glyph in small:
        said, before = runs[-1][-1] if runs else ("", glyph)
        gap = glyph.box.left - before.box.right
        dashes = said in "- " and letter in "- "  # a change drawn out over the notes: 5-- --1
        if (
            said
            and abs(glyph.y - before.y) <= 0.1 * space
            and (abs(gap) <= 0.12 * space or (dashes and 0 <= gap <= 10 * space))
        ):
            runs[-1].append((letter, glyph))
        else:
            runs.append([(letter, glyph)])
    signs = [word.box for word in _octave_words(mine) if _octave_line(mine, word.box) is not None]
    signs += [*others, *_circles(mine)]
    rows: list[tuple[str, Box]] = []
    for run in _apart(runs):
        text = re.sub(r"[ -]*-[ -]*", "-", "".join(letter for letter, _ in run)).strip(" -")
        box = Box.around(
            point
            for _, glyph in run
            for point in ((glyph.box.left, glyph.box.top), (glyph.box.right, glyph.box.bottom))
        )
        known = not _FINGER_ROW.fullmatch(text) or any(sign.overlaps(box) for sign in signs)
        if not known and mine.owns(run[0][1].box):
            rows.append((text, box))
    return rows


def _circles(mine: _Mine) -> list[Box]:
    """The small circles that are drawn on the page."""
    boxes = [s.box for s in mine.page.strokes if s.shape == "curve" and not s.filled]
    return [
        box
        for box in boxes
        if abs(box.width - box.height) <= 0.1 * box.width and box.width <= 3 * mine.space
    ]


def _fingers(
    mine: _Mine, others: Sequence[Box] = ()
) -> tuple[
    list[tuple[int, int, int, bool]], list[tuple[int, str, bool]], list[tuple[int, str, Box]]
]:
    """The fingers of the heads, those beyond one for each head, and where all stand."""
    by_chord: dict[int, list[tuple[float, str]]] = {}
    stand: list[tuple[int, str, Box]] = []
    inks = _inks(mine.page, mine.systems, mine.space)
    rows = [
        (text, box, chord)
        for text, box in _finger_rows(mine, others)
        if (chord := _fingered_chord(mine, box, _hugged_staff(mine, inks, box))) is not None
    ]
    for stack in _stacks(rows, mine.space):
        whole = _whose_stack(mine, stack)
        for text, box, chord in stack:
            own = chord if whole is None else whole
            by_chord.setdefault(own, []).append((box.middle_y, text))
            stand.append((own, text, box))
    found: list[tuple[int, int, int, bool]] = []
    more: list[tuple[int, str, bool]] = []
    for number, texts in sorted(by_chord.items()):
        given, left = _give_fingers(mine.found.chords[number], texts)
        found.extend((number, head, finger, below) for head, (finger, below) in given.items())
        more.extend((number, text, below) for text, below in left)
    return sorted(found), more, sorted(stand, key=lambda each: each[2].middle_y)


def _spots(
    mine: _Mine, signs: Iterable[tuple[int, str, Box]]
) -> Iterator[tuple[int, str, float, float]]:
    """Where signs of chords stand beside the nearest head and under the top of the staff."""
    for number, name, box in signs:
        chord = mine.found.chords[number]
        middles = [head.glyph.box.middle_x for head in chord.heads] or [chord.middle]
        aside = min((box.middle_x - middle for middle in middles), key=abs)
        yield number, name, aside / mine.space, mine.under_top(number, box.middle_y)


type _Finger = tuple[str, Box, int]
"""A line of fingering, where it stands, and the chord it seems to be of."""

_STACKED = 0.8
"""How far apart, in staff spaces, the fingers of one chord are at most over one another."""


def _stacks(rows: Iterable[_Finger], space: float) -> list[list[_Finger]]:
    """The lines of fingering that stand close under one another together, from the top."""
    found: list[list[_Finger]] = []
    for row in sorted(rows, key=lambda each: each[1].top):
        for stack in found:
            over = stack[-1][1]
            level = abs(over.middle_x - row[1].middle_x) <= 0.3 * space
            if level and 0 <= row[1].top - over.bottom <= _STACKED * space:
                stack.append(row)
                break
        else:
            found.append([row])
    return found


def _whose_stack(mine: _Mine, stack: Sequence[_Finger]) -> int | None:
    """The chord a stack of fingers between two staves is of; None when nothing is in doubt.

    Its ends may be near a chord each. It is of the one it stands close to, as a finger does to
    the heads, the lines of the staff or a beam: a stem alone it stands beside.
    """
    over, under = mine.found.chords[stack[0][2]], mine.found.chords[stack[-1][2]]
    if over.staff >= under.staff:
        return None
    low = max(_span(over)[1], mine.system.staves[over.staff].bottom)
    high = min(_span(under)[0], mine.system.staves[under.staff].top)
    if over.group >= 0 and over.tip is not None:
        low = max(low, over.tip)
    if under.group >= 0 and under.tip is not None:
        high = min(high, under.tip)
    return stack[0][2] if stack[0][1].top - low <= high - stack[-1][1].bottom else stack[-1][2]


def _fingered_chord(mine: _Mine, box: Box, staff: int) -> int | None:
    """The chord a line of fingering stands at: a note before a rest, one right over or under it.

    It is of the staff whose note the digits hug, or of another when that one has none there.
    """
    space = mine.space
    near = []
    for number, chord in enumerate(mine.found.chords):
        off = abs(chord.middle - box.middle_x)
        if off <= 1.5 * space:
            place = (chord.rest is not None, chord.staff != staff, off > 0.6 * space)
            near.append((*place, _gap(chord, box.middle_y), number))
    return min(near)[-1] if near else _chord_beside(mine, box, staff)


def _chord_beside(mine: _Mine, box: Box, staff: int) -> int | None:
    """The chord with a head level with a digit and just right of it: fingers set to its left."""
    space = mine.space
    near = [
        (head.glyph.box.left - box.right, number)
        for number, chord in enumerate(mine.found.chords)
        if chord.staff == staff
        for head in chord.heads
        if abs(head.glyph.y - box.middle_y) <= 0.6 * space
        and 0 <= head.glyph.box.left - box.right <= 1.5 * space
    ]
    return min(near)[1] if near else None


def _give_fingers(
    chord: Chord, rows: list[tuple[float, str]]
) -> tuple[dict[int, tuple[int, bool]], list[tuple[str, bool]]]:
    """A chord's fingers by head, and those beyond, each with whether it is set below.

    A stack over the chord is given from its highest head down, one under it from its lowest up;
    of a stack taller than the chord the outer ones, which name no head, are left over.
    """
    top, bottom = _span(chord)
    heads = len(chord.heads)
    above = sorted((row for row in rows if row[0] < top), reverse=True)
    below = sorted(row for row in rows if row[0] > bottom)
    given: dict[int, tuple[int, bool]] = {}
    left: list[tuple[str, bool]] = []
    for stack, under in ((above, False), (below, True)):
        single = [text for _, text in stack if len(text) == 1]
        free = [head for head in range(heads) if head not in given]
        count = min(len(single), len(free))
        taken = free[:count][::-1] if under else free[len(free) - count :]
        given.update({head: (int(text), under) for head, text in zip(taken, single, strict=False)})
        left += [(text, under) for text in single[count:]]
        left += [(text, under) for _, text in stack if len(text) > 1]
    for y, text in (row for row in rows if top <= row[0] <= bottom):
        free = [head for head in range(heads) if head not in given]
        if free and len(text) == 1:
            given[min(free, key=lambda h: abs(chord.heads[h].glyph.y - y))] = (int(text), False)
        else:
            left.append((text, False))
    return given, left


def _pedalled_chord(mine: _Mine, box: Box) -> int | None:
    """The chord a pedal sign stands under, of the lowest staff with one there.

    It is centred on its note, or begins at it. A release between two notes is of the one
    before it.
    """
    space = mine.space
    staves = range(len(mine.system.staves) - 1, -1, -1)
    for staff in staves:
        chord = mine.found.nearest(box.middle_x, max(2 * space, 0.6 * box.width), staff)
        if chord is not None:
            return chord
    before = [
        (each.staff, each.x, number)
        for number, each in enumerate(mine.found.chords)
        if not each.small and each.x < box.middle_x
    ]
    return max(before)[-1] if before else None


def _sostenuto(mine: _Mine) -> tuple[list[tuple[int, str]], list[Word]]:
    """The sostenuto pedal, ``Sost. Ped.`` and the end of its bracket, with the words it takes."""
    space = mine.space
    found: list[tuple[int, str]] = []
    taken: list[Word] = []
    uprights = thin_uprights(mine.page, space)
    for word in (w for w in mine.page.words if w.text == "Sost."):
        after = next((w for w in mine.page.words if _is_next(word, w, space)), None)
        staff = mine.place(word.box.middle_x, word.box.middle_y)
        if after is None or after.text != "Ped." or staff is None:
            continue
        start = mine.found.nearest((word.box.left + after.box.right) / 2, 4 * space, staff)
        if start is None:
            continue
        found.append((start, "sostenuto down"))
        taken += [word, after]
        ends = [
            line.x
            for line in uprights
            if line.x > after.box.right
            and abs((line.top + line.bottom) / 2 - word.box.middle_y) <= space
            and line.bottom - line.top <= 2 * space
        ]
        stop = mine.found.nearest(min(ends), 3 * space, staff) if ends else None
        if stop is not None and stop != start:
            found.append((stop, "sostenuto up"))
    return found, taken


def _is_next(word: Word, after: Word, space: float) -> bool:
    """Whether a word follows another on its line."""
    level = abs(after.box.bottom - word.box.bottom) <= 0.5 * space
    return level and 0 < after.box.left - word.box.right <= 2 * space


def _pedals(mine: _Mine, others: Collection[Word] = ()) -> list[tuple[int, str]]:
    """What the sustain pedal does, by chord. ``others`` are the words of another pedal."""
    found: dict[int, set[str]] = {}
    for glyph in mine.page.glyphs:
        kind = names.pedal(glyph.name)
        if kind is None or not mine.owns(glyph.box):
            continue
        chord = _pedalled_chord(mine, _pressed_again(mine, glyph) if kind == "stop" else glyph.box)
        if chord is not None:
            found.setdefault(chord, set()).add(kind)
    for x, y, kind in _pedal_brackets(mine, others):
        head = Box(x, y - mine.space, x + 1.3 * mine.space, y)
        chord = _pedalled_chord(mine, head)
        if chord is not None:
            found.setdefault(chord, set()).add(kind)
    return sorted(
        (n, "change" if len(kinds) == 2 else next(iter(kinds))) for n, kinds in found.items()
    )


def _pressed_again(mine: _Mine, star: Glyph) -> Box:
    """The ``Ped.`` that a star stands right before, for a change at one note; or the star's own."""
    return next(
        (
            glyph.box
            for glyph in mine.page.glyphs
            if names.pedal(glyph.name) == "start"
            and abs(glyph.box.left - star.box.right) <= 0.5 * mine.space
            and star.box.top < glyph.box.bottom
            and glyph.box.top < star.box.bottom
        ),
        star.box,
    )


def _pedal_brackets(mine: _Mine, others: Collection[Word] = ()) -> list[tuple[float, float, str]]:
    """What the sustain pedal does by its line under the staff: (where, height, what).

    The line begins and ends with a stroke up to the notes. Where the pedal is changed the two
    strokes lean together to a peak. After the sign ``Ped.`` the line begins with none, and so
    it does where it goes on from the line of music before.
    """
    space = mine.space
    lines: list[tuple[tuple[float, float], tuple[float, float], Box]] = []
    for stroke in mine.page.strokes:
        if stroke.shape == "line" and not stroke.dashed and stroke.width < 0.3 * space:
            first, last = sorted(_ends(stroke))
            lines.append((first, last, stroke.box))
    bottom = mine.system.staves[-1].bottom
    level = [
        (left, right)
        for left, right, box in lines
        if abs(left[1] - right[1]) <= 0.02
        and right[0] - left[0] >= space
        and left[1] > bottom + 0.5 * space
        and mine.owns(box)
    ]
    found: list[tuple[float, float, str]] = []
    for left, right in level:
        ends = [_rises_at(lines, end, space) for end in (left, right)]
        if _is_numbered(mine, left, right, ends):
            continue
        if any(_leads(word.box, left, space) for word in others):
            continue
        for x, kind in zip(ends, ("start", "stop"), strict=True):
            if x is not None:
                found.append((x, left[1], kind))
    return found


def _leads(word: Box, left: tuple[float, float], space: float) -> bool:
    """Whether a line begins right after a word, level with it."""
    return -0.5 * space <= left[0] - word.right <= 3 * space and (
        word.top - space <= left[1] <= word.bottom + space
    )


def _rises_at(
    lines: Sequence[tuple[tuple[float, float], tuple[float, float], Box]],
    end: tuple[float, float],
    space: float,
) -> float | None:
    """Where the stroke up from the end of a pedal's line leads to, across; None without one."""
    for one, other, _box in lines:
        for foot, tip in ((one, other), (other, one)):
            at_end = abs(foot[0] - end[0]) <= 0.1 * space and abs(foot[1] - end[1]) <= 0.1 * space
            if at_end and 0.8 * space <= foot[1] - tip[1] <= 2 * space:
                return tip[0]
    return None


def _is_numbered(
    mine: _Mine,
    left: tuple[float, float],
    right: tuple[float, float],
    ends: Sequence[float | None],
) -> bool:
    """Whether a line with a stroke at one end is half a tuplet's bracket: its figure is by it."""
    space = mine.space
    free = [end[0] for end, x in zip((left, right), ends, strict=True) if x is None]
    return any(
        word.text.isdigit()
        and abs(word.box.middle_y - left[1]) <= space
        and any(word.box.left - 1.5 * space <= x <= word.box.right + 1.5 * space for x in free)
        for word in mine.page.words
    )


def _octave_sources(mine: _Mine) -> tuple[Word, ...]:
    """The page words an octave sign is written with: their text and a dashed line after them."""
    lines = _dashed_levels(mine)
    space = mine.space
    found = []
    for word in mine.page.words:
        if word.text.lower() not in _OCTAVE_WORDS:
            continue
        box = word.box
        if any(
            box.right - space <= left <= box.right + 3 * space
            and box.top - space <= y <= box.bottom + space
            and mine.place_of_octave(box.left, right, y) is not None
            for left, right, y in lines
        ):
            found.append(word)
    return tuple(found)


@dataclass(frozen=True, slots=True)
class _Word:
    text: str
    box: Box


def _octave_words(mine: _Mine) -> list[_Word]:
    words = [
        _Word(w.text.lower(), w.box) for w in mine.page.words if w.text.lower() in _OCTAVE_WORDS
    ]
    glyphs = sorted(
        (g for g in mine.page.glyphs if names.digit(g.name) in (1, 5, 8)),
        key=lambda g: g.box.left,
    )
    for number, glyph in enumerate(glyphs):
        digit = names.digit(glyph.name)
        if digit == 8:
            words.append(_Word("8", glyph.box))
        elif digit == 1 and number + 1 < len(glyphs):
            after = glyphs[number + 1]
            if (
                names.digit(after.name) == 5
                and 0 <= after.box.left - glyph.box.right <= 0.5 * mine.space
            ):
                words.append(_Word("15", Box.of((glyph.box, after.box))))
    return words


def _octave_line(mine: _Mine, box: Box, claimed: Collection[int] = ()) -> int | None:
    """Which of the system's dashed lines follows an octave sign's figure; None when none does."""
    space = mine.space
    return next(
        (
            n
            for n, (left, _right, y) in enumerate(_dashed_levels(mine))
            if n not in claimed
            and box.right - space <= left <= box.right + 3 * space
            and box.top - space <= y <= box.bottom + space
        ),
        None,
    )


def _dashed_levels(mine: _Mine) -> list[tuple[float, float, float]]:
    """The dashed level lines of the page: (left end, right end, height)."""
    found: list[tuple[float, float, float]] = []
    for stroke in mine.page.strokes:
        if stroke.shape != "line" or not stroke.dashed:
            continue
        (x0, y0), (x1, y1) = _ends(stroke)
        if abs(y1 - y0) > 0.05 or abs(x1 - x0) < mine.space:
            continue
        found.append((min(x0, x1), max(x0, x1), y0))
    return found


def _uprights(mine: _Mine) -> list[tuple[float, float, float]]:
    found: list[tuple[float, float, float]] = []
    for stroke in mine.page.strokes:
        if stroke.shape != "line":
            continue
        (x0, y0), (x1, y1) = _ends(stroke)
        if abs(x1 - x0) <= 0.05 and abs(y1 - y0) < 3 * mine.space:
            found.append((x0, y0, y1))
    return found


def _octaves(mine: _Mine, system: System) -> list[OctaveSign]:
    space = mine.space
    lines = _dashed_levels(mine)
    uprights = _uprights(mine)
    claimed: set[int] = set()
    signs: list[OctaveSign] = []
    for word in _octave_words(mine):
        box = word.box
        match = _octave_line(mine, box, claimed)
        if match is None:
            continue
        claimed.add(match)
        _, right, y = lines[match]
        staff = mine.place_of_octave(box.left, right, y)
        if staff is None:
            continue
        above = box.middle_y < system.staves[staff].top
        octaves = _OCTAVE_WORDS[word.text] * (1 if above else -1)
        hooked = any(
            abs(x - right) <= 0.2 and min(a, b) - 0.2 <= y <= max(a, b) + 0.2
            for x, a, b in uprights
        )
        reaches = right >= system.right - 2 * space
        signs.append(
            OctaveSign(staff, box.left - 0.5 * space, right, octaves, reaches and not hooked)
        )
    signs.extend(_continuations(mine, system, lines, claimed))
    return sorted(signs, key=lambda s: (s.staff, s.left))


def _continuations(
    mine: _Mine,
    system: System,
    lines: list[tuple[float, float, float]],
    claimed: set[int],
) -> list[OctaveSign]:
    space = mine.space
    chords = mine.found.chords
    if not chords:
        return []
    first_x = min(chord.x for chord in chords)
    uprights = _uprights(mine)
    found: list[OctaveSign] = []
    for number, (left, right, y) in enumerate(lines):
        if number in claimed or left > first_x + space:
            continue
        crowded = any(
            0 <= left - word.box.right <= 3 * space and abs(word.box.middle_y - y) <= 2 * space
            for word in mine.page.words
        )
        if crowded:
            continue
        staff = mine.place_of_octave(left, right, y)
        if staff is None:
            continue
        hooked = any(
            abs(x - right) <= 0.2 and min(a, b) - 0.2 <= y <= max(a, b) + 0.2
            for x, a, b in uprights
        )
        reaches = right >= system.right - 2 * space
        found.append(OctaveSign(staff, system.left, right, 0, reaches and not hooked))
    return found
