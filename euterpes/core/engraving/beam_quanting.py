"""Where a beam lies and where a stem ends, as LilyPond has them.

The rules and the numbers here were found from outside: LilyPond 2.26.0 was run on thousands of
small scores (``tools/probes/beam_probe.py``, ``tools/probes/beam_heights.py``), was asked where it
laid each beam and what its documented settings hold, and the rules were fitted to its answers.
None of its source was read for this module. Its answers to 900 random beams are kept in
``tests/fixtures/lilypond/beam_heights.json``.

Known to differ: of beams of five strokes and more, about one in forty lies a place away.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise, product
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from euterpes.core.engraving.beam_room import BeamRoom

GRACE_STEM_SIZE = 0.8
"""How large the stems and beams of grace notes are beside those of the other notes."""

_STEM_LENGTHS = (3.5, 3.5, 3.5, 4.25, 5.0, 6.0, 7.0, 8.0, 9.0)
"""How long a stem with no beam is, by its flags, in staff spaces."""

_WRONG_WAY = ((1 / 6, 1.0), (1 / 8, 0.5), (1 / 8, 0.25))
"""A stem that points away from the middle line is shortened: by so much for each staff position
its note lies beyond the line, and by so much at most; without a flag, with one, with more."""

_BEAMED_LENGTHS = (3.26, 3.5, 3.6)
"""How long a stem under one, two, three or more beams wishes to be, to the beam's far edge."""

_FREE_LENGTHS = (1.83, 1.5, 1.25)
"""How much of such a stem should show between its note and the nearest beam."""

_LEAST_FREE_LENGTHS = (2.0, 1.25)
"""How much of it must show, under one beam and under more."""

_BEAM_SHORTENING = (1.0, 0.5, 0.25)
"""How much shorter the stems of a beam are when all point away from the middle line."""


@dataclass(frozen=True, slots=True)
class BeamedStem:
    """A stem under a beam.

    Attributes:
        x: Where it stands, counted from the beam's left end, in staff spaces.
        heads: The lowest and the highest of its notes, in staff positions (half spaces from the
            middle line of its staff, up positive).
        beams: How many beams its value asks for.
        up: Whether it points up.
        staff_offset: How far the middle line of its staff lies above that of the staff the beam
            begins on, in staff spaces.
    """

    x: float
    heads: tuple[int, int]
    beams: int
    up: bool
    staff_offset: float = 0.0


def beam_translation(count: int, thickness: float, line: float) -> float:
    """How far apart the middles of two beams of a group lie.

    Up to three beams fill two staff spaces, from the top of the first to the foot of the last
    with a staff line's thickness to spare; four or more spread over three spaces.
    """
    spaces = 2 if count <= 3 else 3
    return (spaces + line - thickness) / spaces


def natural_up(heads: tuple[int, int]) -> bool | None:
    """Which way a stem points by its notes alone: away from the one further from the middle line.

    None where the lowest and the highest are as far from it: the notes around then decide.
    """
    balance = heads[0] + heads[1]
    return None if balance == 0 else balance < 0


def unbeamed_stem_end(heads: tuple[int, int], up: bool, flags: int) -> float:
    """Where the stem of a note with no beam ends, in staff positions.

    Its length is counted from the note nearest its end. A stem that points away from the
    middle line is the shorter the further out its note lies; one that would not reach the
    middle line is drawn as far as it.
    """
    end = _stem_end(heads, up, flags, 1.0)
    return end if (end > 0) == up else 0.0


def grace_stem_end(heads: tuple[int, int], up: bool, flags: int) -> float:
    """Where the stem of a grace note with no beam ends, in staff positions.

    As that of another note at the size of grace notes, but never drawn out to the middle line.
    """
    return _stem_end(heads, up, flags, GRACE_STEM_SIZE)


def _stem_end(heads: tuple[int, int], up: bool, flags: int, size: float) -> float:
    """Where a stem with no beam ends by its length alone, in staff positions."""
    way = 1 if up else -1
    tip = way * (heads[1] if up else heads[0])
    length = _STEM_LENGTHS[min(flags, len(_STEM_LENGTHS) - 1)]
    if tip >= 0:
        step, most = _WRONG_WAY[min(flags, 2)]
        length -= min(most, (tip + 1) * step)
    return way * (tip + 2 * length * size)


class _Wish(NamedTuple):
    """What a stem asks of its beam.

    Heights are counted towards the beam from the middle line of the staff the beam begins
    on: the notes in staff positions, the wishes in staff spaces.

    Attributes:
        x: Where the stem stands, from the beam's left end.
        note: Its note nearest the beam.
        far: Its note furthest from the beam.
        top: The higher of the two on the page.
        ideal: Where it wishes the middle of the outermost beam.
        least: The nearest to its note that it bears it.
    """

    x: float
    note: float
    far: float
    top: float
    ideal: float
    least: float


def _wishes(
    stems: Sequence[BeamedStem], thickness: float, line: float, size: float = 1.0
) -> list[_Wish]:
    """What each stem of a beam asks of it; ``size`` is that of its notes beside full ones.

    Every stem asks as one with all the strokes of the beam. The stems are the shorter the
    more of them point the way their notes alone would not have them point.
    """
    strokes = max(stem.beams for stem in stems)
    forced = sum(1 for stem in stems if natural_up(stem.heads) not in (None, stem.up))
    shortening = _BEAM_SHORTENING[min(strokes, 3) - 1] * forced / len(stems)
    return [_wish(stem, strokes, thickness, line, shortening, size) for stem in stems]


def _towards(stem: BeamedStem) -> int:
    """The note of a stem nearest the beam, in staff positions counted towards the beam."""
    return stem.heads[1] if stem.up else -stem.heads[0]


def _wish(
    stem: BeamedStem, strokes: int, thickness: float, line: float, shortening: float, size: float
) -> _Wish:
    """What one stem asks of a beam of so many strokes.

    Small notes have all their lengths smaller by their size, but not the shortening, and
    their stems are not drawn out to the middle line.
    """
    stack = (strokes - 1) * beam_translation(strokes, thickness / size, line) * size
    note = _towards(stem)
    length = max(
        _BEAMED_LENGTHS[min(strokes, 3) - 1] * size - thickness / 2,
        _FREE_LENGTHS[min(strokes, 3) - 1] * size + stack + thickness / 2,
    )
    ideal = note / 2 + length
    if size == 1.0:
        ideal = max(ideal, stack - 1.0, 0.0)
    least = note / 2 + _LEAST_FREE_LENGTHS[min(strokes, 2) - 1] * size + stack + thickness / 2
    far = stem.heads[0] if stem.up else -stem.heads[1]
    lift = stem.staff_offset if stem.up else -stem.staff_offset  # of a stem on another staff
    near, away = note + 2 * lift, far + 2 * lift
    return _Wish(
        stem.x, near, away, near if stem.up else away, ideal - shortening + lift, least + lift
    )


_KEPT_SLANT = 0.6
"""How much of the slant of the line through its stems' wishes a beam keeps."""

_REGION = 2
"""How many staff spaces either way from that line the places of a beam's end are looked for."""

_LENGTH_COST = 5.0
"""What a stem longer than it wishes costs, for each staff space, shared among the stems."""

_SHORTER_COST = 1.5
"""How many times dearer a stem shorter than it wishes is."""

_TOO_SHORT_COST = 5000.0
"""What a stem shorter than it bears costs, for each staff space, shared among the stems."""

_SLANT_COST = 10.0
"""What a beam flatter than its line costs, for each staff space of rise."""

_STEEPER_COST = 1.5
"""How many times dearer a beam steeper than its line is."""

_OVERSLANT_COST = 400.0
"""What a beam steeper than the line through its stems' wishes costs, for each staff space."""

_WRONG_SLANT_COST = 800.0
"""What a beam costs that does not slant the way its line does."""

_CROSSING_SLANT = 10.0
"""How many times dearer its slant is to a beam over notes of two staves."""

_FORBIDDEN = 255.0
"""What an end between two staff lines costs a level beam inside the staff."""

_TIE = 1e-4
"""Among places that cost the same, the nearest to the whole staff space of the line wins."""

_ROUNDING = 1e-9
"""More than the sums of two costs can differ by for the order they are added up in."""
_LINE, _SIT, _BETWEEN, _HANG = range(4)

_Prices = Mapping[int, Sequence[tuple[int, int, float, float]]]
"""What the strokes of a beam pay by the place of the outermost: which stroke, the lowest of the
five staff spaces where it pays, and how much under a falling and under a rising beam."""

_THREE: _Prices = {
    _LINE: ((3, 0, 19.28, 9.27),),
    _SIT: ((2, -1, 19.28, 9.27), (3, 0, 5.22, 5.22)),
    _BETWEEN: ((1, -2, 7.245, 7.245),),
}
_MORE: _Prices = {
    _LINE: ((3, 0, 15.38, 5.38), (4, 1, 8.57, 8.57)),
    _SIT: ((2, -1, 16.97, 6.98), (3, 0, 9.84, 9.84), (4, 1, 6.64, 6.64)),
    _BETWEEN: ((1, -2, 8.41, 8.41), (2, -1, 5.215, 5.215)),
}
_SMALL_THREE: _Prices = {
    _LINE: ((2, -1, 1.82, 1.82), (3, -1, 2.01, 0.0)),
    _SIT: ((2, -1, 2.86, 0.835),),
    _BETWEEN: ((1, -2, 0.79, 0.79), (3, -1, 1.185, 1.185)),
    _HANG: ((2, -2, 1.225, 1.225),),
}
_SMALL_MORE: _Prices = {
    _LINE: ((2, -1, 1.72, 1.72), (3, -1, 2.02, 0.0)),
    _SIT: ((2, -1, 3.464, 1.442),),
    _BETWEEN: ((1, -2, 1.10, 1.10), (4, 0, 1.685, 1.685)),
    _HANG: ((2, -2, 0.8625, 0.8625), (3, -1, 1.343, 1.343)),
}
"""The prices, measured at level beams in LilyPond over their notes and under them: of up to three
strokes and of more, which lie further apart, at full size and at that of grace notes."""


class _Place(NamedTuple):
    """A place for one end of a beam, as its stems see it.

    Attributes:
        height: Where the middle of the outermost stroke lies, towards the beam.
        space: The staff line that the stroke taking the place is counted from, towards the
            beam: the outermost, or the fourth from the notes where there are more.
        kind: Whether that stroke straddles the line, sits on it, lies between it and the
            next or hangs from the next.
    """

    height: float
    space: int
    kind: int


@dataclass(frozen=True, slots=True)
class _Plain:
    """The line a beam would take were there no staff lines.

    Attributes:
        left: Its height at the beam's left end, towards the beam.
        right: Its height at the right end.
        rise: How much the line through the stems' wishes rises from end to end.
    """

    left: float
    right: float
    rise: float


def beam_positions(
    stems: Sequence[BeamedStem],
    span: float,
    thickness: float,
    line: float,
    room: BeamRoom | None = None,
    size: float = 1.0,
) -> tuple[float, float]:
    """Where the middle of the outermost beam lies at its left and right ends.

    In staff spaces above the middle line of the staff the beam begins on. The stems wish a
    length each; the line through their wishes, slanted less than they ask, is moved clear of
    the notes; then, of the places near it where a stroke straddles a staff line, sits on one,
    hangs from one or lies between two, the cheapest is taken: what the stems lose or gain in
    length, how far the slant is from the line's, and what the place itself costs.
    """
    way = 1 if stems[0].up else -1
    wishes = _wishes(stems, thickness, line, size)
    crossing = any(stem.staff_offset != stems[0].staff_offset for stem in stems)
    plain = _cleared(wishes, span, _plain(wishes, span, (thickness - line) / 2, crossing))
    strokes = (stems[0].beams, stems[-1].beams)
    sit = (thickness - line) / 2
    held = _CROSSING_SLANT if crossing else 1.0
    nearer = further = 0
    if room is not None:  # as far as passes between the signs and the notes, or beyond them
        nearer = math.ceil(room.inward(way * plain.left, way * plain.right))
        further = max(0, room.reach(way * plain.left, way * plain.right))
    most = max(stem.beams for stem in stems)
    few, more = (_THREE, _MORE) if size == 1.0 else (_SMALL_THREE, _SMALL_MORE)
    prices = few if most <= 3 else more
    beyond = max(0, most - 4) * beam_translation(most, thickness / size, line) * size
    # What a place costs its own end is worked out once, not again for every place of the other.
    lefts = _places(plain.left, way, sit, nearer, further, beyond)
    rights = _places(plain.right, way, sit, nearer, further, beyond)
    left_ends = _ends(lefts, strokes[0], prices, plain.left)
    right_ends = _ends(rights, strokes[1], prices, plain.right)
    shared = max(strokes)
    pairs = list(product(left_ends, right_ends))
    floors = _floors(left_ends, right_ends, plain, wishes, span, held)

    def cost_of(left: _End, right: _End, most: float) -> float:
        """What a pair of places costs; infinity as soon as it is known to be over ``most``."""
        slanted = held * _slant_cost(plain, right.height - left.height)
        placed = _places_cost(left, right, shared, way)
        off = _TIE * (left.off + right.off)
        if slanted + placed + off > most:  # no cost is negative: the stems only add to it
            return math.inf
        cost = _stems_cost(wishes, span, left.height, right.height) + slanted + placed + off
        if room is not None and cost <= most:  # nor is what the signs between them add
            cost += room.cost(way * left.height, way * right.height)
        return cost

    # The likeliest pairs first, until no other can cost as little; of two alike the first wins.
    chosen, least = 0, math.inf
    for index in sorted(range(len(pairs)), key=floors.__getitem__):
        if floors[index] > least + _ROUNDING:
            break
        cost = cost_of(*pairs[index], least)
        if cost < least or (cost == least and index < chosen):
            chosen, least = index, cost
    left, right = pairs[chosen]
    return way * left.height, way * right.height


def _plain(
    wishes: Sequence[_Wish], span: float, least_slant: float, crossing: bool = False
) -> _Plain:
    """The line of a beam before it is moved clear of its notes and onto the staff lines.

    One over notes of two staves (``crossing``) slants as its stems ask, whatever the notes
    between its ends.
    """
    first, last = wishes[0], wishes[-1]
    at_left, slope = _fitted(wishes)
    if abs(first.ideal - last.ideal) < 1e-9:
        if len(wishes) == 2 and first.note != last.note and abs(first.ideal) < 1e-9:
            rise = math.copysign(0.48, last.note - first.note)  # both drawn out to the middle line
            slant = _KEPT_SLANT * math.tanh(rise / span) * span
            return _Plain(first.ideal - slant / 2, first.ideal + slant / 2, rise)
        return _Plain(first.ideal, first.ideal, 0.0)
    rise = slope * span
    if abs(rise) < 1e-9:  # LilyPond's own sum comes out nought or a hair off it: level, or not
        return _Plain(at_left, at_left, 0.0)
    if abs(rise) < least_slant:
        rise = math.copysign(least_slant, rise)
    if not crossing and _level_outright([wish.top for wish in wishes]):
        return _Plain(at_left + rise, at_left + rise, rise)
    near, far = [wish.note for wish in wishes], [wish.far for wish in wishes]
    hollow = 0.0 if crossing else (_hollowness(near) + _hollowness(far)) / 2
    slant = _KEPT_SLANT * math.tanh(rise / span) / (1 + hollow) * span
    if abs(slant) < least_slant:
        slant = math.copysign(least_slant, slant)
    left = at_left + (rise - slant) / 2
    return _Plain(left, left + slant, rise)


def _fitted(wishes: Sequence[_Wish]) -> tuple[float, float]:
    """The straight line nearest the stems' wishes: its height at the left end and its slope."""
    count = len(wishes)
    along = sum(wish.x for wish in wishes) / count
    high = sum(wish.ideal for wish in wishes) / count
    spread = sum((wish.x - along) ** 2 for wish in wishes)
    slope = sum((wish.x - along) * (wish.ideal - high) for wish in wishes) / spread
    return high - slope * along, slope


def _level_outright(notes: Sequence[float]) -> bool:
    """Whether the notes between the first and the last keep a beam level whatever its ends.

    They are the highest of each stem on the page, counted towards the beam and read from the
    end nearer the notes' side to the other (either way where the two ends are alike).
    """
    if len(notes) < 3:
        return False
    if notes[0] == notes[-1]:
        return _keeps_level(notes) or _keeps_level(notes[::-1])
    return _keeps_level(notes if notes[0] < notes[-1] else notes[::-1])


def _keeps_level(notes: Sequence[float]) -> bool:
    """The same, of notes read from the lower end to the higher.

    The inner ones all lie beyond the higher end; or one as far out as the higher end is
    followed at once by one no further out; or one nearer than the lower end is followed, at
    once or later, by one beyond the higher end (or level with it, if that is not the last of
    them).
    """
    low, high, inner = notes[0], notes[-1], notes[1:-1]
    if all(note > high for note in inner):
        return True
    if any(a >= high and b <= a for a, b in pairwise(inner)):
        return True
    return any(
        note < low and any(b > high or (b == high and j < len(inner) - 1) for j, b in later)
        for note, later in ((note, list(enumerate(inner))[i + 1 :]) for i, note in enumerate(inner))
    )


def _hollowness(notes: Sequence[float]) -> float:
    """How far the inner notes lie beyond the straight line from the first to the last.

    The sum of what each lies beyond it, over the rise of that line (if it rises) and the
    number of notes; a beam slants the less the greater it is.
    """
    count, first, last = len(notes), notes[0], notes[-1]
    if count < 3:
        return 0.0
    beyond = sum(
        max(0.0, note - (first + (last - first) * place / (count - 1)))
        for place, note in enumerate(notes[1:-1], 1)
    )
    return beyond / max(abs(last - first), 1) / count


def _cleared(wishes: Sequence[_Wish], span: float, plain: _Plain) -> _Plain:
    """The line moved away from the notes where a stem would be shorter than it bears.

    The stem with the least to spare then has the whole region of places to spare.
    """
    slope = (plain.right - plain.left) / span
    spare = min(plain.left + slope * wish.x - wish.least for wish in wishes)
    if spare >= -1e-9:
        return plain
    return _Plain(plain.left + _REGION - spare, plain.right + _REGION - spare, plain.rise)


def _places(
    end: float, way: int, sit: float, nearer: int = 0, further: int = 0, beyond: float = 0.0
) -> list[_Place]:
    """The places tried for a beam's end whose line is at ``end``, towards the beam.

    The four of each staff space, from as many spaces below the one the line lies in (cut
    towards the middle line) as the region has, to as many above it less one, as the page has
    them; and ``nearer`` spaces more towards the notes, ``further`` more away from them. Of
    five strokes and more it is the fourth from the notes that takes a place, and the
    outermost lies ``beyond`` it.
    """
    base = math.trunc(way * (end - beyond))
    kinds = (_LINE, _SIT, _BETWEEN, _HANG) if way > 0 else (_LINE, _HANG, _BETWEEN, _SIT)
    below, above = (nearer, further) if way > 0 else (further, nearer)
    found = []
    for space in range(base - _REGION - below, base + _REGION + above):
        for part, kind in zip((0.0, sit, 0.5, 1.0 - sit), kinds, strict=True):
            seen = space if way > 0 else -space - (kind != _LINE)
            found.append(_Place(way * (space + part) + beyond, seen, kind))
    return found


def _stems_cost(wishes: Sequence[_Wish], span: float, left: float, right: float) -> float:
    """What the stems pay for a beam from ``left`` to ``right``.

    For being longer than they wish, more for being shorter, and far more for being shorter
    than they bear.
    """
    slope = (right - left) / span
    longer = shorter = short = 0.0
    for wish in wishes:  # the innermost loop of a layout: no call is made in it
        height = left + slope * wish.x
        over = height - wish.ideal
        if over > 0.0:
            longer += over
        elif over < 0.0:
            shorter += wish.ideal - height
        under = wish.least - height
        if under > 0.0:
            short += under
    cost = _LENGTH_COST * (longer + _SHORTER_COST * shorter) + _TOO_SHORT_COST * short
    return cost / len(wishes)


def _slant_cost(plain: _Plain, slant: float) -> float:
    """What a beam pays for rising by ``slant`` where its line rises otherwise."""
    wished = plain.right - plain.left
    steeper = abs(slant) - abs(wished)
    cost = _SLANT_COST * (_STEEPER_COST * steeper if steeper > 0 else -steeper)
    if _sign(slant) != _sign(wished):  # level where the line slants, or slanting where it is level
        cost += _WRONG_SLANT_COST
    if abs(slant) > abs(plain.rise) + 1e-9:
        cost += _OVERSLANT_COST * (abs(slant) - abs(plain.rise))
    return cost


def _sign(slant: float) -> int:
    return 0 if abs(slant) < 1e-9 else 1 if slant > 0 else -1


class _End(NamedTuple):
    """A place for one end of a beam, with what that end alone pays for it.

    Attributes:
        height: Where the middle of the outermost stroke lies, towards the beam.
        barred: Whether no level beam may lie there: between two staff lines, inside the staff.
        falling: What the end's strokes pay for where they lie under a falling beam.
        rising: What they pay under a rising one.
        off: How far the place lies from the whole staff space the beam's line is cut down to.
    """

    height: float
    barred: bool
    falling: float
    rising: float
    off: float


def _floors(
    lefts: Sequence[_End],
    rights: Sequence[_End],
    plain: _Plain,
    wishes: Sequence[_Wish],
    span: float,
    held: float,
) -> list[float]:
    """The least each pair of places can cost, quickly told without going over the stems.

    The slant pays at least for its size, whichever way it goes. The stems pay at least for how
    far the beam lies from their wishes in the mean: what one gains and another loses adds to it.
    """
    count = len(wishes)
    along = sum(wish.x for wish in wishes) / count / span
    high = sum(wish.ideal for wish in wishes) / count
    wished, steep = abs(plain.right - plain.left), held * _SLANT_COST
    of_right = [(right.height, right.height * along) for right in rights]
    return [
        steep * abs(abs(height - left.height) - wished) + _LENGTH_COST * abs(lower + upper)
        for left in lefts
        for lower in (left.height * (1 - along) - high,)
        for height, upper in of_right
    ]


def _ends(places: Sequence[_Place], strokes: int, prices: _Prices, line: float) -> list[_End]:
    """The places of one end of a beam whose line is at ``line``, each with what it costs alone.

    ``strokes`` is how many that end's own stem has: an end pays for those.
    """
    whole = math.trunc(line)
    ends = []
    for place in places:
        falling, rising = _place_costs(place, strokes, prices)
        barred = place.kind == _BETWEEN and -2 <= place.space <= 1
        ends.append(_End(place.height, barred, falling, rising, abs(place.height - whole)))
    return ends


def _places_cost(left: _End, right: _End, strokes: int, way: int) -> float:
    """What the two ends pay for where their strokes lie among the staff lines.

    Every price is shared over ``strokes``, those of whichever end stem has more. A level beam
    counts as rising under its notes and as falling over them.
    """
    slant = right.height - left.height
    level = abs(slant) < 1e-9
    if level and left.barred:
        return 2 * _FORBIDDEN
    if slant > 1e-9 or (level and way < 0):
        return (left.rising + right.rising) / strokes
    return (left.falling + right.falling) / strokes


def _place_costs(place: _Place, strokes: int, prices: _Prices) -> tuple[float, float]:
    """What an end of so many strokes pays for its place, under a falling and a rising beam."""
    paid = [
        (falling, rising)
        for stroke, lowest, falling, rising in prices.get(place.kind, ())
        if stroke <= strokes and lowest <= place.space <= lowest + 4
    ]
    return sum([falling for falling, _ in paid]), sum([rising for _, rising in paid])
