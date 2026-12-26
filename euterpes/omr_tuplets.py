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

import contextlib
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
from euterpes.core.reading.timing import FLAGGED, SURE, Bar, is_whole_rest, timed_bar
from euterpes.omr_beams import Head as Place
from euterpes.omr_beams import Stem, are_one, beamed, is_at, stem_of
from euterpes.omr_brackets import Bracket, bracket_of
from euterpes.omr_columns import Loose, Voices, by_columns
from euterpes.omr_heads import centre
from euterpes.omr_made_up import length_of, of_rhythm
from euterpes.omr_metre import is_metre
from euterpes.omr_staves import side_by_side
from euterpes.omr_steps import step_of
from euterpes.omr_timing import TimedBar, as_timed
from euterpes.omr_words import MIN_SCORE, Line, Staff
from euterpes.omr_words import Box as Bounds

WIDE = 1.2
"""How wide a head is that was not found on the page, or a rest, in staff spaces."""
ASIDE = 1.5
"""How far from the middle of its notes a figure stands at most, in staff spaces."""
OUT = 0.2
"""How far past the ends of its bracket a tuplet's notes are at most, in staff spaces."""
SIX = 6
"""How many notes under one beam are two threes, with no figure to say so."""
NEAR = 6.0
"""How far from their beam or heads it stands at most, over their fingers' numbers, in staff
spaces."""
BESIDE = (0.2, 2.6)
"""From how far to how far off the tips of their stems a figure is looked for, in staff spaces."""
_MIDDLE = 34
"""The step of the B on the middle line of a treble staff."""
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
        bracket: The bracket that a figure stands in, None where it stands in none.
        space: The staff space.
        text_in: What is read in a box of the page, from its left, top, right and bottom.
    """

    heads: Mapping[tuple[float, float], Place]
    stem: Callable[[tuple[Place, ...], bool | None], Stem | None]
    beamed: Callable[[Stem, Stem], bool]
    bracket: Callable[[Line], Bracket | None]
    space: float
    text_in: Callable[[Bounds], str]


@dataclass(frozen=True, slots=True)
class Figured:
    """The notes under one printed figure.

    Attributes:
        number: What the figure says.
        places: Where each note is, to the pixel.
        at: The middle of the figure on the page.
    """

    number: int
    places: frozenset[tuple[int, int]]
    at: tuple[float, float]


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
        columns: The number of those homr had begin together that each is of, in its order.
        unseen: The chords without a head on the page where homr saw them.
    """

    line: int = 0
    metre: int = 0
    printed: Fraction | None = None
    symbols: list[list[Any]] = field(default_factory=list)
    chords: list[Chord] = field(default_factory=list)
    voices: list[tuple[int, str]] = field(default_factory=list)
    stems: list[Stem | None] = field(default_factory=list)
    columns: list[int] = field(default_factory=list)
    unseen: set[int] = field(default_factory=set)

    def of_voice(self, voice: tuple[int, str]) -> list[int]:
        """The places of a voice's chords, from the left."""
        own = [k for k, each in enumerate(self.voices) if each == voice]
        return sorted(own, key=lambda k: self.chords[k].x)


def drawn_on(
    ink: Any, heads: Sequence[Place], space: float, text_in: Callable[[Bounds], str]
) -> Drawn:
    """What a page's ink, of these heads, shows of the notes; each stem is looked for once."""
    return Drawn(
        {centre(head): head for head in heads},
        functools.cache(lambda heads, up: stem_of(ink, heads, space, up)),
        lambda one, other: beamed(ink, one, other, space),
        lambda figure: bracket_of(ink, figure, space),
        space,
        text_in,
    )


def with_tuplets_as_printed(
    parts: Sequence[Sequence[Any]],
    chords: Sequence[Sequence[Together]],
    figures: Sequence[Line],
    drawn: Drawn,
    reach: Sequence[Sequence[tuple[float, float]]],
    figured: list[Figured] | None = None,
    timed: list[TimedBar] | None = None,
    goes_on: Fraction | None = None,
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
        goes_on: How long a bar is by the metre of the page before, where that is plain to read.
    """
    read = [
        list(_bars(part, staff, drawn, goes_on))
        for part, staff in zip(chords, _staves(chords), strict=True)
    ]
    together = _side_by_side(read)
    metres = _metres([bar for part in read for bar in part])
    marks = _at_their_notes(_figures(figures, reach, drawn), together, drawn.space)
    bars = [bar for bar in together if bar.chords]
    overs = [
        _over(bar, marks[bar.line], drawn.space) if bar.line < len(marks) else [] for bar in bars
    ]
    unread = [
        _unread(bar, over, metres[bar.metre], drawn) for bar, over in zip(bars, overs, strict=True)
    ]
    boxes = [beam.box(drawn.space) for beams in unread for beam in beams]
    changed: dict[int, Any] = {}
    # The boxes of all the bars are read meanwhile, several at a time; each bar takes its own.
    with contextlib.closing(side_by_side(drawn.text_in, boxes)) as texts:
        for bar, over, beams in zip(bars, overs, unread, strict=True):
            over += _passed_over(beams, list(itertools.islice(texts, len(beams))))
            seen = {own: mark for mark in over if (own := _own_notes(bar, mark, drawn.space))}
            if figured is not None:
                figured += [
                    Figured(mark.number, frozenset(_places(bar, own)), (mark.x, mark.y))
                    for own, mark in seen.items()
                ]
            ratios, whole = _tuplets(bar, over, seen, metres[bar.metre], drawn.space)
            if whole is not None and timed is not None:
                timed.append(whole)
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
    they tell nothing of the fingerings. Nor does what is read with less than
    :data:`~euterpes.omr_words.MIN_SCORE`: a figure is plain, and that is the hook of a bracket.
    """
    digits = [
        (line, line.text.strip(), lean, any(_inside(line, staff) for staff in staves))
        for line, lean in zip(lines, leans, strict=True)
        if line.score >= MIN_SCORE and line.text.strip().isdigit()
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


def is_on(line: Line, staff: Staff) -> bool:
    """Whether a line of a staff may go through what was read.

    The lines are rubbed out before it is read, and some of its own ink with them.
    """
    middle = (line.left + line.right) / 2
    across = staff.left <= middle <= staff.right
    return across and line.top <= staff.bottom and line.bottom >= staff.top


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


def _bars(
    part: Sequence[Together], staff: int, drawn: Drawn, goes_on: Fraction | None
) -> Iterator[_Bar]:
    """The bars of a part, those with neither a note nor a rest too."""
    bar = _Bar(printed=goes_on)
    for chord in part:
        rhythm = chord[0].rhythm
        line, metre = bar.line + (rhythm == "newline"), bar.metre + is_metre(chord[0])
        printed = getattr(chord[0], "printed", None) if is_metre(chord[0]) else bar.printed
        begins = (line, metre) != (bar.line, bar.metre)
        if rhythm.startswith(("note", "rest")):
            _add(bar, chord, staff, drawn)
        elif begins or "barline" in rhythm or rhythm.startswith("repeat"):
            if bar.symbols or not begins:
                yield _in_order(_beamed(bar, drawn), drawn.space)
            bar = _Bar(line, metre, printed)
    if bar.symbols:
        yield _in_order(_beamed(bar, drawn), drawn.space)


def _add(bar: _Bar, together: Together, staff: int, drawn: Drawn) -> None:
    """Add to a bar the chords that begin at one time, one for each voice and note value."""
    voices: dict[tuple[str, str], list[Any]] = defaultdict(list)
    for each in together:
        if each.rhythm.startswith(("note", "rest")) and "G" not in each.rhythm:
            voices[each.position, each.remove_tuplet().rhythm].append(each)
    places = [each.image_coordinates for own in voices.values() for each in own]
    across = median([place[0] for place in places if place] or [math.nan])
    column = 1 + max(bar.columns, default=-1)
    chords = [chord for own in voices.values() for chord in _by_their_stems(own, drawn)]
    for own in _on_one_stem(chords, drawn):
        position, rhythm = own[0].position, own[0].remove_tuplet().rhythm
        value = _value(rhythm)
        if value is None or math.isnan(across):
            continue
        heads = [drawn.heads.get(each.image_coordinates) for each in own]
        up = getattr(own[0], "turned", None)
        stem = _stem([each for each in heads if each], drawn, up) if value > 0 else None
        on = staff + position.startswith("lower")
        if not any(heads):
            bar.unseen.add(len(bar.symbols))
        bar.columns.append(column)
        bar.symbols.append(own)
        bar.voices.append((on, position))
        bar.stems.append(stem)
        bar.chords.append(_chord(own, heads, (value, rhythm.count(".")), stem, on, across, drawn))


def _by_their_stems(own: list[Any], drawn: Drawn) -> list[list[Any]]:
    """The notes homr read as one chord by their stems: those up and those down are of two.

    One stem stands at each head of its chord; another voice's, moved aside, is off it.
    """
    heads = [drawn.heads.get(each.image_coordinates) for each in own]
    seen = tuple(head for head in heads if head)
    stem = drawn.stem(seen, None) if len(seen) > 1 else None
    if len(seen) < 2 or (stem and all(is_at(stem, head, drawn.space) for head in seen)):
        return [own]
    goes_up = [head is not None and drawn.stem((head,), True) is not None for head in heads]
    parted = [
        [each for each, up in zip(own, goes_up, strict=True) if up == way] for way in (True, False)
    ]
    return [part for part in parted if part]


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

    A note that two voices share is on two, each voice's on the one that is known to be its, and
    so are two side by side whose stems, one up and one down, are in line. A whole note is on
    none, and a half note on none with a filled head.
    """
    if own[0].position[:5] != other[0].position[:5] or _look(own) != _look(other):
        return False
    both = [
        [head for each in chord if (head := drawn.heads.get(each.image_coordinates))]
        for chord in (own, other)
    ]
    if not all(both) or {*both[0]} & {*both[1]}:
        return False
    known = {getattr(each, "turned", None) for each in (*own, *other)} - {None}
    if len(known) > 1:
        return False
    up = next(iter(known), None)
    alone = [_stem(heads, drawn, up) for heads in both]
    heads = (*both[0], *both[1])
    return are_one(heads, alone, drawn.stem(heads, up), drawn.space)


def _look(chord: Sequence[Any]) -> int:
    """0 for a whole note, 1 for a half note, and 2 for one with a filled head."""
    return min(_value(chord[0].remove_tuplet().rhythm) or 0, 2)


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
    found = [
        Head(_sign("noteheads.s2", place, head, drawn.space), _height(each))
        for each, place, head in zip(own, places, heads, strict=True)
    ]
    found.sort(key=lambda head: -head.glyph.y)
    turned = 0 if stem is None else 1 if stem.up else -1
    left = min(head.glyph.box.left for head in found)
    return Chord(left, staff, tuple(found), None, *value, turned)


def _height(note: Any) -> int:
    """How many steps a note is over the middle line of a treble staff, or as many as in any clef.

    A line has an even number in all of them, and a space an odd one.
    """
    return (step_of(note.pitch) or _MIDDLE) - _MIDDLE


def _sign(name: str, where: tuple[float, float], head: Place | None, space: float) -> Glyph:
    x, y = where
    half = WIDE * space / 2
    left, right = (head[0], head[2]) if head is not None else (x - half, x + half)
    return Glyph(name, Box(left, y - space / 2, right, y + space / 2), left, y, 20.0, "")


def _beamed(bar: _Bar, drawn: Drawn) -> _Bar:
    """The bar, each chord with the number of its beam, and those of a beam in one voice.

    A beam passes over no stem of its own direction without joining it, whatever voice homr gave
    the note to. All its notes are of the voice that most of them were read in.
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
    for beam in range(group):
        own = [k for k, chord in enumerate(bar.chords) if chord.group == beam]
        [(voice, _count)] = Counter(bar.voices[k] for k in own).most_common(1)
        for k in own:
            bar.voices[k] = voice
    return bar


def _in_order(bar: _Bar, space: float) -> _Bar:
    """The bar, what has no head on the page where homr saw it put where homr's order has it.

    homr may be wrong about where it saw a note, and hardly ever about what it comes after.
    """
    seen: dict[int, list[float]] = defaultdict(list)
    for k, (column, chord) in enumerate(zip(bar.columns, bar.chords, strict=True)):
        if k not in bar.unseen:
            seen[column].append(chord.x)
    for k in bar.unseen:
        column, chord = bar.columns[k], bar.chords[k]
        before = max((max(own) for at, own in seen.items() if at < column), default=-math.inf)
        after = min((min(own) for at, own in seen.items() if at > column), default=math.inf)
        if not before < chord.x < after and before < after:
            beside = seen.get(column, [chord.x])
            bar.chords[k] = _at(chord, min(max(min(beside), before + space), after - space))
    return bar


def _at(chord: Chord, x: float) -> Chord:
    """A chord moved along the line."""
    by = x - chord.x
    heads = tuple(replace(head, glyph=_moved(head.glyph, by)) for head in chord.heads)
    return replace(chord, x=x, heads=heads, rest=chord.rest and _moved(chord.rest, by))


def _moved(sign: Glyph, by: float) -> Glyph:
    left, right = sign.box.left + by, sign.box.right + by
    return replace(sign, x=sign.x + by, box=replace(sign.box, left=left, right=right))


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
        whole.unseen |= {len(whole.columns) + k for k in bar.unseen}
        whole.columns += bar.columns
        whole.chords += [
            replace(chord, group=chord.group + more) if chord.group >= 0 else chord
            for chord in bar.chords
        ]
    return whole


def _as_read(bar: _Bar) -> list[list[Any]]:
    """What of a bar was read to begin together, without the rests of whole bars."""
    together: dict[int, list[Any]] = defaultdict(list)
    for column, own, chord in zip(bar.columns, bar.symbols, bar.chords, strict=True):
        if not is_whole_rest(chord):
            together[column] += own
    return [together[column] for column in sorted(together)]


def _metres(bars: Sequence[_Bar]) -> dict[int, Fraction]:
    """How long the bars after each time signature are: as it says, or as most were read.

    A voice alone fills its bar, unless a hand goes from one staff to the other in it: then only
    both staves do together. So these count for one more.
    """
    lengths: dict[int, Counter[Fraction]] = defaultdict(Counter)
    for bar in bars:
        lengths[bar.metre] += Counter()
        for staff in {on for on, _voice in bar.voices}:
            voices: dict[str, Fraction] = defaultdict(Fraction)
            for own, chord, (on, voice) in zip(bar.symbols, bar.chords, bar.voices, strict=True):
                if on == staff and not is_whole_rest(chord):
                    voices[voice] += own[0].get_duration().fraction
            if voices:
                lengths[bar.metre][max(voices.values())] += 1
        if any(on != bar.voices[0][0] for on, _voice in bar.voices):
            lengths[bar.metre][length_of(_as_read(bar))] += 1
    read = {
        metre: max(own, key=own.__getitem__, default=Fraction(1)) for metre, own in lengths.items()
    }
    return read | {bar.metre: bar.printed for bar in bars if bar.printed}


def _figures(
    lines: Sequence[Line], reach: Sequence[Sequence[tuple[float, float]]], drawn: Drawn
) -> list[list[Figure]]:
    """The figures of each line of music, each with the staff it is nearest to.

    The ends of a bracket turn to its notes: it is of the nearest one on that side.
    """
    found: list[list[Figure]] = [[] for _ in reach]
    for line in lines:
        text = line.text.strip()
        if not text.isdigit() or int(text) not in RATIOS:
            continue
        x, y = (line.left + line.right) / 2, (line.top + line.bottom) / 2
        bracket = drawn.bracket(line)
        turned = bracket.turned if bracket else 0
        _aside, _away, music, staff = min(
            (((top + bottom) / 2 - y) * turned < 0, max(top - y, y - bottom, 0.0), music, staff)
            for music, staves in enumerate(reach)
            for staff, (top, bottom) in enumerate(staves)
        )
        across = (bracket.left, bracket.right) if bracket else None
        found[music].append(Figure(int(text), x, y, staff, across, turned))
    return found


def _at_their_notes(
    marks: list[list[Figure]], bars: Sequence[_Bar], space: float
) -> list[list[Figure]]:
    """The figures of each line of music, one in no bracket on the line whose notes it is nearer to.

    Under a beam that hangs below its staff, a figure is nearer to the next line's.
    """
    found: list[list[Figure]] = [[] for _ in marks]
    for line, mark in ((line, mark) for line, own in enumerate(marks) for mark in own):
        beside = range(max(line - 1, 0), min(line + 2, len(marks)))
        ways = [
            (_nearest_run(bar, mark, space)[0], bar.line != line, bar.line)
            for bar in bars
            if not mark.bracket and bar.line in beside and _over(bar, [mark], space)
        ]
        away, _other, own = min(ways, default=(math.inf, False, line))
        found[line if math.isinf(away) else own].append(mark)
    return found


def _places(bar: _Bar, own: Sequence[int]) -> tuple[tuple[int, int], ...]:
    """Where the notes of some chords are, to the pixel, as homr writes it into the score."""
    places = (each.image_coordinates for k in own for each in bar.symbols[k])
    return tuple((round(place[0]), round(place[1])) for place in places if place)


def _over(bar: _Bar, figures: Sequence[Figure], space: float) -> list[Figure]:
    """The figures of a line of music that stand over or under a bar, none where it has no notes."""
    if not bar.chords:
        return []
    left = min(chord.x for chord in bar.chords) - space
    right = max(chord.x for chord in bar.chords) + 2 * space
    return [mark for mark in figures if left < mark.x < right]


@dataclass(frozen=True, slots=True)
class _Unread:
    """The middle of a beam where a figure may stand that is not among the digits of the page.

    Attributes:
        x: Where it is across the page.
        near: How high its end next to the tips of the stems is.
        far: How high its other end is.
        fitting: The numbers that fit all the notes of the beam.
        staff: The staff of the first of them.
    """

    x: float
    near: float
    far: float
    fitting: frozenset[str]
    staff: int

    def box(self, space: float) -> Bounds:
        """What is read of the page there: a staff space to each side of the middle."""
        return self.x - space, min(self.near, self.far), self.x + space, max(self.near, self.far)


def _unread(bar: _Bar, known: Sequence[Figure], metre: Fraction, drawn: Drawn) -> list[_Unread]:
    """The middles of a bar's beams where a figure was not found among the digits of the page.

    A slur or the number of a finger runs through such a figure: only what is known to be there
    can be read. A bar that adds up in plain notes lacks none.
    """
    if not _read_in_tuplets(bar) and _is_full(bar, metre):
        return []
    numbers: dict[tuple[int, ...], set[str]] = defaultdict(set)
    for number in RATIOS:
        for members in _under_beams(bar, number):
            if _is_whole(bar, members, number):
                numbers[tuple(members)].add(str(number))
    found = []
    for members, fitting in numbers.items():
        stems = [stem for k in members if (stem := bar.stems[k]) is not None]
        x, tip = (stems[0].x + stems[-1].x) / 2, (stems[0].tip + stems[-1].tip) / 2
        near, far = (tip + (-off if stems[0].up else off) * drawn.space for off in BESIDE)
        if any(
            abs(mark.x - x) <= ASIDE * drawn.space for mark in known if _is_by(mark, tip, drawn)
        ):
            continue
        found.append(_Unread(x, near, far, frozenset(fitting), bar.chords[members[0]].staff))
    return found


def _passed_over(beams: Sequence[_Unread], texts: Sequence[str]) -> list[Figure]:
    """The figures at the middles of some beams, of what was read at each.

    What does not fit all the notes of a beam is a finger's number.
    """
    found = []
    for beam, text in zip(beams, texts, strict=True):
        if text.isdigit():
            found += [
                Figure(int(said), beam.x, (beam.near + beam.far) / 2, beam.staff)
                for said in dict.fromkeys((text, text[0], text[-1]))
                if said in beam.fitting
            ][:1]
    return found


def _is_by(mark: Figure, tip: float, drawn: Drawn) -> bool:
    """Whether a figure is near enough to the tip of a stem to be that of its beam."""
    return abs(mark.y - tip) <= NEAR * drawn.space


def _read_in_tuplets(bar: _Bar) -> bool:
    """Whether any note of a bar was read in a tuplet."""
    return any(each.is_tuplet() for own in bar.symbols for each in own)


def _tuplets(
    bar: _Bar,
    marks: Sequence[Figure],
    seen: Mapping[tuple[int, ...], Figure],
    metre: Fraction,
    space: float,
) -> tuple[dict[int, Ratio | None], TimedBar | None]:
    """The tuplet of each chord of a bar the page tells it of, by its place; None for no tuplet.

    With them the bar as it is timed, where that is told of any of its voices.
    """
    every = range(len(bar.chords))
    if not _read_in_tuplets(bar) and (
        not marks or (_is_full(bar, metre) and not any(mark.bracket for mark in marks))
    ):
        # what adds up in plain notes is right, and a digit over it a finger's; but threes often go
        # on without their figure, which the notes of another voice tell, or a printed metre does
        found, whole = _solved(bar, every, (), metre, space, sizes=UNNUMBERED, most=SURE)
        if whole is not None and (
            len({*bar.voices}) > 1
            or not any(found.values())
            or (bar.printed and _are_beams_of_six(bar, found))
        ):
            return found, _timed(bar, whole)
        return {}, _in_part(bar, {}, metre, space)[1]
    sizes = UNNUMBERED | {mark.number for mark in marks}
    found, whole = _solved(bar, every, marks, metre, space, sizes=sizes, most=FLAGGED)
    if found and not _against(found, seen) and (whole or _as_figured(found, seen)):
        return found, _timed(bar, whole) if whole else _in_part(bar, seen, metre, space)[1]
    return _in_part(bar, seen, metre, space)


def _are_beams_of_six(bar: _Bar, found: Mapping[int, Ratio | None]) -> bool:
    """Whether the tuplets told under beams are sixes, each all the notes under one.

    A beam of three is no such sign: three plain notes beside a rest are under one too.
    """
    beams: dict[int, list[Ratio | None]] = defaultdict(list)
    for k, ratio in found.items():
        if bar.chords[k].group >= 0:
            beams[bar.chords[k].group].append(ratio)
    return all(
        not any(own) or (len(own) == SIX and {*own} == {RATIOS[SIX]}) for own in beams.values()
    )


def _is_full(bar: _Bar, metre: Fraction) -> bool:
    """Whether each voice of a bar fills it as it was read."""
    voices: dict[tuple[int, str], Fraction] = defaultdict(Fraction)
    for own, chord, voice in zip(bar.symbols, bar.chords, bar.voices, strict=True):
        voices[voice] += metre if is_whole_rest(chord) else own[0].get_duration().fraction
    return all(length == metre for length in voices.values())


def _as_figured(found: Mapping[int, Ratio | None], seen: Mapping[tuple[int, ...], Figure]) -> bool:
    """Whether the notes that figures stand over are in tuplets, and all tuplets such as printed."""
    told = all(found.get(k) is not None for notes in seen for k in notes)
    return told and {*found.values()} - {None} <= _printed(seen)


def _against(found: Mapping[int, Ratio | None], seen: Mapping[tuple[int, ...], Figure]) -> bool:
    """Whether notes that a figure stands over are told to be in a tuplet of another number.

    Those in a bracket are not in none either: no finger's digit has one. And none are ten in the
    time of seven with no ten to say so: a bar that comes out whole only with such tuplets is one
    with a note missed or a figure misread.
    """
    numbers = {mark.number for mark in seen.values()}
    odd = {
        ratio[0] for ratio in found.values() if ratio is not None and ratio not in RATIOS.values()
    }
    if odd - numbers:
        return True
    told = ((found.get(k), mark) for notes, mark in seen.items() for k in notes)
    return any(
        ratio[0] != mark.number if ratio is not None else mark.bracket is not None
        for ratio, mark in told
    )


def _printed(seen: Mapping[tuple[int, ...], Figure]) -> set[Ratio]:
    return {RATIOS[mark.number] for mark in seen.values()}


def _in_part(
    bar: _Bar, seen: Mapping[tuple[int, ...], Figure], metre: Fraction, space: float
) -> tuple[dict[int, Ratio | None], TimedBar | None]:
    """The tuplets of the figures plainly over their notes, and of the voices they then fill.

    With no other to bear it out, a voice that lacks a note would be filled with tuplets nobody
    printed. So it is timed with only those that are printed over its own notes, and where it does
    not fill the bar with them, they are all it is told. With them comes the bar as it is timed by
    the staves and the voices that fill it.
    """
    found: dict[int, Ratio | None] = {}
    sure: list[tuple[float, Voices]] = []
    left = {*range(len(bar.chords))}
    staves = [
        [k for k, (on, _voice) in enumerate(bar.voices) if on == staff]
        for staff in sorted({on for on, _voice in bar.voices})
    ]
    for mine in (*staves, *map(bar.of_voice, dict.fromkeys(bar.voices))):
        if not left.issuperset(mine):
            continue
        own = {notes: mark for notes, mark in seen.items() if set(notes) <= set(mine)}
        alone, full = _solved(
            bar, mine, [*own.values()], metre, space, sizes=frozenset(), most=SURE
        )
        if full and _has_no_gap(full) and _as_figured(alone, own):
            found.update(alone)
            left.difference_update(mine)
            sure.append((full.cost, _timed(bar, full, bar.chords[mine[0]].staff).voices))
    for notes, mark in seen.items():
        found.update(dict.fromkeys(notes, RATIOS[mark.number]))
    voices = [*dict.fromkeys(bar.voices)]
    unseen = _without_a_head(bar)
    whole = [notes for notes, mark in seen.items() if _is_whole(bar, notes, mark.number)]
    loose = [
        Loose(
            _in(bar, k, found),
            voices.index(bar.voices[k]),
            _places(bar, [k]),
            next((number for number, notes in enumerate(whole) if k in notes), -1),
            k not in unseen,
        )
        for k in sorted(left)
    ]
    sure.sort(key=lambda each: each[0])
    return found, by_columns([own for _cost, own in sure], loose, metre, space)


def _has_no_gap(full: Bar) -> bool:
    """Whether a voice of each staff goes on from the bar's start to its end.

    Only beside such a voice can it be told where another one is silent.
    """
    return all(any(not any(lane.gaps) for lane in lanes) for lanes in full.staves if lanes)


def _in(bar: _Bar, k: int, found: Mapping[int, Ratio | None]) -> Chord:
    """A chord in the tuplet that it was told, or else in the one it was read in."""
    if k in found:
        return replace(bar.chords[k], ratio=found[k])
    chord, lasts = bar.chords[k], bar.symbols[k][0].get_duration().fraction
    part = Fraction(lasts) / chord.written if lasts else Fraction(1)
    return chord if part == 1 else replace(chord, ratio=(part.denominator, part.numerator))


def _timed(bar: _Bar, whole: Bar, first: int = 0) -> TimedBar:
    """A bar as its columns time it, its notes by where they are."""
    places = [_places(bar, [k]) for k in range(len(bar.symbols))]
    return as_timed(whole, places, first, _without_a_head(bar))


def _without_a_head(bar: _Bar) -> set[int]:
    """The notes of a bar that are nowhere to be seen on the page; not its rests."""
    return {k for k in bar.unseen if bar.chords[k].rest is None}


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
    """The notes in a figure's bracket, or that it stands at the middle of, that make its number."""
    if figure.bracket is not None:
        return _in_its_bracket(bar, figure, space)
    return _nearest_run(bar, figure, space)[1]


def _nearest_run(bar: _Bar, figure: Figure, space: float) -> tuple[float, tuple[int, ...]]:
    """The notes that a figure stands at the middle of and nearest to, with how far off it is."""
    best: tuple[float, tuple[int, ...]] = (math.inf, ())
    voices = (bar.of_voice(voice) for voice in dict.fromkeys(bar.voices))
    runs = (_runs(bar, voice, figure.number) for voice in voices)
    for members in itertools.chain(*runs, _under_beams(bar, figure.number)):
        if not _apart(bar, members, space):
            continue
        first, last = bar.chords[members[0]], bar.chords[members[-1]]
        aside = abs((first.x + last.x + last.sign.box.width) / 2 - figure.x)
        away = min(_away(bar, k, figure.y) for k in members)
        if aside <= ASIDE * space and away <= NEAR * space:
            best = min(best, (aside + away, tuple(members)))
    return best


def _in_its_bracket(bar: _Bar, figure: Figure, space: float) -> tuple[int, ...]:
    """The notes in a figure's bracket: those nearest to it that begin one after the other.

    They are of the staff that the bracket is by. One of them may not have been read.
    """
    assert figure.bracket is not None
    left, right = figure.bracket[0] - OUT * space, figure.bracket[1] + OUT * space
    within = [
        k
        for k, chord in enumerate(bar.chords)
        if chord.staff == figure.staff
        and left <= chord.x + chord.sign.box.width
        and chord.x <= right
        and not is_whole_rest(chord)
    ]
    within.sort(key=lambda k: bar.chords[k].x)
    best: tuple[bool, Fraction | float, float, tuple[int, ...]] = (True, math.inf, math.inf, ())
    for members in _voices_of(bar, within, up=figure.points > 0):
        if not members or not _apart(bar, members, space):
            continue
        whole = _is_whole(bar, members, figure.number)
        lengths = [bar.chords[k].written for k in members]
        many = sum(lengths, Fraction(0)) / min(lengths)
        if whole or figure.number / 2 < many < figure.number:
            away = min(_away(bar, k, figure.y) for k in members)
            best = min(best, (not whole, abs(figure.number - many), away, tuple(members)))
    return best[3]


def _voices_of(bar: _Bar, within: Sequence[int], *, up: bool) -> Iterator[list[int]]:
    """Some chords of a staff by voice: as they were read, and those whose stems go one way.

    homr may give a voice's notes to two where they share a staff with another one's: their stems
    go up or down all the same, and one beam's are together. The rests between them may be theirs
    or the other's.
    """
    for voice in dict.fromkeys(bar.voices):
        yield [k for k in within if bar.voices[k] == voice]
    turned = [k for k in within if (stem := bar.stems[k]) is not None and stem.up == up]
    yield turned
    yield [k for k in within if k in turned or bar.chords[k].rest is not None]
    for beam in {bar.chords[k].group for k in turned} - {-1}:
        yield [k for k in turned if bar.chords[k].group == beam]


def _apart(bar: _Bar, members: Sequence[int], space: float) -> bool:
    """Whether no two of some chords stand so near one another that they begin together."""
    across = [bar.chords[k].x for k in members]
    return all(after - before > space for before, after in itertools.pairwise(across))


def _runs(bar: _Bar, line: Sequence[int], number: int) -> Iterator[Sequence[int]]:
    """The chords of a voice in a row that may be a tuplet's of a number.

    They last as long as so many notes of one value, or are those of one beam and less than the
    number: one was not read. Fewer than half as many are no tuplet of that number, however long
    they last.
    """
    group = [bar.chords[k].group for k in line]
    for first in range(len(line)):
        for end in range(first + 1 + number // 2, min(first + 2 * number, len(line)) + 1):
            inside = {*group[first:end]}
            beside = {*group[max(first - 1, 0) : first], *group[end : end + 1]}
            if not inside & beside - {-1} and _may_be(bar, line[first:end], number):
                yield line[first:end]


def _under_beams(bar: _Bar, number: int) -> Iterator[Sequence[int]]:
    """The notes of a beam that may be a tuplet's of a number, whatever voices they were read in.

    They are taken all together, or in as many tuplets as they make.
    """
    for beam in {chord.group for chord in bar.chords} - {-1}:
        own = [k for k, chord in enumerate(bar.chords) if chord.group == beam]
        own.sort(key=lambda k: bar.chords[k].x)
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
    under_one = len(groups) == 1 and -1 not in groups
    return _is_whole(bar, own, number) or (under_one and number > sum(lengths) / min(lengths))


def _is_whole(bar: _Bar, own: Sequence[int], number: int) -> bool:
    """Whether some chords last as long as so many notes of one value."""
    return _is_a_value(sum((bar.chords[k].written for k in own), Fraction(0)) / number)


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
