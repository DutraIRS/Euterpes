"""Reading MusicXML (``.musicxml``, ``.xml`` and compressed ``.mxl``) into a score model.

MusicXML is what notation programs and recognition engines exchange. The importer reads the
partwise form: parts and their staves, voices, chords, rests, ties, tuplets, grace notes, keys,
clefs, time signatures, tempo, dynamics, hairpins, articulations, slurs, lyrics, words at
notes, the sustain pedal, bar lines, the names of the parts and the title, subtitle, composer,
poet and arranger. Layout is left out. Files are untrusted: sizes are limited and entities
are never resolved.
"""

from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass, field, replace
from fractions import Fraction
from xml.etree import ElementTree

from euterpes.core.bars import build_bars
from euterpes.core.duration import Duration
from euterpes.core.model import (
    DEFAULT_TIME,
    Barline,
    Clef,
    ClefChange,
    Event,
    EventKind,
    GroupKind,
    KeyChange,
    Note,
    Score,
    Section,
    Staff,
    StaffGroup,
    Syllable,
    TempoMark,
    TextMark,
    TimeChange,
    TimeSignature,
    Tuplet,
    Voice,
)
from euterpes.core.pitch import C_MAJOR, Key, Pitch

LARGEST_FILE = 50_000_000
"""The largest MusicXML text the importer reads, in bytes."""

_TYPES = {
    "maxima": -3,
    "long": -2,
    "breve": -1,
    "whole": 0,
    "half": 1,
    "quarter": 2,
    "eighth": 3,
    "16th": 4,
    "32nd": 5,
    "64th": 6,
    "128th": 7,
}
_CLEFS = {("G", 2): Clef.TREBLE, ("F", 4): Clef.BASS, ("C", 3): Clef.ALTO, ("C", 4): Clef.TENOR}
_STEPS = "CDEFGAB"
_ARTICULATIONS = {
    "staccato": "staccato",
    "staccatissimo": "staccatissimo",
    "accent": "accent",
    "tenuto": "tenuto",
    "strong-accent": "marcato",
    "detached-legato": "portato",
}
_DYNAMICS = frozenset({"ppp", "pp", "p", "mp", "mf", "f", "ff", "fff", "sf", "sfz", "fp"})

TEMPO_SYSTEMS = frozenset({"only-top", "also-top"})
"""A direction marked for the top of the system: a tempo, whose words are the tempo's."""
_BAR_STYLES = {
    "light-light": Barline.DOUBLE,
    "light-heavy": Barline.FINAL,
    "none": Barline.INVISIBLE,
}


class MusicXmlError(ValueError):
    """The file is not MusicXML the importer can read."""


def read_musicxml(data: bytes) -> Score:
    """Read a MusicXML file, plain or compressed, into a score model.

    Raises:
        MusicXmlError: If it is not readable partwise MusicXML.
    """
    root = _root(data)
    if root.tag == "score-timewise":
        raise MusicXmlError("timewise MusicXML is not supported; save it as partwise")
    if root.tag != "score-partwise":
        raise MusicXmlError("this is not a MusicXML score")
    reader = _Reader(_part_names(root))
    for part in root.findall("part"):
        reader.read_part(part)
    return reader.score(_header(root))


def _root(data: bytes) -> ElementTree.Element:
    """The root element, unzipping a compressed file first."""
    if data[:2] == b"PK":
        data = _unzip(data)
    if len(data) > LARGEST_FILE:
        raise MusicXmlError("the file is too large")
    try:
        return ElementTree.fromstring(data)
    except ElementTree.ParseError as error:
        raise MusicXmlError(f"not well-formed XML: {error}") from error


def _unzip(data: bytes) -> bytes:
    """The score inside a compressed MusicXML file, as its container names it."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
        name = _rootfile(archive)
        info = archive.getinfo(name)
        if info.file_size > LARGEST_FILE:
            raise MusicXmlError("the compressed score is too large")
        return archive.read(info)
    except (zipfile.BadZipFile, KeyError) as error:
        raise MusicXmlError(f"not a compressed MusicXML file: {error}") from error


def _rootfile(archive: zipfile.ZipFile) -> str:
    try:
        container = ElementTree.fromstring(archive.read("META-INF/container.xml"))
        found = container.find(".//rootfile")
        if found is not None and found.get("full-path"):
            return str(found.get("full-path"))
    except KeyError:
        pass
    names = [
        name
        for name in archive.namelist()
        if name.endswith((".xml", ".musicxml")) and not name.startswith("META-INF")
    ]
    if not names:
        raise MusicXmlError("the compressed file holds no score")
    return names[0]


_CREATOR_FIELDS = {
    "composer": "composer",
    "lyricist": "poet",
    "poet": "poet",
    "arranger": "arranger",
}
_FIELD_NAME = re.compile(r"[A-Za-z][A-Za-z0-9-]*")
"""A header field name LilyPond can take back."""
_NUMBERED = re.compile(r"(Part|P)\s*\d+", re.IGNORECASE)


def _header(root: ElementTree.Element) -> tuple[tuple[str, str], ...]:
    found = {"title": root.findtext("work/work-title") or root.findtext("movement-title") or ""}
    for credit in root.findall("credit"):
        if credit.findtext("credit-type") == "subtitle":
            found.setdefault("subtitle", credit.findtext("credit-words") or "")
    for creator in root.findall("identification/creator"):
        field_name = _CREATOR_FIELDS.get(creator.get("type", ""))
        if field_name:
            found.setdefault(field_name, creator.text or "")
    rights = root.findtext("identification/rights")
    if rights:
        found["copyright"] = rights
    for entry in root.findall("identification/miscellaneous/miscellaneous-field"):
        name = entry.get("name", "")
        if name and _FIELD_NAME.fullmatch(name):
            found.setdefault(name, entry.text or "")
    first = ("title", "subtitle", "composer", "poet", "arranger")
    order = [*first, *(name for name in found if name not in first)]
    return tuple((name, found[name].strip()) for name in order if found.get(name, "").strip())


def _part_names(root: ElementTree.Element) -> dict[str, tuple[str, bool]]:
    """Each part's name by its id, and whether it is printed beside the staff.

    Names that only number the parts (``Part 2``, ``P2``) are left out.
    """
    names = {}
    for entry in root.findall("part-list/score-part"):
        element = entry.find("part-name")
        if element is None:
            continue
        text = (element.text or "").strip()
        if text and not _NUMBERED.fullmatch(text):
            names[entry.get("id", "")] = (text, element.get("print-object") != "no")
    return names


def _marks_of_direction(element: ElementTree.Element, staff: int, state: _PartState) -> None:
    """Hairpins and the sustain pedal, waiting for the next note of their staff."""
    for wedge in element.findall("direction-type/wedge"):
        kind = wedge.get("type")
        if kind == "stop":
            state.pending_hairpin_end.add(staff)
        elif kind in ("crescendo", "diminuendo"):
            state.pending_hairpin[staff] = "cresc" if kind == "crescendo" else "dim"
    for pedal in element.findall("direction-type/pedal"):
        steps = {"start": ["down"], "stop": ["up"], "change": ["up", "down"]}
        state.pending_pedal.setdefault(staff, []).extend(steps.get(pedal.get("type") or "", []))


def _pending_marks(staff: int, state: _PartState) -> tuple[str, bool, tuple[str, ...]]:
    """The hairpin start, hairpin end and pedal steps waiting for a staff's next note, taken."""
    ended = staff in state.pending_hairpin_end
    state.pending_hairpin_end.discard(staff)
    return state.pending_hairpin.pop(staff, ""), ended, tuple(state.pending_pedal.pop(staff, ()))


def _lyrics(element: ElementTree.Element) -> tuple[Syllable, ...]:
    """The syllables sung on a note, one per verse."""
    found = []
    for lyric in element.findall("lyric"):
        text = "".join(part.text or "" for part in lyric.findall("text"))
        if not text:
            continue
        number = lyric.get("number", "1")
        verse = int(number) - 1 if number.isdigit() and int(number) > 0 else 0
        place = lyric.findtext("syllabic") or "single"
        extender = lyric.find("extend") is not None
        found.append(Syllable(text, verse, place in ("begin", "middle"), extender))
    return tuple(found)


@dataclass
class _PartState:
    """What carries over from measure to measure within a part."""

    divisions: int = 1
    staves: int = 1
    tuplets: list[int] = field(default_factory=list)
    """The ids of the tuplets currently open, innermost last."""
    pending_dynamic: dict[int, str] = field(default_factory=dict)
    pending_texts: dict[int, list[TextMark]] = field(default_factory=dict)
    """Words met in directions, waiting for the next note of their staff."""
    pending_hairpin: dict[int, str] = field(default_factory=dict)
    pending_hairpin_end: set[int] = field(default_factory=set)
    pending_pedal: dict[int, list[str]] = field(default_factory=dict)


class _Reader:
    """Reads every part into events per staff and voice, and the global changes."""

    def __init__(self, part_names: dict[str, tuple[str, bool]] | None = None) -> None:
        self._part_names = part_names or {}
        self._events: dict[tuple[int, int, str], list[Event]] = {}
        self._clefs: dict[tuple[int, int], dict[Fraction, Clef]] = {}
        self._keys: dict[tuple[int, int], dict[Fraction, Key]] = {}
        self._staff_counts: list[int] = []
        self._names: list[str] = []
        self._times: dict[Fraction, TimeSignature] = {}
        self._tempos: dict[Fraction, TempoMark] = {}
        self._barlines: dict[Fraction, Barline] = {}
        self._pickup: Fraction | None = None
        self._length = Fraction(0)
        self._next_id = 0
        self._next_tuplet = 0

    def read_part(self, part: ElementTree.Element) -> None:
        index = len(self._staff_counts)
        state = _PartState()
        start = Fraction(0)
        for number, measure in enumerate(part.findall("measure")):
            end = self._read_measure(index, measure, start, state)
            if number == 0 and measure.get("implicit") == "yes" and end > start:
                self._pickup = end - start
            start = end
        self._staff_counts.append(state.staves)
        self._names.append(part.get("id", ""))
        self._length = max(self._length, start)

    def _read_measure(
        self, part: int, measure: ElementTree.Element, start: Fraction, state: _PartState
    ) -> Fraction:
        """Read one measure and return where the next one starts."""
        position = start
        furthest = start
        previous: tuple[int, str] | None = None
        for child in measure:
            if child.tag == "attributes":
                self._attributes(part, child, position, state)
            elif child.tag == "note":
                position, previous = self._note(part, child, position, state, previous)
            elif child.tag in ("backup", "forward"):
                step = self._length_of(child, state)
                position += step if child.tag == "forward" else -step
            elif child.tag == "direction":
                self._direction(child, position, state)
            elif child.tag == "barline":
                self._barline(child, start)
            elif child.tag == "sound" and child.get("tempo"):
                self._tempo(position, float(child.get("tempo", "0")), Fraction(1, 4), "")
            furthest = max(furthest, position)
        self._barlines.update(self._measure_end_signs(measure, furthest))
        return furthest

    @staticmethod
    def _length_of(element: ElementTree.Element, state: _PartState) -> Fraction:
        return Fraction(int(element.findtext("duration") or 0), state.divisions * 4)

    def _attributes(
        self, part: int, element: ElementTree.Element, position: Fraction, state: _PartState
    ) -> None:
        state.divisions = int(element.findtext("divisions") or state.divisions)
        state.staves = int(element.findtext("staves") or state.staves)
        for key in element.findall("key"):
            fifths = int(key.findtext("fifths") or 0)
            mode = key.findtext("mode") or "major"
            number = key.get("number")
            staves = [int(number)] if number else range(1, state.staves + 1)
            for staff in staves:
                self._keys.setdefault((part, staff), {})[position] = Key(fifths, mode)
        time = element.find("time")
        if time is not None and time.findtext("beats") and time.findtext("beat-type"):
            beats = sum(
                int(part_beats) for part_beats in (time.findtext("beats") or "4").split("+")
            )
            self._times[position] = TimeSignature(beats, int(time.findtext("beat-type") or 4))
        for clef in element.findall("clef"):
            found = _clef(clef)
            if found is not None:
                self._clefs.setdefault((part, int(clef.get("number", "1"))), {})[position] = found

    def _note(
        self,
        part: int,
        element: ElementTree.Element,
        position: Fraction,
        state: _PartState,
        previous: tuple[int, str] | None,
    ) -> tuple[Fraction, tuple[int, str] | None]:
        """Read one note; returns the position after it and where it went (staff, voice)."""
        staff = int(element.findtext("staff") or 1)
        voice = element.findtext("voice") or "1"
        grace = element.find("grace") is not None
        length = Fraction(0) if grace else self._length_of(element, state)
        lane = self._events.setdefault((part, staff, voice), [])
        pitch = _pitch(element)
        tie = any(tie.get("type") == "start" for tie in element.findall("tie"))
        slurs = element.findall("notations/slur")
        if element.find("chord") is not None and lane and pitch is not None:
            last = lane[-1]
            lane[-1] = replace(last, notes=(*last.notes, Note(pitch, tie=tie)))
            return position, (staff, voice)
        onset = position - length if element.find("chord") is not None else position
        tuplets = self._tuplets(element, state)
        duration = _duration(element, length, tuplets)
        kind = EventKind.NOTE if pitch is not None else EventKind.REST
        rest = element.find("rest")
        if rest is not None and rest.get("measure") == "yes":
            kind = EventKind.MEASURE_REST
        hairpin_start, hairpin_end, pedal = (
            ("", False, ()) if grace else _pending_marks(staff, state)
        )
        lane.append(
            Event(
                id=self._next_id,
                kind=kind,
                onset=onset,
                length=length,
                duration=duration,
                notes=(Note(pitch, tie=tie),) if pitch is not None else (),
                tuplets=tuplets,
                grace=grace,
                articulations=_articulations(element),
                dynamic=state.pending_dynamic.pop(staff, ""),
                texts=tuple(state.pending_texts.pop(staff, ())),
                slur_starts=sum(1 for slur in slurs if slur.get("type") == "start"),
                slur_ends=sum(1 for slur in slurs if slur.get("type") == "stop"),
                lyrics=_lyrics(element),
                hairpin_start=hairpin_start,
                hairpin_end=hairpin_end,
                pedal=pedal,
            )
        )
        self._next_id += 1
        return position + length, (staff, voice)

    def _tuplets(self, element: ElementTree.Element, state: _PartState) -> tuple[Tuplet, ...]:
        """The tuplets the note sits in, outermost first, from the open stack and this note."""
        modification = element.find("time-modification")
        if modification is None:
            state.tuplets.clear()
            return ()
        actual = int(modification.findtext("actual-notes") or 3)
        normal = int(modification.findtext("normal-notes") or 2)
        starts = any(mark.get("type") == "start" for mark in element.findall("notations/tuplet"))
        if starts or not state.tuplets:
            state.tuplets.append(self._next_tuplet)
            self._next_tuplet += 1
        found = tuple(Tuplet(tuplet_id, actual, normal) for tuplet_id in state.tuplets)
        if any(mark.get("type") == "stop" for mark in element.findall("notations/tuplet")):
            state.tuplets.pop()
        return found

    def _direction(
        self, element: ElementTree.Element, position: Fraction, state: _PartState
    ) -> None:
        staff = int(element.findtext("staff") or 1)
        _marks_of_direction(element, staff, state)
        for dynamics in element.findall("direction-type/dynamics"):
            for mark in dynamics:
                if mark.tag in _DYNAMICS:
                    state.pending_dynamic[staff] = mark.tag
        words = element.findall("direction-type/words")
        metronome = element.find("direction-type/metronome")
        sound = element.find("sound")
        word = " ".join((w.text or "").strip() for w in words).strip()
        tempo_word = (
            word
            if words
            and (
                metronome is not None or sound is not None or element.get("system") in TEMPO_SYSTEMS
            )
            else ""
        )
        if metronome is not None and metronome.findtext("per-minute"):
            unit = _TYPES.get(metronome.findtext("beat-unit") or "quarter", 2)
            beat = Duration(unit, 1 if metronome.find("beat-unit-dot") is not None else 0).length
            self._tempo(position, float(metronome.findtext("per-minute") or 0), beat, tempo_word)
        elif sound is not None and sound.get("tempo") and position not in self._tempos:
            self._tempo(position, float(sound.get("tempo", "0")), Fraction(1, 4), tempo_word)
        elif tempo_word:
            self._tempos[position] = TempoMark(position, Fraction(1, 4), None, tempo_word)
        elif word:
            state.pending_texts.setdefault(staff, []).extend(
                _text_mark(w, element.get("placement") == "below") for w in words if w.text
            )

    def _tempo(self, position: Fraction, per_minute: float, beat: Fraction, word: str) -> None:
        if per_minute > 0:
            self._tempos[position] = TempoMark(position, beat, per_minute, word)

    def _barline(self, element: ElementTree.Element, start: Fraction) -> None:
        repeat = element.find("repeat")
        if (
            element.get("location") == "left"
            and repeat is not None
            and repeat.get("direction") == "forward"
            and start > 0
        ):
            closing = self._barlines.get(start) in (Barline.REPEAT_END, Barline.REPEAT_END_START)
            self._barlines[start] = Barline.REPEAT_END_START if closing else Barline.REPEAT_START

    @staticmethod
    def _measure_end_signs(measure: ElementTree.Element, end: Fraction) -> dict[Fraction, Barline]:
        for barline in measure.findall("barline"):
            if barline.get("location", "right") != "right":
                continue
            repeat = barline.find("repeat")
            if repeat is not None and repeat.get("direction") == "backward":
                return {end: Barline.REPEAT_END}
            style = _BAR_STYLES.get(barline.findtext("bar-style") or "")
            if style is not None:
                return {end: style}
        return {}

    def score(self, header: tuple[tuple[str, str], ...]) -> Score:
        staves: list[Staff] = []
        groups: list[StaffGroup] = []
        for part, count in enumerate(self._staff_counts):
            numbers = []
            for staff in range(1, count + 1):
                numbers.append(len(staves))
                staves.append(self._staff(part, staff, len(staves)))
            if count > 1:
                groups.append(StaffGroup(GroupKind.BRACE, tuple(numbers)))
        times = dict(self._times)
        times.setdefault(Fraction(0), DEFAULT_TIME)
        changes = tuple(TimeChange(at, time) for at, time in sorted(times.items()))
        length = self._length
        return Score(
            staves=tuple(staves),
            groups=tuple(groups),
            times=changes,
            tempos=tuple(mark for _, mark in sorted(self._tempos.items())),
            bars=build_bars(changes, length, self._pickup, self._barlines),
            play_order=(Section(Fraction(0), length),) if length else (),
            header=header,
        )

    def _staff(self, part: int, staff: int, number: int) -> Staff:
        lanes = sorted(
            (voice, events)
            for (p, s, voice), events in self._events.items()
            if p == part and s == staff and events
        )
        voices = tuple(
            Voice(
                0 if len(lanes) == 1 else index + 1,
                tuple(sorted(events, key=lambda event: event.onset)),
            )
            for index, (_, events) in enumerate(lanes)
        )
        clefs = self._clefs.get((part, staff), {})
        keys = self._keys.get((part, staff), {})
        name, printed = ("", False)
        if self._staff_counts[part] == 1:
            name, printed = self._part_names.get(self._names[part], ("", False))
        clefs.setdefault(Fraction(0), Clef.TREBLE)
        keys.setdefault(Fraction(0), C_MAJOR)
        return Staff(
            number=number,
            voices=voices,
            clefs=tuple(ClefChange(at, clef) for at, clef in sorted(clefs.items())),
            keys=tuple(KeyChange(at, key) for at, key in sorted(keys.items())),
            name="" if printed else name,
            instrument=name if printed else "",
        )


def _clef(element: ElementTree.Element) -> Clef | None:
    sign = element.findtext("sign") or "G"
    line = int(element.findtext("line") or {"G": 2, "F": 4, "C": 3}.get(sign, 2))
    found = _CLEFS.get((sign, line))
    if found is Clef.TREBLE and element.findtext("clef-octave-change") == "-1":
        return Clef.TREBLE_8VB
    return found


def _pitch(element: ElementTree.Element) -> Pitch | None:
    pitch = element.find("pitch")
    if pitch is None:
        unpitched = element.find("unpitched")
        if unpitched is None:
            return None
        pitch = unpitched
        step, octave = (
            pitch.findtext("display-step") or "C",
            int(pitch.findtext("display-octave") or 4),
        )
        return Pitch(_STEPS.index(step), 0, octave)
    step = pitch.findtext("step") or "C"
    alter = round(float(pitch.findtext("alter") or 0))
    return Pitch(
        _STEPS.index(step.upper()), max(min(alter, 2), -2), int(pitch.findtext("octave") or 4)
    )


def _duration(
    element: ElementTree.Element, length: Fraction, tuplets: tuple[Tuplet, ...]
) -> Duration:
    """The notated duration: from the note type and dots, else from the length.

    The type and dots are what the note looks like; ``length`` (from ``<duration>``) is how long
    it lasts, and places everything after it. A file whose two disagree (a dotted sixteenth that
    lasts two sixteenths, from too coarse ``<divisions>``) gets a multiplier, so that the text
    lasts what the file says and the staves stay together.
    """
    plain = length
    for tuplet in tuplets:
        plain /= tuplet.ratio
    written = element.findtext("type")
    if written in _TYPES:
        shown = Duration(_TYPES[written], len(element.findall("dot")))
        if plain and shown.length != plain:
            return Duration(shown.log2, shown.dots, plain / shown.length)
        return shown
    return Duration.from_length(plain) or Duration(2, 0, plain * 4 if plain else Fraction(1))


def _text_mark(words: ElementTree.Element, below: bool) -> TextMark:
    """Words of a direction as words at a note, in italics or bold as they are set."""
    return TextMark(
        (words.text or "").strip(),
        below=below,
        italic=words.get("font-style") == "italic",
        bold=words.get("font-weight") == "bold",
    )


def _articulations(element: ElementTree.Element) -> tuple[str, ...]:
    found = [
        _ARTICULATIONS[mark.tag]
        for mark in element.findall("notations/articulations/*")
        if mark.tag in _ARTICULATIONS
    ]
    if element.find("notations/fermata") is not None:
        found.append("fermata")
    return tuple(found)
