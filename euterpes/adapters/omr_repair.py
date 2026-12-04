"""Putting back the notes Audiveris saw and left out of the MusicXML it wrote.

Audiveris marks a measure *abnormal* when its notes do not fill the time signature, and then
writes only as many of them as fit: the rest are dropped from the MusicXML, though they stay in
the sheet's own file (the ``.omr`` book). The common case is music in triplets with the sign
written on the first bar only, as in the nine eighths of every bar of *Jesu, Joy of Man's
Desiring* in 3/4: the first six are written and the last three lost.

:func:`repaired` reads the ``.omr`` sheets and, in each such measure, adds the notes that were
left out (their pitch from the head's place on the staff, their value from its stem and beams)
when the whole bar then fits: either it adds up to the time signature, or it is one value
throughout and adds up to half as much again, so that it is triplets. A bar it is not sure of it
leaves as Audiveris wrote it.
"""

from __future__ import annotations

import io
import logging
import re
import zipfile
from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import pairwise
from xml.etree import ElementTree

log = logging.getLogger(__name__)

STEPS = "CDEFGAB"
SHARPS_ORDER = "FCGDAEB"
"""The letters in the order sharps are added to a key signature; flats come in the reverse."""

_CLEF_MIDDLE = {("G", 2): 34, ("F", 4): 22, ("C", 3): 28, ("C", 4): 26, ("G", 1): 32, ("F", 3): 24}
"""The diatonic number (octave * 7 + step, C = 0) of the middle line of each clef."""

_REST_TYPES = {
    "WHOLE_REST": "whole",
    "HALF_REST": "half",
    "QUARTER_REST": "quarter",
    "EIGHTH_REST": "eighth",
    "ONE_16TH_REST": "16th",
    "ONE_32ND_REST": "32nd",
}
_BEAM_TYPES = {0: "quarter", 1: "eighth", 2: "16th", 3: "32nd", 4: "64th"}
_LENGTHS = {
    "whole": Fraction(1),
    "half": Fraction(1, 2),
    "quarter": Fraction(1, 4),
    "eighth": Fraction(1, 8),
    "16th": Fraction(1, 16),
    "32nd": Fraction(1, 32),
    "64th": Fraction(1, 64),
}
_ALTERS = {"SHARP": 1, "FLAT": -1, "NATURAL": 0, "DOUBLE_SHARP": 2, "DOUBLE_FLAT": -2}
_SAME_PLACE = 6
"""Chords closer than this many pixels sideways count as one place: not a single line to read."""


@dataclass(slots=True)
class _Chord:
    """A chord or rest of the sheet: where it is, and what it is."""

    x: int
    rest: bool
    pitch: int = 0
    type: str = "quarter"
    dots: int = 0
    alter: int | None = None


@dataclass(frozen=True, slots=True)
class _Context:
    """What is in force at a measure of a part."""

    fifths: int
    clefs: dict[int, tuple[str, int, int]]
    bar: Fraction
    divisions: int


def repaired(musicxml: bytes, book: bytes) -> bytes | None:
    """The MusicXML with the notes Audiveris dropped put back, or None when nothing changed.

    Args:
        musicxml: The uncompressed MusicXML Audiveris wrote.
        book: The ``.omr`` book (a zip) it wrote beside it.
    """
    try:
        root = ElementTree.fromstring(musicxml)
        sheets = _sheets(book)
    except (ElementTree.ParseError, zipfile.BadZipFile, OSError):
        return None
    parts = root.findall("part")
    changed = False
    first_number = 0
    for part in parts:
        changed |= _dropped_opening_grace(part)
    for sheet in sheets:
        for system in sheet.iter("system"):
            for index, part in enumerate(system.findall("part")):
                if index < len(parts):
                    changed |= _repair_part(system, part, parts[index], first_number)
        page = sheet.find("page")
        first_number += int(page.get("measure-count", "0")) if page is not None else 0
    if not changed:
        return None
    written: bytes = ElementTree.tostring(root, encoding="utf-8", xml_declaration=True)
    return written


def repaired_archive(archive: bytes, book: bytes) -> bytes | None:
    """A compressed MusicXML file (``.mxl``) with its dropped notes put back, or None."""
    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            container = zipped.read("META-INF/container.xml").decode("utf-8")
            match = re.search(r'full-path="([^"]+)"', container)
            if match is None:
                return None
            main = match.group(1)
            data = repaired(zipped.read(main), book)
            if data is None:
                return None
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as written:
                for name in zipped.namelist():
                    written.writestr(name, data if name == main else zipped.read(name))
            return out.getvalue()
    except (zipfile.BadZipFile, KeyError, UnicodeDecodeError):
        return None


def _sheets(book: bytes) -> list[ElementTree.Element]:
    with zipfile.ZipFile(io.BytesIO(book)) as zipped:
        found = [
            (int(match.group(1)), name)
            for name in zipped.namelist()
            if (match := re.fullmatch(r"sheet#(\d+)/sheet#\d+\.xml", name))
        ]
        return [ElementTree.fromstring(zipped.read(name)) for _number, name in sorted(found)]


class _System:
    """The inters of a system that the repair reads, by id, and how they are joined."""

    def __init__(self, system: ElementTree.Element) -> None:
        self.inters: dict[str, ElementTree.Element] = {}
        inters = system.find("sig/inters")
        for element in inters if inters is not None else ():
            if element.get("id"):
                self.inters[element.get("id", "")] = element
        self._links: dict[str, list[tuple[str, str]]] = {}
        relations = system.find("sig/relations")
        for relation in relations if relations is not None else ():
            kind = next(iter(relation), None)
            if kind is not None:
                source, target = relation.get("source", ""), relation.get("target", "")
                self._links.setdefault(source, []).append((target, kind.tag))
                self._links.setdefault(target, []).append((source, kind.tag))

    def linked(self, identifier: str, kind: str, tag: str | None = None) -> list[str]:
        """The ids joined to one by a relation of this kind, of this kind of inter if given."""
        return [
            other
            for other, how in self._links.get(identifier, [])
            if how == kind and (tag is None or self._tag(other) == tag)
        ]

    def _tag(self, identifier: str) -> str:
        element = self.inters.get(identifier)
        return element.tag if element is not None else ""

    def _x(self, identifier: str) -> int:
        bounds = self.inters[identifier].find("bounds")
        if bounds is None:
            return 0
        return int(bounds.get("x", "0")) + int(bounds.get("w", "0")) // 2

    def chord(self, identifier: str) -> _Chord | None:
        """A head chord or rest chord as a :class:`_Chord`, or None if it cannot be read."""
        element = self.inters.get(identifier)
        if element is None:
            return None
        if element.tag == "rest-chord":
            rests = self.linked(identifier, "containment", "rest")
            shape = self.inters[rests[0]].get("shape", "") if rests else ""
            return (
                _Chord(self._x(identifier), True, type=_REST_TYPES[shape])
                if shape in _REST_TYPES
                else None
            )
        heads = self.linked(identifier, "containment", "head")
        if not heads:
            return None
        head = self.inters[heads[0]]
        shape = head.get("shape", "")
        stems = self.linked(identifier, "chord-stem")
        beams = len(self.linked(stems[0], "beam-stem")) if stems else 0
        if shape == "WHOLE_NOTE":
            kind = "whole"
        elif shape == "NOTEHEAD_VOID":
            kind = "half"
        elif shape == "NOTEHEAD_BLACK" and beams in _BEAM_TYPES:
            kind = _BEAM_TYPES[beams]
        else:
            return None
        shapes = (self.inters[a].get("shape", "") for a in self.linked(heads[0], "alter-head"))
        alters = [_ALTERS[shape] for shape in shapes if shape in _ALTERS]
        return _Chord(
            self._x(identifier),
            False,
            pitch=round(float(head.get("pitch", "0"))),
            type=kind,
            dots=len(self.linked(heads[0], "augmentation")),
            alter=alters[0] if alters else None,
        )


def _dropped_opening_grace(part: ElementTree.Element) -> bool:
    """Take out a grace chord the engine read for the key signature it missed.

    Audiveris now and then fails to see a first system's key signature, and reads its
    accidentals as a chord of grace notes before the first real note: the same part
    declaring a key later, with none at the opening, marks the chord as that failure.
    A piece with a real ornament at its head writes its key like any other bar.

    Returns whether the part was changed.
    """
    measures = part.findall("measure")
    if not measures:
        return False
    first, notes = measures[0], measures[0].findall("note")
    if not notes or notes[0].find("grace") is None:
        return False
    if first.find("attributes/key/fifths") is not None:
        return False
    if not any(each.find("attributes/key/fifths") is not None for each in measures[1:]):
        return False
    for note in notes:
        if note is not notes[0] and note.find("chord") is None:
            break
        first.remove(note)
    return True


def _repair_part(
    system: ElementTree.Element,
    sheet_part: ElementTree.Element,
    part: ElementTree.Element,
    first_number: int,
) -> bool:
    inters = _System(system)
    by_number = {measure.get("number", ""): measure for measure in part.findall("measure")}
    first_staff = min((int(s.get("id", "1")) for s in sheet_part.findall("staff")), default=1)
    changed = False
    for measure in sheet_part.findall("measure"):
        # An abnormal measure keeps its number with a letter at the end, such as "4C".
        numbered = re.fullmatch(r"(\d+)[^\d]*", measure.get("id", ""))
        written = by_number.get(str(first_number + int(numbered.group(1)))) if numbered else None
        if measure.get("abnormal") != "true" or written is None:
            continue
        chords = [
            (int(inters.inters[cid].get("staff", "1")), cid)
            for tag in ("head-chords", "rest-chords")
            for cid in (measure.findtext(tag) or "").split()
            if cid in inters.inters
        ]
        for staff in sorted({staff for staff, _cid in chords}):
            ids = [cid for owner, cid in chords if owner == staff]
            read = [chord for cid in ids if (chord := inters.chord(cid)) is not None]
            if len(read) == len(ids):
                changed |= _repair_staff(part, written, staff - first_staff + 1, read)
    return changed


def _context(part: ElementTree.Element, measure: ElementTree.Element) -> _Context:
    """The key, clefs, bar length and divisions in force at a measure of a part."""
    fifths, clefs, bar, divisions = 0, {}, Fraction(1), 0
    for each in part.findall("measure"):
        for attributes in each.findall("attributes"):
            divisions = int(attributes.findtext("divisions") or divisions)
            if (found := attributes.findtext("key/fifths")) is not None:
                fifths = int(found)
            if (beats := attributes.findtext("time/beats")) is not None:
                unit = int(attributes.findtext("time/beat-type") or "4")
                bar = Fraction(sum(int(b) for b in beats.split("+") if b.isdigit()), unit)
            for clef in attributes.findall("clef"):
                clefs[int(clef.get("number", "1"))] = (
                    clef.findtext("sign") or "G",
                    int(clef.findtext("line") or "2"),
                    int(clef.findtext("clef-octave-change") or "0"),
                )
        if each is measure:
            break
    return _Context(fifths, clefs, bar, divisions)


def _key_alter(step: int, fifths: int) -> int:
    letter = STEPS[step]
    if fifths > 0:
        return 1 if letter in SHARPS_ORDER[:fifths] else 0
    return -1 if fifths < 0 and letter in SHARPS_ORDER[::-1][:-fifths] else 0


def _diatonic(note: ElementTree.Element) -> int | None:
    step, octave = note.findtext("pitch/step"), note.findtext("pitch/octave")
    if step is None or octave is None or step not in STEPS:
        return None
    return int(octave) * 7 + STEPS.index(step)


def _repair_staff(
    part: ElementTree.Element, measure: ElementTree.Element, staff: int, chords: list[_Chord]
) -> bool:
    """Put back the notes of one staff that Audiveris left out, and set the bar's values.

    The values are the sheet's. Returns whether the measure was changed.
    """
    number = measure.get("number")
    chords = sorted(chords, key=lambda chord: chord.x)
    if any(b.x - a.x < _SAME_PLACE for a, b in pairwise(chords)):
        log.debug("measure %s: chords in one place", number)
        return False  # chords of several voices at once: not one line to read
    notes = [
        note
        for note in measure.findall("note")
        if int(note.findtext("staff") or "1") == staff
        and note.find("chord") is None
        and note.find("grace") is None
    ]
    if not notes or len(notes) > len(chords) or len({n.findtext("voice") for n in notes}) > 1:
        log.debug("measure %s: %s notes, %s chords", number, len(notes), len(chords))
        return False
    if any(note.find("time-modification") is not None for note in notes):
        return False  # tuplets that were written on the page: Audiveris read them
    context = _context(part, measure)
    sign, line, shift = context.clefs.get(staff, context.clefs.get(1, ("G", 2, 0)))
    middle = _CLEF_MIDDLE.get((sign, line))
    if middle is None or not context.divisions:
        return False
    middle += 7 * shift
    altered = _matched(notes, chords, middle)
    if altered is None:
        log.debug("measure %s: the notes are not where the sheet has them", number)
        return False
    added = [
        _new_note(notes[-1], chord, middle, context, altered) for chord in chords[len(notes) :]
    ]
    plan = _values(chords, context)
    if plan is None:
        log.debug("measure %s: the bar is not filled", number)
        return False
    whole = [*notes, *added]
    set_values = [
        _set_value(note, chord, run, context) for note, chord, run in zip(whole, *plan, strict=True)
    ]
    changed = bool(added) or any(set_values)
    if added:
        at = list(measure).index(notes[-1]) + 1
        for offset, note in enumerate(added):
            measure.insert(at + offset, note)
    _mark_triplets(whole, plan[1])
    return changed or any(plan[1])


def _matched(
    notes: list[ElementTree.Element], chords: list[_Chord], middle: int
) -> dict[tuple[int, int], int] | None:
    """The accidentals the written notes carry, if each is where the sheet puts its chord."""
    altered: dict[tuple[int, int], int] = {}
    for note, chord in zip(notes, chords, strict=False):
        if chord.rest != (note.find("rest") is not None):
            return None
        if not chord.rest:
            place = _diatonic(note)
            if place is None or place != middle - chord.pitch:
                return None
            octave, step = divmod(place, 7)
            altered[(step, octave)] = int(note.findtext("pitch/alter") or 0)
    return altered


def _new_note(
    template: ElementTree.Element,
    chord: _Chord,
    middle: int,
    context: _Context,
    altered: dict[tuple[int, int], int],
) -> ElementTree.Element:
    note = ElementTree.Element("note")
    if chord.rest:
        ElementTree.SubElement(note, "rest")
    else:
        octave, step = divmod(middle - chord.pitch, 7)
        if chord.alter is not None:
            altered[(step, octave)] = chord.alter
        alter = altered.get((step, octave), _key_alter(step, context.fifths))
        pitch = ElementTree.SubElement(note, "pitch")
        ElementTree.SubElement(pitch, "step").text = STEPS[step]
        if alter:
            ElementTree.SubElement(pitch, "alter").text = str(alter)
        ElementTree.SubElement(pitch, "octave").text = str(octave)
    ElementTree.SubElement(note, "duration").text = "0"
    if (found := template.findtext("voice")) is not None:
        ElementTree.SubElement(note, "voice").text = found
    ElementTree.SubElement(note, "type").text = chord.type
    if (found := template.findtext("staff")) is not None:
        ElementTree.SubElement(note, "staff").text = found
    return note


def _written_length(kind: str, dots: int) -> Fraction:
    return _LENGTHS[kind] * (2 - Fraction(1, 2**dots))


def _values(chords: list[_Chord], context: _Context) -> tuple[list[_Chord], list[bool]] | None:
    """The sheet's values for a bar, and which of them are in triplets, so that it is full.

    The values are taken as read when some choice of triplets fills the bar. When none does, a
    bar of one value throughout is taken to be all of that value (the most common) with its stray
    dots dropped, as a bar of unmarked triplets is.
    """
    runs = _triplet_runs([_written_length(c.type, c.dots) for c in chords], context.bar)
    if runs is not None:
        return chords, runs
    common = Counter(c.type for c in chords).most_common(1)[0][0]
    level = [replace(c, type=common, dots=0) for c in chords]
    runs = _triplet_runs([_LENGTHS[common]] * len(chords), context.bar)
    return (level, runs) if runs is not None else None


def _triplet_runs(lengths: list[Fraction], bar: Fraction) -> list[bool] | None:
    """Which notes are in triplets (runs of three of one length), if exactly one way fills the bar.

    Returns None when no way does or when two do, which would be a guess.
    """
    found: list[list[bool]] = []

    def walk(at: int, left: Fraction, marks: list[bool]) -> None:
        if len(found) > 1 or left < 0:
            return
        if at == len(lengths):
            if left == 0:
                found.append(marks)
            return
        walk(at + 1, left - lengths[at], [*marks, False])
        run = lengths[at : at + 3]
        if len(run) == 3 and len(set(run)) == 1 and run[0] < Fraction(1, 2):
            walk(at + 3, left - run[0] * 2, [*marks, True, True, True])

    walk(0, bar, [])
    return found[0] if len(found) == 1 else None


def _set_value(note: ElementTree.Element, chord: _Chord, triplet: bool, context: _Context) -> bool:
    """Give a written note the sheet's value and its duration. Returns whether it changed."""
    length = _written_length(chord.type, chord.dots) * (Fraction(2, 3) if triplet else 1)
    duration = length * 4 * context.divisions
    if duration.denominator != 1:
        return False
    before = (note.findtext("type"), len(note.findall("dot")), note.findtext("duration"))
    for dot in note.findall("dot"):
        note.remove(dot)
    kind = note.find("type")
    if kind is None:
        kind = ElementTree.SubElement(note, "type")
    kind.text = chord.type
    where = list(note).index(kind)
    for offset in range(chord.dots):
        note.insert(where + 1 + offset, ElementTree.Element("dot"))
    duration_tag = note.find("duration")
    if duration_tag is None:
        duration_tag = ElementTree.Element("duration")
        note.insert(0, duration_tag)
    duration_tag.text = str(duration)
    return before != (chord.type, chord.dots, str(duration))


def _mark_triplets(notes: list[ElementTree.Element], triplet: list[bool]) -> None:
    """Mark the notes in triplets: three take the time of two, each run opened and closed."""
    for index, (note, inside) in enumerate(zip(notes, triplet, strict=True)):
        if not inside:
            continue
        modification = ElementTree.Element("time-modification")
        ElementTree.SubElement(modification, "actual-notes").text = "3"
        ElementTree.SubElement(modification, "normal-notes").text = "2"
        children = list(note)
        after = [
            i for i, child in enumerate(children) if child.tag in ("type", "dot", "accidental")
        ]
        note.insert(max(after) + 1 if after else len(children), modification)
        position = _run_position(triplet, index)
        if position in (0, 2):
            notations = note.find("notations")
            if notations is None:
                notations = ElementTree.SubElement(note, "notations")
            ElementTree.SubElement(
                notations, "tuplet", {"type": "start" if position == 0 else "stop"}
            )


def _run_position(triplet: list[bool], index: int) -> int:
    """Where a note is in its run of triplet notes: 0, 1 or 2 (runs are of three)."""
    start = index
    while start > 0 and triplet[start - 1]:
        start -= 1
    return (index - start) % 3
