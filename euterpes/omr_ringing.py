"""Notes that ring on over a bar line, where an edition of old music leaves the staves open.

Such an edition draws its bar lines between the staves only (:mod:`euterpes.omr_early`), so that
a note may last over one with no tie. homr reads such a note as long as it is, and its bar comes
out too long by what the next one lacks. Here the bar gets what it has room for, and what is left
is written at the start of the next: a note that is not printed, held by a tie that is not. The
importer makes one note of the two (:mod:`euterpes.core.importers.musicxml`).

Each staff is one voice whose notes follow one another. A bar line that a note of every staff
rings over may not be drawn at all: a measure that is two bars on every staff is parted.

A staff that has not as many bars on a line of music as most is left out there: which of its bars
sounds with which of theirs is not known. The others hold their notes all the same.

A note may ring on from one page to the next. So a page says what it is, :func:`say_open`, and
its notes are written once the pages are joined, :func:`write_ringing`.
"""

from __future__ import annotations

import copy
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from statistics import multimode
from xml.etree import ElementTree

from euterpes.core.duration import Duration
from euterpes.core.musicxml_names import NOTE_TYPES
from euterpes.omr_joining import Line, bars_of, lines_of_music, number_by_lines

Chord = list[ElementTree.Element]
"""A note or a rest, or the notes of a chord."""

_OPEN = "Mensurstrich"
"""What MusicXML calls bar lines that stand between the staves of a group, not through them."""
_NONE, _HALF = Fraction(0), Fraction(1, 2)
_BEFORE_NOTE = 15.0
"""How far before a note a bar begins at most where no line is drawn, in tenths of a space."""
_WRONG = 2
"""What a bar costs that does not come out, and a note that ends at the bar line after all."""
_FULL = 1
"""What a note costs that rings on into a bar full without it. A run of notes off the beat has a
few; a value misread in one bar and made up for in another has them all the way between."""


@dataclass(slots=True)
class _Bar:
    """What a staff has in one measure.

    Attributes:
        measure: The measure.
        divisions: How many of the file's units of time a whole note has.
        chords: Its notes and rests one after another; none when it is not one voice, or when
            a note of a bar before rings on all through it.
        starts: When each begins, from the first one, and at last when the last one ends.
    """

    measure: ElementTree.Element
    divisions: int
    chords: list[Chord] = field(default_factory=list)
    starts: list[Fraction] = field(default_factory=lambda: [_NONE])

    @property
    def length(self) -> Fraction:
        """How long its notes last."""
        return self.starts[-1]

    @property
    def is_empty(self) -> bool:
        """Whether nothing is printed in it."""
        return self.measure.find("note") is None


@dataclass(frozen=True, slots=True)
class _Way:
    """How the bars of a staff so far may be held to one another.

    Attributes:
        cost: What speaks against it.
        held: For each bar how much of it the last note of the bar before takes; None where the
            bar does not come out.
    """

    cost: int = 0
    held: tuple[Fraction | None, ...] = ()


def say_open(score: ElementTree.Element) -> None:
    """Say of a page's score that its bar lines stand between the staves only."""
    parts = score.find("part-list")
    if parts is None:
        return
    group = ElementTree.Element("part-group", type="start", number="1")
    ElementTree.SubElement(group, "group-barline").text = _OPEN
    parts.insert(0, group)
    ElementTree.SubElement(parts, "part-group", type="stop", number="1")


def open_stretches(pages: Sequence[ElementTree.Element]) -> list[range]:
    """The numbers of the bars that pages with open staves have, page after page, once joined."""
    stretches: list[range] = []
    first = 1
    for page in pages:
        after = first + bars_of(page)
        if page.findtext("part-list/part-group/group-barline") == _OPEN:
            joins = stretches and stretches[-1].stop == first
            begin = stretches.pop().start if joins else first
            stretches.append(range(begin, after))
        first = after
    return stretches


def write_ringing(score: ElementTree.Element, stretches: Sequence[range]) -> None:
    """Have the notes of the bars with these numbers ring on over the bar lines."""
    parts = score.findall("part")
    lines = lines_of_music(score)
    for stretch in stretches:
        _ring(_beside_one_another([_bars_of(part, stretch) for part in parts], lines), parts)
    if stretches:  # bars were added
        for line in lines_of_music(score):
            _share_widths(line)
        number_by_lines(score)


def _beside_one_another(staves: list[list[_Bar]], lines: Sequence[Line]) -> list[list[_Bar]]:
    """The bars of each staff so that those that sound together have one place in all of them.

    On a line of music where a staff has not as many bars as most, bars that do not come out stand
    for its own.
    """
    own = [{id(bar.measure): bar for bar in staff} for staff in staves]
    out: list[list[_Bar]] = [[] for _staff in staves]
    for line in lines:
        found = [
            [bars[id(measure)] for measure in measures if id(measure) in bars]
            for bars, measures in zip(own, line, strict=True)
        ]
        count, staffs = Counter(map(len, found)).most_common(1)[0]
        for staff, bars in zip(out, found, strict=True):
            agrees = len(bars) == count and 2 * staffs > len(found)
            staff += bars if agrees else [_unknown() for _ in range(count)]
    return out


def _unknown() -> _Bar:
    """A bar of which nothing is known but that it is not empty."""
    measure = ElementTree.Element("measure")
    ElementTree.SubElement(measure, "note")
    return _Bar(measure, 1)


def _share_widths(line: Line) -> None:
    """Give the bars that a measure was parted into their shares of its width.

    No line is drawn between them: the first ends a little before what is printed next on any
    staff. The places of the notes of the others are from the left of the whole measure still.
    """
    left: float | None = None  # of the bar before, in the measure it was parted from
    for column in zip(*line, strict=False):
        if any(bar.get("width") for bar in column):
            left, before = 0.0, column
            continue
        if left is None or any(bar.find("print") is not None for bar in column):
            left = None  # a measure of a line whose bars have no widths
            continue
        starts = [note for bar in column for note in _places(bar)]
        ends = [note for bar in before for note in _places(bar)]
        if not starts:
            left = None
            continue
        first, last = min(starts), left + max(ends, default=0.0)
        edge = max(first - _BEFORE_NOTE, (first + last) / 2)
        for bar, old in zip(column, before, strict=True):
            whole = float(old.get("width") or 0)
            old.set("width", f"{edge - left:.2f}")
            bar.set("width", f"{whole - (edge - left):.2f}")
            for note in bar.iter("note"):
                if place := note.get("default-x"):
                    note.set("default-x", f"{float(place) - edge:.2f}")
        left, before = edge, column


def _places(bar: ElementTree.Element) -> list[float]:
    """Where the printed notes of a bar stand along it, in tenths of a staff space."""
    return [
        float(note.get("default-x", "")) for note in bar.iter("note") if "default-x" in note.attrib
    ]


def _ring(staves: list[list[_Bar]], parts: Sequence[ElementTree.Element]) -> None:
    """Have the notes of some bars, by staff, ring on over the bar lines."""
    lengths = [bar.length for staff in staves for bar in staff if bar.chords]
    if not lengths:
        return
    measure = max(multimode(lengths))
    counts = [_count(column, measure) for column in zip(*staves, strict=True)]
    ways = [_way(staff, counts, measure) for staff in staves]
    wrong = {at for way in ways for at, held in enumerate(way.held) if held is None}
    if any(counts[at] > 1 for at in wrong):  # more is wrong there than a line not drawn
        counts = [1 if at in wrong else count for at, count in enumerate(counts)]
        ways = [_way(staff, counts, measure) for staff in staves]
    for part, staff, way in zip(parts, staves, ways, strict=True):
        _write(part, list(zip(staff, counts, way.held, strict=True)), measure)


def _bars_of(part: ElementTree.Element, stretch: range) -> list[_Bar]:
    """A staff's measures of these numbers, each with its notes and rests one after another."""
    bars, divisions = [], 4
    for measure in part.findall("measure"):
        said = measure.findtext("attributes/divisions")
        divisions = 4 * int(said) if said else divisions
        if int(measure.get("number", "0")) not in stretch:
            continue
        bar = _Bar(measure, divisions)
        bars.append(bar)
        if any(child.tag in ("backup", "forward") for child in measure):
            continue
        for note in measure.findall("note"):
            if note.find("chord") is not None and bar.chords:
                bar.chords[-1].append(note)
            elif note.find("grace") is None:
                lasts = Fraction(int(note.findtext("duration") or 0), divisions)
                bar.chords.append([note])
                bar.starts.append(bar.length + lasts)
    return bars


def _count(column: Sequence[_Bar], measure: Fraction) -> int:
    """How many bars a measure is, by how long its staves are on average."""
    share = sum((bar.length for bar in column), _NONE) / len(column) / measure
    return max(int(share + _HALF), 1)


def _way(staff: Sequence[_Bar], counts: Sequence[int], measure: Fraction) -> _Way:
    """The way for the bars of a staff that the least speaks against."""
    ways = {_NONE: _Way()}
    for bar, count in zip(staff, counts, strict=True):
        after: dict[Fraction, _Way] = {}
        for held, way in ways.items():
            for takes in {held, _NONE}:
                left = _left_over(bar, takes, measure, count)
                wrong = (takes != held) + (left is None)
                full = bool(takes) and bar.length == count * measure
                cost = way.cost + _WRONG * wrong + _FULL * full
                key = left or _NONE
                if key not in after or cost < after[key].cost:
                    after[key] = _Way(cost, (*way.held, None if left is None else takes))
        ways = after
    return min(ways.items(), key=lambda each: each[1].cost + _WRONG * bool(each[0]))[1]


def _left_over(bar: _Bar, held: Fraction, measure: Fraction, count: int) -> Fraction | None:
    """How long the last note of a bar rings on after it; None when the bar does not come out."""
    if not bar.chords:
        return held - count * measure if bar.is_empty and held >= count * measure else None
    room = count * measure - held - bar.starts[-2]
    left = bar.length - bar.starts[-2] - room
    rest = bar.chords[-1][0]
    if rest.find("rest") is None:
        return left if room > 0 and left >= 0 else None
    return _NONE if not left or _is_half(rest, room) else None


def _is_half(rest: ElementTree.Element, room: Fraction) -> bool:
    """Whether a whole rest is a half one, for which the bar has room: they are the same sign."""
    return room == _HALF and rest.find("rest") is not None and rest.findtext("type") == "whole"


def _write(
    part: ElementTree.Element,
    bars: Sequence[tuple[_Bar, int, Fraction | None]],
    measure: Fraction,
) -> None:
    """Write the notes of a staff that ring on, and part the bars with no line between them."""
    left: Chord = []
    for (bar, count, held), after in zip(bars, [*bars[1:], None], strict=True):
        if held is None or not (bar.chords or held):
            continue
        if bar.chords and _is_half(bar.chords[-1][0], count * measure - held - bar.starts[-2]):
            _last_for(bar.chords[-1][0], _HALF, bar.divisions)
        starts = [held + start for start in bar.starts]
        sounding = list(zip(starts, starts[1:], bar.chords, strict=False))
        if held:
            _begin_with(bar.measure, left)
            sounding.insert(0, (_NONE, held, left))
        into = bar.measure
        for number in range(1, count + (after is not None and bool(after[2]))):
            line = number * measure
            start, end, chord = [each for each in sounding if each[0] < line][-1]
            left = _cut(chord, line - start, end - line, bar.divisions) if end > line else []
            sounding = [each for each in sounding if each[0] >= line]
            if number < count:
                into = _parted(part, into, chord[-1])
                _begin_with(into, left)
            if left:
                sounding.insert(0, (line, end, left))


def _last_for(note: ElementTree.Element, length: Fraction, divisions: int) -> None:
    """Have a note last so long, and be printed as one of that length."""
    lasts, value = note.find("duration"), note.find("type")
    shown = Duration.from_length(length)
    if lasts is not None:
        lasts.text = str(int(length * divisions))
    if value is not None and shown is not None:
        value.text = NOTE_TYPES[shown.log2]
        for _dot in range(shown.dots):
            note.insert(list(note).index(value) + 1, ElementTree.Element("dot"))


def _cut(chord: Chord, inside: Fraction, beyond: Fraction, divisions: int) -> Chord:
    """End a chord at the bar line, printed as it was; what is left of it, held on unseen."""
    left = []
    for note in chord:
        lasts = note.find("duration")
        assert lasts is not None
        lasts.text = str(int(inside * divisions))
        note.insert(list(note).index(lasts) + 1, ElementTree.Element("tie", type="start"))
        rest = ElementTree.Element("note", {"print-object": "no"})
        for name in ("chord", "pitch", "duration", "voice", "type", "staff"):
            child = note.find(name)
            if child is not None:
                rest.append(copy.deepcopy(child))
            if name == "duration":
                ElementTree.SubElement(rest, "tie", type="stop")
        _last_for(rest, beyond, divisions)
        left.append(rest)
    return left


def _begin_with(measure: ElementTree.Element, chord: Chord) -> None:
    """Put a chord held on from the bar before at the start of a measure."""
    signs = [n for n, child in enumerate(measure) if child.tag in ("attributes", "print")]
    after = max(signs, default=-1) + 1  # where nothing is printed in it
    at = next((n for n, child in enumerate(measure) if child.tag in ("note", "direction")), after)
    for note in reversed(chord):
        measure.insert(at, note)


def _parted(
    part: ElementTree.Element, measure: ElementTree.Element, last: ElementTree.Element
) -> ElementTree.Element:
    """Begin a new measure after the note ``last`` of another, with all that follows it there."""
    after = ElementTree.Element("measure")
    children = list(measure)
    for child in children[children.index(last) + 1 :]:
        measure.remove(child)
        after.append(child)
    part.insert(list(part).index(measure) + 1, after)
    return after
