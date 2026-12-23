"""Tuplets as the page prints them: the figure over a beam or in a bracket, and the notes it is for.

The recogniser reads heads, flags and dots well and the tuplet they are in badly: it makes one
where a bar seems to want it, most often of three. The page says which, with a figure. So each bar
is timed anew by what times the bars of a PDF (:mod:`euterpes.core.reading.timing`), from the
notes as they are written, their beams, where they stand, and the figures over them. The bar
decides: a figure is a tuplet's when its notes then fill the bar.

A picture is not read as surely as a PDF, and one note missed in the left hand would leave the
right one untold. So what does not come out for all staves together is looked at staff by staff,
then voice by voice; and where nothing comes out, a figure at the middle of notes that make up its
number is theirs.
"""

from __future__ import annotations

import functools
import itertools
import math
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from statistics import median
from typing import Any

from euterpes.core.reading.figures import RATIOS, UNNUMBERED, Figure
from euterpes.core.reading.notes import Chord, Head
from euterpes.core.reading.page import Box, Glyph
from euterpes.core.reading.timing import FLAGGED, SURE, Bar, timed_bar
from euterpes.omr_beams import Head as Place
from euterpes.omr_beams import Stem, beamed, stem_of
from euterpes.omr_heads import centre
from euterpes.omr_made_up import of_rhythm
from euterpes.omr_metre import is_metre
from euterpes.omr_timing import TimedBar, as_timed
from euterpes.omr_words import Line, Staff

WIDE = 1.2
"""How wide a head is that was not found on the page, or a rest, in staff spaces."""
ASIDE = 1.5
"""How far from the middle of its notes a figure stands at most, in staff spaces."""
NEAR = 4.0
"""How far from their beam or heads it stands at most, in staff spaces."""
LEANS = {2: 0.13, 3: 0.1, 4: 0.1, 5: 0.07, 6: 0.07, 7: 0.22, 9: 0.06}
"""How far each digit leans at least that is italic: halfway between the upright and the italic
ones of the usual book faces. A 7 leans when upright, and a 5 a little backward."""

Together = Sequence[Any]
"""The symbols of a part that begin together."""
Ratio = tuple[int, int]
"""So many notes in the time of so many."""


@dataclass(frozen=True, slots=True)
class Drawn:
    """What the page shows of the notes.

    Attributes:
        heads: Each head by its middle, where the notes seen at one say they are.
        stem: The stem that some heads share, None where they share none; the one that goes up,
            or down, where that is asked for.
        beamed: Whether a beam joins two stems.
        space: The staff space.
    """

    heads: Mapping[tuple[float, float], Place]
    stem: Callable[[tuple[Place, ...], bool | None], Stem | None]
    beamed: Callable[[Stem, Stem], bool]
    space: float


@dataclass(frozen=True, slots=True)
class Figured:
    """The notes under one printed figure: its number, and where each is, to the pixel."""

    number: int
    places: frozenset[tuple[int, int]]


@dataclass(slots=True)
class _Bar:
    """A bar of one part.

    Attributes:
        line: The page's line of music it is on.
        metre: How many time signatures the page has had before it.
        printed: How long a bar is by the last of them, where that is plain to read.
        symbols: Those of each of its chords.
        chords: The chords as they are seen.
        voices: The staff and the voice of each.
        stems: The stem of each; None where none was found.
    """

    line: int = 0
    metre: int = 0
    printed: Fraction | None = None
    symbols: list[list[Any]] = field(default_factory=list)
    chords: list[Chord] = field(default_factory=list)
    voices: list[tuple[int, str]] = field(default_factory=list)
    stems: list[Stem | None] = field(default_factory=list)

    def of_voice(self, voice: tuple[int, str]) -> list[int]:
        """The places of a voice's chords, from the left."""
        own = [k for k, each in enumerate(self.voices) if each == voice]
        return sorted(own, key=lambda k: self.chords[k].x)


def drawn_on(ink: Any, heads: Sequence[Place], space: float) -> Drawn:
    """What a page's ink, of these heads, shows of the notes; each stem is looked for once."""
    return Drawn(
        {centre(head): head for head in heads},
        functools.cache(lambda heads, up: stem_of(ink, heads, space, up)),
        lambda one, other: beamed(ink, one, other, space),
        space,
    )


def with_tuplets_as_printed(
    parts: Sequence[Sequence[Any]],
    chords: Sequence[Sequence[Together]],
    figures: Sequence[Line],
    drawn: Drawn,
    reach: Sequence[Sequence[tuple[float, float]]],
    figured: list[Figured] | None = None,
    timed: list[TimedBar] | None = None,
) -> list[list[Any]]:
    """The symbols of a page's parts, their tuplets those its figures and beams show.

    Args:
        parts: The symbols of each part, in homr's order.
        chords: The same, those that begin together in one list.
        figures: The digits that may be a tuplet's.
        drawn: The heads, stems and beams of the page.
        reach: For each line of music, from where to where each of its staves goes, down the page.
        figured: Where the notes found under each figure are added.
        timed: Where the bars that come out full are added, with when each note begins.
    """
    read = [
        list(_bars(part, staff, drawn)) for part, staff in zip(chords, _staves(chords), strict=True)
    ]
    together = _side_by_side(read)
    metres, marks = _metres(together), _figures(figures, reach)
    changed: dict[int, Any] = {}
    for bar in together:
        if not bar.chords:
            continue
        over = _over(bar, marks[bar.line], drawn.space) if bar.line < len(marks) else []
        seen = {own: mark for mark in over if (own := _own_notes(bar, mark, drawn.space))}
        if figured is not None:
            figured += [
                Figured(mark.number, frozenset(_places(bar, own))) for own, mark in seen.items()
            ]
        ratios, whole = _tuplets(bar, over, seen, metres[bar.metre], drawn.space)
        if whole is not None and timed is not None:
            timed.append(as_timed(whole, [_places(bar, [k]) for k in range(len(bar.symbols))]))
        for k, ratio in ratios.items():
            for symbol in bar.symbols[k]:
                meant = _rhythm(symbol, ratio)
                if meant is not None and meant != symbol.rhythm:
                    changed[id(symbol)] = of_rhythm(symbol, meant)
    return [[changed.get(id(symbol), symbol) for symbol in part] for part in parts]


def tuplet_figures(
    lines: Sequence[Line], leans: Sequence[float], staves: Sequence[Staff]
) -> list[Line]:
    """The digits of a page that may be a tuplet's: the italic ones, as fingerings are upright.

    Where its 2s and 4s lean as often as not, the fingerings are italic too, and all over and
    under the staves may be. The curl of a clef and a flat, inside a staff, are read as a 2 too:
    they tell nothing of the fingerings.
    """
    digits = [
        (line, line.text.strip(), lean, any(_inside(line, staff) for staff in staves))
        for line, lean in zip(lines, leans, strict=True)
        if line.text.strip().isdigit()
    ]
    italic = [lean > LEANS.get(int(text), math.inf) for _line, text, lean, _in in digits]
    fingers = [
        leaning
        for (_line, text, _lean, inside), leaning in zip(digits, italic, strict=True)
        if text in ("2", "4") and not inside
    ]
    all_lean = 2 * sum(fingers) > len(fingers)
    return [
        line
        for (line, _, _, inside), leaning in zip(digits, italic, strict=True)
        if leaning or (all_lean and not inside)
    ]


def _inside(line: Line, staff: Staff) -> bool:
    """Whether the middle of what was read is between a staff's outer lines."""
    x, y = (line.left + line.right) / 2, (line.top + line.bottom) / 2
    return staff.left <= x <= staff.right and staff.top < y < staff.bottom


def _staves(chords: Sequence[Sequence[Together]]) -> list[int]:
    """The number of each part's upper staff among the staves of a line of music."""
    first, found = 0, []
    for part in chords:
        found.append(first)
        lower = any(each.position.startswith("lower") for chord in part for each in chord)
        first += 2 if lower else 1
    return found


def _bars(part: Sequence[Together], staff: int, drawn: Drawn) -> Iterator[_Bar]:
    """The bars of a part, those with neither a note nor a rest too."""
    bar = _Bar()
    for chord in part:
        rhythm = chord[0].rhythm
        line, metre = bar.line + (rhythm == "newline"), bar.metre + is_metre(chord[0])
        printed = getattr(chord[0], "printed", None) if is_metre(chord[0]) else bar.printed
        begins = (line, metre) != (bar.line, bar.metre)
        if rhythm.startswith(("note", "rest")):
            _add(bar, chord, staff, drawn)
        elif begins or "barline" in rhythm or rhythm.startswith("repeat"):
            if bar.symbols or not begins:
                yield _beamed(bar, drawn)
            bar = _Bar(line, metre, printed)
    if bar.symbols:
        yield _beamed(bar, drawn)


def _add(bar: _Bar, together: Together, staff: int, drawn: Drawn) -> None:
    """Add to a bar the chords that begin at one time, one for each voice and note value."""
    voices: dict[tuple[str, str], list[Any]] = defaultdict(list)
    for each in together:
        if each.rhythm.startswith(("note", "rest")) and "G" not in each.rhythm:
            voices[each.position, each.remove_tuplet().rhythm].append(each)
    places = [each.image_coordinates for own in voices.values() for each in own]
    across = median([place[0] for place in places if place] or [math.nan])
    for own in _on_one_stem(list(voices.values()), drawn):
        position, rhythm = own[0].position, own[0].remove_tuplet().rhythm
        value = _value(rhythm)
        if value is None or math.isnan(across):
            continue
        heads = [drawn.heads.get(each.image_coordinates) for each in own]
        up = getattr(own[0], "turned", None)
        stem = _stem([each for each in heads if each], drawn, up) if value > 0 else None
        on = staff + position.startswith("lower")
        bar.symbols.append(own)
        bar.voices.append((on, position))
        bar.stems.append(stem)
        bar.chords.append(_chord(own, heads, (value, rhythm.count(".")), stem, on, across, drawn))


def _on_one_stem(chords: list[list[Any]], drawn: Drawn) -> list[list[Any]]:
    """The notes that begin together by their chords: all that one stem goes through are one.

    homr gives a head of a chord to another voice now and then, or another length. What most of
    the heads were read as comes first in the chord.
    """
    joined: list[list[Any]] = []
    for own in sorted(chords, key=len, reverse=True):
        for other in joined:
            if _share_a_stem(own, other, drawn):
                other += own
                break
        else:
            joined.append(list(own))
    return joined


def _share_a_stem(own: Sequence[Any], other: Sequence[Any], drawn: Drawn) -> bool:
    """Whether the heads of two chords of a staff are all on one stem.

    A note that two voices share is on two, and so are two side by side whose stems, one up and
    one down, are in line.
    """
    if own[0].position[:5] != other[0].position[:5]:
        return False
    both = [
        [head for each in chord if (head := drawn.heads.get(each.image_coordinates))]
        for chord in (own, other)
    ]
    if not all(both) or {*both[0]} & {*both[1]}:
        return False
    stems = [*(_stem(heads, drawn) for heads in both), drawn.stem((*both[0], *both[1]), None)]
    found = [stem for stem in stems if stem]
    across = [stem.x for stem in found]
    return (
        len(found) == 3 and len({stem.up for stem in found}) == 1 and max(across) - min(across) <= 1
    )


def _stem(heads: Sequence[Place], drawn: Drawn, up: bool | None = None) -> Stem | None:
    """The stem of a chord, or of the first of its heads that has one of its own."""
    if not heads:
        return None
    whole = drawn.stem(tuple(heads), up)
    alone = (drawn.stem((head,), up) for head in heads)
    return whole or next((each for each in alone if each), None)


def _value(rhythm: str) -> int | None:
    """A plain rhythm's note value as the page's reader counts them: 0 a whole note, 1 a half."""
    kern = rhythm.partition("_")[2].rstrip(".")
    if not kern.isdigit():
        return None
    number = int(kern)
    if number == 0:
        return -1
    return number.bit_length() - 1 if not number & (number - 1) else None


def _chord(
    own: Sequence[Any],
    heads: Sequence[Place | None],
    value: tuple[int, int],
    stem: Stem | None,
    staff: int,
    across: float,
    drawn: Drawn,
) -> Chord:
    """One chord, or a rest, as it is seen on the page; ``value`` is its note value and dots."""
    places = [each.image_coordinates or (across, 0.0) for each in own]
    if own[0].rhythm.startswith("rest"):
        sign = _sign(f"rests.{value[0]}", places[0], None, drawn.space)
        return Chord(sign.box.left, staff, (), sign, *value, 0)
    signs = [
        _sign("noteheads.s2", place, head, drawn.space)
        for place, head in zip(places, heads, strict=True)
    ]
    signs.sort(key=lambda sign: -sign.y)
    turned = 0 if stem is None else 1 if stem.up else -1
    left = min(sign.box.left for sign in signs)
    return Chord(left, staff, tuple(Head(sign, 0) for sign in signs), None, *value, turned)


def _sign(name: str, where: tuple[float, float], head: Place | None, space: float) -> Glyph:
    x, y = where
    half = WIDE * space / 2
    left, right = (head[0], head[2]) if head is not None else (x - half, x + half)
    return Glyph(name, Box(left, y - space / 2, right, y + space / 2), left, y, 20.0, "")


def _beamed(bar: _Bar, drawn: Drawn) -> _Bar:
    """The bar, each chord with the number of the beam it is under.

    A beam passes over no stem of its own direction without joining it, whatever voice homr gave
    the note to.
    """
    group = 0
    found = [(k, stem) for k, stem in enumerate(bar.stems) if stem and bar.chords[k].value > 2]
    for way in dict.fromkeys((bar.voices[k][0], stem.up) for k, stem in found):
        notes = [(k, stem) for k, stem in found if (bar.voices[k][0], stem.up) == way]
        notes.sort(key=lambda each: each[1].x)
        for (before, one), (after, other) in itertools.pairwise(notes):
            if not drawn.beamed(one, other):
                continue
            if bar.chords[before].group < 0:
                bar.chords[before] = replace(bar.chords[before], group=group)
                group += 1
            bar.chords[after] = replace(bar.chords[after], group=bar.chords[before].group)
    return bar


def _side_by_side(read: Sequence[Sequence[_Bar]]) -> list[_Bar]:
    """The bars of all the parts that sound together as one, or each alone where a line differs."""
    lines: dict[int, list[list[_Bar]]] = defaultdict(list)
    for bars in read:
        own: dict[int, list[_Bar]] = defaultdict(list)
        for bar in bars:
            own[bar.line].append(bar)
        for line, found in own.items():
            lines[line].append(found)
    together: list[_Bar] = []
    for _line, parts in sorted(lines.items()):
        if len({len(bars) for bars in parts}) == 1:
            together += [_joined(bars) for bars in zip(*parts, strict=True)]
        else:
            together += [bar for bars in parts for bar in bars]
    return together


def _joined(bars: Sequence[_Bar]) -> _Bar:
    """The bars of several parts as one, no beam of one with the number of another's."""
    whole = _Bar(bars[0].line, bars[0].metre, bars[0].printed)
    for bar in bars:
        more = 1 + max((chord.group for chord in whole.chords), default=-1)
        whole.symbols += bar.symbols
        whole.voices += bar.voices
        whole.stems += bar.stems
        whole.chords += [
            replace(chord, group=chord.group + more) if chord.group >= 0 else chord
            for chord in bar.chords
        ]
    return whole


def _metres(bars: Sequence[_Bar]) -> dict[int, Fraction]:
    """How long the bars after each time signature are: as it says, or as most were read."""
    lengths: dict[int, Counter[Fraction]] = defaultdict(Counter)
    for bar in bars:
        lengths[bar.metre] += Counter()
        for staff in {on for on, _voice in bar.voices}:
            voices: dict[str, Fraction] = defaultdict(Fraction)
            for own, (on, voice) in zip(bar.symbols, bar.voices, strict=True):
                if on == staff:
                    voices[voice] += own[0].get_duration().fraction
            lengths[bar.metre][max(voices.values())] += 1
    read = {
        metre: max(own, key=own.__getitem__, default=Fraction(1)) for metre, own in lengths.items()
    }
    return read | {bar.metre: bar.printed for bar in bars if bar.printed}


def _figures(
    lines: Sequence[Line], reach: Sequence[Sequence[tuple[float, float]]]
) -> list[list[Figure]]:
    """The figures of each line of music, each with the staff it is nearest to."""
    found: list[list[Figure]] = [[] for _ in reach]
    for line in lines:
        text = line.text.strip()
        if not text.isdigit() or int(text) not in RATIOS:
            continue
        x, y = (line.left + line.right) / 2, (line.top + line.bottom) / 2
        _away, music, staff = min(
            (max(top - y, y - bottom, 0.0), music, staff)
            for music, staves in enumerate(reach)
            for staff, (top, bottom) in enumerate(staves)
        )
        found[music].append(Figure(int(text), x, y, staff))
    return found


def _places(bar: _Bar, own: Sequence[int]) -> tuple[tuple[int, int], ...]:
    """Where the notes of some chords are, to the pixel, as homr writes it into the score."""
    places = (each.image_coordinates for k in own for each in bar.symbols[k])
    return tuple((round(place[0]), round(place[1])) for place in places if place)


def _over(bar: _Bar, figures: Sequence[Figure], space: float) -> list[Figure]:
    """The figures of a line of music that stand over or under a bar."""
    left = min(chord.x for chord in bar.chords) - space
    right = max(chord.x for chord in bar.chords) + 2 * space
    return [mark for mark in figures if left < mark.x < right]


def _tuplets(
    bar: _Bar,
    marks: Sequence[Figure],
    seen: Mapping[tuple[int, ...], Figure],
    metre: Fraction,
    space: float,
) -> tuple[dict[int, Ratio | None], Bar | None]:
    """The tuplet of each chord of a bar the page tells it of, by its place; None for no tuplet.

    With them the bar as it is timed, where that is told and fills it.
    """
    every = range(len(bar.chords))
    read = any(each.is_tuplet() for own in bar.symbols for each in own)
    if not read and (not marks or _is_full(bar, metre)):
        # what adds up in plain notes is right, and a digit over it a finger's
        plain, whole = _solved(bar, every, (), metre, space, sizes=frozenset(), most=SURE)
        return {}, None if any(plain.values()) else whole
    sizes = UNNUMBERED | {mark.number for mark in marks}
    found, whole = _solved(bar, every, marks, metre, space, sizes=sizes, most=FLAGGED)
    if found and not _against(found, seen) and (whole or _as_figured(found, seen)):
        return found, whole
    return _in_part(bar, seen, metre, space), None


def _is_full(bar: _Bar, metre: Fraction) -> bool:
    """Whether each voice of a bar fills it as it was read."""
    voices: dict[tuple[int, str], Fraction] = defaultdict(Fraction)
    for own, voice in zip(bar.symbols, bar.voices, strict=True):
        voices[voice] += own[0].get_duration().fraction
    return all(length == metre for length in voices.values())


def _as_figured(found: Mapping[int, Ratio | None], seen: Mapping[tuple[int, ...], Figure]) -> bool:
    """Whether the notes that figures stand over are in tuplets, and all tuplets such as printed."""
    told = all(found.get(k) is not None for notes in seen for k in notes)
    return told and {*found.values()} - {None} <= _printed(seen)


def _against(found: Mapping[int, Ratio | None], seen: Mapping[tuple[int, ...], Figure]) -> bool:
    """Whether notes that a figure stands over are told to be in a tuplet of another number."""
    told = ((found.get(k), mark.number) for notes, mark in seen.items() for k in notes)
    return any(ratio is not None and ratio[0] != number for ratio, number in told)


def _printed(seen: Mapping[tuple[int, ...], Figure]) -> set[Ratio]:
    return {RATIOS[mark.number] for mark in seen.values()}


def _in_part(
    bar: _Bar, seen: Mapping[tuple[int, ...], Figure], metre: Fraction, space: float
) -> dict[int, Ratio | None]:
    """The tuplets of the figures plainly over their notes, and of the voices they then fill.

    With no other to bear it out, a voice that lacks a note would be filled with tuplets nobody
    printed. So it is timed with only those that are printed over its own notes, and where it does
    not fill the bar with them, they are all it is told.
    """
    found: dict[int, Ratio | None] = {}
    for voice in dict.fromkeys(bar.voices):
        mine = bar.of_voice(voice)
        own = {notes: mark for notes, mark in seen.items() if set(notes) <= set(mine)}
        alone, full = _solved(
            bar, mine, [*own.values()], metre, space, sizes=frozenset(), most=SURE
        )
        if full:
            found.update(alone)
    for notes, mark in seen.items():
        found.update(dict.fromkeys(notes, RATIOS[mark.number]))
    return found


def _solved(
    bar: _Bar,
    mine: Sequence[int],
    figures: Sequence[Figure],
    metre: Fraction,
    space: float,
    *,
    sizes: frozenset[int],
    most: float,
) -> tuple[dict[int, Ratio | None], Bar | None]:
    """The tuplets of some chords of a bar as they are timed best, and the bar if they fill it.

    There are none, not even for a plain note, where no reading is good enough. ``sizes`` are the
    tuplets that may go without a figure, ``most`` what a reading may ask to be taken on trust.
    """
    first = min(bar.chords[k].staff for k in mine)
    staves: list[list[tuple[int, Chord]]] = [
        [] for _ in range(first, 1 + max(bar.chords[k].staff for k in mine))
    ]
    for k in sorted(mine, key=lambda k: bar.chords[k].x):
        staff = bar.chords[k].staff - first
        staves[staff].append((k, replace(bar.chords[k], staff=staff)))
    own = [replace(figure, staff=figure.staff - first) for figure in figures]
    timed = timed_bar(staves, own, sizes, metre, space, most=most)
    if timed is None:
        return {}, None
    lanes = [lane for staff in timed.staves for lane in staff]
    ratios = {k: chord.ratio for lane in lanes for k, chord in lane.entries}
    return ratios, timed if timed.length == metre else None


def _own_notes(bar: _Bar, figure: Figure, space: float) -> tuple[int, ...]:
    """The notes a figure stands at the middle of, over or under, that make up its number."""
    best: tuple[float, tuple[int, ...]] = (math.inf, ())
    for voice in dict.fromkeys(bar.voices):
        for members in _runs(bar, bar.of_voice(voice), figure.number):
            first, last = bar.chords[members[0]], bar.chords[members[-1]]
            aside = abs((first.x + last.x + last.sign.box.width) / 2 - figure.x)
            away = min(_away(bar, k, figure.y) for k in members)
            if aside <= ASIDE * space and away <= NEAR * space:
                best = min(best, (aside + away, tuple(members)))
    return best[1]


def _runs(bar: _Bar, line: Sequence[int], number: int) -> Iterator[Sequence[int]]:
    """The chords of a voice in a row that may be a tuplet's of a number.

    They last as long as so many notes of one value, or are those of one beam and less than the
    number: one was not read. A beam's notes are taken all together, or in as many tuplets as they
    make, whatever else the voice was read to have between them. Fewer than half as many are no
    tuplet of that number, however long they last.
    """
    group = [bar.chords[k].group for k in line]
    for first in range(len(line)):
        for end in range(first + 1 + number // 2, min(first + 2 * number, len(line)) + 1):
            inside = {*group[first:end]}
            beside = {*group[max(first - 1, 0) : first], *group[end : end + 1]}
            if not inside & beside - {-1} and _may_be(bar, line[first:end], number):
                yield line[first:end]
    for beam in {*group} - {-1}:
        own = [k for k in line if bar.chords[k].group == beam]
        if number // 2 < len(own) <= 2 * number and _may_be(bar, own, number):
            yield own
        if len(own) > number and len(own) % number == 0:
            for first in range(0, len(own), number):
                part = own[first : first + number]
                if _may_be(bar, part, number):
                    yield part


def _may_be(bar: _Bar, own: Sequence[int], number: int) -> bool:
    """Whether some chords last as long as a tuplet's notes, or are a beam's that lacks some."""
    lengths = [bar.chords[k].written for k in own]
    groups = {bar.chords[k].group for k in own}
    whole = sum(lengths, Fraction(0))
    under_one = len(groups) == 1 and -1 not in groups
    return _is_a_value(whole / number) or (under_one and number > whole / min(lengths))


def _is_a_value(length: Fraction) -> bool:
    """Whether a length is a plain note's."""
    return length.numerator == 1 and not length.denominator & (length.denominator - 1)


def _away(bar: _Bar, k: int, y: float) -> float:
    """How far a height is from the nearer end of a chord: the tip of its stem, or a head."""
    chord, stem = bar.chords[k], bar.stems[k]
    ends = [chord.sign.y, *(head.glyph.y for head in chord.heads)]
    if stem is not None:
        ends.append(stem.tip)
    return min(abs(each - y) for each in ends)


def _rhythm(symbol: Any, ratio: Ratio | None) -> str | None:
    """A symbol's rhythm in a tuplet, or in none, as homr spells it: 20 for a fifth of a quarter.

    None for a length that homr has no name for.
    """
    plain: str = symbol.remove_tuplet().rhythm
    if ratio is None:
        return plain
    kind, _, rest = plain.partition("_")
    kern = rest.rstrip(".")
    number = Fraction(int(kern) * ratio[0], ratio[1])
    if number.denominator != 1:
        return None
    return f"{kind}_{number}{rest[len(kern) :]}"
