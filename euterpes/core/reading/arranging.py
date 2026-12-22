"""Which score of a file, and which of its staves, each system of a printed page is.

A file prints one score after another (a song, then its flute part), and within a score a system
may print only the staves that play: a song's piano alone while the voice rests, an organ's
manuals without the pedal. Reading a system's music needs to know whose staves they are.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from euterpes.core.reading import names
from euterpes.core.reading.page import Page
from euterpes.core.reading.staves import System, braced

_INDENT = 2.0  # spaces: how far a score's first line stands in from the others
_WIDE = 15.0  # spaces from a staff's left end within which its opening clef stands


@dataclass(frozen=True, slots=True)
class Place:
    """Where a system's music goes.

    Attributes:
        piece: Which score of the file it belongs to, from 0.
        offset: The score's staff its first staff is, from 0.
        flagged: Whether two places fitted it equally well and one was chosen.
    """

    piece: int
    offset: int
    flagged: bool = False


@dataclass(frozen=True, slots=True)
class _Facts:
    """What a system shows of which staves it holds."""

    count: int
    left: float
    space: float
    page: int
    groups: frozenset[tuple[int, ...]]
    opening: tuple[str, ...]
    closing: tuple[str, ...]
    labels: tuple[str, ...]


def place_systems(every: list[tuple[Page, System]]) -> list[Place]:
    """For each system, its score and the score's staff its first staff is.

    A score's first line stands in from the others (the room for the instruments' names), so
    an indented line after the first begins another score. Within a score, a system with fewer
    staves than the widest is a window of the widest's staves, in order, chosen in this order
    of trust: the braces (a braced pair stays a pair, a lone staff stays alone), the instrument
    name at the left, the clef each staff opens with against the clef the staff last ended
    with, then the place the system before had. A system that the braces cannot place in the
    score begins another one. When two windows still fit equally, one is taken and flagged.
    """
    facts = [_facts(page, system) for page, system in every]
    places: list[Place] = []
    for number, (start, end) in enumerate(_scores(facts)):
        places += [Place(number, p.offset, p.flagged) for p in _windows(facts[start:end])]
    return places


def widths(every: list[tuple[Page, System]], places: list[Place]) -> list[int]:
    """How many staves each score of the file has: its widest system's."""
    found: list[int] = []
    for (_page, system), place in zip(every, places, strict=True):
        while len(found) <= place.piece:
            found.append(0)
        found[place.piece] = max(found[place.piece], len(system.staves))
    return found


def _facts(page: Page, system: System) -> _Facts:
    groups = frozenset(braced(page, system.staves))
    marks = [_clefs(page, system, number) for number in range(len(system.staves))]
    return _Facts(
        len(system.staves),
        system.left,
        system.space,
        page.number,
        groups,
        tuple(mark[0] for mark in marks),
        tuple(mark[1] for mark in marks),
        _labels(page, system, groups),
    )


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
        top = system.staves[unit[0]].top - staff.space
        bottom = system.staves[unit[-1]].bottom + staff.space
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

    An indented line, or a system whose braces fit no window of the widest, begins another.
    """
    if not facts:
        return []
    least = min(fact.left for fact in facts)
    starts = [0]
    for number, fact in enumerate(facts[1:], 1):
        if fact.left - least >= _INDENT * fact.space:
            starts.append(number)
    bounds = [*starts, len(facts)]
    runs: list[tuple[int, int]] = []
    for begin, end in pairwise(bounds):
        runs += _unfitted(facts, begin, end)
    return runs


def _unfitted(facts: list[_Facts], begin: int, end: int) -> list[tuple[int, int]]:
    """The run cut where a system's braces fit no window of the widest system's staves."""
    widest = max(facts[begin:end], key=lambda fact: fact.count)
    fitting = [_fits(fact, widest) for fact in facts[begin:end]]
    if not fitting[0]:
        cut = begin + fitting.index(True) if True in fitting else end
    else:
        cut = begin + fitting.index(False) if False in fitting else end
    return [(begin, end)] if cut >= end else [(begin, cut), *_unfitted(facts, cut, end)]


def _fits(fact: _Facts, widest: _Facts) -> bool:
    return fact.count == widest.count or bool(_braced_windows(fact, widest))


def _braced_windows(fact: _Facts, widest: _Facts) -> list[int]:
    """The windows of the widest system's staves that keep every brace as it is."""
    return [
        start
        for start in range(widest.count - fact.count + 1)
        if _shifted(fact.groups, start) == _inside(widest.groups, start, fact.count)
    ]


def _shifted(groups: frozenset[tuple[int, ...]], start: int) -> frozenset[tuple[int, ...]]:
    return frozenset(tuple(index + start for index in group) for group in groups)


def _inside(
    groups: frozenset[tuple[int, ...]], start: int, count: int
) -> frozenset[tuple[int, ...]]:
    """The braces that touch the window: each must lie wholly within it to be kept."""
    touching = {g for g in groups if any(start <= index < start + count for index in g)}
    return frozenset(touching)


def _windows(run: list[_Facts]) -> list[Place]:
    """Each system of a score as a window of the staves of its widest system."""
    widest = max(run, key=lambda fact: fact.count)
    ended = [""] * widest.count
    named = [""] * widest.count
    last = 0
    places: list[Place] = []
    for fact in run:
        if fact.count == widest.count:
            place = Place(0, 0)
        else:
            place = _choose(fact, widest, ended, named, last)
        places.append(place)
        last = place.offset
        for number in range(fact.count):
            if fact.closing[number]:
                ended[place.offset + number] = fact.closing[number]
            if fact.labels[number]:
                named[place.offset + number] = fact.labels[number]
    return places


def _choose(fact: _Facts, widest: _Facts, ended: list[str], named: list[str], last: int) -> Place:
    fitting = _braced_windows(fact, widest)
    flagged = not fitting
    options = fitting or list(range(widest.count - fact.count + 1))

    def merit(start: int) -> tuple[int, int]:
        clefs = names_ = 0
        for number in range(fact.count):
            slot = start + number
            if fact.opening[number] and ended[slot]:
                clefs += 1 if fact.opening[number] == ended[slot] else -1
            if fact.labels[number] and fact.labels[number] == named[slot]:
                names_ += 1
        return (names_, clefs)

    best = max(merit(start) for start in options)
    tied = [start for start in options if merit(start) == best]
    if len(tied) == 1:
        return Place(0, tied[0], flagged)
    return Place(0, min(tied, key=lambda start: (abs(start - last), start)), True)
