"""Ties and slurs: the curves of a page joined to the notes they join."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass, field, replace
from math import hypot, inf

from euterpes.core.reading import names
from euterpes.core.reading.along import Along
from euterpes.core.reading.arcs import TINY, Arc, arcs
from euterpes.core.reading.notes import Chord, Found
from euterpes.core.reading.page import Box, Glyph, Page, once_a_page
from euterpes.core.reading.signatures import ClefSign
from euterpes.core.reading.staves import System, Upright, nearest, thin_uprights


@dataclass(frozen=True, slots=True)
class Joins:
    """What the curves of a system join, and those that join nothing.

    Attributes:
        ties: The heads a tie begins at, each as (index of its chord in ``found.chords``,
            index of the head in that chord).
        slurs: The chords each slur begins and ends at, by index; None for an end on another line.
        tied: The head each tie of the line ends at, with that it begins at.
        loose: The chords that level curves from the line before lead to: the rest of a tie, it
            seems, but a slur may look the same.
        ringing: The chords with a short tie that leads to no note: they are left to ring.
        resumed: The chords with a short tie that comes from no note, as at a second ending.
        sides: Which side of its notes each of the ``slurs`` is on: 1 over them, -1 under them.
        tie_sides: The same of the ``ties``, by the head each begins at.
    """

    ties: frozenset[tuple[int, int]]
    slurs: tuple[tuple[int | None, int | None], ...]
    tied: Mapping[tuple[int, int], tuple[int, int]] = field(default_factory=dict)
    loose: tuple[int, ...] = ()
    ringing: frozenset[int] = frozenset()
    resumed: frozenset[int] = frozenset()
    sides: tuple[int, ...] = ()
    tie_sides: Mapping[tuple[int, int], int] = field(default_factory=dict)

    @property
    def slur_starts(self) -> tuple[tuple[int, int], ...]:
        """For the chords a slur begins at, how many: (index of the chord, count)."""
        return tuple(sorted(Counter(n for n, _ in self.slurs if n is not None).items()))

    @property
    def slur_stops(self) -> tuple[tuple[int, int], ...]:
        """The same for the chords a slur ends at."""
        return tuple(sorted(Counter(n for _, n in self.slurs if n is not None).items()))


@dataclass(frozen=True, slots=True)
class _Post:
    """A chord as a slur's end finds it.

    Attributes:
        number: Its index in ``found.chords``.
        chord: The chord.
        points: Where a slur may rest: the middle of each head, and the end of the stem.
    """

    number: int
    chord: Chord
    points: tuple[tuple[float, float], ...]


_Line = tuple[Page, Sequence[System], int]
"""A line of music: its page, the systems of that page, and which of them it is."""


def read_joins(
    page: Page,
    systems: Sequence[System],
    index: int,
    found: Found,
    after: tuple[Page, Sequence[System]] | None = None,
    clefs: Sequence[ClefSign] = (),
) -> Joins:
    """The ties and slurs of one system; ``after`` is the next page with its systems, if any.

    ``clefs`` are the clefs of the system: a note tied over a change of clef has the second of
    its heads at another place of the staff.
    """
    following = _next_line((page, systems, index), after)
    space = systems[index].space
    chords = found.chords
    if not chords:
        return Joins(frozenset(), ())
    edges = min(chord.x for chord in chords), max(chord.x for chord in chords)
    stems = _stems(page, space)
    posts = _posts(chords, stems, space)
    placed = _by_pitch(chords, clefs)
    own = {head.glyph for chord in chords for head in chord.heads}
    ties: dict[tuple[int, int], int] = {}
    tied: dict[tuple[int, int], tuple[int, int]] = {}
    slurs: list[tuple[int | None, int | None]] = []
    sides: list[int] = []
    loose: list[int] = []
    mine = [a for a in arcs(page) if _system_of(a, page, systems, stems, (index, own)) == index]
    open_ties = _open_ties(mine, placed, systems[index])
    for arc in sorted((arc for arc in mine if arc not in open_ties), key=_from_outside):
        level = _is_level(arc, space)
        tie, end = _tie(arc, placed, space, edges[1], ties.keys()) if level else (None, None)
        if tie and arc.right[0] > edges[1] + space:
            tie = _goes_on((page, systems, index), following, chords, tie, arc)
        side = 1 if arc.up else -1
        if tie is not None:
            ties[tie] = side
            if end is not None:
                tied[end] = tie
        elif arc.right[0] - arc.left[0] >= TINY:
            slur = _slur(arc, posts, space, edges)
            if level and _is_second_half(arc, chords, space, edges[0]):
                loose += [] if slur is None or slur[1] is None else [slur[1]]
            elif slur is not None:
                slurs.append(slur)
                sides.append(side)
    ringing, resumed = (
        frozenset(number for number, side in open_ties.values() if side == way) for way in (1, -1)
    )
    ends = tuple(slurs), tied, tuple(loose), ringing, resumed
    return Joins(frozenset(ties), *ends, tuple(sides), ties)


def _is_level(arc: Arc, space: float) -> bool:
    return abs(arc.left[1] - arc.right[1]) <= 0.15 * space


_OPEN = 2.5
"""How long, in staff spaces, a tie with a note at one end only is at most."""


_LEVEL_WITH = 1.1
"""How far in height a tie with one end begins or ends from its head at most, in staff spaces."""


def _open_ties(
    mine: Sequence[Arc], chords: Sequence[Chord], system: System
) -> dict[Arc, tuple[int, int]]:
    """The curves that are ties with a note at one end only, each as :func:`_open_tie` tells."""
    level = (arc for arc in mine if _is_level(arc, system.space))
    told = {arc: _open_tie(arc, chords, system) for arc in level}
    return {arc: place for arc, place in told.items() if place is not None}


def _open_tie(arc: Arc, chords: Sequence[Chord], system: System) -> tuple[int, int] | None:
    """The chord a short level curve with a note at one end only is at, and the side it is on.

    The side is 1 for a tie that leaves the chord and -1 for one that comes to it. The curve is
    beside a head, as a tie is, and has no note at its other end, nor the end of the line of
    music, which a tie to the next line reaches.
    """
    space = system.space
    left, right = arc.left[0], arc.right[0]
    ends = max((line.left for line in system.boundaries), default=system.right)
    begins = min((chord.x for chord in chords), default=0.0)
    if right - left > _OPEN * space or right > ends - space:
        return None
    if _tie(arc, chords, space, inf, frozenset())[1] is not None:
        return None
    near = [
        (abs(head.glyph.y - arc.left[1]), number, head.glyph.box)
        for number, chord in enumerate(chords)
        for head in chord.heads
        if not chord.small and abs(head.glyph.y - arc.left[1]) <= _ASIDE * space
    ]
    beyond = [each for each in near if each[2].right + 0.5 * space <= right]
    before = [each for each in near if left <= each[2].left - 0.5 * space]
    leaves = [(off, n) for off, n, box in beyond if box.middle_x < left <= box.right + space]
    comes = [(off, n) for off, n, box in before if box.left - space <= right < box.middle_x]
    over = [box for _, _, box in near if box.left < right + space and box.right > left - space]
    if len(over) > len(leaves) + len(comes):
        return None  # it may be of a note that it is right over or under
    if min([*leaves, *comes], default=(inf, 0))[0] > _LEVEL_WITH * space:
        return None  # a short slur over the stems of high notes
    if any(chord.small and left - space <= chord.x <= left + space for chord in chords):
        return None  # a grace note's slur
    if leaves and not comes:
        return min(leaves)[1], 1
    if comes and not leaves and left > begins:
        return min(comes)[1], -1
    return None


def _next_line(line: _Line, after: tuple[Page, Sequence[System]] | None) -> _Line | None:
    """The line of music after one, which may be the first of the next page; None at the end."""
    page, systems, index = line
    if index + 1 < len(systems):
        return page, systems, index + 1
    return (*after, 0) if after else None


def _from_outside(arc: Arc) -> tuple[bool, float]:
    """What puts the ties of a chord in the order of its heads, the outermost first."""
    return arc.up, arc.left[1] if arc.up else -arc.left[1]


@once_a_page
def _stems(page: Page, space: float) -> Along[Upright]:
    """The upright strokes of a page that may be stems."""
    lines = thin_uprights(page, space)
    tall = (each for each in lines if each.bottom - each.top > 1.2 * space)
    return Along((each for each in tall if each.width < 0.3 * space), lambda stem: (stem.x,))


@once_a_page
def _heads(page: Page, systems: Sequence[System]) -> Along[tuple[Glyph, int | None]]:
    """The note heads of a page, each at its middle, with the system it is nearest to."""
    heads = [glyph for glyph in page.glyphs if names.head(glyph.name) is not None]
    places = [nearest(systems, head.box.left, head.y) for head in heads]
    found = [(head, at[0] if at else None) for head, at in zip(heads, places, strict=True)]
    return Along(found, lambda each: (each[0].box.middle_x,))


def _system_of(
    arc: Arc,
    page: Page,
    systems: Sequence[System],
    stems: Along[Upright],
    known: tuple[int, set[Glyph]],
) -> int | None:
    """Which system a curve is of: that of the note it is nearest to, when it is between two.

    A slur over high stems may stand nearer the staff above than its own. It bends away from its
    notes, so what stands on its other side is not a note of its own, and it is set at the end of
    a stem that is turned to it. ``known`` are the heads of one system: a head far below its staff
    may stand nearer to the staff under it.
    """
    place = nearest(systems, arc.left[0], (arc.left[1] + arc.right[1]) / 2)
    if place is None:
        return None
    system = systems[place[0]]
    if len(systems) == 1 or system.staves[0].top <= arc.left[1] <= system.staves[-1].bottom:
        return place[0]
    best = (float("inf"), place[0])
    for x, y in (arc.left, arc.right):
        for head, near in _heads(page, systems).near(x, 2.2 * system.space):
            of = _line_of(head, near, known)
            at_it = _stems_at(stems, head.box, system.space)
            tips = [stem.top if arc.up else stem.bottom for stem in at_it]
            inside = [
                abs(each - y)
                for each in (head.y, *tips)
                if (each - y if arc.up else y - each) > -0.5 * system.space
            ]
            if of is not None and inside:
                best = min(best, (min(inside), of))
    return best[1]


def _line_of(head: Glyph, near: int | None, known: tuple[int, set[Glyph]]) -> int | None:
    """Which system a head is of: the known one, or the nearest to a head that is not of that."""
    index, heads = known
    if head in heads:
        return index
    return None if near == index else near


def _stems_at(stems: Along[Upright], head: Box, space: float) -> list[Upright]:
    """The stems that stand at a head's side."""
    beside = stems.between(head.left - 0.2 * space, head.right + 0.2 * space)
    return [stem for stem in beside if stem.top <= head.bottom and stem.bottom >= head.top]


def _by_pitch(chords: Sequence[Chord], clefs: Sequence[ClefSign]) -> Sequence[Chord]:
    """The chords with their heads' places told from C0, by the clef before each, not the staff."""
    if len(clefs) == len({clef.staff for clef in clefs}):
        return chords  # no clef changes
    made = []
    for chord in chords:
        before = [clef for clef in clefs if clef.staff == chord.staff and clef.x < chord.x]
        middle = max(before, key=lambda clef: clef.x).middle if before else 0
        heads = tuple(replace(head, position=head.position + middle) for head in chord.heads)
        made.append(replace(chord, heads=heads))
    return made


def _goes_on(
    line: _Line,
    following: _Line | None,
    chords: Sequence[Chord],
    tie: tuple[int, int],
    arc: Arc,
) -> tuple[int, int] | None:
    """The head a tie over the end of a line begins at; None when the next line has no end of it.

    With no line after it, only a curve that begins right at its head is a tie. A tie leads to
    the very next note of its voice: a curve over a whole bar more is a slur.
    """
    last = max(chord.x for chord in chords)
    if any(
        arc.left[0] < bar.left and bar.right < last and not bar.between
        for bar in line[1][line[2]].boundaries
    ):
        return None
    chord = chords[tie[0]]
    head = chord.heads[tie[1]]
    if following is None:
        space = line[1][line[2]].space
        return tie if abs(head.glyph.y - arc.left[1]) < 1.1 * space else None
    return tie if _tied_on(line, following, (chord.staff, head.position, arc.left[0])) else None


def _clef_by(line: _Line, number: int, x: float) -> str:
    """The name and the line of the last clef of a staff left of ``x``; empty for none."""
    page, systems, index = line
    staff = systems[index].staves[number]
    clefs = [
        glyph
        for glyph in page.glyphs
        if names.clef(glyph.name) is not None
        and glyph.box.left < x
        and nearest(systems, glyph.box.left, glyph.y) == (index, number)
    ]
    if not clefs:
        return ""
    last = max(clefs, key=lambda glyph: glyph.box.left)
    sign = names.clef(last.name)
    return f"{sign[0] if sign else ''} {round(staff.position(last.y))}"


def _tied_on(line: _Line, after: _Line, where: tuple[int, int, float]) -> bool:
    """Whether a tie over the end of a line has its other half on the line ``after`` it.

    ``where`` is the staff, the place on it of the tied head, and where the tie begins. The slur
    of a note that is slurred over the end of its line looks like a tie there. The next line tells
    them apart: a tie's other half ends short of the first head at that place, and a slur's goes
    on. When the clef has changed the place is another, and the tie is looked for at every place.
    """
    staff_index, position, x = where
    page, systems, following = after
    if staff_index >= len(systems[following].staves):
        return True
    staff, space = systems[following].staves[staff_index], systems[following].space
    firsts: dict[int, Glyph] = {}
    for glyph in sorted(page.glyphs, key=lambda each: each.box.left):
        here = nearest(systems, glyph.box.left, glyph.y) == (following, staff_index)
        if here and names.head(glyph.name) is not None:
            firsts.setdefault(round(staff.position(glyph.y)), glyph)
    reached: set[int] = set()
    for arc in arcs(page):
        if abs(arc.left[1] - arc.right[1]) <= 0.15 * space:
            gaps = {
                place: _from_head(arc, head, arc.right[1], space)
                for place, head in firsts.items()
                if _ends_before(arc, head.box, space)
            }
            close = min(_ASIDE * space, min(gaps.values(), default=0) + 0.3 * space)
            reached.update(place for place, gap in gaps.items() if gap <= close)
    if position in reached or position in firsts or not reached:
        return position in reached
    first = min((glyph.box.left for glyph in firsts.values()), default=0.0)
    return _clef_by(line, staff_index, x) != _clef_by(after, staff_index, first)


def _is_second_half(arc: Arc, chords: Sequence[Chord], space: float, first_x: float) -> bool:
    """Whether a level curve is the rest of a tie from the line before.

    It then begins left of the first note, and does not reach the middle of the head it leads
    to, as a slur's end does. That head is the first of its line in its place.
    """
    if arc.left[0] >= first_x:
        return False
    heads = [(chord.staff, head) for chord in chords for head in chord.heads]
    near = [
        (staff, head)
        for staff, head in heads
        if head.glyph.box.left - space < arc.right[0] < head.glyph.box.right + 0.5 * space
    ]
    if not near:
        return True
    place, last = min(near, key=lambda each: abs(each[1].glyph.y - arc.right[1]))
    if any(
        staff == place
        and head.position == last.position
        and head.glyph.box.right < last.glyph.box.left - space
        for staff, head in heads
    ):
        return False
    return arc.right[0] <= last.glyph.box.middle_x - 0.08 * space


def _tie_starts(arc: Arc, chords: Sequence[Chord], space: float) -> list[tuple[int, int]]:
    """The heads a tie's left end may rest against: the nearest in height, then across, first."""
    found: list[tuple[float, float, int, int]] = []
    for number, chord in enumerate(chords):
        for head_number, head in enumerate(chord.heads):
            box = head.glyph.box
            if not box.right - 0.9 * space <= arc.left[0] <= box.right + 1.5 * space:
                continue
            if abs(head.glyph.y - arc.left[1]) <= _ASIDE * space:
                gap = _from_head(arc, head.glyph, arc.left[1], space)
                found.append((gap, abs(arc.left[0] - box.right), number, head_number))
    return [(number, head_number) for *_, number, head_number in sorted(found)]


def _from_head(arc: Arc, head: Glyph, end: float, space: float) -> float:
    """How far in height a tie's end is from a head, the more when it bends towards it.

    A tie bends away from its head: between two heads, one that bends up is the lower one's.
    """
    return abs(head.y - end) + (0 if (head.y > end) == arc.up else 0.3 * space)


_NEAR = 1.4
"""How far in height, in staff spaces, a tie's ends are from its heads with nothing in the way."""
_ASIDE = 2.4
"""How far they are at most where the notes or accidentals of another voice push the tie aside."""
_AT_HEAD = 1.0
"""How far across from its head, in staff spaces, a tie pushed aside in height begins at most."""


def _tie(
    arc: Arc, chords: Sequence[Chord], space: float, last_x: float, tied: Set[tuple[int, int]]
) -> tuple[tuple[int, int] | None, tuple[int, int] | None]:
    """The head a level curve ties to a like one after it, or over the line's end, and that one.

    Its heads are near it in height. When none there will do, it may have been pushed aside, and
    then it still begins right after its head: a level slur may begin a note further on.
    """
    beginnings = [each for each in _tie_starts(arc, chords, space) if each not in tied]
    near = [
        (number, head)
        for number, head in beginnings
        if abs(chords[number].heads[head].glyph.y - arc.left[1]) <= _NEAR * space
    ]
    found = _tie_from(near, arc, chords, space, last_x)
    if found[0] is None:
        aside = [
            (number, head)
            for number, head in beginnings
            if arc.left[0] - chords[number].heads[head].glyph.box.right <= _AT_HEAD * space
        ]
        found = _tie_from(aside, arc, chords, space, last_x)
    return found


def _tie_from(
    beginnings: Sequence[tuple[int, int]],
    arc: Arc,
    chords: Sequence[Chord],
    space: float,
    last_x: float,
) -> tuple[tuple[int, int] | None, tuple[int, int] | None]:
    """The first of some heads that a level curve can tie to another, and that other.

    The heads have no tie yet: a head has one, and a second level curve from it is another head's
    of the chord, or a slur. A tie joins a note to the next of its voice: two heads with notes of
    theirs between them are tied only when no others may be, and never over a like note there.
    """
    others: list[tuple[tuple[int, int], tuple[int, int]]] = []
    for number, head_number in beginnings:
        chord, head = chords[number], chords[number].heads[head_number]
        after = head.glyph.box.right + 0.1 * space  # two voices' heads may stand side by side
        likes = (
            ((k, place), other.glyph)
            for k, each in enumerate(chords)
            if each.staff == chord.staff and each.x > after
            for place, other in enumerate(each.heads)
            if other.position == head.position
        )
        for passed, (end, like) in enumerate(likes):
            within = _within(chord, arc.left[1]) and _within(chords[end[0]], arc.right[1])
            if _between(arc, head.glyph, like, space, within):
                end = _of_its_voice(chords, chord, end)
                if not _passed_over(chords, number, end[0]):
                    return (number, head_number), end  # one between them is another voice's
                others += [] if passed else [((number, head_number), end)]
                break
    if others:
        return others[0]
    clear = [
        (number, head_number)
        for number, head_number in beginnings
        if arc.left[0] >= chords[number].heads[head_number].glyph.box.middle_x + 0.08 * space
    ]
    return (clear[0] if clear and arc.right[0] > last_x + space else None), None


def _of_its_voice(chords: Sequence[Chord], start: Chord, end: tuple[int, int]) -> tuple[int, int]:
    """The head a tie leads to; of two in one place, the one whose stem goes as that it is from."""
    first = chords[end[0]]
    if not start.stem or first.stem == start.stem:
        return end
    position = first.heads[end[1]].position
    for number, chord in enumerate(chords):
        if chord.stem == start.stem and chord.staff == first.staff and chord.x == first.x:
            for place, head in enumerate(chord.heads):
                if head.position == position and not chord.small:
                    return number, place
    return end


def _passed_over(chords: Sequence[Chord], start: int, end: int) -> bool:
    """Whether a note under the beam of one of two chords stands between them."""
    first, last = chords[start], chords[end]
    groups = {first.group, last.group} - {-1}
    return any(
        chord.group in groups and first.x < chord.x < last.x and chord.staff == first.staff
        for chord in chords
    )


def _within(chord: Chord, height: float) -> bool:
    """Whether a height is between two heads of a chord."""
    heights = [head.glyph.y for head in chord.heads]
    return min(heights) < height < max(heights)


def _between(arc: Arc, head: Glyph, like: Glyph, space: float, within: bool) -> bool:
    """Whether a level curve from one head to a like one is a tie, and not a slur.

    A slur goes from the middle of the one to the middle of the other, a full space off them. A
    tie is shorter than that. One of its ends may still reach a middle, where the stem or a head
    of the same chord is in its way; it then lies nearer to its head than a slur does, or
    ``within`` its chords: a slur goes round them.
    """
    left, right = arc.left[0] - head.box.middle_x, like.box.middle_x - arc.right[0]
    if not like.box.left - 1.5 * space <= arc.right[0] <= like.box.left + 0.9 * space:
        return False
    if min(left, right) >= 0.08 * space:
        return True
    near = abs(head.y - arc.left[1]) < 0.9 * space
    return max(left, right) >= 0.5 * space and (near or within)


def _ends_before(arc: Arc, head: Box, space: float) -> bool:
    """Whether a curve ends as a tie to this head does: beside it, short of its middle."""
    near = head.left - 1.5 * space <= arc.right[0] <= head.left + 0.9 * space
    return near and arc.right[0] <= head.middle_x - 0.08 * space


def _posts(chords: Sequence[Chord], stems: Along[Upright], space: float) -> list[_Post]:
    """The chords of a system as a slur's ends find them."""
    made: list[_Post] = []
    for number, chord in enumerate(chords):
        points = [(head.glyph.box.middle_x, head.glyph.y) for head in chord.heads]
        if chord.rest is not None:
            points.append((chord.rest.box.middle_x, chord.rest.box.middle_y))
        made.append(_Post(number, chord, (*points, *_tip(chord, stems, space))))
    return made


def _tip(chord: Chord, stems: Along[Upright], space: float) -> list[tuple[float, float]]:
    """Where a chord's stem ends away from its heads; nothing for a chord without one."""
    if not chord.stem:
        return []
    own = [stem for head in chord.heads for stem in _stems_at(stems, head.glyph.box, space)]
    if not own:
        return []
    if chord.stem > 0:
        stem = min(own, key=lambda each: each.top)
        return [(stem.x, stem.top)]
    stem = max(own, key=lambda each: each.bottom)
    return [(stem.x, stem.bottom)]


_BESIDE = 1.6
"""How far, in staff spaces, a slur's end may stand inside the slur from its note: past a flag."""

_OUTSIDE = 1.1
"""How far it may stand outside of the slur from its note, where it hardly moves."""


def _end_at(
    posts: Sequence[_Post], space: float, end: tuple[float, float], side: int
) -> _Post | None:
    """The chord a slur's end stands at, its head's middle or its stem's end being the nearest.

    ``side`` is 1 for the end a slur begins with and -1 for the other. Notes of every staff are
    looked at: a slur drawn over stems may stand nearer another staff than its own, and a slur
    may cross to a note of the other staff.
    """
    best: tuple[float, _Post] | None = None
    for post in posts:
        inside = [side * (end[0] - x) for x, _ in post.points]
        if max(inside) < -_OUTSIDE * space or min(inside) > _BESIDE * space:
            continue
        gap = min(hypot(x - end[0], y - end[1]) for x, y in post.points)
        if best is None or gap < best[0]:
            best = (gap, post)
    return None if best is None else best[1]


def _beyond_grace(
    left: _Post | None,
    right: _Post | None,
    posts: Sequence[_Post],
    space: float,
    end: tuple[float, float],
) -> _Post | None:
    r"""The chord a slur starts at, a grace note not being it unless the slur is the grace note's.

    A slur from a grace note ends at the next full-size note: that is the slur the program
    draws for ``\appoggiatura``. A longer slur that begins beside a grace note begins at the
    note the grace note leads to, though the end of the curve may stand nearer the small head;
    not when that note is out of its reach.
    """
    if left is None or not left.chord.small:
        return left
    full = [post for post in posts if not post.chord.small]
    x, staff = left.chord.x, left.chord.staff
    after = [post.chord.x for post in full if post.chord.x > x and post.chord.staff == staff]
    if after and right is not None and right.chord.x < min(after) + space:
        return left
    return _end_at(full, space, end, 1) or left


def _past_graces(
    right: _Post | None, posts: Sequence[_Post], end: tuple[float, float]
) -> _Post | None:
    r"""The chord a slur ends at: the note that grace notes lead to when it passes the last.

    So LilyPond draws the slur of ``\acciaccatura { d16 e } f2``. One that ends over or under a
    grace note is among them, as in ``\grace { d16( e) } f2``.
    """
    if right is None or not right.chord.small:
        return right
    if end[0] <= max(head.glyph.box.right for head in right.chord.heads):
        return right
    after = [
        post
        for post in posts
        if post.chord.staff == right.chord.staff and post.chord.x > right.chord.x
    ]
    led_to = min(after, key=lambda post: post.chord.x, default=right)
    return right if led_to.chord.small else led_to


def _slur(
    arc: Arc, posts: Sequence[_Post], space: float, edges: tuple[float, float]
) -> tuple[int | None, int | None] | None:
    """The chord a slur begins at and that it ends at: one of the two when a line's end cuts it.

    Neither when it goes over the whole line.
    """
    comes, goes = arc.left[0] < edges[0] - 0.2 * space, arc.right[0] > edges[1] + space
    if comes and goes:
        return None, None
    left = None if comes else _end_at(posts, space, arc.left, 1)
    right = None if goes else _end_at(posts, space, arc.right, -1)
    left = _beyond_grace(left, right, posts, space, arc.left)
    right = _past_graces(right, posts, arc.right)
    if left is not None and right is not None and left.number != right.number:
        return left.number, right.number
    if left is not None and left is right:  # one short curve at the line's first note or its last
        beside = [post.chord.x for post in posts if post.chord.staff == left.chord.staff]
        if left.chord.x == max(beside):
            return left.number, None
        return (None, left.number) if left.chord.x == min(beside) else None
    if left is not None and right is None and goes:
        return left.number, None
    if right is not None and left is None and comes:
        return None, right.number
    return None
