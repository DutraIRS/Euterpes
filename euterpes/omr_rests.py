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
import xml.etree.ElementTree as ElementTree
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from euterpes.core.engraving.notation import MIDDLE_LINE
from euterpes.core.engraving.rests import place_given
from euterpes.core.importers.musicxml import clef_of
from euterpes.core.model import Clef
from euterpes.core.pitch import Pitch
from euterpes.omr_accidentals import Accidental
from euterpes.omr_beams import Head
from euterpes.omr_lines import Lines
from euterpes.omr_made_up import of_rhythm, without
from euterpes.omr_picture import opened, runs_of
from euterpes.omr_put_in import Hand, Music, Place, add, between, ends_a_bar, sounds, staff_at
from euterpes.omr_steps import NO_PITCH

BLOCK = (1.1, 1.9), (0.54, 0.9)
"""How wide and tall a whole or a half rest is, in staff spaces: a staff line that a slur or a ring
runs into is not so thick."""
SOLID = 0.9
"""How much of its box is ink at least."""
RUN_INTO = 1.3, 0.6
"""How wide and tall one is at least that a stem or a ledger line runs into: the short beam of a
single note is less."""
BARE = 0.12
"""How far around such a one the paper is bare, in staff spaces."""
INTO_IT = 0.6
"""How much of a side of it may have ink there all the same, what runs into it: a beam goes on, and
so does the inside of a black head."""
GOES_ON = 0.5
"""How thick the ink right beside a block is at most, in staff spaces: a beam goes on beside a piece
of it, and beside a rest there is but a line."""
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
QUARTER = (2.45, 3.3), (0.8, 1.35)
"""How tall and wide a quarter rest is, in staff spaces: the C of a metre is two tall, and its ink
spreads a little more."""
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
    known = {box for box, _value in found}
    for box in _run_into(clear, space):
        value = _on_its_line(box, staves)
        if value is not None and not any(_overlap(box, other) for other in known):
            found.append((box, value))
    return [Rest(box, value, _dots(box, dots, space)) for box, value in found]


def _run_into(clear: Any, space: float) -> Iterator[Head]:
    """The boxes of the blocks on a page that may be of one piece with a stem or a ledger line."""
    import cv2
    import numpy

    wide, tall = (max(math.ceil(side * space), 1) for side in RUN_INTO)
    solid = opened(clear, numpy.ones((tall, wide), numpy.uint8))
    count, _labels, stats, _centres = cv2.connectedComponentsWithStats(solid)
    off = max(round(BARE * space), 1)
    ink = numpy.pad(clear > 0, off)
    for x, y, width, height, _area in (stats[number].tolist() for number in range(1, count)):
        across = ink[[y, y + height - 1 + 2 * off], off + x : off + x + width].mean(axis=1)
        beside = ink[off + y : off + y + height, [x, x + width - 1 + 2 * off]].mean(axis=0)
        fits = width <= BLOCK[0][1] * space and height <= BLOCK[1][1] * space
        if fits and max(*across, *beside) <= INTO_IT:
            yield x, y, x + width, y + height


def is_of_a_beam(rest: Rest, ink: Any, space: float) -> bool:
    """Whether a whole or a half rest is a piece of a beam on the page, which goes on beside it.

    Without the staff lines a beam that crosses one is in pieces.

    Args:
        rest: The rest, as :func:`find_rests` has it.
        ink: The page's ink with its lines, true on false.
        space: The staff space.
    """
    if rest.value > 1:
        return False
    left, top, right, bottom = rest.box
    off = max(round(BARE * space), 1)
    beside = (at for at in (left - 1 - off, right + off) if 0 <= at < ink.shape[1])
    return any(
        last - first + 1 >= GOES_ON * space
        for at in beside
        for first, last in runs_of(ink[top:bottom, at])
    )


def _overlap(one: Head, other: Head) -> bool:
    return one[0] < other[2] and other[0] < one[2] and one[1] < other[3] and other[1] < one[3]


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
    read without a pitch is a rest too if there is a sign for it, and else stays. A rest that has
    no sign was made up, and is left out where the page has others of its value that are told. A
    sign that was not read is put where it stands, but for one far over or under its staff. What
    looks like a sign on the head of a note is a piece of it: a ring cut in two by its staff line.

    Args:
        voices: The symbols of each part, in homr's order, the notes seen at their heads.
        rests: The rests of the page.
        staves: The lines of its staves.
        heads: The heads of the page, by their middles.
        bars: Where the bar lines of each line of music are printed, from the left.
        space: The staff space.
    """
    voices = [_without_signs_as_notes(voice, rests, heads) for voice in voices]
    music = Music(voices, staves, heads, bars, space)
    rests = _off_the_notes(rests, voices, heads)
    of_staff = [staff_at(_middle(rest.box), staves) for rest in rests]
    read = [
        each
        for part, lines in enumerate(music.parts)
        for at in range(len(lines))
        for each in _read(music, part, at)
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
    for lines in music.parts:
        for line in lines:
            line[:] = [[new for old in own for new in changed.get(id(old), [old])] for own in line]
            line[:] = [group for group in line if group]
    for number, (rest, staff) in enumerate(zip(rests, of_staff, strict=True)):
        hand = music.hand_on(staff)
        near = hand and abs(staves[staff].down(*_middle(rest.box))) <= 2 * NEAR
        if hand and near and number not in signs.values():
            _put(music, rest, hand)
    return music.voices()


def heights_of(rests: Sequence[Rest], staves: Sequence[Lines]) -> dict[Place, int]:
    """How many steps over the middle line of its staff each rest is set, by its middle.

    The middle is in whole pixels, as homr writes in its score where it saw a note.
    """
    found: dict[Place, int] = {}
    for rest in rests:
        x, y = _middle(rest.box)
        staff = staff_at((x, y), staves)
        if staff >= 0:
            top = -staves[staff].down(x, rest.box[1]) / 2
            found[round(x), round(y)] = place_given(top, rest.value)
    return found


def write_heights(
    score: ElementTree.Element,
    heights: Mapping[Place, int],
    seen: Iterable[tuple[ElementTree.Element, Place]],
) -> None:
    """Say in a score how high its rests stand, as MusicXML does: at the height of which note.

    Args:
        score: The score, its clefs as they are printed.
        heights: How high each rest of the page is, as :func:`heights_of` finds them.
        seen: The notes and rests of the score, each with where on the picture it was seen.
    """
    places = {id(note): heights[at] for note, at in seen if at in heights}
    for part in score.findall("part"):
        clefs: dict[str, Clef] = {}
        for element in part.iter():
            if element.tag == "clef" and (clef := clef_of(element)) is not None:
                clefs[element.get("number", "1")] = clef
            elif id(element) in places:
                clef = clefs.get(element.findtext("staff", "1"), Clef.TREBLE)
                rest = element.find("rest")
                if rest is not None and not len(rest):
                    height = Pitch.from_diatonic(MIDDLE_LINE[clef] + places[id(element)])
                    ElementTree.SubElement(rest, "display-step").text = "CDEFGAB"[height.step]
                    ElementTree.SubElement(rest, "display-octave").text = str(height.octave)


def _without_signs_as_notes(
    voice: Sequence[Any], rests: Sequence[Rest], heads: Mapping[Place, Any]
) -> list[Any]:
    """The symbols of a part but the notes read at a head that is all of a rest's sign."""
    signs = {rest.box for rest in rests}
    gone = {
        at
        for at, each in enumerate(voice)
        if _value(each) is None and heads.get(each.image_coordinates) in signs
    }
    return without(voice, gone)


def _off_the_notes(
    rests: Sequence[Rest], voices: Sequence[Sequence[Any]], heads: Mapping[Place, Any]
) -> list[Rest]:
    """The rests whose middle is on the head of no note that was read."""
    own = [
        box
        for voice in voices
        for each in voice
        if _value(each) is None and (box := heads.get(each.image_coordinates)) is not None
    ]
    return [
        rest
        for rest in rests
        if not any(
            box[0] < x < box[2] and box[1] < y < box[3]
            for x, y in [_middle(rest.box)]
            for box in own
        )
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


def _put(music: Music, rest: Rest, hand: Hand) -> None:
    """Put a rest that was not read where its sign is, a whole rest at the start of its bar."""
    part, line, position = hand
    groups = music.parts[part][line]
    kind = type(next(each for group in groups for each in group))
    new = kind(f"rest_{2**rest.value}{'.' * rest.dots}", "_", "_", "_", "_", position)
    new.image_coordinates = _middle(rest.box)
    if rest.value > 0:
        music.put_in(new, hand)
        return
    new.whole_bar, new.read_as = True, new.rhythm
    at = music.after(hand, new.image_coordinates[0])
    if at is None:
        return
    while at > 0 and sounds(groups[at - 1]):
        at -= 1
    if at < len(groups) and sounds(groups[at]):
        add(groups[at], new, position)
    else:
        groups.insert(at, [new])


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
            symbol = of_rhythm(symbol, rest_as_long_as(bar) or symbol.read_as)
        out.append(symbol)
    return out


def rest_as_long_as(length: Fraction | None) -> str | None:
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


def _read(music: Music, part: int, at: int) -> Iterator[_Read]:
    """The rests that were read on a line of music."""
    line, hands = music.parts[part][at], _staves_of_hands(music.notes, part, at)
    ends = [ends_a_bar(group) for group in line]
    known = [
        place if is_end else music.across(group)
        for group, place, is_end in zip(line, music.places(part, at), ends, strict=True)
    ]
    for k, group in enumerate(line):
        first = max((at + 1 for at in range(k) if ends[at]), default=0)
        last = min((at for at in range(k, len(line)) if ends[at]), default=len(line))
        whole = between(known, first, last)
        beside = between(known, k, k + 1)
        for symbol in group:
            value = _value(symbol)
            if value is not None and symbol.image_coordinates:
                on = staff_at(symbol.image_coordinates, music.staves)
                yield _Read(symbol, value, hands.get(symbol.position[:5], on), beside, whole)


def _staves_of_hands(notes: Mapping[int, Counter[Hand]], part: int, line: int) -> dict[str, int]:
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
    no_pitch = symbol.rhythm.startswith("note_") and symbol.pitch in NO_PITCH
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
