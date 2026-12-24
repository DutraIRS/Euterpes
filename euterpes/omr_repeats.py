"""The signs that say the beat or the bar before once more, written out as the notes they stand for.

A slash across the two spaces in the middle of a staff, or a few side by side, is the beat before
again, and one between two dots the whole bar before. On a bar line two of them between two dots
are the two bars before. The recogniser takes one for a rest, a clef or the sign of a repeat: so
it is a rest until the notes are written, and then it is what it repeats.
"""

from __future__ import annotations

import copy
import itertools
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any
from xml.etree import ElementTree

from euterpes.omr_beams import Head
from euterpes.omr_heads import centre
from euterpes.omr_lines import Lines
from euterpes.omr_made_up import of_rhythm, without
from euterpes.omr_picture import runs_of
from euterpes.omr_put_in import ends_a_bar
from euterpes.omr_rests import Rest, rest_as_long_as

SLANTS = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2)
"""How far to the right a slash goes for each step up: that of a whole bar leans more."""
WIDE = 0.3, 1.2
"""How wide a slash is along the staff, in staff spaces, at least and at most."""
CLEAR = 0.15
"""How far to each side of a slash the paper is bare, in staff spaces."""
INKED, BARE = 0.95, 0.25
"""How much of the height of a slash its ink fills at least, and at most what is beside it."""
PAST = 0.35
"""How far past the lines it goes between a slash has ended, in staff spaces."""
APART = 0.8
"""How far apart the slashes of one sign are at most, in staff spaces."""
ROW = 0.15, 0.85
"""From where to where in a space, between its lines, what is in it is looked at."""
DOT = 0.25, 0.65
"""How wide and tall a dot is at least and at most, in staff spaces."""
ASIDE = 1.3
"""How far from its slash a dot is at most, in staff spaces."""
BESIDE = 1.0
"""How far from a sign what was made of it may have been seen, in staff spaces."""

Seen = Callable[[ElementTree.Element], list[tuple[ElementTree.Element, tuple[float, float]]]]


@dataclass(frozen=True, slots=True)
class Repeat:
    """A sign that says once more what is before it.

    Attributes:
        box: Its slashes, in the pixels of the page.
        bars: How many bars before it the one is that it says once more; 0 for the beat before.
        space: The staff space there.
    """

    box: Head
    bars: int
    space: float

    def has(self, place: tuple[float, float] | None) -> bool:
        """Whether something was seen at the sign."""
        if place is None:
            return False
        (left, top, right, bottom), near = self.box, BESIDE * self.space
        x, y = place
        return left - near <= x <= right + near and top - near <= y <= bottom + near


def find_repeats(ink: Any, staves: Sequence[Lines]) -> list[Repeat]:
    """The signs on a page that say the beat or a bar before once more.

    Args:
        ink: The page's ink, true on false.
        staves: The lines of its staves.
    """
    return [each for staff in staves for each in _on_a_staff(ink, staff)]


def _on_a_staff(ink: Any, staff: Lines) -> list[Repeat]:
    space = staff.space
    slashes: list[tuple[int, int]] = []
    for slant in SLANTS:
        for found in _slashes(ink, staff, slant):
            if not any(found[0] <= right and left <= found[1] for left, right in slashes):
                slashes.append(found)
    signs: list[list[tuple[int, int]]] = []
    for each in sorted(slashes):
        if signs and each[0] - signs[-1][-1][1] <= APART * space:
            signs[-1].append(each)
        else:
            signs.append([each])
    out = []
    for own in signs:
        ends = own[0][0], own[-1][1]
        bars = 0
        if _has_dots(ink, staff, ends) and (len(own) == 1 or _is_on_a_bar_line(ink, staff, ends)):
            bars = len(own)
        for left, right in own if bars else [ends]:
            top, bottom = (round(staff.height((left + right) / 2, down)) for down in (-2, 2))
            out.append(Repeat((left, top, right, bottom), bars, space))
    return out


def _slashes(ink: Any, staff: Lines, slant: float) -> list[tuple[int, int]]:
    """Where the slashes of one slant begin and end along a staff, at the height of its middle."""
    import numpy

    space = staff.space
    first, end = max(round(staff.staff.left), 0), min(round(staff.staff.right), ink.shape[1])
    down = [*numpy.arange(*ROW, 1 / space), *(1 + numpy.arange(*ROW, 1 / space))]
    filled = _slanted(ink, staff, slant, (first, end), down).mean(axis=0)
    past = _slanted(ink, staff, slant, (first, end), (-PAST, 2 + PAST))
    near = max(round(CLEAR * space), 1)
    return [
        (first + left, first + right)
        for left, right in runs_of(filled >= INKED)
        if WIDE[0] * space <= right - left + 1 <= WIDE[1] * space
        and near <= left
        and right + near < len(filled)
        and max(filled[left - near], filled[right + near]) <= BARE
        and not past[:, left : right + 1].all(axis=1).any()
    ]


def _slanted(
    ink: Any, staff: Lines, slant: float, across: tuple[int, int], down: Sequence[float]
) -> Any:
    """Rows of a staff, so many spaces under its second line, pushed along till a slash is upright.

    They stay where they are at its middle line.
    """
    import numpy

    columns, rows = numpy.arange(*across), numpy.array(down)[:, None]
    x = numpy.clip(columns + numpy.rint(slant * (1 - rows) * staff.space).astype(int), 0, None)
    x = numpy.minimum(x, ink.shape[1] - 1)
    y = numpy.interp(x, staff.middles, staff.tops) + (1 + rows) * staff.space
    return ink[numpy.clip(numpy.rint(y).astype(int), 0, ink.shape[0] - 1), x]


def _has_dots(ink: Any, staff: Lines, ends: tuple[int, int]) -> bool:
    """Whether there is a dot left of a sign over the middle line, and one right of it under it."""
    far, near = round(ASIDE * staff.space), round(ROW[1] * staff.space / 2)
    left, right = ends
    return _has_a_dot(ink, staff, (left - far, left + near), 0) and _has_a_dot(
        ink, staff, (right - near, right + far), 1
    )


def _has_a_dot(ink: Any, staff: Lines, across: tuple[int, int], down: int) -> bool:
    """Whether a dot stands by itself in the second or the third space, between two columns."""
    import cv2
    import numpy

    first, end = max(across[0], 0), min(across[1], ink.shape[1])
    top = staff.height((first + end) / 2, -2) + down * staff.space
    rows = slice(max(round(top + 2), 0), max(round(top + staff.space - 1), 0))
    piece = ink[rows, first:end].astype(numpy.uint8)
    if not piece.size:
        return False
    count, _labels, stats, _centres = cv2.connectedComponentsWithStats(piece, connectivity=8)
    return any(
        all(DOT[0] * staff.space <= side <= DOT[1] * staff.space for side in (wide, tall))
        and x > 0
        and x + wide < piece.shape[1]
        for x, _y, wide, tall, _area in (stats[number].tolist() for number in range(1, count))
    )


def _is_on_a_bar_line(ink: Any, staff: Lines, ends: tuple[int, int]) -> bool:
    """Whether a line comes out over a sign and under it, up to the staff's first and last lines."""
    left, right = ends
    x = (left + right) / 2
    over, second, fourth, under = (round(staff.height(x, down)) for down in (-4, -2, 2, 4))
    rows = [*range(over + 1, second - 1), *range(fourth + 2, under)]
    return bool(ink[rows, left : right + 1].all(axis=0).any())


def as_rests(signs: Iterable[Repeat]) -> list[Rest]:
    """The signs as rests of the page, a beat's as a crotchet's and a bar's as a whole one."""
    return [Rest(sign.box, 0 if sign.bars else 2) for sign in signs]


def without_what_was_made_of_them(voice: Sequence[Any], signs: Sequence[Repeat]) -> list[Any]:
    """The symbols homr read of a part, less the metres and repeats that it saw in such a sign.

    A repeat's sign stands for the bar line after it as well: that stays.
    """
    out, gone = list(voice), set()
    for at, symbol in enumerate(voice):
        sign = next((each for each in signs if each.has(symbol.image_coordinates)), None)
        if sign is None:
            continue
        if symbol.rhythm.startswith("repeat"):
            out[at] = of_rhythm(symbol, "barline")
            out[at].image_coordinates = (sign.box[2] + sign.space, symbol.image_coordinates[1])
        elif symbol.rhythm.startswith("timeSignature"):
            gone.add(at)
    return without(out, gone)


def is_at_one_of(signs: Iterable[Repeat], symbol: Any) -> bool:
    """Whether a symbol was seen where one of the signs stands."""
    return any(sign.has(symbol.image_coordinates) for sign in signs)


def as_long_as_they_repeat(
    voice: Sequence[Any], signs: Sequence[Repeat], goes_on: Fraction | None
) -> list[Any]:
    """The symbols, the rest that stands for each sign as long as what it says once more.

    The signs of a beat share what the notes of their bar leave of it, where that is a beat each, or
    some, or a part of one, and the notes before them end in a stretch so long. If not, and where no
    metre is known, each is a beat: the notes may be a tuplet.

    Args:
        voice: The symbols of a part, the rests of :func:`as_rests` at their signs.
        signs: The signs of the page.
        goes_on: How long a bar is by the metre at the end of the page before.
    """
    if not signs:
        return list(voice)
    bars = {centre(sign.box): sign.bars for sign in signs}
    out, metre, beat = list(voice), goes_on, Fraction(1, 4)
    before: dict[str, list[list[Fraction]]] = defaultdict(list)
    bar: list[int] = []
    hands: set[str] = set()  # of the symbols that begin together with the next
    for at, symbol in enumerate(voice):
        if symbol.rhythm.startswith(("note", "rest")):
            if voice[at - 1].rhythm != "chord":
                hands.clear()
            if symbol.position not in hands:
                bar.append(at)
            hands.add(symbol.position)
        elif symbol.rhythm.startswith("timeSignature"):
            metre, beat = getattr(symbol, "printed", None), _beat(symbol.rhythm)
        if at == len(voice) - 1 or ends_a_bar([symbol]):
            for hand in dict.fromkeys(voice[k].position for k in bar):
                own = [k for k in bar if voice[k].position == hand]
                _share(out, own, bars, before[hand], (metre, beat))
            bar = []
    return out


def _beat(metre: str) -> Fraction:
    """A beat of a metre by the note value under it: three quavers over 8."""
    below = metre.partition("/")[2]
    unit = int(below) if below.isdigit() else 4
    return Fraction(3 if unit >= 8 else 1, unit)


def _share(
    out: list[Any],
    own: Sequence[int],
    bars: Mapping[tuple[float, float], int],
    before: list[list[Fraction]],
    metre_and_beat: tuple[Fraction | None, Fraction],
) -> None:
    """Give the signs of a bar in one hand their length, and add the bar to those ``before``."""
    metre, beat = metre_and_beat
    signs = {k: bars[out[k].image_coordinates] for k in own if out[k].image_coordinates in bars}
    lengths = {k: Fraction(out[k].get_duration().fraction) for k in own}
    for k, back in signs.items():
        if 0 < back <= len(before):
            out[k] = copy.copy(out[k])
            lengths[k] = sum(before[-back], Fraction())
            out[k].read_as = rest_as_long_as(lengths[k]) or out[k].read_as
    beats = [k for k, back in signs.items() if not back]
    if beats and metre is not None:
        left = (metre - sum(lengths[k] for k in own if k not in beats)) / len(beats)
        past = [length for bar in before for length in bar]
        is_even = left > 0 and 1 in ((left / beat).denominator, (beat / left).denominator)
        if is_even and _ends(past + [lengths[k] for k in own if k < beats[0]], left):
            beat = left
    for k in beats:
        out[k], lengths[k] = of_rhythm(out[k], rest_as_long_as(beat) or out[k].rhythm), beat
    before.append([lengths[k] for k in own])


def _ends(lengths: Sequence[Fraction], stretch: Fraction) -> bool:
    """Whether some of the last of these lengths, one after the other, are so long together."""
    return stretch in itertools.accumulate(reversed(lengths))


def write_repeats(score: ElementTree.Element, signs: Sequence[Repeat], seen: Seen) -> None:
    """Write the notes that the signs say once more, in the place of the rests that stand for them.

    One whose rest is not as long as the last notes before it, or as the bar, stays a rest.
    """
    places = {id(note): place for note, place in seen(score)}
    for part in score.iter("part"):
        measures = part.findall("measure")
        before: list[ElementTree.Element] = []
        for at, measure in enumerate(measures):
            for note in measure.findall("note"):
                sign = _sign_at(places.get(id(note)), signs) if _is_a_rest(note) else None
                again: list[ElementTree.Element] = []
                if sign is not None and not sign.bars:
                    again = _beat_before(note, before)
                elif sign is not None and sign.bars <= at:
                    again = _bar_before(note, measures[at - sign.bars])
                if again:
                    place = list(measure).index(note)
                    measure[place : place + 1] = again
                before += again or [note]


def _sign_at(place: tuple[float, float] | None, signs: Iterable[Repeat]) -> Repeat | None:
    if place is None:
        return None
    x, y = place
    middles = ((centre(sign.box), sign) for sign in signs)
    return next((sign for (a, b), sign in middles if abs(a - x) <= 1 and abs(b - y) <= 1), None)


def _is_a_rest(note: ElementTree.Element) -> bool:
    return note.find("rest") is not None


def _lasts(note: ElementTree.Element) -> Fraction:
    """How long the music goes on by a note: not at all by a chord's others and by a grace note."""
    if note.find("chord") is not None:
        return Fraction()
    return Fraction(note.findtext("duration", "0"))


def _in_the_voice_of(note: ElementTree.Element, notes: Iterable[ElementTree.Element]) -> Any:
    own = [note.findtext(name) for name in ("staff", "voice")]
    return [each for each in notes if [each.findtext(name) for name in ("staff", "voice")] == own]


def _beat_before(
    rest: ElementTree.Element, before: Sequence[ElementTree.Element]
) -> list[ElementTree.Element]:
    """The last notes of a voice as long as a rest, once more; none where they are not so long."""
    own, left = _in_the_voice_of(rest, before), _lasts(rest)
    first = len(own)
    while first and (left > 0 or own[first - 1].find("grace") is not None):
        first -= 1
        left -= _lasts(own[first])
    return _once_more(own[first:]) if left == 0 else []


def _bar_before(rest: ElementTree.Element, bar: ElementTree.Element) -> list[ElementTree.Element]:
    """The notes of a bar on the staff of a rest as long, once more, one voice after the other."""
    out: list[ElementTree.Element] = []
    of_staff = [
        each for each in bar.findall("note") if each.findtext("staff") == rest.findtext("staff")
    ]
    for voice in dict.fromkeys(each.findtext("voice") for each in of_staff):
        own = [each for each in of_staff if each.findtext("voice") == voice]
        if sum(map(_lasts, own)) != _lasts(rest):
            continue
        if out:
            back = ElementTree.Element("backup")
            ElementTree.SubElement(back, "duration").text = rest.findtext("duration")
            out.append(back)
        out += _once_more(own)
    return out


def _once_more(notes: Sequence[ElementTree.Element]) -> list[ElementTree.Element]:
    """Copies of notes, without their words and what ties them to others than these."""
    copies = [copy.deepcopy(note) for note in notes]
    for note in copies:
        note.attrib.pop("default-x", None)
        for child in list(note):
            if not isinstance(child.tag, str) or child.tag in ("accidental", "lyric"):
                note.remove(child)
    for name in ("tie", "tied", "slur", "beam"):
        _without_ends_elsewhere(copies, name)
    return copies


def _without_ends_elsewhere(notes: Sequence[ElementTree.Element], name: str) -> None:
    """Take all the signs of one kind off notes of which one begins or ends on another note."""
    marks = [
        (note, parent, mark)
        for note in notes
        for parent in note.iter()
        for mark in parent.findall(name)
    ]
    ends = Counter(mark.get("type") or (mark.text or "").strip() for _note, _parent, mark in marks)
    begun, ended = ends["start"] + ends["begin"], ends["stop"] + ends["end"]
    if begun != ended:
        for _note, parent, mark in marks:
            parent.remove(mark)
