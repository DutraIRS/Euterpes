"""Which score of a file, and which of its staves, each system of a printed page is.

A file prints one score after another (a song, then its flute part), and within a score a system
may print only the staves that play: a song's piano alone while the voice rests, an organ's
manuals without the pedal. Reading a system's music needs to know whose staves they are.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from itertools import pairwise

from euterpes.core.reading import names
from euterpes.core.reading.level_lines import tablatures
from euterpes.core.reading.page import Page, Word
from euterpes.core.reading.staves import System, braced, bracketed, find_staves
from euterpes.core.reading.titles import headings, side_of

_INDENT = 2.0  # spaces: how far a score's first line stands in from the others
_WIDE = 15.0  # spaces from a staff's left end within which its opening clef stands
_RESIZED = 0.1  # of a staff's size: how much two staves differ that are not of one score


@dataclass(frozen=True, slots=True)
class Place:
    """Where a system's music goes.

    Attributes:
        piece: Which score of the file it belongs to, from 0.
        slots: Which of the score's staves each of its staves is, from 0.
        flagged: Whether two places fitted it equally well and one was chosen.
    """

    piece: int
    slots: tuple[int, ...]
    flagged: bool = False


@dataclass(frozen=True, slots=True)
class _Facts:
    """What a system shows of which staves it holds.

    ``joined`` are the staves that a bracket joins to the one above. The last three are whether
    it opens with a time signature, whether it tells one at its end, after its last bar line, for
    the next line, and whether that bar line is a final one.
    """

    count: int
    left: float
    space: float
    page: int
    groups: frozenset[tuple[int, ...]]
    opening: tuple[str, ...]
    closing: tuple[str, ...]
    labels: tuple[str, ...]
    joined: frozenset[int] = frozenset()
    timed: bool = False
    warned: bool = False
    ended: bool = False
    headed: bool = False
    """Whether it comes after music that came to its end, with a heading between them."""


@dataclass(frozen=True, slots=True)
class Ensemble:
    """The staves of a score: how they are joined at the left, and what they are called.

    Attributes:
        groups: The staves each brace or bracket joins, as (``brace`` or ``bracket``, the first
            staff, the last staff), from 0, those within others first.
        names: For a staff with a name before its first line or the others, by its number, the
            two. The name of a braced pair is its first staff's.
    """

    groups: tuple[tuple[str, int, int], ...] = ()
    names: tuple[tuple[int, str, str], ...] = ()


def ensembles(every: list[tuple[Page, System]], places: list[Place]) -> list[Ensemble]:
    """What the staves of each score of the file are.

    Its first widest system shows how they are joined. A staff's name is the one before the
    score's first line, and the short one that before the next line the staff is in.
    """
    found: list[Ensemble] = []
    for number, width in enumerate(widths(every, places)):
        mine = [
            (*each, place.slots)
            for each, place in zip(every, places, strict=True)
            if place.piece == number
        ]
        page, system = next(each[:2] for each in mine if len(each[2]) == width)
        braces, brackets = braced(page, system.staves), bracketed(page, system.staves)
        groups = [
            (kind, staves[0], staves[-1])
            for kind, joined in (("bracket", brackets), ("brace", braces))
            for staves in joined
        ]
        groups.sort(key=lambda group: group[2] - group[1])
        first = _names(*mine[0][:2])
        named = dict(zip(mine[0][2], first, strict=True))
        short: dict[int, str] = {}
        for each in mine[1:]:
            if not short.keys() >= {*each[2]}:
                short = dict(zip(each[2], _names(*each[:2]), strict=True)) | short
        names = tuple(
            (staff, named.get(staff, ""), short.get(staff, ""))
            for staff in range(width)
            if named.get(staff) or short.get(staff)
        )
        found.append(Ensemble(tuple(groups), names))
    return found


def _names(page: Page, system: System) -> list[str]:
    """What is written before each staff; what is before a braced pair, at its first staff.

    In a pair of two players each staff has a name of its own.
    """
    found = [_said_before(page, system, (number,)) for number in range(len(system.staves))]
    for group in braced(page, system.staves):
        if not all(found[number] for number in group):
            name = _said_before(page, system, group)
            for number in group:
                found[number] = name if number == group[0] else ""
    return found


def _said_before(page: Page, system: System, unit: Sequence[int]) -> str:
    """What is written before some staves, at their height, and after a score in their row."""
    top, bottom = _reach(page, system, unit)
    edge = min(system.staves[n].left for n in unit)
    beside = [s for s in find_staves(page) if s.right < edge and s.top < bottom and top < s.bottom]
    after = max((staff.right for staff in beside), default=0.0)
    signs = {-1: "♭", 1: "♯"}
    accidentals = [
        Word(sign, glyph.box, glyph.size, glyph.font)
        for glyph in page.glyphs
        if (sign := signs.get(names.accidental(glyph.name) or 0)) is not None
    ]
    near = [
        word
        for word in (*page.words, *accidentals)
        if after <= word.box.left and word.box.right <= edge and top <= word.box.middle_y <= bottom
    ]
    return re.sub(r" (?=[♭♯])", "", _in_rows(near))


def _reach(page: Page, system: System, unit: Sequence[int]) -> tuple[float, float]:
    """Between which heights the name of some staves stands: with the tablature under them."""
    first, last = system.staves[unit[0]], system.staves[unit[-1]]
    bottom = last.bottom
    if unit[-1] + 1 < len(system.staves):
        beyond = system.staves[unit[-1] + 1].top
    else:
        beyond = last.bottom + 12 * last.space
    under = [box.bottom for box in tablatures(page) if last.bottom < box.top < beyond]
    return first.top - first.space, max([bottom, *under]) + last.space


def _in_rows(words: list[Word]) -> str:
    """Words read in their rows from left to right; a number alone on its row is a bar's."""
    rows: list[list[Word]] = []
    for word in sorted(words, key=lambda each: each.box.bottom):
        if rows and word.box.top < rows[-1][-1].box.middle_y:
            rows[-1].append(word)
        else:
            rows.append([word])
    texts = [[each.text for each in sorted(row, key=lambda w: w.box.left)] for row in rows]
    return " ".join(" ".join(row) for row in texts if not all(text.isdigit() for text in row))


def place_systems(every: list[tuple[Page, System]]) -> list[Place]:
    """For each system, its score and which of the score's staves its staves are.

    A score's first line stands in from the others (the room for the instruments' names), so
    an indented line after the first begins another score, and so does a time signature at the
    beginning of a line that the music before, at its end, gave no warning of. Where none is
    printed, so does a heading over a line where the music before came to its end. Within a score,
    a system with fewer staves than the widest leaves out those that rest. It shows the others in
    their order, and which they are is told, in this order of trust, by the braces (a braced pair
    stays a pair, a lone staff stays alone), the instruments' names at the left, short or whole,
    the brackets, the clef each staff opens with against the clef the staff last ended with, then
    by the staves being neighbours and by the place the system before had. A system that the
    braces cannot place in the score begins another one. When two places still fit equally, one
    is taken and flagged.
    """
    facts = [_facts(page, system) for page, system in every]
    for number in range(1, len(facts)):
        facts[number] = replace(facts[number], headed=_is_headed(every, number))
    places: list[Place] = []
    for number, (start, end) in enumerate(_scores(facts)):
        places += [replace(place, piece=number) for place in _placed(facts[start:end])]
    return places


def widths(every: list[tuple[Page, System]], places: list[Place]) -> list[int]:
    """How many staves each score of the file has: its widest system's."""
    found: list[int] = []
    for (_page, system), place in zip(every, places, strict=True):
        while len(found) <= place.piece:
            found.append(0)
        found[place.piece] = max(found[place.piece], len(system.staves))
    return found


def _is_headed(every: Sequence[tuple[Page, System]], number: int) -> bool:
    """Whether a heading stands between a system and the one before it on its page.

    What stands at the right edge alone (*Fine*, *Da Capo*) is said at the end of the music.
    """
    page = every[number][0]
    if every[number - 1][0] is not page:
        return False
    systems = [system for other, system in every if other is page]
    lines = headings(page, systems, systems.index(every[number][1]))
    return any(side_of(page, systems, line) != "right" for line in lines)


def _facts(page: Page, system: System) -> _Facts:
    groups = frozenset(braced(page, system.staves))
    marks = [_clefs(page, system, number) for number in range(len(system.staves))]
    times = _times(page, system)
    last = system.boundaries[-1] if system.boundaries else None
    first = system.boundaries[0].left if system.boundaries else system.right
    opening = min(first, system.left + _WIDE * system.space)
    return _Facts(
        len(system.staves),
        system.left,
        system.space,
        page.number,
        groups,
        tuple(mark[0] for mark in marks),
        tuple(mark[1] for mark in marks),
        _labels(page, system, groups),
        frozenset(n for group in bracketed(page, system.staves) for n in group[1:]),
        timed=any(x < opening for x in times),
        warned=last is not None and any(x > last.left for x in times),
        ended=last is not None and last.heavy > 0,
    )


def _times(page: Page, system: System) -> list[float]:
    """Where the first staff has time signatures: a sign, or two numbers that meet at its middle."""
    staff, near = system.staves[0], 0.3 * system.space
    found: list[float] = []
    lower: list[float] = []
    upper: list[float] = []
    for glyph in page.glyphs:
        if not staff.left <= glyph.x <= staff.right or staff.distance(glyph.box.middle_y) > 0.0:
            continue
        if names.time_sign(glyph.name) is not None:
            found.append(glyph.x)
        elif names.digit(glyph.name) is not None:
            if abs(glyph.y - staff.lines[2]) < near:
                upper.append(glyph.box.middle_x)
            elif abs(glyph.y - staff.lines[-1]) < near:
                lower.append(glyph.box.middle_x)
    return found + [x for x in upper if any(abs(x - other) < system.space for other in lower)]


def _clefs(page: Page, system: System, number: int) -> tuple[str, str]:
    """The sign (G, F or C) a staff opens with, and the one it ends with; empty for none."""
    staff = system.staves[number]
    found = sorted(
        (glyph.box.left, sign)
        for glyph in page.glyphs
        if (sign := names.clef(glyph.name)) is not None
        and staff.left - staff.space <= glyph.box.left <= staff.right
        and staff.distance(glyph.box.middle_y) == 0.0
    )
    opening = [
        sign[0] for left, sign in found if not sign[1] and left <= staff.left + _WIDE * staff.space
    ]
    return (opening[0] if opening else "", found[-1][1][0] if found else "")


def _labels(page: Page, system: System, groups: frozenset[tuple[int, ...]]) -> tuple[str, ...]:
    """The name written at the left of each staff: of its brace's pair when it has one."""
    labels: list[str] = []
    for number, staff in enumerate(system.staves):
        unit = next((group for group in groups if number in group), (number,))
        top, bottom = _reach(page, system, unit)
        words = sorted(
            (word.box.left, word.text)
            for word in page.words
            if word.box.right <= staff.left + 0.5
            and top <= word.box.middle_y <= bottom
            and not word.text.isdigit()
        )
        labels.append(" ".join(text for _left, text in words))
    return tuple(labels)


def _scores(facts: list[_Facts]) -> list[tuple[int, int]]:
    """The runs of systems that are one score each, as (first, one past the last).

    An indented line, or a system whose braces fit none of the widest's, begins another.
    So does a line that opens with a time signature after music that came to its end, or with a
    heading over it, or in another size: within a score a change is told at the end of the line
    before. And so does one with a heading over it after music that came to its end, among pieces
    that print no time signature: over one that does, the heading is of a part of it (*Minore*).
    """
    if not facts:
        return []
    edges = _edges(facts)
    starts = [0]
    for number, (before, fact) in enumerate(pairwise(facts), 1):
        stands_in = fact.left - edges[fact.page % 2] >= _INDENT * fact.space
        told = any(each.timed for each in facts[starts[-1] : number])
        titled = fact.headed and before.ended and not told
        if stands_in or titled or _begins_anew(before, fact):
            starts.append(number)
    bounds = [*starts, len(facts)]
    runs: list[tuple[int, int]] = []
    for begin, end in pairwise(bounds):
        runs += _unfitted(facts, begin, end)
    return runs


def _begins_anew(before: _Facts, fact: _Facts) -> bool:
    """Whether a line opens with a time signature that is another score's."""
    resized = abs(fact.space - before.space) > _RESIZED * fact.space
    return fact.timed and not before.warned and (before.ended or resized or fact.headed)


def _edges(facts: list[_Facts]) -> tuple[float, float]:
    """Where the lines of music begin that stand in from no others: on even pages, and on odd.

    A book's left and right pages have margins of their own. One line alone does not tell a
    margin from an indent.
    """
    least = min(fact.left for fact in facts)
    found = []
    for side in (0, 1):
        lefts = sorted(fact.left for fact in facts if fact.page % 2 == side)
        told = len(lefts) > 1 and lefts[1] - lefts[0] < 0.5 * facts[0].space
        found.append(lefts[0] if told else least)
    return found[0], found[1]


def _unfitted(facts: list[_Facts], begin: int, end: int) -> list[tuple[int, int]]:
    """The run cut where a system's braces fit none of the widest system's staves."""
    widest = max(facts[begin:end], key=lambda fact: fact.count)
    fitting = [_fits(fact, widest) for fact in facts[begin:end]]
    if not fitting[0]:
        cut = begin + fitting.index(True) if True in fitting else end
    else:
        cut = begin + fitting.index(False) if False in fitting else end
    return [(begin, end)] if cut >= end else [(begin, cut), *_unfitted(facts, cut, end)]


def _fits(fact: _Facts, widest: _Facts) -> bool:
    return fact.count == widest.count or _taken(_units(fact), _units(widest))


type _Units = list[tuple[int, ...]]
"""The staves of a system from the top: those that a brace joins as one, the others alone."""


def _units(fact: _Facts) -> _Units:
    found: _Units = []
    for number in range(fact.count):
        if not any(number in unit for unit in found):
            found.append(next((each for each in fact.groups if number in each), (number,)))
    return found


def _taken(units: _Units, widest: _Units) -> bool:
    """Whether the units of a system are some of the widest's, in their order."""
    left = iter(len(unit) for unit in widest)
    return all(len(unit) in left for unit in units)


def _placed(run: list[_Facts]) -> list[Place]:
    """The staves of each system of a score among those of its widest system."""
    widest = max(run, key=lambda fact: fact.count)
    ended = list(widest.opening)
    named: list[set[str]] = [set() for _ in range(widest.count)]
    for fact in run:
        if fact.count == widest.count:
            for names_, label in zip(named, fact.labels, strict=True):
                names_.add(label)
    last = 0
    places: list[Place] = []
    for fact in run:
        if fact.count == widest.count:
            place = Place(0, tuple(range(fact.count)))
        else:
            place = _Choice(fact, widest, ended, named, last).best()
        places.append(place)
        last = place.slots[0]
        for slot, closing, label in zip(place.slots, fact.closing, fact.labels, strict=True):
            ended[slot] = closing or ended[slot]
            named[slot].add(label)
    return places


type _Merit = tuple[int, int, int, int]
"""How well staves fit: by their names, their brackets, their clefs, and as neighbours."""


class _Choice:
    """Which of the widest system's staves those of a system with fewer are."""

    def __init__(
        self, fact: _Facts, widest: _Facts, ended: list[str], named: list[set[str]], last: int
    ) -> None:
        self.fact, self.widest = fact, widest
        self.ended, self.named, self.last = ended, named, last
        self.units, self.slots = _units(fact), _units(widest)
        self.braced = _taken(self.units, self.slots)
        if not self.braced:
            self.units = [(number,) for number in range(fact.count)]
            self.slots = [(number,) for number in range(widest.count)]
        self._known: dict[tuple[int, int], tuple[_Merit, int, tuple[int, ...]]] = {}

    def best(self) -> Place:
        """The staves that fit best; of those that fit alike the nearest to the last place."""
        ways = [
            self._from(0, place) for place in range(len(self.slots)) if self._possible(0, place)
        ]
        most = max(way[0] for way in ways)
        tied = [way for way in ways if way[0] == most]
        _merit, count, slots = min(tied, key=lambda way: (abs(way[2][0] - self.last), way[2]))
        return Place(0, slots, not self.braced or len(tied) > 1 or count > 1)

    def _possible(self, unit: int, place: int) -> bool:
        """Whether a unit may be the widest's at a place, the units after it finding theirs."""
        same = len(self.units[unit]) == len(self.slots[place])
        return same and _taken(self.units[unit + 1 :], self.slots[place + 1 :])

    def _from(self, unit: int, place: int) -> tuple[_Merit, int, tuple[int, ...]]:
        """The best places for the units from one on, that one's place given.

        They are told as how well they fit, in how many ways as well, and the staves they are.
        """
        if (unit, place) not in self._known:
            self._known[unit, place] = self._found(unit, place)
        return self._known[unit, place]

    def _found(self, unit: int, place: int) -> tuple[_Merit, int, tuple[int, ...]]:
        own = self._merit(unit, place)
        if unit + 1 == len(self.units):
            return own, 1, self.slots[place]
        ways: list[tuple[_Merit, int, tuple[int, ...]]] = []
        for after in range(place + 1, len(self.slots)):
            if self._possible(unit + 1, after):
                merit, count, slots = self._from(unit + 1, after)
                ways.append((_sum(merit, self._beside(unit, place, after)), count, slots))
        most = max(way[0] for way in ways)
        tied = [way for way in ways if way[0] == most]
        return _sum(own, most), sum(way[1] for way in tied), self.slots[place] + tied[0][2]

    def _merit(self, unit: int, place: int) -> _Merit:
        """How well a unit's names and clefs are those of the staves at a place."""
        clefs = names_ = 0
        for number, slot in zip(self.units[unit], self.slots[place], strict=True):
            opening, label = self.fact.opening[number], self.fact.labels[number]
            if opening and self.ended[slot]:
                clefs += 1 if opening == self.ended[slot] else -1
            if label:
                names_ += max((_alike(label, name) for name in self.named[slot]), default=0)
        return names_, 0, clefs, 0

    def _beside(self, unit: int, place: int, after: int) -> _Merit:
        """How well a unit and the next one are joined as the staves at two places are."""
        above, below = self.slots[place][-1], self.slots[after][0]
        together = all(slot in self.widest.joined for slot in range(above + 1, below + 1))
        joined = self.units[unit + 1][0] in self.fact.joined
        return 0, 1 if joined == together else 0, 0, 1 if after == place + 1 else 0


def _sum(one: _Merit, other: _Merit) -> _Merit:
    return one[0] + other[0], one[1] + other[1], one[2] + other[2], one[3] + other[3]


def _alike(label: str, name: str) -> int:
    """How well a name before a staff is that of an instrument: 3 for the same, 0 for another.

    A shortened one is the beginning of the name (Ob., Oboe), or some of its letters in their
    order from the first (Vc., Violoncello). The number of a player is his alone.
    """
    if label == name:
        return 3
    one, other = _spelled(label), _spelled(name)
    if not one[0] or not other[0] or one[1] != other[1]:
        return 0
    short, long = sorted((one[0], other[0]), key=len)
    if long.startswith(short):
        return 2
    letters = iter(long)
    return 1 if short[0] == long[0] and all(letter in letters for letter in short) else 0


def _spelled(name: str) -> tuple[str, tuple[str, ...]]:
    """The letters of an instrument's name in small, and the numbers of its players."""
    words = re.findall(r"[^\W\d_]+|\d+", name)
    numbers = [word for word in words[1:] if word.isdigit() or re.fullmatch("[IV]+", word)]
    letters = "".join(word for word in words if word not in numbers)
    romans = {"I": "1", "II": "2", "III": "3", "IV": "4", "V": "5", "VI": "6"}
    return letters.casefold(), tuple(romans.get(number, number) for number in numbers)
