"""Reading MEI (the Music Encoding Initiative's XML, ``.mei``) into a score model.

MEI is the notation format of music libraries and editions. The reader takes the title,
subtitle, composer, lyricist and arranger from the header; the staves of the score definition
(a brace joins its staves into one part) with their names, keys, clefs and metres, and the
changes to them; and measure by measure each staff's layers as voices: notes, chords, rests,
bar rests, spaces, grace notes, durations and dots, written and sounding accidentals, ties,
slurs, tuplets (``tuplet`` and ``tupletSpan``), articulations, fermatas, trills and other
ornaments, dynamics, hairpins, tempo marks, words (``dir``), lyrics, bar lines, repeats and
endings. Each ``mdiv`` is a piece of its own. Layout (system and page breaks, positions) is
left out. Files are untrusted: sizes and nesting are limited, and a file that declares
entities is refused (:mod:`euterpes.core.importers.untrusted`).

The notes are written as MusicXML (:mod:`euterpes.core.importers.partwise`) and read by the
MusicXML reader, as the ABC reader does.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from fractions import Fraction
from xml.etree import ElementTree

from euterpes.core.duration import Duration
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.partwise import Bar, Part, Sounding, Tempo, to_musicxml
from euterpes.core.importers.untrusted import parse_xml
from euterpes.core.lilypond.mark_reader import DYNAMICS
from euterpes.core.model import Clef, Score
from euterpes.core.pitch import C_MAJOR, STEPS_PER_OCTAVE, Key, Pitch
from euterpes.core.text import N_, MarkedError

LARGEST_FILE = 50_000_000
"""The largest MEI text the importer reads, in bytes."""

DEEPEST = 100
"""How deep beams, tuplets and the like may nest in a layer; real music nests a few deep."""

MOST_BARS = 10_000
"""The most bars a rest of several may bring a piece to."""

MOST_DOTS = 8
"""The most dots a duration is given; a file asking for more is read with these."""

_XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
_STEPS = "CDEFGAB"
_DURATIONS = {"maxima": -3, "long": -2, "breve": -1, "1": 0, "2": 1, "4": 2, "8": 3}
_DURATIONS |= {"16": 4, "32": 5, "64": 6, "128": 7}
_ACCIDENTALS = {"s": 1, "f": -1, "ss": 2, "x": 2, "ff": -2, "n": 0, "ns": 1, "nf": -1}
_ARTICULATIONS = {
    "stacc": "staccato",
    "stacciss": "staccatissimo",
    "acc": "accent",
    "ten": "tenuto",
    "marc": "marcato",
    "ten-stacc": "portato",
    "upbow": "upbow",
    "dnbow": "downbow",
    "harm": "flageolet",
    "open": "open",
}
_ORNAMENTS = {"fermata": "fermata", "trill": "trill", "turn": "turn", "arpeg": "arpeggio"}
_ORNAMENTS |= {"breath": "breathe"}
_WORD_PLACES = {"i": "begin", "m": "middle", "t": "end"}
_C_CLEFS = {"1": Clef.SOPRANO, "2": Clef.MEZZOSOPRANO, "4": Clef.TENOR, "5": Clef.BARITONE}


class MeiError(MarkedError, ValueError):
    """The file is not MEI the importer can read. The message is marked for translation."""


def read_mei(data: bytes) -> list[Score]:
    """Read each piece (``mdiv``) of an MEI file into a score model.

    Raises:
        MeiError: If it is not MEI, or holds no music.
    """
    return [read_musicxml(xml) for xml in mei_to_musicxml(data)]


def mei_to_musicxml(data: bytes) -> list[bytes]:
    """Each piece of an MEI file as a MusicXML file.

    Raises:
        MeiError: If it is not MEI, or holds no music.
    """
    if len(data) > LARGEST_FILE:
        raise MeiError(N_("the file is too large"))
    root = parse_xml(data, MeiError)
    for element in root.iter():
        if isinstance(element.tag, str) and "}" in element.tag:
            element.tag = element.tag.split("}", 1)[1]
    if root.tag not in ("mei", "meiCorpus", "music"):
        raise MeiError(N_("this is not an MEI file"))
    header = _header(root)
    scores = [element for element in root.iter("score")]
    found = [xml for xml in (_Piece(score, header).musicxml() for score in scores) if xml]
    if not found:
        raise MeiError(N_("the file holds no music"))
    return found


def _text(element: ElementTree.Element | None) -> str:
    return " ".join("".join(element.itertext()).split()) if element is not None else ""


def _header(root: ElementTree.Element) -> dict[str, str]:
    header: dict[str, str] = {}
    statement = root.find("meiHead/fileDesc/titleStmt")
    if statement is None:
        statement = root.find(".//work")
    if statement is None:
        return header
    for title in statement.findall("title"):
        kind = "subtitle" if title.get("type") in ("subordinate", "sub") else "title"
        if _text(title):
            header.setdefault(kind, _text(title))
    roles = {"composer": "composer", "lyricist": "poet", "librettist": "poet"}
    roles |= {"arranger": "arranger"}
    for tag, name in roles.items():
        element = statement.find(f".//{tag}")
        if element is not None and _text(element):
            header.setdefault(name, _text(element))
    for person in statement.findall(".//persName"):
        role = roles.get((person.get("role") or "").lower())
        if role and _text(person):
            header.setdefault(role, _text(person))
    return {name: value for name, value in header.items() if value}


def _key(signature: str | None, mode: str | None) -> Key | None:
    if signature is None:
        return None
    found = re.fullmatch(r"(\d+)([sf]?)", signature.strip())
    if found is None:
        return C_MAJOR if signature.strip() in ("0", "none") else None
    digits = found.group(1).lstrip("0") or "0"
    if len(digits) > 1 or int(digits) > STEPS_PER_OCTAVE:
        return None  # no signature has more than seven sharps or flats
    count = int(digits)
    return Key(-count if found.group(2) == "f" else count, mode or "major")


def _clef(shape: str | None, line: str | None, dis: str | None, place: str | None) -> Clef | None:
    if shape is None:
        return None
    if shape == "G":
        return Clef.TREBLE_8VB if dis == "8" and place == "below" else Clef.TREBLE
    if shape == "F":
        return Clef.BASS
    if shape == "C":
        return _C_CLEFS.get(line or "", Clef.ALTO)
    return None


@dataclass
class _Definition:
    """What a ``scoreDef`` or ``staffDef`` sets, where it sets it."""

    key: Key | None = None
    meter: tuple[int, int, str] | None = None
    clef: Clef | None = None
    tempo: Tempo | None = None
    sounding: int | None = None
    """Semitones from a written note to the note that sounds (``trans.semi``)."""


def _definition(element: ElementTree.Element) -> _Definition:
    """The key, metre and clef an element defines, as attributes or as children."""
    found = _Definition()
    found.key = _key(_either(element, "key", "sig"), _either(element, "key", "mode"))
    count = _either(element, "meter", "count")
    unit = _either(element, "meter", "unit")
    symbol = _either(element, "meter", "sym") or ""
    if symbol and not (count and unit):
        count, unit = ("2", "2") if symbol == "cut" else ("4", "4")
    if count and unit:
        beats = sum(int(part) for part in re.findall(r"\d+", count))
        if beats > 0 and unit.isdigit() and int(unit) > 0:
            found.meter = (beats, int(unit), symbol if symbol in ("common", "cut") else "")
    clef = element.find("clef")
    if clef is not None:
        found.clef = _clef(
            clef.get("shape"), clef.get("line"), clef.get("dis"), clef.get("dis.place")
        )
    else:
        found.clef = _clef(
            element.get("clef.shape"),
            element.get("clef.line"),
            element.get("clef.dis"),
            element.get("clef.dis.place"),
        )
    if element.get("midi.bpm"):
        found.tempo = Tempo(Fraction(1, 4), _number(element.get("midi.bpm")))
    transposed = (element.get("trans.semi") or "").strip()
    if re.fullmatch(r"[+-]?\d{1,2}", transposed):
        found.sounding = int(transposed)
    return found


def _either(element: ElementTree.Element, kind: str, name: str) -> str | None:
    """A definition's attribute, written on it (``meter.count``) or on its child (``meterSig``)."""
    child = element.find({"key": "keySig", "meter": "meterSig"}[kind])
    written = element.get(f"{kind}.{name}")
    return written or (child.get(name) if child is not None else None)


def _number(text: str | None) -> float:
    found = re.search(r"\d+(?:\.\d+)?", text or "")
    return float(found.group()) if found else 0.0


def _ref(value: str | None) -> str:
    """An element's id from a reference: ``#n1`` gives ``n1``; the first of a list."""
    return (value or "").split()[0].lstrip("#") if value and value.split() else ""


@dataclass
class _Controls:
    """The marks written apart from the notes, by the id of the note they begin or end at."""

    ties: set[str] = field(default_factory=set)
    slur_starts: dict[str, int] = field(default_factory=dict)
    slur_stops: dict[str, int] = field(default_factory=dict)
    hairpins: dict[str, str] = field(default_factory=dict)
    hairpin_stops: set[str] = field(default_factory=set)
    marks: dict[str, list[str]] = field(default_factory=dict)
    dynamics: dict[str, str] = field(default_factory=dict)
    above: set[tuple[str, str]] = field(default_factory=set)
    """The dynamics and hairpins over the staff: (the element's name, the note's id)."""
    words: dict[str, list[tuple[str, bool]]] = field(default_factory=dict)
    tuplets: dict[str, tuple[int, int, str]] = field(default_factory=dict)
    """Tuplets written as spans: (notes, in the time of, the id of the last note)."""


def _controls(score: ElementTree.Element) -> _Controls:
    found = _Controls()
    for element in score.iter():
        start, end = _ref(element.get("startid")), _ref(element.get("endid"))
        if start:
            _span(found, element, start, end)
            _mark(found, element, start)
    return found


def _span(found: _Controls, element: ElementTree.Element, start: str, end: str) -> None:
    """A tie, a slur, a hairpin or a tuplet, from the note it begins at to the one it ends at."""
    if element.tag == "tie":
        found.ties.add(start)
    elif element.tag == "slur":
        found.slur_starts[start] = found.slur_starts.get(start, 0) + 1
        if end:
            found.slur_stops[end] = found.slur_stops.get(end, 0) + 1
    elif element.tag == "hairpin":
        found.hairpins[start] = "diminuendo" if element.get("form") == "dim" else "crescendo"
        _place(found, element, start)
        if end:
            found.hairpin_stops.add(end)
    elif element.tag == "tupletSpan" and end:
        numbers = _ratio(element)
        if numbers is not None:
            found.tuplets[start] = (*numbers, end)


def _place(found: _Controls, element: ElementTree.Element, start: str) -> None:
    """Keep that a dynamic or a hairpin is over the staff, where the file says so."""
    if element.get("place") == "above":
        found.above.add((element.tag, start))


def _ratio(element: ElementTree.Element) -> tuple[int, int] | None:
    """A tuplet's notes and the notes in whose time they sound, or None for no tuplet at all.

    Raises:
        ValueError: If either is not a number.
    """
    numbers = (int(element.get("num", "3")), int(element.get("numbase", "2")))
    return numbers if min(numbers) > 0 else None


def _mark(found: _Controls, element: ElementTree.Element, start: str) -> None:
    """An ornament, a dynamic or words at a note."""
    text = _text(element)
    if element.tag in _ORNAMENTS:
        found.marks.setdefault(start, []).append(_ORNAMENTS[element.tag])
    elif element.tag == "mordent":
        mark = "prall" if element.get("form") == "upper" else "mordent"
        found.marks.setdefault(start, []).append(mark)
    elif element.tag == "dynam" and text in DYNAMICS:
        found.dynamics[start] = text
        _place(found, element, start)
    elif element.tag in ("dynam", "dir") and text:
        # Words a dynamic holds (cresc., dolce) stand below; words of a direction above.
        below = element.get("place") != "above" if element.tag == "dynam" else None
        place = below if below is not None else element.get("place") == "below"
        found.words.setdefault(start, []).append((text, place))


@dataclass
class _Staff:
    """Where a staff of the file goes: its part, its number there, and its signature."""

    part: int
    number: int
    key: Key = C_MAJOR
    meter: tuple[int, int, str] | None = None


@dataclass
class _Layer:
    """A layer being read in one measure: its notes and what is running through it."""

    notes: list[Sounding] = field(default_factory=list)
    onsets: list[Fraction] = field(default_factory=list)
    at: Fraction = Fraction(0)
    ratios: list[tuple[int, int]] = field(default_factory=list)
    spans: list[tuple[int, int, str]] = field(default_factory=list)
    clef: Clef | None = None
    depth: int = 0
    """How many elements deep the walk through the layer is."""
    tied: dict[tuple[int, int], int] = field(default_factory=dict)
    """The alteration of each note tied from the one before, by step and octave."""
    before: list[Sounding] = field(default_factory=list)
    """What this layer held in the measure before, which ``mRpt`` asks for again."""


class _Piece:
    """One ``score`` element: its staves and its measures."""

    def __init__(self, score: ElementTree.Element, header: dict[str, str]) -> None:
        self._score = score
        self._header = header
        self._controls = _controls(score)
        self._parts: list[Part] = []
        self._staves: dict[str, _Staff] = {}
        self._pending: dict[int, Bar] = {}
        """What the next bar of each part begins with: keys, metres, clefs and the tempo."""
        self._layers: dict[str, _Layer] = {}
        """The layers of the measure read last, by their voice names."""
        self._ties: dict[str, dict[tuple[int, int], int]] = {}
        """For each voice, what is tied from its last note."""
        self._ending: str = ""
        self._ending_left = 0

    def musicxml(self) -> bytes | None:
        definition = self._score.find("scoreDef")
        if definition is None:
            return None
        self._read_staves(definition)
        if not self._parts:
            return None
        for child in self._score:
            self._section(child)
        if not any(part.bars for part in self._parts):
            return None
        return to_musicxml(self._parts, self._header)

    # The score definition ------------------------------------------------------------------

    def _read_staves(self, definition: ElementTree.Element) -> None:
        overall = _definition(definition)
        group = definition.find("staffGrp")
        if group is None:
            return
        self._group(group, overall)

    def _group(self, group: ElementTree.Element, overall: _Definition) -> None:
        staves = [child for child in group if child.tag == "staffDef"]
        joined = group.get("symbol") == "brace" and len(staves) == len(list(group)) > 1
        if joined:
            self._new_part(_label(group) or _label(staves[0]), len(staves))
        for child in group:
            if child.tag == "staffGrp":
                self._group(child, overall)
            elif child.tag == "staffDef":
                if not joined:
                    self._new_part(_label(child), 1)
                part = len(self._parts) - 1
                number = staves.index(child) + 1 if joined else 1
                self._staff(child, overall, part, number)

    def _new_part(self, name: str, staves: int) -> None:
        self._parts.append(Part(name=name, staves=staves))
        self._pending[len(self._parts) - 1] = Bar()

    def _staff(
        self, element: ElementTree.Element, overall: _Definition, part: int, number: int
    ) -> None:
        own = _definition(element)
        staff = _Staff(part, number, own.key or overall.key or C_MAJOR, own.meter or overall.meter)
        self._staves[element.get("n", str(len(self._staves) + 1))] = staff
        bar = self._pending[part]
        bar.key = staff.key
        bar.time = bar.time or staff.meter or (4, 4, "")
        bar.clefs[number] = own.clef or Clef.TREBLE
        if own.sounding is not None:
            bar.transposes[number] = own.sounding
        if part == 0 and (own.tempo or overall.tempo):
            bar.tempo = own.tempo or overall.tempo

    def _change(self, element: ElementTree.Element) -> None:
        """A ``scoreDef`` or ``staffDef`` between measures: what changes from the next one."""
        overall = _definition(element)
        targets = (
            [(element.get("n", ""), _definition(element))]
            if element.tag == "staffDef"
            else [(child.get("n", ""), _definition(child)) for child in element.iter("staffDef")]
        )
        if element.tag == "scoreDef":
            targets += [(n, _Definition()) for n in self._staves]
        for n, own in targets:
            staff = self._staves.get(n)
            if staff is None:
                continue
            bar = self._pending[staff.part]
            key, meter = own.key or overall.key, own.meter or overall.meter
            if key is not None:
                staff.key = bar.key = key
            if meter is not None:
                staff.meter = bar.time = meter
            if own.clef is not None:
                bar.clefs[staff.number] = own.clef
            if own.sounding is not None:
                bar.transposes[staff.number] = own.sounding
            if overall.tempo is not None and staff.part == 0:
                bar.tempo = overall.tempo

    # Measures ------------------------------------------------------------------------------

    def _section(self, element: ElementTree.Element) -> None:
        if element.tag in ("section", "lem", "rdg"):
            for child in element:
                self._section(child)
        elif element.tag in ("app", "choice"):
            chosen = _first(element, "lem", "rdg", "reg")
            if chosen is not None:
                self._section(chosen)
        elif element.tag == "ending":
            measures = list(element.iter("measure"))
            self._ending = element.get("n") or element.get("label") or "1"
            self._ending_left = len(measures)
            for child in element:
                self._section(child)
        elif element.tag in ("scoreDef", "staffDef"):
            self._change(element)
        elif element.tag == "measure":
            self._measure(element)

    def _measure(self, measure: ElementTree.Element) -> None:
        bars = [self._pending.pop(part, Bar()) for part in range(len(self._parts))]
        for index in range(len(self._parts)):
            self._pending[index] = Bar()
        self._bar_lines(measure, bars)
        self._contents(measure, bars)
        for index, bar in enumerate(bars):
            if not bar.voices:
                meter = next(
                    (s.meter for s in self._staves.values() if s.part == index and s.meter),
                    (4, 4, ""),
                )
                bar.voices["1"] = [Sounding(Fraction(meter[0], meter[1]), (), whole_bar=True)]
            part = self._parts[index]
            if not part.bars:
                bar.pickup = measure.get("metcon") == "false" or self._short(bar)
            part.bars.append(bar)
        self._more_bar_rests(measure, bars)

    def _more_bar_rests(self, measure: ElementTree.Element, bars: list[Bar]) -> None:
        """A rest of several bars (``multiRest``) is one measure here: write the others."""
        counts = [element.get("num", "") for element in measure.iter("multiRest")]
        numbers = [int(c) if len(c) < 7 else MOST_BARS + 1 for c in counts if c.isdecimal()]
        count = max(numbers, default=1)
        if any(note.pitches for bar in bars for notes in bar.voices.values() for note in notes):
            return
        if count - 1 + max(len(part.bars) for part in self._parts) > MOST_BARS:
            raise MeiError(N_("a tune longer than {count} bars cannot be read"), count=MOST_BARS)
        for part in self._parts:
            first = part.bars[-1]
            rest = first.voices[next(iter(first.voices))][0]
            more = [Bar(voices={"1": [replace(rest)]}) for _ in range(count - 1)]
            if more:  # the bar line at the end of the measure is at the end of the last
                for name in ("repeat_end", "style", "ending_stop"):
                    setattr(more[-1], name, getattr(first, name))
                first.repeat_end, first.style, first.ending_stop = False, "", False
            part.bars += more

    def _bar_lines(self, measure: ElementTree.Element, bars: list[Bar]) -> None:
        """Repeats, double and final bar lines, endings and the tempo of a measure."""
        left, right = measure.get("left", ""), measure.get("right", "")
        tempo = self._tempo(measure)
        for index, bar in enumerate(bars):
            bar.repeat_start = bar.repeat_start or left in ("rptstart", "rptboth")
            bar.repeat_end = right in ("rptend", "rptboth")
            bar.style = {"dbl": "light-light", "end": "light-heavy"}.get(right, "")
            if self._ending:
                bar.ending = re.sub(r"[^\d,]", "", self._ending.replace(" ", ",")) or "1"
            bar.ending_stop = self._ending_left == 1
            if tempo is not None and index == 0:
                bar.tempo = tempo
        if right == "rptboth":
            for index in range(len(self._parts)):
                self._pending[index].repeat_start = True
        self._ending = ""
        self._ending_left = max(self._ending_left - 1, 0)

    def _contents(self, measure: ElementTree.Element, bars: list[Bar]) -> None:
        """Each staff's layers, as voices of its part's bar."""
        before, self._layers = self._layers, {}
        for staff_element in measure.findall("staff"):
            staff = self._staves.get(staff_element.get("n", "1"))
            if staff is None:
                continue
            for number, layer in enumerate(staff_element.findall("layer"), 1):
                name = str((staff.number - 1) * 4 + int(layer.get("n") or number))
                key = f"{staff.part}:{name}"
                previous = before[key].notes if key in before else []
                read = _Layer(before=previous, tied=self._ties.get(key, {}))
                self._layer(layer, staff, measure, read)
                self._layers[key] = read
                self._ties[key] = read.tied
                if read.notes:
                    bars[staff.part].voices[name] = read.notes
                if read.clef is not None:
                    self._pending[staff.part].clefs[staff.number] = read.clef

    @staticmethod
    def _short(bar: Bar) -> bool:
        meter = bar.time or (4, 4, "")
        longest = max(
            (sum((n.length for n in notes), Fraction(0)) for notes in bar.voices.values()),
            default=Fraction(0),
        )
        return 0 < longest < Fraction(meter[0], meter[1])

    def _tempo(self, measure: ElementTree.Element) -> Tempo | None:
        element = measure.find("tempo")
        if element is None:
            return None
        per_minute = _number(element.get("mm") or element.get("midi.bpm"))
        beat = Fraction(1, 4)
        unit = _DURATIONS.get(element.get("mm.unit", ""))
        if unit is not None and element.get("mm"):
            beat = Duration(unit, min(int(element.get("mm.dots") or 0), MOST_DOTS)).length
        return Tempo(beat, per_minute, _text(element))

    def _layer(
        self,
        layer: ElementTree.Element,
        staff: _Staff,
        measure: ElementTree.Element,
        read: _Layer,
    ) -> None:
        accidentals: dict[tuple[int, int], int] = {}
        self._walk(layer, read, staff, accidentals)
        self._timed(measure, staff, read)

    def _walk(
        self,
        element: ElementTree.Element,
        read: _Layer,
        staff: _Staff,
        accidentals: dict[tuple[int, int], int],
    ) -> None:
        read.depth += 1
        if read.depth > DEEPEST:
            raise MeiError(N_("the music is nested too deeply"))
        for child in element:
            tag = child.tag
            if tag == "tuplet":
                self._tuplet(child, read, staff, accidentals)
            elif tag in ("note", "chord", "rest", "space"):
                self._event(child, read, staff, accidentals)
            elif tag in ("mRest", "mRpt"):
                self._whole_measure(tag, read, staff)
            elif tag == "clef":
                read.clef = _clef(
                    child.get("shape"), child.get("line"), child.get("dis"), child.get("dis.place")
                )
            elif tag in (
                "beam",
                "graceGrp",
                "fTrem",
                "bTrem",
                "ligature",
                "reg",
                "lem",
                "sic",
                "corr",
            ):
                self._walk(child, read, staff, accidentals)
            elif tag in ("choice", "app"):
                chosen = _first(child, "corr", "reg", "lem")
                if chosen is not None:
                    self._walk(chosen, read, staff, accidentals)
        read.depth -= 1

    @staticmethod
    def _whole_measure(tag: str, read: _Layer, staff: _Staff) -> None:
        """A rest of the whole measure (``mRest``), or the measure before again (``mRpt``)."""
        if tag == "mRpt":
            added = [replace(note, lyrics=()) for note in read.before]
        else:
            meter = staff.meter or (4, 4, "")
            length = Fraction(meter[0], meter[1])
            added = [Sounding(length, (), whole_bar=True, staff=staff.number)]
            read.tied = {}
        for note in added:
            read.onsets.append(read.at)
            read.notes.append(note)
            read.at += note.length

    def _tuplet(
        self,
        element: ElementTree.Element,
        read: _Layer,
        staff: _Staff,
        accidentals: dict[tuple[int, int], int],
    ) -> None:
        ratio = _ratio(element)
        if ratio is None:  # a tuplet of no notes: its notes are read as plain ones
            self._walk(element, read, staff, accidentals)
            return
        read.ratios.append(ratio)
        first = len(read.notes)
        self._walk(element, read, staff, accidentals)
        read.ratios.pop()
        self._bracket(read, first, ratio)

    @staticmethod
    def _bracket(read: _Layer, first: int, ratio: tuple[int, int]) -> None:
        """Mark where a tuplet's bracket begins and ends among the notes just read."""
        timed = [note for note in read.notes[first:] if not note.grace]
        if timed:
            timed[0].tuplet_start = True
            timed[-1].tuplet_stop = True
            for note in timed:
                note.tuplet = note.tuplet or ratio

    def _event(
        self,
        element: ElementTree.Element,
        read: _Layer,
        staff: _Staff,
        accidentals: dict[tuple[int, int], int],
    ) -> None:
        ident = element.get(_XML_ID, "")
        span = self._controls.tuplets.get(ident)
        if span is not None:
            read.spans.append(span)
        log2 = _DURATIONS.get(element.get("dur", ""))
        if log2 is None:
            first = element.find("note")
            log2 = _DURATIONS.get(first.get("dur", "") if first is not None else "", 2)
        dots = int(element.get("dots") or 0) or len(element.findall("dot"))
        shown = Duration(log2, min(dots, MOST_DOTS))
        length = shown.length
        ratio = None
        for numerator, denominator in [*read.ratios, *((n, d) for n, d, _end in read.spans)]:
            length = length * Fraction(denominator, numerator)
            ratio = (numerator, denominator)
        grace = element.get("grace") is not None or (
            element.tag == "chord" and any(n.get("grace") for n in element.findall("note"))
        )
        notes = element.findall("note") if element.tag == "chord" else [element]
        ids = [ident] + [note.get(_XML_ID, "") for note in notes if note is not element]
        pitches, ties = self._heads(element, staff, accidentals, read.tied)
        if not grace:
            read.tied = {
                (pitch.step, pitch.octave): pitch.alter
                for pitch, tied in zip(pitches, ties, strict=True)
                if tied
            }
        sounding = Sounding(
            Fraction(0) if grace else length,
            tuple(pitches),
            shown=shown,
            ties=tuple(ties),
            tuplet=ratio if not read.ratios and ratio else None,
            grace=grace,
            grace_slash=element.get("grace") == "acc" or element.get("stem.mod") == "1slash",
            staff=staff.number,
            lyrics=_verses(notes),
        )
        if span is not None:
            sounding.tuplet_start = True
        self._marks(sounding, element, ids)
        read.onsets.append(read.at)
        read.notes.append(sounding)
        read.at += sounding.length
        for numerator, denominator, end in list(read.spans):
            if end in ids:
                sounding.tuplet_stop = True
                read.spans.remove((numerator, denominator, end))

    def _heads(
        self,
        element: ElementTree.Element,
        staff: _Staff,
        accidentals: dict[tuple[int, int], int],
        tied: dict[tuple[int, int], int],
    ) -> tuple[list[Pitch], list[bool]]:
        """The pitches of a note or chord, and whether each is tied on. A rest has none."""
        pitches: list[Pitch] = []
        ties: list[bool] = []
        if element.tag not in ("note", "chord"):
            return pitches, ties
        for note in element.findall("note") if element.tag == "chord" else [element]:
            pitch = self._pitch(note, staff, accidentals, tied)
            if pitch is None:
                continue
            pitches.append(pitch)
            tie = note.get("tie", "") or element.get("tie", "")
            ties.append(
                "i" in tie
                or "m" in tie
                or note.get(_XML_ID, "") in self._controls.ties
                or element.get(_XML_ID, "") in self._controls.ties
            )
        return pitches, ties

    def _pitch(
        self,
        note: ElementTree.Element,
        staff: _Staff,
        accidentals: dict[tuple[int, int], int],
        tied: dict[tuple[int, int], int],
    ) -> Pitch | None:
        name = (note.get("pname") or "").upper()
        octave = note.get("oct")
        if name not in _STEPS or octave is None or not octave.lstrip("-").isdigit():
            return None
        step, number = _STEPS.index(name), int(octave)
        child = note.find("accid")
        written = note.get("accid") or (child.get("accid") if child is not None else None)
        sounding = note.get("accid.ges") or (child.get("accid.ges") if child is not None else None)
        if written in _ACCIDENTALS:
            accidentals[(step, number)] = _ACCIDENTALS[written]
        if sounding in _ACCIDENTALS:
            alter = _ACCIDENTALS[sounding]
        elif written not in _ACCIDENTALS and (step, number) in tied:
            alter = tied[step, number]  # the same note, whose accidental goes with it
        else:
            alter = accidentals.get((step, number), staff.key.alteration(step))
        return Pitch(step, max(min(alter, 2), -2), number)

    def _marks(self, sounding: Sounding, element: ElementTree.Element, ids: list[str]) -> None:
        """The articulations and slurs written on a note, and the marks pointing at it."""
        marks: list[str] = []
        for holder in [element, *element.findall("note")]:
            names = (holder.get("artic") or "").split()
            names += [n for a in holder.findall("artic") for n in (a.get("artic") or "").split()]
            marks += [_ARTICULATIONS.get(name, "") for name in names]
            if holder.get("fermata"):
                marks.append("fermata")
        for slur in (element.get("slur") or "").split():
            sounding.slur_starts += slur.startswith("i")
            sounding.slur_stops += slur.startswith("t")
        sounding.marks = tuple(mark for mark in marks if mark)
        _apply(self._controls, sounding, ids)

    def _timed(self, measure: ElementTree.Element, staff: _Staff, read: _Layer) -> None:
        """Marks placed by beat (``tstamp``) rather than at a note, on the note standing there."""
        if not read.notes:
            return
        meter = staff.meter or (4, 4, "")
        number = next((n for n, s in self._staves.items() if s is staff), "")
        for element in measure:
            if element.get("startid") or element.get("tstamp") is None:
                continue
            if (element.get("staff") or "1").split()[0] != number:
                continue
            if element.tag not in ("dynam", "dir", "hairpin", *_ORNAMENTS):
                continue
            try:
                beat = Fraction(element.get("tstamp", "1")) - 1
            except (ValueError, ZeroDivisionError):
                continue
            offset = beat / meter[1]
            target = next(
                (
                    note
                    for note, onset in zip(read.notes, read.onsets, strict=True)
                    if onset >= offset and not note.grace
                ),
                read.notes[-1],
            )
            here = _Controls()
            _span(here, element, "here", "")
            _mark(here, element, "here")
            _apply(here, target, ["here"])


def _apply(controls: _Controls, sounding: Sounding, ids: list[str]) -> None:
    """Hang on a note the slurs, hairpins, ornaments, dynamics and words pointing at its ids."""
    marks = list(sounding.marks)
    for ident in ids:
        sounding.slur_starts += controls.slur_starts.get(ident, 0)
        sounding.slur_stops += controls.slur_stops.get(ident, 0)
        marks.extend(controls.marks.get(ident, ()))
        sounding.dynamic = sounding.dynamic or controls.dynamics.get(ident, "")
        sounding.dynamic_above |= ("dynam", ident) in controls.above
        sounding.hairpin_above |= ("hairpin", ident) in controls.above
        sounding.words += tuple(controls.words.get(ident, ()))
        if ident in controls.hairpins:
            sounding.hairpin = controls.hairpins[ident]
        elif ident in controls.hairpin_stops and not sounding.hairpin:
            sounding.hairpin = "stop"
    sounding.marks = tuple(dict.fromkeys(marks))


def _label(element: ElementTree.Element) -> str:
    """A staff's or a group's name: its ``label`` attribute or element."""
    return element.get("label") or _text(element.find("label"))


def _verses(notes: list[ElementTree.Element]) -> tuple[tuple[int, str, str, bool], ...]:
    found: list[tuple[int, str, str, bool]] = []
    for verse in notes[0].findall("verse") if notes else []:
        number = verse.get("n", "1")
        syllable = verse.find("syl")
        if syllable is None or not _text(syllable):
            continue
        place = _WORD_PLACES.get(syllable.get("wordpos", ""), "single")
        verse_number = int(number) if number.isdigit() and int(number) > 0 else 1
        found.append((verse_number, _text(syllable), place, syllable.get("con") == "u"))
    return tuple(found)


def _first(element: ElementTree.Element, *tags: str) -> ElementTree.Element | None:
    """The first child of these tags, in the order given: the reading an edition prefers."""
    for tag in tags:
        found = element.find(tag)
        if found is not None:
            return found
    return None


__all__ = ["MeiError", "mei_to_musicxml", "read_mei"]
