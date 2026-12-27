"""The ways the notes of a bar may be read before they are timed: its tuplets and its dots.

A tuplet's figure stands over a beam or in a bracket, and says of how many notes; in the time
of how many is left to the bar. A figure repeated is numbered once. A dot beside a head that
two voices share may lengthen either. Each way of settling these is one reading of the bar,
with how much it asks to be taken on trust; the grid (:mod:`grid`) tells which one adds up.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import pairwise, product

from euterpes.core.importers.partwise import Over, Under, Unprinted
from euterpes.core.reading.notes import Chord, Head
from euterpes.core.reading.page import Page, Word

RATIOS = {
    2: (2, 3),
    3: (3, 2),
    4: (4, 3),
    5: (5, 4),
    6: (6, 4),
    7: (7, 4),
    9: (9, 8),
    10: (10, 8),
    11: (11, 8),
    12: (12, 8),
    13: (13, 8),
}
"""A tuplet's number and what it means: so many notes in the time of so many."""

UNNUMBERED = frozenset({3, 6})
"""The tuplets that go without a number: triplets and sextuplets of a repeated figure. Others
(five, seven) are read so only when the piece numbers one of that size somewhere."""

_TIMES = {
    2: (3,),
    3: (2, 4),
    4: (3, 6),
    5: (4, 6, 3),
    6: (4, 9),
    7: (4, 8, 6),
    8: (6, 9),
    9: (8, 6),
}
"""In the time of how many a tuplet's notes may be played, the usual first."""
_MOST = 64
"""The largest number of a tuplet, as of a run of small notes."""

_OTHER_TIME = 0.2
_NO_FIGURE = 0.6
_UNSEEN = 1.0
_FINGERING = 0.6
_NO_TUPLET = 2.0
_FINGERS = 5
_MOVED_DOT = 0.1
_UNBEAMED = 0.3
_JOINED = 0.3
_BESIDE = 1.6
"""How far a rest of a beam's tuplet is from its notes, by how far these are from one another."""
_HOOK = 2.0
"""How long the hook at a bracket's end is at most, in staff spaces."""


@dataclass(frozen=True, slots=True)
class Figure:
    """A tuplet's figure on the page.

    Attributes:
        number: What it says.
        x: Its middle, across.
        y: Its middle, down.
        staff: The staff it is nearest to.
        bracket: Where the bracket it stands in begins and ends, across; None without one.
        points: Which way the hooks at the bracket's ends turn, to its notes: 1 down the page,
            -1 up, 0 without hooks.
        time: In the time of how many it says its notes are played, as in ``3:2``; 0 when it
            does not say.
    """

    number: int
    x: float
    y: float
    staff: int
    bracket: tuple[float, float] | None = None
    points: int = 0
    time: int = 0

    @property
    def times(self) -> tuple[int, ...]:
        """In the time of how many its notes may be played, the usual first."""
        return (self.time,) if self.time else _times(self.number)


@dataclass(frozen=True, slots=True)
class Group:
    """Some of a bar's chords, by their places in its list, as one tuplet.

    Attributes:
        members: The chords.
        ratio: How many are played in the time of how many.
        printed: Whether its figure is on the page.
        many: Whether it is all the notes of a stretch, to be cut into tuplets once timed.
    """

    members: tuple[int, ...]
    ratio: tuple[int, int]
    printed: bool = True
    many: bool = False


@dataclass(frozen=True, slots=True)
class Reading:
    """One way to read a bar's chords, and how much it asks to be taken on trust.

    Attributes:
        chords: The chords, with their dots and ratios.
        groups: The tuplets.
        doubt: What it asks before it is timed.
        last: Whether it is for a bar that no other reading solves.
    """

    chords: tuple[Chord, ...]
    groups: tuple[Group, ...]
    doubt: float
    last: bool = False


def figures_of(page: Page, words: dict[int, list[Word]], space: float) -> list[Figure]:
    """The tuplet figures of a system, each with the bracket it stands in."""
    made = []
    for staff, found in words.items():
        for word in found:
            left, right = _bracket(page, word, space)
            across = (left[0], right[0]) if left is not None and right is not None else None
            points = _hooks(page, (left, right), space) if left and right else 0
            number, time = said_by(word.text) or (0, 0)
            made.append(
                Figure(number, word.box.middle_x, word.box.middle_y, staff, across, points, time)
            )
    return made


_SAID = re.compile(r"(\d+)(?::(\d+))?")


def said_by(text: str) -> tuple[int, int] | None:
    """What a tuplet's figure says: of how many notes, and in the time of how many.

    0 for that when it is not said (``3``, and not ``3:2``). None for no such figure.
    """
    found = _SAID.fullmatch(text)
    if found is None:
        return None
    number, time = int(found[1]), int(found[2] or 0)
    if not _is_tuplet(number) or (found[2] and not 1 < time != number):
        return None
    return number, time


def _hooks(page: Page, ends: Sequence[tuple[float, float]], space: float) -> int:
    """Which way the short uprights at a bracket's ends turn: 1 down the page, -1 up, 0 none."""
    turns = 0
    for stroke in page.strokes:
        corners = stroke.corners
        if len(corners) != 2 or abs(corners[0][0] - corners[1][0]) > 0.1 * space:
            continue
        for x, y in ends:
            here, there = sorted((each[1] for each in corners), key=lambda end: abs(end - y))
            near = abs(corners[0][0] - x) <= 0.1 * space and abs(here - y) <= 0.1 * space
            if near and abs(there - here) <= _HOOK * space:
                turns += 1 if there > here else -1
    return (turns > 0) - (turns < 0)


_End = tuple[float, float]


def _bracket(page: Page, word: Word, space: float) -> tuple[_End | None, _End | None]:
    """The ends of the bracket broken by a figure: a thin line on each side of it."""
    left = right = None
    for stroke in page.strokes:
        box = stroke.box
        if box.width < 0.3 * space or box.height > 0.35 * box.width + 0.3 * space:
            continue
        if len(stroke.corners) != 2:
            continue
        ends = sorted(stroke.corners)
        if abs(ends[1][0] - word.box.left) < space and abs(ends[1][1] - word.box.middle_y) < space:
            left = ends[0]
        if abs(ends[0][0] - word.box.right) < space and abs(ends[0][1] - word.box.middle_y) < space:
            right = ends[1]
    return left, right


def on_their_staves(
    chords: Sequence[Chord], figures: Sequence[Figure], staves: int, space: float
) -> list[Figure]:
    """The figures, each with the staff of the notes its bracket spans or its beam joins.

    A figure under a staff's beam may stand nearer to the staff below, whose notes it cannot be
    for: they do not add up to it, or only as notes shorter than all of them. A bracket's hooks
    turn to its notes.
    """
    found = []
    every = [k for k, chord in enumerate(chords) if not chord.small]
    for figure in figures:
        near = sorted(range(staves), key=lambda staff: abs(staff - figure.staff))
        if figure.points:
            near.sort(key=lambda staff: not _turned_to(chords, figure, staff, space))
        ways: Iterable[tuple[int, list[int]]] = (
            (
                (staff, members)
                for staff in near
                for members in _spanned(chords, figure, staff, space)
            )
            if figure.bracket is not None
            else ((chords[each[0]].staff, each) for each in _beamed(chords, every, figure, space))
        )
        fits = [
            (_splits(chords, each, figure.number), staff)
            for staff, each in ways
            if _makes(chords, each, figure.number)
        ]
        _split, staff = min(fits, key=lambda fit: fit[0], default=(False, figure.staff))
        found.append(replace(figure, staff=staff))
    return found


def _turned_to(chords: Sequence[Chord], figure: Figure, staff: int, space: float) -> bool:
    """Whether a staff's notes within a bracket stand on the side its hooks turn to."""
    assert figure.bracket is not None
    left, right = figure.bracket
    heights = [
        _height(chord)
        for chord in chords
        if chord.staff == staff and left <= _right(chord) and chord.x <= right + 0.2 * space
    ]
    middle = sum(heights) / len(heights) if heights else figure.y
    return (middle - figure.y) * figure.points > 0


def _spanned(
    chords: Sequence[Chord], figure: Figure, staff: int, space: float
) -> Iterator[list[int]]:
    """The chords of one staff that a figure's bracket may span."""
    mine = [k for k, chord in enumerate(chords) if chord.staff == staff and not chord.small]
    yield from _bracketed(chords, mine, replace(figure, staff=staff), space)


def over_bar_lines(
    chords: Sequence[Chord],
    figures: Sequence[Figure],
    spans: Sequence[tuple[float, float]],
    space: float,
) -> tuple[list[Chord], list[Figure]]:
    """The chords of a system, and its figures but those of beams that cross a bar line.

    A bar is read by itself, so the notes under such a figure are given its ratio beforehand:
    those before the bar line show the figure, those after it go on in it.
    """
    made, left = list(chords), []
    for figure in figures:
        free = [k for k, chord in enumerate(made) if chord.ratio is None and not chord.small]
        ways = _beamed(made, free, figure, space)
        mine = next((each for each in ways if _makes(made, each, figure.number)), None)
        if (
            mine is None
            or figure.bracket is not None
            or any(start <= made[mine[0]].x and made[mine[-1]].x < end for start, end in spans)
        ):
            left.append(figure)
            continue
        ratio = _sided(figure, [made[k] for k in mine])((figure.number, figure.times[0]))
        for number, (start, end) in enumerate(spans):
            part = [k for k in mine if start <= made[k].x < end]
            shown = number == 0 or made[mine[0]].x >= start
            for k in part:
                made[k] = replace(
                    made[k],
                    ratio=ratio if shown else Unprinted(ratio),
                    opens=k == part[0],
                    closes=k == part[-1],
                )
    return made, left


def _sided(figure: Figure, chords: Sequence[Chord]) -> type[Over] | type[Under]:
    """What a figure's ratio is, as it stands over most of the heads of its chords or not."""
    heads = [head.glyph.box.middle_y for chord in chords for head in chord.heads]
    return Over if 2 * sum(figure.y < head for head in heads) >= len(heads) else Under


def _begun(chords: Sequence[Chord]) -> list[Group]:
    """The tuplets that cross one of the bar's lines, already given their ratio."""
    found: dict[tuple[int, int], list[int]] = {}
    for k, chord in enumerate(chords):
        if chord.ratio is not None:
            found.setdefault((chord.staff, chord.group), []).append(k)
    return [
        Group(tuple(members), ratio, not isinstance(ratio, Unprinted))
        for members in found.values()
        if (ratio := chords[members[0]].ratio) is not None
    ]


def readings(
    chords: Sequence[Chord],
    figures: Sequence[Figure],
    sizes: frozenset[int],
    space: float,
    measure: Fraction,
) -> list[Reading]:
    """The ways to read a bar's chords, all staves together, the likeliest first."""
    found: list[Reading] = []
    kinds = {(figure.number, figure.time): figure.times for figure in figures}
    begun = _begun(chords)
    for dotted, moved in _dottings(list(chords), space):
        claimed = _claimed(dotted, figures, space)
        said = {f: _sided(figures[f], [dotted[k] for k in own]) for f, own in claimed.items()}
        ways = [[*range(len(kinds[kind])), None] for kind in sorted(kinds)]
        for choice in product(*ways):
            chosen = dict(zip(sorted(kinds), choice, strict=True))
            groups = begun + [
                Group(members, said[f]((figures[f].number, figures[f].times[way])))
                for f, members in claimed.items()
                if (way := chosen[figures[f].number, figures[f].time]) is not None
            ]
            doubt = moved + sum(
                _dropped(*kind) if way is None else way * _OTHER_TIME
                for kind, way in chosen.items()
            )
            others = (*_unfigured(dotted, groups, sizes, measure, space), *_joined(dotted, groups))
            for more, extra in others:
                every = (*groups, *extra)
                last = any(group.many for group in extra)
                found.append(Reading(_given(dotted, every), every, doubt + more, last))
    found.sort(key=lambda reading: (reading.last, reading.doubt))
    return found


def _dropped(number: int, time: int) -> float:
    """What it asks to take a figure for no tuplet's: a finger's, when it may be one."""
    return _NO_TUPLET if time or number > _FINGERS else _FINGERING


def _is_tuplet(number: int) -> bool:
    """Whether a tuplet may have so many notes."""
    return number in RATIOS or max(RATIOS) < number <= _MOST


def _times(number: int) -> tuple[int, ...]:
    """In the time of how many the notes of a tuplet may be played, the usual first.

    Those of a large one are more than they stand for and fewer than twice as many, which are
    2, 4, 8 and so on, or, in a beat of three parts, 3, 6, 12 and so on. Seldom they are one or
    a few too little: 11 in the time of 12, as 7 may be in that of 8.
    """
    if number in _TIMES:
        return _TIMES[number]
    every = [*(2**power for power in range(3, 7)), *(3 * 2**power for power in range(1, 5))]
    fewer = [time for time in every if 0.8 * time <= number < time]
    return (*(time for time in every if time < number < 2 * time), *fewer)


def _usual(number: int) -> tuple[int, int]:
    return number, _times(number)[0]


def _given(chords: Sequence[Chord], groups: Iterable[Group]) -> tuple[Chord, ...]:
    """The chords with the ratios of their tuplets, the smaller of two that hold one its own."""
    made = list(chords)
    given: set[int] = set()
    for group in sorted(groups, key=lambda group: -len(group.members)):
        for k in group.members:
            around = made[k].ratio if k in given else None
            made[k] = replace(made[k], ratio=group.ratio, around=around)
        given.update(group.members)
    return tuple(made)


def _one_dot(one: Chord, other: Chord, space: float) -> bool:
    """Whether a dot may be either chord's: they share a head, or stand side by side.

    Two voices on one place, or a step apart, are set side by side, and there is room for one dot
    only, after both. Notes on two lines side by side share the space between them for a dot:
    one that stands in the space beyond is its own note's alone.
    """
    if not one.heads or not other.heads or one.staff != other.staff:
        return False
    if {id(head.glyph) for head in one.heads} & {id(head.glyph) for head in other.heads}:
        return True
    return abs(one.x - other.x) <= 1.6 * space and any(
        abs(a.position - b.position) <= 1
        or (abs(a.position - b.position) == 2 and a.position % 2 == 0 and _between(a, b))
        for a in one.heads
        for b in other.heads
    )


def _between(one: Head, other: Head) -> bool:
    """Whether the dot of either of two heads stands on the side where the other head is."""
    way = 1 if other.position > one.position else -1
    return one.dot != -way and other.dot != way


def _set_back(chords: Sequence[Chord], space: float) -> list[Chord]:
    """The chords, those set aside past the dots of another voice's put back in its column.

    A note that would stand on the dots of a chord in its own column is set to the right of them.
    One that begins with a third voice's note there, on its staff, is in a column of its own.
    """
    made = list(chords)
    for k, chord in enumerate(chords):
        if any(
            c is not chord and c.staff == chord.staff and abs(c.x - chord.x) < 0.3 * space
            for c in chords
        ):
            continue
        for other in chords:
            aside = space < chord.x - other.x <= _PAST_DOTS * space
            if (
                aside
                and other.dots
                and other.staff == chord.staff
                and any(abs(a.position - b.position) <= 2 for a in chord.heads for b in other.heads)
            ):
                made[k] = replace(chord, x=other.x)
    return made


_PAST_DOTS = 2.8
"""Spaces: how far a note is set aside by the dots of another in its column."""


def _dottings(chords: Sequence[Chord], space: float) -> Iterator[tuple[tuple[Chord, ...], float]]:
    """The chords as they stand, then with a note set back in its column or a dot given away.

    A dot by a head that two stems share may be the one's, the other's or both's: mostly the
    longer note's, or both notes' when they are alike. So may the one that two heads side by
    side at one height have room for.
    """
    pairs = [
        (j, k)
        for k, chord in enumerate(chords)
        for j in range(k)
        if (chord.dots or chords[j].dots) and _one_dot(chords[j], chord, space)
    ]
    yield tuple(chords), 0.0
    back = _set_back(chords, space)
    if back != chords:
        yield tuple(back), _MOVED_DOT
    if not pairs:
        return
    for one, two, alike in (
        (True, False, True),
        (True, False, False),
        (False, True, False),
        (True, True, True),
    ):
        made = list(chords)
        for j, k in pairs:
            dots = max(chords[j].dots, chords[k].dots)
            long, short = (j, k) if chords[j].value <= chords[k].value else (k, j)
            both = alike and chords[j].value == chords[k].value
            made[long] = replace(made[long], dots=dots if one else 0)
            made[short] = replace(made[short], dots=dots if two or both else 0)
        yield tuple(made), _MOVED_DOT if one else 2 * _MOVED_DOT


def _claimed(
    chords: Sequence[Chord], figures: Sequence[Figure], space: float
) -> dict[int, tuple[int, ...]]:
    """The chords each figure stands over, by the figure's place in the list."""
    found: dict[int, tuple[int, ...]] = {}
    taken = {k for k, chord in enumerate(chords) if chord.ratio is not None}
    order = sorted(range(len(figures)), key=lambda f: figures[f].bracket is None)
    for f in order:
        figure = figures[f]
        free = [k for k in range(len(chords)) if k not in taken and not chords[k].pair]
        best: tuple[int, list[int]] | None = None
        for members in _candidates(chords, free, figure, space):
            if _makes(chords, members, figure.number):
                odd = _oddness(chords, members, figure, space)
                if best is None or odd < best[0]:
                    best = odd, members
                if odd == 0:
                    break
        if best is not None:
            found[f] = tuple(best[1])
            taken.update(best[1])
    return {**found, **_around(chords, figures, found, space)}


def _around(
    chords: Sequence[Chord],
    figures: Sequence[Figure],
    found: Mapping[int, tuple[int, ...]],
    space: float,
) -> dict[int, tuple[int, ...]]:
    """The chords of the tuplets that hold others, whose notes count as their own figures say."""
    inner = [Group(members, _usual(figures[f].number)) for f, members in found.items()]
    counted = _given(chords, inner)
    free = [k for k, chord in enumerate(chords) if chord.ratio is None and not chord.pair]
    holding: dict[int, tuple[int, ...]] = {}
    for f, figure in enumerate(figures):
        if f in found:
            continue
        for members in _candidates(chords, free, figure, space):
            holds = any(set(group.members) <= set(members) for group in inner)
            if holds and _makes(counted, members, figure.number):
                holding[f] = tuple(members)
                break
    return holding


def _oddness(chords: Sequence[Chord], members: Sequence[int], figure: Figure, space: float) -> int:
    """How unlike a figure's notes these are that make up its number: 0 when like in every way.

    The equal parts are as long as the shortest of the notes at least, and the bracket goes from
    the first note to the last.
    """
    split = _splits(chords, members, figure.number)
    if figure.bracket is None:
        return int(split)
    left, right = figure.bracket
    ends = min(chords[k].x for k in members), max(_right(chords[k]) for k in members)
    short = ends[0] > left + 3 * space or ends[1] < right - 3 * space
    return int(split) + int(short)


def _splits(chords: Sequence[Chord], members: Sequence[int], number: int) -> bool:
    """Whether ``number`` equal parts of what chords add up to are shorter than each of them."""
    lengths = [chords[k].length for k in members]
    return sum(lengths, Fraction(0)) / number < min(lengths)


def _makes(chords: Sequence[Chord], members: Sequence[int], number: int) -> bool:
    """Whether chords add up to ``number`` equal parts, each a note value, plain or dotted."""
    if any(_one_column(chords[one], chords[two]) for one, two in pairwise(members)):
        return False  # they are not of one voice
    total = sum((chords[k].length for k in members), Fraction(0))
    part = total / number
    if not members or part.denominator & (part.denominator - 1):
        return False
    return part.numerator in (1, 3)


def _candidates(
    chords: Sequence[Chord], free: list[int], figure: Figure, space: float
) -> Iterator[list[int]]:
    if figure.bracket is not None:
        yield from _bracketed(chords, free, figure, space)
        return
    yield from _beamed(chords, free, figure, space)
    yield from _near(chords, free, figure, space)


def _height(chord: Chord) -> float:
    if chord.rest is not None:
        return chord.rest.box.middle_y
    return sum(head.glyph.y for head in chord.heads) / len(chord.heads)


def _right(chord: Chord) -> float:
    return chord.x + chord.sign.box.width


def _bracketed(
    chords: Sequence[Chord], free: list[int], figure: Figure, space: float
) -> Iterator[list[int]]:
    """The chords a bracket spans: those of the voice on its side, else all of its staff's.

    A bracket begins at the left of its first chord or, where stems rise to it, at the stem. Not
    every program draws it as far as its last chord.
    """
    assert figure.bracket is not None
    left, right = figure.bracket
    within: list[list[int]] = []
    for reach in (right, right + 0.2 * space):
        inside = [k for k in free if left <= _right(chords[k]) and chords[k].x <= reach]
        if inside not in within:
            within.append(inside)
            yield from _on_its_side(chords, inside, figure, space)


def _on_its_side(
    chords: Sequence[Chord], inside: list[int], figure: Figure, space: float
) -> Iterator[list[int]]:
    """Of the chords within a bracket, those of the voice on its side, then all its staff's."""
    mine = [k for k in inside if chords[k].staff == figure.staff]
    for some in (mine, inside):
        if not some:
            continue
        above = figure.y < sum(_height(chords[k]) for k in some) / len(some)
        if figure.points:
            above = figure.points > 0
        for stem in (1, -1) if above else (-1, 1):
            side = [k for k in some if chords[k].stem == stem]
            both = [k for k in some if chords[k].stem in (stem, 0)]
            yield from _with_own_rests(chords, side, both, stem, space)
            yield from (both, side, _shortest(chords, both))
        yield some


def _with_own_rests(
    chords: Sequence[Chord], notes: Sequence[int], both: Sequence[int], stem: int, space: float
) -> Iterator[list[int]]:
    """A voice's notes with the rests that may be its own, where the staff has two voices.

    A voice does not rest while it strikes a note. Of two rests at one time the upper voice has
    the upper one; and where the rests stand at two heights, each voice has its own height.
    """
    rests = [
        k
        for k in both
        if chords[k].rest is not None and not any(_one_column(chords[n], chords[k]) for n in notes)
    ]
    own = [
        k
        for k in rests
        if not any(
            j != k
            and _one_column(chords[k], chords[j])
            and (_height(chords[j]) - _height(chords[k])) * stem < 0
            for j in rests
        )
    ]
    yield sorted([*notes, *own], key=lambda k: chords[k].x)
    heights = [_height(chords[k]) for k in rests]
    if heights and max(heights) - min(heights) > space:
        middle = (max(heights) + min(heights)) / 2
        own = [k for k in own if (_height(chords[k]) - middle) * stem < 0]
        yield sorted([*notes, *own], key=lambda k: chords[k].x)


def _shortest(chords: Sequence[Chord], members: Sequence[int]) -> list[int]:
    """The chords, the shortest of each column only: one voice's, beside a longer note's."""
    return [
        k
        for k in members
        if not any(
            _one_column(chords[k], chords[j]) and chords[j].written < chords[k].written
            for j in members
        )
    ]


def _one_column(one: Chord, other: Chord) -> bool:
    """Whether two chords begin within half a head of each other."""
    return abs(one.x - other.x) < 0.5 * (_right(one) - one.x)


_NEARER = 5.0
"""How much nearer, in staff spaces, a beam with a rest is than another its figure may be for."""


def _beamed(
    chords: Sequence[Chord], free: Iterable[int], figure: Figure, space: float
) -> Iterator[list[int]]:
    """The beam a figure stands at the middle of, on whichever staves its notes are.

    A figure with no bracket is of a beam's notes alone, before it is of one's and a rest, unless
    this is much nearer.
    """
    groups: dict[int, list[int]] = {}
    for k in free:
        if chords[k].group >= 0:
            groups.setdefault(chords[k].group, []).append(k)
    ranked = []
    for members in groups.values():
        middle = (min(chords[k].x for k in members) + max(_right(chords[k]) for k in members)) / 2
        away = abs(middle - figure.x)
        if away > 1.5 * space or len(members) < 2:
            continue
        away += _apart([chords[k] for k in members], figure)
        ranked.append((away, sorted(members, key=lambda k: chords[k].x)))
        for rest in _rests_beside(chords, free, members, space):
            with_rest = sorted([*members, rest], key=lambda k: chords[k].x)
            ranked.append((away + _NEARER * space, with_rest))
    yield from (members for _rank, members in sorted(ranked))


def _apart(notes: Sequence[Chord], figure: Figure) -> float:
    """How far up or down the page a figure is from the notes of a beam, or from the beam."""
    apart = min(abs(_height(note) - figure.y) for note in notes)
    tips = sorted((note.x, note.tip) for note in notes if note.tip is not None)
    if not tips or tips[0][0] == tips[-1][0]:
        return apart
    (left, start), (right, end) = tips[0], tips[-1]
    beam = start + (end - start) * (figure.x - left) / (right - left)
    return min(apart, abs(beam - figure.y))


def _rests_beside(
    chords: Sequence[Chord], free: Iterable[int], members: Sequence[int], space: float
) -> list[int]:
    """The rests right before and right after a beam's notes, as short as they: of its tuplet.

    No other note of the beam's voice stands between, and the rest is hardly farther from the
    beam than its notes are from one another.
    """
    first, last = chords[members[0]], chords[members[-1]]
    apart = max(chords[two].x - chords[one].x for one, two in pairwise(members))
    reach = _BESIDE * max(apart, 2 * space)
    others = [chord for chord in chords if chord.stem == first.stem and chord.staff == first.staff]
    alike = [
        k
        for k in free
        if chords[k].rest is not None
        and chords[k].written == first.written
        and chords[k].staff in (first.staff, last.staff)
    ]
    before = [
        k
        for k in alike
        if space < first.x - chords[k].x <= reach
        and not any(chords[k].x + space < chord.x < first.x for chord in others)
    ]
    after = [
        k
        for k in alike
        if space < chords[k].x - last.x <= reach
        and not any(last.x < chord.x < chords[k].x - space for chord in others)
    ]
    found = [max(before, key=lambda k: chords[k].x)] if before else []
    return [*found, *([min(after, key=lambda k: chords[k].x)] if after else [])]


def _near(
    chords: Sequence[Chord], free: list[int], figure: Figure, space: float
) -> Iterator[list[int]]:
    """The run of one staff's chords whose middle is nearest the figure.

    The notes with stems one way go together, or all the staff's where it has one voice.
    """
    ranked = []
    mine = sorted((k for k in free if chords[k].staff == figure.staff), key=lambda k: chords[k].x)
    alone = all(chords[two].x - chords[one].x > space for one, two in pairwise(mine))
    for stem in (None,) if alone else (1, -1):
        line = mine if stem is None else _of_a_voice(chords, mine, stem, space)
        for i in range(len(line)):
            for j in range(i + 2, min(len(line), i + 2 * figure.number) + 1):
                run = line[i:j]
                away = abs((chords[run[0]].x + _right(chords[run[-1]])) / 2 - figure.x)
                if away <= 2 * space:
                    split = _cuts_beam(chords, run, line)
                    ranked.append((split, round(away / space), len(run), away, run))
    for *_rank, run in sorted(ranked):
        yield run


def _of_a_voice(chords: Sequence[Chord], line: Sequence[int], stem: int, space: float) -> list[int]:
    """A staff's chords with stems one way, and the rests that stand in none of their columns."""
    notes = [k for k in line if chords[k].stem == stem]
    return [
        k
        for k in line
        if chords[k].stem == stem
        or (chords[k].stem == 0 and all(abs(chords[k].x - chords[n].x) > space for n in notes))
    ]


def _cuts_beam(chords: Sequence[Chord], run: Sequence[int], line: Sequence[int]) -> int:
    """How many beams a run takes only some notes of."""
    inside, outside = set(run), set(line) - set(run)
    return len(
        {chords[k].group for k in inside if chords[k].group >= 0}
        & {chords[k].group for k in outside if chords[k].group >= 0}
    )


def _unfigured(
    chords: Sequence[Chord],
    groups: Sequence[Group],
    sizes: frozenset[int],
    measure: Fraction,
    space: float,
) -> Iterator[tuple[float, list[Group]]]:
    """The other tuplets a bar may hold with no figure: none, then beams of three, of six ...

    A triplet may open or close with a rest, which no beam joins to the two notes. A dotted note
    with a tremolo's strokes stands for three short ones, which are a triplet where the bar has
    no room for them.
    """
    yield 0.0, []
    if sum((chord.length for chord in _given(chords, groups)), Fraction(0)) <= measure:
        return
    taken = {k for group in groups for k in group.members}
    runs = [*_runs(chords, taken), *_begun_apart(chords, taken, sizes, space)]
    shown = {len(group.members): group.ratio for group in groups}
    alike = [Group(run, shown[len(run)], False) for run in runs if len(run) in shown]
    if alike:
        yield 0.3, alike
    trembled = [
        Group((k,), RATIOS[3], False)
        for k, chord in enumerate(chords)
        if chord.strokes and chord.dots == 1 and k not in taken
    ]
    if trembled:
        yield 0.3, trembled
    pairs = [Group(run, RATIOS[3], False) for run in _with_rests(chords, taken, space)]
    if pairs:
        yield 0.4 if 3 in shown else _NO_FIGURE, [*alike, *pairs]
    seen: list[list[Group]] = [alike]
    for chosen in ((3,), (6,), (3, 6), (5,), (7,)):
        some = [Group(run, RATIOS[len(run)], False) for run in runs if len(run) in chosen]
        if not set(chosen) <= sizes | {3, 6} or not some:
            continue
        for part in (some, *_by_staff(chords, some)):
            if part and part not in seen:
                seen.append(part)
                yield _NO_FIGURE, part
    if measure.numerator % 3 == 0 and measure <= _LONGEST_BAR:
        shown_so_far = bool(sizes & {2, 4})
        yield from _duplets(chords, taken, 0.0 if shown_so_far else _UNSEEN)
    yield from _throughout(chords, taken, sizes, measure)


def _duplets(
    chords: Sequence[Chord], taken: set[int], unseen: float
) -> Iterator[tuple[float, list[Group]]]:
    """Beams of two or of four in the time of three or of six, where the beats are dotted.

    ``unseen`` is what it costs besides that the piece has numbered none so far.
    """
    runs = _alike(chords, taken)
    for count in (2, 4):
        some = [Group(run, (2, 3), False) for run in runs if len(run) == count]
        if some:
            yield _NO_FIGURE + 0.1 + unseen, some


def _joined(
    chords: Sequence[Chord], groups: Sequence[Group]
) -> Iterator[tuple[float, list[Group]]]:
    """The other notes of a staff that sound along with a tuplet, played in its time as well.

    A quarter struck with the third of six eighths in the time of nine lasts for two of them:
    it is lengthened as they are, with no figure of its own. A dotted note may be too, if it
    begins after the tuplet does.
    """
    plain = _beside(chords, groups, dotted=False)
    if plain:
        yield _JOINED, plain
    every = _beside(chords, groups, dotted=True)
    if len(every) > len(plain):
        yield _JOINED + 0.1, every


def _beside(chords: Sequence[Chord], groups: Sequence[Group], *, dotted: bool) -> list[Group]:
    """The notes that stand among those of a tuplet on its staves, each to be played in its time."""
    taken = {k for group in groups for k in group.members}
    found: list[Group] = []
    for group in groups:
        staves = {chords[k].staff for k in group.members}
        xs = [chords[k].x for k in group.members]
        more = tuple(
            k
            for k, chord in enumerate(chords)
            if k not in taken
            and chord.staff in staves
            and (not chord.dots or (dotted and chord.x > min(xs) + _SIDE))
            and min(xs) - _SIDE <= chord.x <= max(xs) + _SIDE
            and chord.value > 0
        )
        taken.update(more)
        found += [Group((k,), group.ratio, False) for k in more]
    return found


_LONGEST_BAR = Fraction(3, 2)
"""The longest bar of dotted beats: 12/8."""
_SIDE = 1.0
"""How far aside, in millimetres, a note of a tuplet's column may stand from the tuplet's own."""


def _throughout(
    chords: Sequence[Chord], taken: set[int], sizes: frozenset[int], measure: Fraction
) -> Iterator[tuple[float, list[Group]]]:
    """The tuplets of a stretch that goes on in them: every note of the bar, or of one staff.

    A piece that moves in quintuplets from end to end prints their figure once. Each note of
    such a bar is shortened alike, its quarters and rests too, and some voice fills the bar so.
    Three equal notes with no beam among them may be a triplet inside it.
    """
    threes = [Group(run, RATIOS[3], False) for run in _unbeamed(chords, taken)]
    if threes:
        yield _NO_FIGURE + _UNBEAMED, threes
    staves = sorted({chord.staff for chord in chords})
    for scope in (staves, *([staff] for staff in staves if len(staves) > 1)):
        free = [k for k in range(len(chords)) if k not in taken and chords[k].staff in scope]
        if sum((chords[k].length for k in free), Fraction(0)) <= measure:
            continue
        if all(_adds_up(chords, staff, measure) for staff in {chords[k].staff for k in free}):
            continue  # the notes are right as they are written
        inside = [group for group in threes if set(group.members) <= set(free)]
        for number in sorted(sizes):
            ratio = RATIOS.get(number)
            if ratio is None or ratio[0] < ratio[1]:
                continue
            if not _fills(chords, set(free), ratio, measure):
                continue
            for some in ([], inside) if inside else ([],):
                mine = {k for group in some for k in group.members}
                rest = tuple(k for k in free if k not in mine)
                if rest:
                    doubt = _NO_FIGURE + (_UNBEAMED + 0.1 if some else 0.1)
                    yield doubt, [Group(rest, ratio, False, many=True), *some]


def _adds_up(chords: Sequence[Chord], staff: int, measure: Fraction) -> bool:
    """Whether a voice of the staff fills the bar as written, with room for the staff's others.

    It has the first note of the staff, and those past its last one are over before that ends:
    some notes that make up a bar, with more after them, do not fill it.
    """
    mine = [chord for chord in chords if chord.staff == staff and not chord.small]
    for stems in ((1, 0, -1), (1, 0), (-1, 0), (1,), (-1,)):
        line = [chord for chord in mine if chord.stem in stems]
        if not line or sum((chord.length for chord in line), Fraction(0)) != measure:
            continue
        last = max(line, key=lambda chord: chord.x)
        after = [c for c in mine if c.x > last.x and not _one_column(last, c)]
        begins = min(line, key=lambda chord: chord.x)
        opens = all(c.x >= begins.x or _one_column(begins, c) for c in mine)
        if opens and sum((c.length for c in after), Fraction(0)) <= last.length:
            return True
    return False


def _fills(
    chords: Sequence[Chord], free: set[int], ratio: tuple[int, int], measure: Fraction
) -> bool:
    """Whether one voice, with those of its notes in ``free`` in a tuplet, fills the bar."""
    share = Fraction(ratio[1], ratio[0])
    lengths = [chord.length * (share if k in free else 1) for k, chord in enumerate(chords)]
    staves = {chords[k].staff for k in free}
    lines = [
        [k for k, chord in enumerate(chords) if chord.staff == staff and chord.stem in stems]
        for staff in staves
        for stems in ((1, 0, -1), (1, 0), (-1, 0), (1,), (-1,))
    ]
    return any(sum((lengths[k] for k in line), Fraction(0)) == measure for line in lines)


def _unbeamed(chords: Sequence[Chord], taken: set[int]) -> list[tuple[int, ...]]:
    """The runs of just three equal notes with no beam, one after another on a staff."""
    found: list[tuple[int, ...]] = []
    for staff in sorted({chord.staff for chord in chords}):
        line = sorted(
            (k for k, chord in enumerate(chords) if chord.staff == staff),
            key=lambda k: chords[k].x,
        )
        run: list[int] = []
        for k in [*line, -1]:
            alike = k >= 0 and k not in taken and chords[k].group < 0 and not chords[k].dots
            alike = alike and chords[k].value > 0 and chords[k].rest is None
            if run and not (alike and chords[k].value == chords[run[0]].value):
                if len(run) == 3:
                    found.append(tuple(run))
                run = []
            if alike:
                run.append(k)
    return found


def _by_staff(chords: Sequence[Chord], groups: list[Group]) -> Iterator[list[Group]]:
    for staff in sorted({chords[group.members[0]].staff for group in groups}):
        yield [group for group in groups if chords[group.members[0]].staff == staff]


def _runs(chords: Sequence[Chord], taken: set[int]) -> list[tuple[int, ...]]:
    """The runs of equal beamed notes that may be a tuplet, a long run of threes cut in threes."""
    return [part for run in _alike(chords, taken) for part in _cut(run)]


def _begun_apart(
    chords: Sequence[Chord], taken: set[int], sizes: frozenset[int], space: float
) -> Iterator[tuple[int, ...]]:
    """The beams one note short of a tuplet the piece numbers, with what stands before them.

    A tuplet may begin with a rest, or with a note that has a flag of its own: no beam joins
    either to the notes after it.
    """
    free = [k for k in range(len(chords)) if k not in taken]
    for run in _alike(chords, taken):
        if len(run) < 3 or len(run) + 1 not in sizes:
            continue
        first = chords[run[0]]
        rests = [k for k in _rests_beside(chords, free, run, space) if chords[k].x < first.x]
        before = [
            k
            for k in free
            if chords[k].staff == first.staff
            and chords[k].x < first.x
            and not _one_column(chords[k], first)
        ]
        last = max(before, key=lambda k: chords[k].x, default=None)
        lone = last is not None and chords[last].group < 0 and chords[last].rest is None
        if rests:
            yield (rests[0], *run)
        elif last is not None and lone and chords[last].written == first.written:
            yield (last, *run)


def _with_rests(
    chords: Sequence[Chord], taken: set[int], space: float
) -> Iterator[tuple[int, ...]]:
    """Two notes under a beam and the rest beside them as short as they, each two but once."""
    free = [k for k in range(len(chords)) if k not in taken]
    for run in _alike(chords, taken):
        rests = _rests_beside(chords, free, run, space) if len(run) == 2 else []
        if rests:
            free.remove(rests[0])
            yield tuple(sorted([*run, rests[0]], key=lambda k: chords[k].x))


def _alike(chords: Sequence[Chord], taken: set[int]) -> list[tuple[int, ...]]:
    """The runs of equal notes under one beam."""
    beams: dict[int, list[int]] = {}
    for k in sorted(range(len(chords)), key=lambda k: chords[k].x):
        if chords[k].group >= 0 and k not in taken:
            beams.setdefault(chords[k].group, []).append(k)
    found: list[tuple[int, ...]] = []
    for members in beams.values():
        run: list[int] = []
        for k in [*members, -1]:
            alike = k >= 0 and not chords[k].dots
            if run and not (alike and chords[k].value == chords[run[0]].value):
                found.append(tuple(run))
                run = []
            if alike:
                run.append(k)
    return found


def _cut(run: tuple[int, ...]) -> list[tuple[int, ...]]:
    if len(run) in (3, 5, 6, 7):
        return [run]
    if len(run) % 3 == 0:
        return [run[i : i + 3] for i in range(0, len(run), 3)]
    return []
