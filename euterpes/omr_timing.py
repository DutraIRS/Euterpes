"""Bars written as their columns time them: each note when it begins, in the voice it is in.

homr's writer lets every note begin when a note before it ends, in the two voices a staff has at
most for it; one length misread moves all that comes after it, and a third voice has no place.
Where what times a PDF's bars (:mod:`euterpes.core.reading.timing`) makes the whole bar come out,
it has told when each chord begins, for how long it sounds and which voice it belongs to: so the
measure is written from that.
"""

from __future__ import annotations

import math
import xml.etree.ElementTree as ElementTree
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.importers.musicxml import TIMED
from euterpes.core.musicxml_names import NOTE_TYPES
from euterpes.core.reading.notes import Chord
from euterpes.core.reading.timing import Bar, is_whole_rest
from euterpes.omr_tremolo import Seen
from euterpes.omr_words import notations_of

Place = tuple[int, int]
"""Where a note was seen on the picture, to the pixel."""

VOICES = 4
"""How many voices of a staff have numbers of their own, as homr numbers them."""
_AFTER_TYPE = ("chord", "pitch", "rest", "unpitched", "duration", "tie", "voice", "type", "dot")
"""What stands before the ``time-modification`` of a note."""


@dataclass(frozen=True, slots=True)
class TimedChord:
    """The notes of a chord, or a rest: where they are, when they begin, how long they sound.

    ``seen`` is whether the chord is known to stand where the recogniser saw it.
    """

    places: tuple[Place, ...]
    onset: Fraction
    length: Fraction
    chord: Chord
    seen: bool = True


@dataclass(frozen=True, slots=True)
class TimedBar:
    """A bar whose voices fill it, each with the staff it is on."""

    voices: tuple[tuple[int, tuple[TimedChord, ...]], ...]


def as_timed(
    bar: Bar,
    places: Sequence[tuple[Place, ...]],
    first: int = 0,
    unseen: Collection[int] = frozenset(),
) -> TimedBar:
    """The voices of a bar with when each of their chords begins.

    Args:
        bar: The bar as its columns time it.
        places: Where the notes of each of its chords are, by the chord's number.
        first: The number of the bar's first staff in its line of music.
        unseen: The chords that are not known to stand where they were seen, by number.
    """
    voices = []
    for staff, lanes in enumerate(bar.staves, first):
        for lane in lanes:
            now, own = Fraction(0), []
            for gaps, (number, chord) in zip(lane.gaps, lane.entries, strict=False):
                now += sum((gap.length for gap in gaps), Fraction(0))
                length = bar.length if is_whole_rest(chord) else chord.length
                own.append(TimedChord(places[number], now, length, chord, number not in unseen))
                now += length
            voices.append((staff, tuple(own)))
    return TimedBar(tuple(voices))


def write_timed(score: ElementTree.Element, bars: Iterable[TimedBar], seen: Seen) -> None:
    """Write each measure whose notes are those of a timed bar as that bar is timed."""
    of: dict[Place, list[TimedBar]] = defaultdict(list)
    for bar in bars:
        for _staff, voice in bar.voices:
            for chord in voice:
                for place in chord.places:
                    of[place].append(bar)
    where = {id(note): (round(x), round(y)) for note, (x, y) in seen(score)}
    for part in score.findall("part"):
        planned = []
        for measure in part.findall("measure"):
            own = _notes_of(measure, where, of)
            if own is not None:
                planned.append((measure, own))
        divisions = _in_whole_divisions(part, [voices for _measure, voices in planned])
        for measure, voices in planned:
            _rewrite(measure, voices, divisions)
            measure.set(TIMED, "yes")


_Voices = list[tuple[int, list[tuple[TimedChord, list[ElementTree.Element]]]]]
"""The voices of a measure: the staff of each, and its chords with their notes."""


def _notes_of(
    measure: ElementTree.Element, where: dict[int, Place], of: dict[Place, list[TimedBar]]
) -> _Voices | None:
    """The notes of each chord of the timed bar a measure is; None where it is none.

    Every note of the measure has to be the bar's, and all that the bar has on its staves there.
    """
    notes: dict[tuple[Place, bool], list[ElementTree.Element]] = defaultdict(list)
    for note in measure.findall("note"):
        if note.find("grace") is None:
            if id(note) not in where:
                return None
            notes[where[id(note)], note.find("rest") is not None].append(note)
    shared = Counter(id(bar) for place, _rest in notes for bar in of.get(place, ()))
    if not shared:
        return None
    [(most, _count)] = shared.most_common(1)
    bar = next(bar for place, _rest in notes for bar in of.get(place, ()) if id(bar) == most)
    voices: _Voices = []
    for staff, voice in bar.voices:
        own = []
        for chord in voice:
            keys = [(place, chord.chord.rest is not None) for place in chord.places]
            found = [notes[key].pop(0) for key in keys if notes.get(key)]
            if len(found) not in (0, len(chord.places)):
                return None
            own.append((chord, found))
        if any(found for _chord, found in own):  # not of another part's staff
            if not all(found for _chord, found in own):
                return None
            voices.append((staff, own))
    return None if any(notes.values()) else voices


def _in_whole_divisions(part: ElementTree.Element, measures: Sequence[_Voices]) -> int:
    """Make the part's divisions of a quarter fine enough for some measures; how many it has."""
    told = part.find("measure/attributes/divisions")
    if told is None or not measures:
        return 0
    divisions = int(told.text or 1)
    need = {
        (4 * time).denominator
        for voices in measures
        for _staff, voice in voices
        for chord, _notes in voice
        for time in (chord.onset, chord.length)
    }
    times = math.lcm(divisions, *need) // divisions
    if times > 1:
        for element in part.iter():
            if element.tag in ("divisions", "duration") and element.text:
                element.text = str(int(element.text) * times)
    return divisions * times


def _rewrite(measure: ElementTree.Element, voices: _Voices, divisions: int) -> None:
    """Write a measure's notes voice by voice, all else before the note it stood before."""
    before: dict[int, list[ElementTree.Element]] = {}
    waiting: list[ElementTree.Element] = []
    for child in list(measure):
        measure.remove(child)
        if child.tag == "note" and child.find("grace") is None:
            before[id(child)], waiting = waiting, []
        elif child.tag not in ("backup", "forward"):
            waiting.append(child)
    first = next(iter(before.values()), [])
    opening = [child for child in first if child.tag != "note"]
    first[:] = [child for child in first if child.tag == "note"]
    measure.extend(opening)
    lowest = min(staff for staff, _voice in voices)
    counted: dict[int, int] = defaultdict(int)
    now = Fraction(0)
    for staff, voice in voices:
        counted[staff] += 1
        number = (staff - lowest) * VOICES + min(counted[staff], VOICES)
        for chord, notes in voice:
            _move(measure, chord.onset - now, divisions)
            for note in notes:
                measure.extend(before[id(note)])
            for at, note in enumerate(notes):
                _write(note, chord, number, divisions, first=at == 0)
                measure.append(note)
            now = chord.onset + chord.length
    measure.extend(waiting)


def _move(measure: ElementTree.Element, by: Fraction, divisions: int) -> None:
    """Go on, or back, in the time of a measure."""
    if by:
        moved = ElementTree.SubElement(measure, "forward" if by > 0 else "backup")
        ElementTree.SubElement(moved, "duration").text = str(abs(by) * 4 * divisions)


def _write(
    note: ElementTree.Element, timed: TimedChord, voice: int, divisions: int, *, first: bool
) -> None:
    """Give a note its length, its voice, its stem and its tuplet as they are timed."""
    chord = timed.chord
    _without(note, "chord", "type", "dot", "stem", "time-modification")
    for notations in note.findall("notations"):
        _without(notations, "tuplet")
    if not first:
        note.insert(0, ElementTree.Element("chord"))
    _said(note, "duration").text = str(timed.length * 4 * divisions)
    _said(note, "voice").text = str(voice)
    _said(note, "type").text = NOTE_TYPES[chord.value]
    at = 1 + max(at for at, child in enumerate(note) if child.tag in _AFTER_TYPE)
    more = [ElementTree.Element("dot") for _ in range(chord.dots)]
    if chord.ratio is not None:
        more.append(ElementTree.Element("time-modification"))
        for name, number in zip(("actual-notes", "normal-notes"), chord.ratio, strict=True):
            ElementTree.SubElement(more[-1], name).text = str(number)
    if chord.stem:
        more.append(ElementTree.Element("stem"))
        more[-1].text = "up" if chord.stem > 0 else "down"
    note[at:at] = more
    for kind, is_so in (("start", chord.opens), ("stop", chord.closes)):
        if is_so and first:
            ElementTree.SubElement(notations_of(note), "tuplet", type=kind)


def _without(element: ElementTree.Element, *names: str) -> None:
    """Take the children of some names off an element."""
    for child in list(element):
        if child.tag in names:
            element.remove(child)


def _said(note: ElementTree.Element, name: str) -> ElementTree.Element:
    """A note's child of a name, made if it has none."""
    found = note.find(name)
    return ElementTree.SubElement(note, name) if found is None else found
