"""The signs that have the music before them played again: for a beat, a bar or two bars.

A slanted stroke stands for the part of the bar before it (two strokes where that is in
sixteenths, and so on). One with a dot on either side, alone in its bar, stands for the bar
before; two with dots, on a bar line, for the two bars before. Such a sign keeps its place while
the bar is timed, as a rest of its length would, and is then given the notes it stands for.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import pairwise

from euterpes.core.importers.partwise import Sounding
from euterpes.core.reading import names
from euterpes.core.reading.notes import Chord, written_length
from euterpes.core.reading.page import Box, Glyph, Page
from euterpes.core.reading.staves import Staff, System

PART = "again.part"
"""The name of the sign for a part of a bar, on the rest that keeps its place."""
BARS = {"again.1": 1, "again.2": 2}
"""The names of the signs for whole bars, each with how many bars back the music is."""
_DOT = "again.dot"
_GROUPS = 1000
"""More than the beams of a line of music: the beams said again are numbered beyond them."""


@dataclass(frozen=True, slots=True)
class Again:
    """Such a sign: its bounds, its staff, and whether it has its two dots."""

    box: Box
    staff: int
    dotted: bool


def _slants(page: Page, staff: Staff) -> list[Box]:
    """The slanted strokes in the middle of a staff, two spaces high, flat at top and bottom.

    A beam is upright at its ends, and the strokes of a tremolo lie across a stem.
    """
    space = staff.space
    found = []
    for stroke in page.strokes:
        box = stroke.box
        if (
            not stroke.filled
            or len(stroke.corners) != 4
            or "C" in stroke.codes
            or not 1.5 * space <= box.height <= 2.5 * space
            or abs(box.middle_y - staff.lines[2]) > 0.3 * space
            or not staff.left <= box.left <= staff.right
        ):
            continue
        top = [x for x, y in stroke.corners if y - box.top <= 0.1 * space]
        bottom = [x for x, y in stroke.corners if box.bottom - y <= 0.1 * space]
        if len(top) == len(bottom) == 2 and min(top) - min(bottom) >= 0.5 * space:
            found.append(box)
    return sorted(found, key=lambda box: box.left)


def _dots_of(page: Page, sign: Box, space: float) -> list[int]:
    """The two dots of a sign: over its left half and under its right half; none without both."""
    over, under = [], []
    for number, glyph in enumerate(page.glyphs):
        if not (names.is_dot(glyph.name) or glyph.name == _DOT):
            continue
        x, y = glyph.box.middle_x, glyph.box.middle_y
        if not (sign.left - 0.5 * space <= x <= sign.right + 0.5 * space):
            continue
        if sign.top <= y < sign.middle_y and x < sign.middle_x:
            over.append(number)
        elif sign.middle_y < y <= sign.bottom and x > sign.middle_x:
            under.append(number)
    return [*over, *under] if len(over) == len(under) == 1 else []


def signs_of(page: Page, system: System) -> list[Again]:
    """The signs of a system, from the left, staff by staff."""
    return [sign for sign, _dots in _found(page, system)]


def _found(page: Page, system: System) -> list[tuple[Again, list[int]]]:
    made = []
    for number, staff in enumerate(system.staves):
        groups: list[list[Box]] = []
        for box in _slants(page, staff):
            if groups and box.left < groups[-1][-1].right:
                groups[-1].append(box)
            else:
                groups.append([box])
        for group in groups:
            whole = Box(group[0].left, group[0].top, group[-1].right, group[0].bottom)
            dots = _dots_of(page, whole, staff.space)
            made.append((Again(whole, number, bool(dots)), dots))
    return made


def with_named_dots(page: Page, systems: Sequence[System]) -> Page:
    """The page with the dots of these signs under a name of their own: they lengthen no note."""
    dots = {n for system in systems for _sign, mine in _found(page, system) for n in mine}
    if not dots:
        return page
    glyphs = [replace(g, name=_DOT) if n in dots else g for n, g in enumerate(page.glyphs)]
    return replace(page, glyphs=tuple(glyphs))


def bars_kept(page: Page, system: System, chords: Sequence[Chord]) -> list[Chord]:
    """The whole rests that keep the places of the bars that signs stand for."""
    lines = [(line.left + line.right) / 2 for line in system.boundaries]
    bars = list(pairwise([system.left, *lines, system.right + system.space]))
    made: list[Chord] = []
    for sign in signs_of(page, system):
        if not sign.dotted:
            continue
        for left, right in bars:
            on_a_line = sign.box.left < left < sign.box.right or (
                right in lines and sign.box.left < right < sign.box.right
            )
            music = any(c.staff == sign.staff and left <= c.x < right for c in chords)
            if on_a_line:
                made.append(_rest(sign, "again.2", (left + right) / 2, (0, 0)))
            elif left <= sign.box.left and sign.box.right <= right and not music:
                made.append(_rest(sign, "again.1", sign.box.left, (0, 0)))
    return made


def parts_kept(
    page: Page,
    system: System,
    chords: Sequence[Chord],
    bars: Sequence[tuple[tuple[float, float], Fraction]],
    figures: Collection[int],
) -> list[Chord]:
    """The rests that keep the places of the parts of bars that signs stand for.

    ``bars`` are the bars of the line with how long the metre has each, and ``figures`` what its
    tuplets say.
    """
    signs = signs_of(page, system)
    made: list[Chord] = []
    for (left, right), measure in bars if signs else ():
        for staff in range(len(system.staves)):
            mine = [
                s for s in signs if s.staff == staff and left <= s.box.left and s.box.right <= right
            ]
            music = [c for c in chords if c.staff == staff and left <= c.x < right and not c.small]
            if not mine or not music or any(_name(chord) in BARS for chord in music):
                continue
            value = _written(_length(music, len(mine), measure, figures))
            if value is not None:
                made += [_rest(sign, PART, sign.box.left, value) for sign in mine]
    return made


def _name(chord: Chord) -> str:
    return chord.rest.name if chord.rest is not None else ""


def bars_back(chord: Chord) -> int:
    """How many bars back the music is that a chord's place is kept for; 0 for another chord."""
    return BARS.get(_name(chord), 0)


def is_part(chord: Chord) -> bool:
    """Whether a chord keeps the place of a part of a bar to be played again."""
    return _name(chord) == PART


def _rest(sign: Again, name: str, x: float, value: tuple[int, int]) -> Chord:
    glyph = Glyph(name, sign.box, x, sign.box.middle_y, 0.0, "")
    return Chord(x, sign.staff, (), glyph, value[0], value[1], 0)


def _length(
    music: Sequence[Chord], count: int, measure: Fraction, figures: Collection[int]
) -> Fraction:
    """How long each of a bar's signs lasts: what its notes leave of the bar, in even shares.

    The notes may be a tuplet, whose figure tells how much shorter they are than written, or
    those of two voices, with their stems up and down; of the ways to read them, the one in
    which they are what a sign has played again is right.
    """
    ways = [sum((chord.length for chord in music), Fraction(0))]
    for side in (1, -1):
        ways.append(sum((chord.length for chord in music if chord.stem == side), Fraction(0)))
    tuplets = [Fraction(2 ** (n.bit_length() - 1), n) for n in sorted(figures) if n > 2]
    ways += [way * shorter for shorter in tuplets for way in ways[:3]]
    shares = [((measure - way) / count, way) for way in ways]
    return next((share for share, way in shares if share == way), shares[0][0])


def _written(length: Fraction) -> tuple[int, int] | None:
    """The note value and dots of a length; None when it is not one note's."""
    for value in range(1, 7):
        for dots in range(3):
            if written_length(value, dots) == length:
                return value, dots
    return None


def said_again(
    voices: Mapping[str, Sequence[Sounding]], signs: Collection[int]
) -> dict[str, list[Sounding]]:
    """The voices of a staff with the notes each sign for a part of a bar stands for in its place.

    ``signs`` are the numbers of the signs among the chords of the pages. One sign is for every
    voice that is silent where it stands.
    """
    placed = {
        (onset, sound.length): sound
        for sounds in voices.values()
        for onset, sound in _timed(sounds)
        if sound.chord in signs
    }

    def filled(sounds: Sequence[Sounding]) -> Iterator[Sounding]:
        for onset, sound in _timed(sounds):
            yield placed.get((onset, sound.length), sound) if _is_gap(sound) else sound

    return {name: _said(filled(sounds), signs) for name, sounds in voices.items()}


def _is_gap(sound: Sounding) -> bool:
    """Whether a rest is one the page does not print."""
    return sound.hidden and not sound.chord and not sound.grace


def _timed(sounds: Iterable[Sounding]) -> Iterator[tuple[Fraction, Sounding]]:
    """The notes and rests of a voice, each with the time since its first."""
    now = Fraction(0)
    for sound in sounds:
        yield now, sound
        now += sound.length


def _said(sounds: Iterable[Sounding], signs: Collection[int]) -> list[Sounding]:
    """A voice with the notes that each sign in it stands for in its place."""
    made: list[Sounding] = []
    for sound in sounds:
        if sound.chord not in signs:
            made.append(sound)
            continue
        before = _last(made, sound.length)
        made += copies(before, sound.chord) if before else [replace(sound, hidden=True)]
    return made


def _last(sounds: Sequence[Sounding], length: Fraction) -> list[Sounding]:
    """The last notes of a voice that together last so long; none when a note runs across."""
    start = len(sounds)
    while length > 0 and start:
        start -= 1
        length -= sounds[start].length
    while start and sounds[start - 1].grace:
        start -= 1
    return list(sounds[start:]) if length == 0 else []


def copies(sounds: Iterable[Sounding], sign: int) -> list[Sounding]:
    """Notes to be played again: without their words, on beams of their own."""
    return [
        replace(
            sound,
            group=sound.group % _GROUPS + sign * _GROUPS if sound.group >= 0 else -1,
            beam="",
            words=(),
            word_styles=(),
            lyrics=(),
            clef=None,
        )
        for sound in sounds
    ]
