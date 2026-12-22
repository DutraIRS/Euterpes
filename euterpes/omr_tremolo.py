"""Tremolos, which the recogniser does not read: a stem slashed, or two half notes under beams.

A slashed dotted quarter is three eighths; homr reads the dotted quarter alone, so it would be
held where it is to be struck again and again. A slash is a short thick stroke that stands out
on both sides of a stem: a note head or a flag stands out on one side, a beam goes on to the next
stem, and a staff or ledger line is thin. It is higher on the right, but under a beam it runs as
the beam does, down with one that falls.

Two half notes that beams join are struck by turns for as long as one of them says: read as two
half notes, they last twice as long as they should.
"""

from __future__ import annotations

import copy
import re
import xml.etree.ElementTree as ElementTree
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from math import inf
from typing import Any

from euterpes.omr_beams import Head, Stem, beamed, find_stem
from euterpes.omr_clefs import grey_picture

Place = tuple[float, float]

_NOTE = re.compile(r"note_(\d+)(\.*)")
"""A note in homr's words: ``note_16`` is a semiquaver, ``note_24`` one of a triplet."""
_HALF = re.compile(r"note_2\.*")
_BESIDE = 0.45
"""Where a slash is looked for, in staff spaces either side of its stem."""
_PAST = 1.2
"""How far from its stem nothing of a slash is left, in staff spaces."""
_BEAMED = 1.5
"""How far from its stem a beam still goes on, in staff spaces, and a note head no more."""
_STROKES = 4
_THINNEST = 0.36
"""The least thickness of a slash, in staff spaces: a coarse scan's staff lines reach 0.3."""
_THICKEST = 0.75
_THICKEST_UNDER_A_BEAM = 0.95
"""The most: under a beam a slash is drawn as thick as the beam, and worn type spreads."""

_AT_THE_END = 0.5
"""How near the end of its stem a beam begins, in staff spaces."""

_APART = 6
"""How far apart the stems of a beamed group stand at most, in staff spaces."""

Seen = Callable[[ElementTree.Element], list[tuple[ElementTree.Element, tuple[float, float]]]]
"""The notes of a score homr wrote, each with where on the picture it saw it."""


@dataclass(frozen=True, slots=True)
class Slashed:
    """A slashed stem.

    Attributes:
        x: The column it stands in.
        top: Its upper end.
        bottom: Its lower end.
        strokes: How many slashes cross it.
        beams: How many beams join it to its neighbours.
    """

    x: float
    top: float
    bottom: float
    strokes: int
    beams: int = 0


@dataclass(frozen=True, slots=True)
class Trembled:
    """A tremolo between two notes, or two chords.

    Attributes:
        first: homr's symbols of the note it begins with.
        second: Those of the other.
        strokes: How many beams join the two.
    """

    first: tuple[Any, ...]
    second: tuple[Any, ...]
    strokes: int


def find_slashed(page: Any, space: float) -> list[Slashed]:
    """The slashed stems of a page's picture, given as one or as its file."""
    import cv2

    grey = grey_picture(page)
    ink = cv2.threshold(grey, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    stems = _uprights(ink, 2 * space, space)
    short = _uprights(ink, space, space)
    found = []
    for x, top, bottom in stems:
        strokes, beams = _strokes(ink, x, (top, bottom), space)
        least = 1.8 * space if beams else space  # a slash run into its beam stands upright too
        if any(  # a second upright beside it: an accidental, whose bars look like slashes
            0.3 * space <= abs(other - x) <= space
            and begins < bottom
            and top < ends
            and ends - begins >= least
            for other, begins, ends in short
        ):
            continue
        if 0 < strokes <= _STROKES:
            found.append(Slashed(x, float(top), float(bottom), strokes, beams))
    return [each for each in found if not each.beams or _has_a_neighbour(each, found, space)]


def _has_a_neighbour(stem: Slashed, others: list[Slashed], space: float) -> bool:
    """Whether another stem close by is slashed under a beam too, as the notes of a group are.

    One alone is a worn double beam, its two run together beside a stem.
    """
    return any(
        other is not stem
        and other.beams
        and abs(other.x - stem.x) <= _APART * space
        and other.top < stem.bottom
        and stem.top < other.bottom
        for other in others
    )


def _uprights(ink: Any, least: float, space: float) -> list[tuple[float, int, int]]:
    """The thin upright strokes at least ``least`` long: each its column, top and bottom."""
    import cv2
    import numpy

    tall = numpy.ones((max(int(least), 2), 1), numpy.uint8)
    upright = cv2.morphologyEx(ink, cv2.MORPH_OPEN, tall)
    _count, _labels, stats, _centres = cv2.connectedComponentsWithStats(upright)
    return [
        (float(x + width / 2), int(y), int(y + height))
        for x, y, width, height, _area in stats[1:]
        if width <= 0.35 * space and height <= 9 * space  # no brace or line through staves
    ]


def _strokes(ink: Any, x: float, reach: tuple[int, int], space: float) -> tuple[int, int]:
    """How many slashes cross the stem at ``x``, and how many beams stand at an end of it."""
    columns = [round(x + side * space) for side in (-_PAST, -_BESIDE, _BESIDE, _PAST)]
    if columns[0] < 0 or columns[-1] >= ink.shape[1]:
        return 0, 0
    part = ink[reach[0] : reach[1]] > 0
    far_left, left, right, far_right = (ink[reach[0] : reach[1], column] > 0 for column in columns)
    sides = ((left, far_left), (right, far_right))
    beams = [
        beam if beam and _goes_past(part, x, side, beam, space) else None
        for side, beam in (
            (side, _beam(*pair, space)) for side, pair in zip((-1, 1), sides, strict=True)
        )
    ]
    least, thickest = (-0.7, _THICKEST_UNDER_A_BEAM) if any(beams) else (0.1, _THICKEST)
    slashes, more = [], [0]
    for (near, away), beam in zip(sides, beams, strict=True):
        if beam:
            near, away = _without(near, beam[0]), _without(away, beam[1])
        carries_on = _runs(away, space, inf)  # a second beam, or a note head
        runs = _runs(near, space, thickest)
        slashes.append([run for run in runs if not _overlaps(carries_on, run)])
        if beam:
            more.append(sum(_overlaps(carries_on, run) for run in runs if _close(run, beam[0])))
    count = sum(
        any(least * space <= (sum(run) - sum(other)) / 2 <= 0.7 * space for other in slashes[1])
        for run in slashes[0]
    )
    return count, 1 + max(more) if any(beams) else 0


def _beam(near: Any, away: Any, space: float) -> tuple[tuple[int, int], tuple[int, int]] | None:
    """The rows of the beam beside one end of a stem, close to it and farther off.

    It is what is thick there and carries on. A slash close under it runs into it on one of the
    two sides, or a second beam does: the thinner side tells how thick the beam alone is.
    """
    for top, bottom in _runs(near, space, inf):
        for start, end in _runs(away, space, inf):
            if not _overlaps([(start, end)], (top, bottom)):
                continue
            thick = min(end - start, bottom - top)
            if top <= _AT_THE_END * space:
                return (top, top + thick), (start, start + thick)
            if bottom >= len(near) - _AT_THE_END * space:
                return (bottom - thick, bottom), (end - thick, end)
    return None


def _goes_past(
    part: Any, x: float, side: int, beam: tuple[tuple[int, int], tuple[int, int]], space: float
) -> bool:
    """Whether a beam seen beside a stem goes on unbroken for longer than a note head does.

    In a chord of two notes a step apart a head stands on each side of the stem, one a little
    higher: the one would pass for a beam and the other for a slash.
    """
    near, away = (sum(rows) / 2 for rows in beam)
    slope = (away - near) / (_PAST - _BESIDE)
    for column in range(round(_BESIDE * space), round(_BEAMED * space) + 1):
        at = round(x + side * column)
        row = round(near + slope * (column / space - _BESIDE))
        if not (0 <= at < part.shape[1] and 0 <= row < part.shape[0] and part[row, at]):
            return False
    return True


def _close(run: tuple[int, int], beam: tuple[int, int]) -> bool:
    """Whether a stroke stands no farther from a beam than a second beam does: its own width."""
    thick = beam[1] - beam[0]
    return run[0] - beam[1] <= thick and beam[0] - run[1] <= thick


def _without(column: Any, rows: tuple[int, int]) -> Any:
    """A column of ink with some rows of it left blank."""
    left = column.copy()
    left[rows[0] : rows[1]] = False
    return left


def _overlaps(runs: list[tuple[int, int]], run: tuple[int, int]) -> bool:
    return any(top < run[1] and run[0] < bottom for top, bottom in runs)


def _runs(column: Any, space: float, thickest: float) -> list[tuple[int, int]]:
    """The stretches of ink down a column that are as thick as a slash, or up to ``thickest``."""
    runs, start = [], None
    for row, inked in enumerate([*column, False]):
        if inked and start is None:
            start = row
        elif not inked and start is not None:
            if _THINNEST * space <= row - start <= thickest * space:
                runs.append((start, row))
            start = None
    return runs


def without_slashes_as_beams(
    voice: Sequence[Any], slashed: Sequence[Slashed], space: float
) -> list[Any]:
    """The symbols homr read, each slashed note as long as its beams say.

    homr takes the slashes of a beamed note for more beams: a quaver slashed once is read as a
    semiquaver, and its bar is half as long.

    Args:
        voice: The symbols, each knowing where on the picture homr saw it.
        slashed: The slashed stems of that picture.
        space: Its staff space.
    """
    under_beams = [stem for stem in slashed if stem.beams]
    mended = [_as_beamed(symbol, under_beams, space) for symbol in voice]
    start = 0
    for end in range(1, len(voice) + 1):
        if end < len(voice) and _goes_on(voice[start], voice[end]):
            continue
        changed = [
            new
            for old, new in zip(voice[start:end], mended[start:end], strict=True)
            if new is not old
        ]
        if 2 * len(changed) > end - start:  # most of a run of even notes: the rest were not seen
            for index in range(start, end):
                if mended[index] is voice[index]:
                    mended[index] = _of_value(voice[index], changed[0].rhythm)
        start = end
    return mended


def beamed_halves(
    chords: Sequence[Sequence[Any]], white: Mapping[Place, Head], ink: Any, space: float
) -> list[Trembled]:
    """The tremolos between two half notes of a part: no beam joins white heads for anything else.

    Args:
        chords: The part's symbols, those that begin together in one list.
        white: The page's white heads, each by its middle, where a note that has it was seen.
        ink: The page's picture, True where it is inked.
        space: The staff space.
    """
    found = []
    before: dict[str, tuple[Sequence[Any], Stem | None]] = {}
    for chord in chords:
        staves: dict[str, list[Any]] = defaultdict(list)
        for symbol in chord:
            if symbol.rhythm.startswith(("note", "rest")):
                staves[symbol.position].append(symbol)
        for staff, notes in staves.items():
            stem = _stem_of_halves(notes, white, ink, space)
            first, begun = before.get(staff, ((), None))
            if stem and begun and first[0].rhythm == notes[0].rhythm:
                strokes = _beams_between(ink, begun, stem, space)
                if strokes and beamed(ink, begun, stem, space):
                    found.append(Trembled(tuple(first), tuple(notes), strokes))
                    stem = None  # the next begins another
            before[staff] = notes, stem
    return found


def _stem_of_halves(
    notes: Sequence[Any], white: Mapping[Place, Head], ink: Any, space: float
) -> Stem | None:
    """The stem of a half note or of a chord of them, None for what else is there."""
    if not all(_HALF.fullmatch(note.rhythm) and note.image_coordinates in white for note in notes):
        return None
    return find_stem(ink, white[notes[0].image_coordinates], space)


def _beams_between(ink: Any, first: Stem, second: Stem, space: float) -> int:
    """How many beams join two stems, midway between them."""
    tip = round((first.tip + second.tip) / 2)
    near, far = round(tip - space / 2), round(tip + 3 * space)
    if not first.up:
        near, far = round(tip - 3 * space), round(tip + space / 2)
    column = ink[max(near, 0) : max(far, 0), (first.x + second.x) // 2]
    return len(_runs(column, space, _THICKEST_UNDER_A_BEAM))


def half_as_long(voice: Sequence[Any], trembled: Sequence[Trembled]) -> list[Any]:
    """The symbols of a part, the two notes of a tremolo each half as long as it is drawn.

    Both are drawn as long as they last together.
    """
    halves = {id(note) for pair in trembled for note in (*pair.first, *pair.second)}
    return [
        _of_value(symbol, symbol.rhythm.replace("note_2", "note_4", 1))
        if id(symbol) in halves
        else symbol
        for symbol in voice
    ]


def write_trembled(score: ElementTree.Element, trembled: Sequence[Trembled], seen: Seen) -> None:
    """Write each tremolo between two notes, as MusicXML has it: one begins it, one ends it."""
    kinds = {
        _rounded(note.image_coordinates): (kind, pair.strokes)
        for pair in trembled
        for kind, notes in (("start", pair.first), ("stop", pair.second))
        for note in notes
    }
    for note, where in seen(score):
        if _rounded(where) in kinds:
            kind, strokes = kinds[_rounded(where)]
            _mark(note, strokes, kind)


def _rounded(place: Place) -> tuple[int, int]:
    """A place as homr writes it into the score: to the pixel."""
    return round(place[0]), round(place[1])


def _goes_on(first: Any, symbol: Any) -> bool:
    """Whether a symbol is one more of a run of notes of one value."""
    return bool(symbol.rhythm == first.rhythm and _NOTE.fullmatch(symbol.rhythm))


def _of_value(symbol: Any, rhythm: str) -> Any:
    changed = copy.copy(symbol)
    changed.rhythm = rhythm
    changed._duration = None  # homr keeps what it worked out from the rhythm
    return changed


def _as_beamed(symbol: Any, slashed: Sequence[Slashed], space: float) -> Any:
    written = _NOTE.fullmatch(symbol.rhythm)
    if written is None or symbol.image_coordinates is None:
        return symbol
    stem = _nearest(symbol.image_coordinates, slashed, space)
    plain = _NOTE.fullmatch(symbol.remove_tuplet().rhythm)
    if stem is None or plain is None:
        return symbol
    if int(plain[1]) != 2 ** (2 + stem.beams + stem.strokes):  # they were not counted as beams
        return symbol
    return _of_value(symbol, f"note_{int(written[1]) // 2**stem.strokes}{written[2]}")


def _nearest(
    where: tuple[float, float], slashed: Sequence[Slashed], space: float
) -> Slashed | None:
    """The slashed stem a note seen at ``where`` hangs on."""
    x, y = where
    near = [
        (abs(x - stem.x), at)
        for at, stem in enumerate(slashed)
        if abs(x - stem.x) <= space and stem.top - space <= y <= stem.bottom + space
    ]
    return slashed[min(near)[1]] if near else None


def write_tremolos(
    score: ElementTree.Element, slashed: list[Slashed], space: float, seen: Seen
) -> None:
    """Write each slashed stem as a one-note tremolo of the note or chord it belongs to."""
    notes = [(note, where) for note, where in seen(score) if note.find("pitch") is not None]
    groups = _chords(score)
    for stem in slashed:
        near = [
            (abs(x - stem.x), at)
            for at, (_note, (x, y)) in enumerate(notes)
            if abs(x - stem.x) <= space and stem.top - space <= y <= stem.bottom + space
        ]
        if near:
            for member in groups[id(notes[min(near)[1]][0])]:
                _mark(member, stem.strokes)


def without_half_tremolos(score: ElementTree.Element) -> None:
    """Take away each half of a two-note tremolo whose other half is not the next note.

    homr calls the notes it thinks tremble a beginning and an end by turns, however far apart
    they stand. A beginning alone would open a repeat that nothing closes.
    """
    groups = _chords(score)
    for measure in score.iter("measure"):
        begun: dict[tuple[str | None, str | None], list[ElementTree.Element]] = {}
        halves = []
        for note in measure.findall("note"):
            if note.find("chord") is not None or note.find("grace") is not None:
                continue
            chord = groups[id(note)]
            voice = (note.findtext("staff"), note.findtext("voice"))
            before = begun.pop(voice, None)
            kinds = {mark.get("type") for each in chord for mark in _tremolos(each)}
            if "stop" in kinds and before is not None:
                before = None
            elif "stop" in kinds:
                halves.append(chord)
            if before is not None:
                halves.append(before)
            if "start" in kinds:
                begun[voice] = chord
        for note in (note for chord in [*halves, *begun.values()] for note in chord):
            _unmark(note, ("start", "stop"))


def _tremolos(note: ElementTree.Element) -> list[ElementTree.Element]:
    return note.findall("notations/ornaments/tremolo")


def _unmark(note: ElementTree.Element, kinds: Sequence[str]) -> None:
    """Take the tremolos of some types off a note."""
    for ornaments in note.findall("notations/ornaments"):
        for mark in ornaments.findall("tremolo"):
            if mark.get("type") in kinds:
                ornaments.remove(mark)


def _chords(score: ElementTree.Element) -> dict[int, list[ElementTree.Element]]:
    """The notes written with each note: itself, and the others of its chord."""
    groups: dict[int, list[ElementTree.Element]] = {}
    for measure in score.iter("measure"):
        chord: list[ElementTree.Element] = []
        for note in measure.findall("note"):
            if note.find("chord") is None:
                chord = []
            chord.append(note)
            groups[id(note)] = chord
    return groups


def _mark(note: ElementTree.Element, strokes: int, kind: str = "single") -> None:
    """Give a note its strokes, in place of the two-note tremolo homr may have guessed."""
    if note.find("grace") is not None:  # an acciaccatura's one slash is no repeat
        return
    for ornaments in note.findall("notations/ornaments"):
        for guess in ornaments.findall("tremolo"):
            ornaments.remove(guess)
    notations = note.find("notations")
    if notations is None:
        notations = ElementTree.SubElement(note, "notations")
    ornaments = ElementTree.SubElement(notations, "ornaments")
    ElementTree.SubElement(ornaments, "tremolo", type=kind).text = str(strokes)
