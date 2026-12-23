"""The rests of a page, told by their shapes.

The recogniser reads a rest it is unsure of as another, passes it over, or makes one up to fill a
bar; and one wrong rest puts all that comes after it in the bar at a wrong time. On the page they
are plain. A whole rest is a block that hangs from a line of the staff, a half rest one that lies
on a line. An eighth rest and the shorter ones have a slanted stem with a ball to the left of it
for each flag of such a note. A quarter rest is a zigzag of about their height, with no stem at
either side.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from statistics import median
from typing import Any

from euterpes.omr_accidentals import Accidental
from euterpes.omr_beams import Head
from euterpes.omr_lines import Lines
from euterpes.omr_made_up import of_rhythm

BLOCK = (1.1, 1.9), (0.4, 0.9)
"""How wide and tall a whole or a half rest is, in staff spaces."""
SOLID = 0.9
"""How much of its box is ink at least."""
TALL = (1.4, 5.2)
"""How tall the other rests are, in staff spaces."""
WIDE = (0.7, 1.8)
"""How wide they are."""
STEM = 0.45
"""How far down the stem of a rest comes out from beside its highest ball, in staff spaces."""
STRAIGHT = 0.2
"""How far from a straight line its right side is at most."""
LEANS = 0.12
"""How far to the side a stem goes at least for each space it goes down."""
BALL = 0.42
"""How far to the left of its stem a ball goes at least, in staff spaces."""
FITS = 0.45
"""How far from a space for each ball, and nearly one more, such a rest's height is at most."""
QUARTER = (2.2, 3.3), (0.8, 1.35)
"""How tall and wide a quarter rest is, in staff spaces."""
NARROW = 0.48
"""How wide it is at most for its height: a figure 2 is wider."""
INKED = (0.28, 0.55)
"""How much of its box is ink."""
UPRIGHT = 0.7
"""How much of its height is ink at most right at its left or its right side, where a note of that
size has its stem."""
DOT = (0.25, 0.65)
"""How wide and tall a dot is, in staff spaces."""
BESIDE = 1.2
"""How far right of a rest, or of the dot before it, a dot begins at most, in staff spaces."""
LEVEL = 1.0
"""How far up or down from the middle of its rest a dot is at most, in staff spaces."""

PAST = 1.0
"""How far past the notes before and after it in its bar a read rest's sign is at most, in staff
spaces."""
SEEN = 0.3
"""What each staff space between where a rest was seen and a sign counts against the sign."""
OTHER = 2.0
"""What it counts that the sign is of another value than was read."""
UNLIKE = 6.0
"""What a sign has against it at most."""
NEAR = 3.25
"""How far from the middle of its staff a rest is at most that was not read, in staff spaces: words
and figures stand farther over or under it."""
TOGETHER = 0.8
"""How far to the side a rest is from what begins with it at most, in staff spaces."""

Place = tuple[float, float]
_Hand = tuple[int, int, str]
"""A part, a line of music, and which hand."""


@dataclass(frozen=True, slots=True)
class Rest:
    """A rest on the picture: its box, its note value and its dots.

    The value is as the page's reader counts them: 0 a whole rest, 1 a half, 2 a quarter.
    """

    box: Head
    value: int
    dots: int = 0


def find_rests(
    clear: Any, space: float, signs: Sequence[Accidental], staves: Sequence[Lines]
) -> list[Rest]:
    """The rests of a page.

    Args:
        clear: The page's ink without its lines, 255 on 0.
        space: The staff space.
        signs: The accidentals of the page, which are no rests.
        staves: The lines of its staves.
    """
    import cv2

    count, labels, stats, _centres = cv2.connectedComponentsWithStats(clear)
    known = {sign.box for sign in signs if sign.kind}
    found, dots = [], []
    for number in range(1, count):
        x, y, width, height, _area = (int(value) for value in stats[number])
        box = (x, y, x + width, y + height)
        if all(DOT[0] * space <= side <= DOT[1] * space for side in (width, height)):
            dots.append(box)
        if box in known or width > WIDE[1] * space * 1.1 or height > TALL[1] * space:
            continue
        shape = labels[y : y + height, x : x + width] == number
        is_block = _is_block(shape, space)
        value = _on_its_line(box, staves) if is_block else _by_its_shape(shape, space)
        if value is not None:
            found.append((box, value))
    return [Rest(box, value, _dots(box, dots, space)) for box, value in found]


def _is_block(shape: Any, space: float) -> bool:
    height, width = shape.shape
    fits = all(
        low * space <= side <= high * space
        for side, (low, high) in zip((width, height), BLOCK, strict=True)
    )
    return fits and bool(shape.mean() >= SOLID)


def _on_its_line(box: Head, staves: Sequence[Lines]) -> int | None:
    """0 for a block that hangs from a line, 1 for one that lies on a line."""
    x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    over = [each for each in staves if each.staff.left <= x <= each.staff.right]
    if not over:
        return None
    staff = min(over, key=lambda each: abs(each.down(x, y)))
    top, bottom = (staff.down(x, end) / 2 for end in (box[1], box[3]))
    return int(abs(bottom - round(bottom)) < abs(top - round(top)))


def _by_its_shape(shape: Any, space: float) -> int | None:
    """The value of a rest with a stem, by its balls, or of a zigzag; None for anything else."""
    import numpy

    height, width = shape.shape
    if not (WIDE[0] * space <= width and TALL[0] * space <= height):
        return None
    rows = numpy.arange(height)
    left, right = shape.argmax(1), width - 1 - shape[:, ::-1].argmax(1)
    under = rows >= STEM * space
    slope, start = numpy.polyfit(rows[under], right[under], 1)
    stem = slope * rows + start
    if abs(right - stem)[under].max() > STRAIGHT * space or -slope < LEANS:
        return 2 if _is_zigzag(shape, space) else None
    out = numpy.concatenate(([False], stem - left >= BALL * space, [False]))
    balls = int((out[1:] & ~out[:-1]).sum())
    fits = balls and abs(height / space - balls - 0.9) <= FITS
    return 2 + balls if fits else None


def _is_zigzag(shape: Any, space: float) -> bool:
    height, width = shape.shape
    fits = all(
        low * space <= side <= high * space
        for side, (low, high) in zip((height, width), QUARTER, strict=True)
    )
    if not fits or width > NARROW * height or not INKED[0] <= shape.mean() <= INKED[1]:
        return False
    side = max(width // 5, 1)
    sides = shape[:, :side].sum(0).max(), shape[:, -side:].sum(0).max()
    return bool(max(sides) <= UPRIGHT * height)


def _dots(box: Head, dots: Sequence[Head], space: float) -> int:
    """How many dots stand in a row right after a rest."""
    edge, middle, found = box[2], (box[1] + box[3]) / 2, 0
    for dot in sorted(dots):
        level = abs((dot[1] + dot[3]) / 2 - middle) <= LEVEL * space
        if level and 0 < dot[0] - edge <= BESIDE * space:
            edge, found = dot[2], found + 1
    return found


def with_rests_as_printed(
    voices: Sequence[Sequence[Any]],
    rests: Sequence[Rest],
    staves: Sequence[Lines],
    heads: Mapping[Place, Any],
    bars: Sequence[Sequence[float]],
    space: float,
) -> list[list[Any]]:
    """The symbols of each part with the rests that its staves have, each seen at its sign.

    A rest was read somewhere between the notes before it and after it: so is its sign, but for a
    whole rest's, which is in the middle of its bar whatever was read before it. A note that was
    read without a pitch is a rest too if there is a sign for it, and else a note that nobody
    knows, whose time is kept. A rest that has
    no sign was made up, and is left out where the page has others of its value that are told. A
    sign that was not read is put where it stands, but for one far over or under its staff.

    Args:
        voices: The symbols of each part, in homr's order, the notes seen at their heads.
        rests: The rests of the page.
        staves: The lines of its staves.
        heads: The heads of the page, by their middles.
        bars: Where the bar lines of each line of music are printed, from the left.
        space: The staff space.
    """
    parts = [_parted(_together(voice), lambda rhythm: rhythm == "newline") for voice in voices]
    ends = [[bars[at] if at < len(bars) else () for at in range(len(lines))] for lines in parts]
    notes = _notes_on_staves(parts, staves, heads)
    of_staff = [_nearest(_middle(rest.box), staves) for rest in rests]
    read = [
        each
        for part, lines in enumerate(parts)
        for at, line in enumerate(lines)
        for each in _read(line, _staves_of_hands(notes, part, at), staves, heads, ends[part][at])
    ]
    signs = _signs_of(read, rests, of_staff, space)
    told = Counter(rests[number].value for number in signs.values())
    lost = Counter(
        each.value for at, each in enumerate(read) if at not in signs and _is_rest(each.symbol)
    )
    changed: dict[int, list[Any]] = {}
    for at, each in enumerate(read):
        if at in signs:
            changed[id(each.symbol)] = [_as_its_sign(each.symbol, rests[signs[at]])]
        elif _is_rest(each.symbol) and lost[each.value] <= told[each.value]:
            changed[id(each.symbol)] = []
    for lines in parts:
        for line in lines:
            line[:] = [[new for old in own for new in changed.get(id(old), [old])] for own in line]
            line[:] = [group for group in line if group]
    for number, (rest, staff) in enumerate(zip(rests, of_staff, strict=True)):
        own = notes.get(staff)
        near = own and abs(staves[staff].down(*_middle(rest.box))) <= 2 * NEAR
        if own and near and number not in signs.values():
            (part, at, hand), _count = own.most_common(1)[0]
            line = parts[part][at]
            _put(line, rest, hand, _places(line, ends[part][at], heads), space)
    return [
        [each for line in lines for group in line for each in _joined(group)] for lines in parts
    ]


def _signs_of(
    read: Sequence[_Read], rests: Sequence[Rest], of_staff: Sequence[int], space: float
) -> dict[int, int]:
    """The sign of each rest that was read, by their numbers: the likeliest pairs first.

    Those of a voice's rests follow one another as the rests do, but for whole rests, which
    stand in the middle of their bars.
    """
    pairs = [
        (against, at, number)
        for at, each in enumerate(read)
        for number, rest in enumerate(rests)
        if of_staff[number] == each.staff and (against := each.against(rest, space)) <= UNLIKE
    ]
    signs: dict[int, int] = {}
    for _against, at, number in sorted(pairs):
        if at not in signs and number not in signs.values():
            signs[at] = number
    rows: dict[tuple[int, str], list[int]] = {}
    for at in sorted(at for at, number in signs.items() if rests[number].value > 0):
        rows.setdefault((read[at].staff, read[at].symbol.position), []).append(at)
    for row in rows.values():
        along = sorted((signs[at] for at in row), key=lambda number: _middle(rests[number].box))
        signs.update(zip(row, along, strict=True))
    return signs


def _put(
    line: list[list[Any]], rest: Rest, hand: str, places: Sequence[float | None], space: float
) -> None:
    """Put a rest that was not read among the symbols of a line of music, where its sign is.

    What stands over or under it begins with it, and a whole rest with its bar. It is put nowhere
    where a bar line may be on either side of it, for it is not to be found on the page.
    """
    x, y = _middle(rest.box)
    after = [k for k, place in enumerate(places) if place is not None and place > x]
    before = [k for k, place in enumerate(places) if place is not None and place < x]
    at = before[-1] + 1 if before else min(after, default=0)
    until = min(after, default=at)
    if any(_ends_a_bar(group[0].rhythm) for group in line[at:until]):
        return
    near = [
        (abs(place - x), k)
        for k, place in enumerate(places)
        if place is not None and _sounds(line[k]) and abs(place - x) <= TOGETHER * space
    ]
    if rest.value == 0:
        while at > 0 and _sounds(line[at - 1]):
            at -= 1
        near = [(0.0, at)] if at < len(line) and _sounds(line[at]) else []
    elif near:
        at = min(near)[1]
    group = line[at] if near else []
    own = hand if all(each.position != hand for each in group) else f"{hand}2"
    kind = type(next(each for group in line for each in group))
    new = kind(f"rest_{2**rest.value}{'.' * rest.dots}", "_", "_", "_", "_", own)
    new.image_coordinates = (x, y)
    if rest.value == 0:
        new.whole_bar, new.read_as = True, new.rhythm
    if near:
        group.append(new)
    else:
        line.insert(at, [new])


def _places(
    line: Sequence[Sequence[Any]], bars: Sequence[float], heads: Mapping[Place, Any]
) -> list[float | None]:
    """Where along the line each group of symbols is, a bar line where it is printed.

    homr sees a bar line a space off or farther, and none at the end of a line: they are those
    of the printed ones, one after the other, that are between the notes they were read between,
    or least far from there, and then those nearest to where homr saw them. One that is not to be
    found between its notes, as in old music with bar lines between the staves only, is nowhere.
    """
    places = [_place(group) for group in line]
    own = [k for k, group in enumerate(line) if _ends_a_bar(group[0].rhythm)]
    notes = [_across(group, heads) for group in line]
    between = [_between(notes, k, k + 1) for k in own]
    seen = [places[k] for k in own]
    printed = _printed(seen, between, bars) if len(own) <= len(bars) else seen
    for k, x, (low, high) in zip(own, printed, between, strict=True):
        places[k] = x if x is not None and low <= x <= high else None
    return places


def _printed(
    seen: Sequence[float | None], between: Sequence[tuple[float, float]], bars: Sequence[float]
) -> Sequence[float]:
    """The printed bar line of each that was read, the one nearest to its notes and its place."""
    best: list[tuple[float, tuple[float, ...]]] = [(0.0, ())] * (len(bars) + 1)
    for place, (low, high) in zip(seen, between, strict=True):
        last, best = best, [(math.inf, ())]
        for number, x in enumerate(bars):
            off, chosen = last[number]
            off += max(low - x, x - high, 0.0)
            off += SEEN * abs(place - x) if place is not None else 0.0
            best.append(min(best[-1], (off, (*chosen, x))))
    return best[-1][1]


def _ends_a_bar(rhythm: str) -> bool:
    return "barline" in rhythm or rhythm.startswith("repeat")


def _place(group: Sequence[Any]) -> float | None:
    """Where along the line some symbols that belong together were seen."""
    own = [each.image_coordinates[0] for each in group if each.image_coordinates]
    return median(own) if own else None


def _sounds(group: Sequence[Any]) -> bool:
    return any(each.rhythm.startswith(("note", "rest")) for each in group)


def as_whole_rests(voice: Sequence[Any]) -> list[Any]:
    """The symbols, each rest whose sign is a whole rest's as one, however long it was read."""
    out = []
    for symbol in voice:
        if getattr(symbol, "whole_bar", False):
            symbol = of_rhythm(symbol, "rest_1")
        out.append(symbol)
    return out


def as_long_as_their_bars(voice: Sequence[Any], goes_on: Fraction | None = None) -> list[Any]:
    """The symbols, each whole rest as long as a bar of the printed metre before it.

    Before the first one of the page a bar is as long as it ``goes_on`` from the page before.
    Where none is plain to read, or no rest has that length, it is as long as it was read.
    """
    out, bar = [], goes_on
    for symbol in voice:
        if symbol.rhythm.startswith("timeSignature"):
            bar = getattr(symbol, "printed", None)
        if getattr(symbol, "whole_bar", False):
            symbol = of_rhythm(symbol, _of_length(bar) or symbol.read_as)
        out.append(symbol)
    return out


def _of_length(length: Fraction | None) -> str | None:
    """The rest that lasts so long, with two dots at most."""
    for value in range(7):
        for dots in range(3):
            if length == Fraction(2 ** (dots + 1) - 1, 2 ** (dots + value)):
                return f"rest_{2**value}{'.' * dots}"
    return None


@dataclass(frozen=True, slots=True)
class _Read:
    """A rest as it was read: its value, its staff, and from where to where its sign may be.

    ``beside`` is between the notes before it and after it, ``bar`` between those of other bars.
    """

    symbol: Any
    value: int
    staff: int
    beside: tuple[float, float]
    bar: tuple[float, float]

    def against(self, rest: Rest, space: float) -> float:
        """What tells against this rest's being a sign."""
        x, y = _middle(rest.box)
        low, high = self.bar if rest.value == 0 else self.beside
        past = max(low - x, x - high, 0.0) / space
        if past > PAST:
            return math.inf
        seen_x, seen_y = self.symbol.image_coordinates
        across, down = abs(seen_x - x), abs(seen_y - y)
        off = down if rest.value == 0 else across + down
        return float(past + SEEN * off / space + OTHER * (rest.value != self.value))


def _read(
    line: Sequence[Sequence[Any]],
    hands: Mapping[str, int],
    staves: Sequence[Lines],
    heads: Mapping[Place, Any],
    bars: Sequence[float],
) -> Iterator[_Read]:
    """The rests that were read on a line of music."""
    ends = [_ends_a_bar(group[0].rhythm) for group in line]
    places = _places(line, bars, heads)
    known = [
        place if is_end else _across(group, heads)
        for group, place, is_end in zip(line, places, ends, strict=True)
    ]
    for k, group in enumerate(line):
        first = max((at + 1 for at in range(k) if ends[at]), default=0)
        last = min((at for at in range(k, len(line)) if ends[at]), default=len(line))
        whole = _between(known, first, last)
        beside = _between(known, k, k + 1)
        for symbol in group:
            value = _value(symbol)
            if value is not None and symbol.image_coordinates:
                on = _nearest(symbol.image_coordinates, staves)
                yield _Read(symbol, value, hands.get(symbol.position[:5], on), beside, whole)


def _between(known: Sequence[float | None], first: int, end: int) -> tuple[float, float]:
    """From where to where on the line is what is not known, by all that is before and after."""
    return (
        max((x for x in known[:first] if x is not None), default=-math.inf),
        min((x for x in known[end:] if x is not None), default=math.inf),
    )


def _together(voice: Sequence[Any]) -> list[list[Any]]:
    """The symbols, those that begin together in one list."""
    groups: list[list[Any]] = []
    joins = False
    for symbol in voice:
        if symbol.rhythm == "chord":
            joins = bool(groups)
        elif joins:
            groups[-1].append(symbol)
            joins = False
        else:
            groups.append([symbol])
    return groups


def _joined(group: Sequence[Any]) -> list[Any]:
    """Symbols that begin together as homr has them in a row."""
    return [each for symbol in group for each in (type(symbol)("chord"), symbol)][1:]


def _parted(groups: Sequence[Sequence[Any]], ends: Any) -> list[list[Any]]:
    """The groups in parts, each up to one that ends it."""
    parts: list[list[Any]] = [[]]
    for group in groups:
        parts[-1].append(list(group))
        if ends(group[0].rhythm):
            parts.append([])
    return parts


def _across(chord: Sequence[Any], heads: Mapping[Place, Any]) -> float | None:
    """Where along the line the notes of a chord are whose heads are known."""
    own = [each.image_coordinates[0] for each in chord if each.image_coordinates in heads]
    return median(own) if own else None


def _notes_on_staves(
    parts: Sequence[Sequence[Sequence[Sequence[Any]]]],
    staves: Sequence[Lines],
    heads: Mapping[Place, Any],
) -> dict[int, Counter[_Hand]]:
    """How many notes each hand has on each staff, on each line of music of each part."""
    notes: dict[int, Counter[_Hand]] = {}
    for part, lines in enumerate(parts):
        for at, line in enumerate(lines):
            for each in (each for group in line for each in group):
                if each.image_coordinates in heads:
                    staff = _nearest(each.image_coordinates, staves)
                    notes.setdefault(staff, Counter())[part, at, each.position[:5]] += 1
    return notes


def _staves_of_hands(notes: Mapping[int, Counter[_Hand]], part: int, line: int) -> dict[str, int]:
    """The staff of each hand on a line of music of a part: the one most of its notes are on."""
    seen = sorted(
        (count, staff, hand)
        for staff, own in notes.items()
        for (its_part, at, hand), count in own.items()
        if (its_part, at) == (part, line)
    )
    return {hand: staff for _count, staff, hand in seen}


def _is_rest(symbol: Any) -> bool:
    return bool(symbol.rhythm.startswith("rest_"))


def _value(symbol: Any) -> int | None:
    """The note value of a rest that was read, or of a note without a pitch; else None."""
    no_pitch = symbol.rhythm.startswith("note_") and symbol.pitch in ("_", ".")
    if not (no_pitch or _is_rest(symbol)) or "G" in symbol.rhythm or symbol.rhythm.endswith("m"):
        return None  # a grace note, or homr's rest of many bars
    return max(int(symbol.get_duration().kern), 1).bit_length() - 1


def _as_its_sign(symbol: Any, rest: Rest) -> Any:
    """The rest that was read, as its sign has it: in the tuplet it was read in, if in one."""
    changed = of_rhythm(symbol, symbol.rhythm.replace("note_", "rest_", 1))
    changed.pitch = changed.lift = "_"
    if rest.value == 0:
        changed.whole_bar, changed.read_as = True, changed.rhythm
    elif (rest.value, rest.dots) != (_value(symbol), symbol.rhythm.count(".")):
        length = symbol.get_duration()
        kern = Fraction(2**rest.value * length.actual_notes, length.normal_notes)
        number = kern.numerator if kern.denominator == 1 else 2**rest.value
        changed = of_rhythm(changed, f"rest_{number}{'.' * rest.dots}")
    changed.image_coordinates = _middle(rest.box)
    return changed


def _middle(box: Head) -> Place:
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def _nearest(place: Place, staves: Sequence[Lines]) -> int:
    """The staff a place is on, or least far over or under; -1 where none is there."""
    x, _y = place
    over = [at for at, each in enumerate(staves) if each.staff.left <= x <= each.staff.right]
    return min(over, key=lambda at: abs(staves[at].down(*place)), default=-1)
