"""Reading ABC notation (``.abc``) into a score model.

ABC is the plain-text notation of folk tunebooks. Each tune (from its ``X:`` line) becomes a
piece of its own. The reader takes the header (``T:`` title and subtitle, ``C:`` composer,
``M:`` metre, ``L:`` unit length, ``Q:`` tempo, ``K:`` key, mode and clef), notes with their
octaves, accidentals (which hold to the end of the bar, as ABC has them) and lengths, broken
rhythm (``>`` and ``<``), rests and bar rests, chords, ties, slurs, tuplets, grace notes, bar
lines, repeats and their numbered endings, decorations (dynamics, hairpins, articulations,
ornaments, words above and below), inline fields, aligned lyrics (``w:``) and voices (``V:``),
each voice on a staff of its own. Chord symbols and voice overlays (``&``) are left out.

The notes are written as MusicXML (:mod:`euterpes.core.importers.partwise`) and read by the
MusicXML reader, which builds the bars, repeats and voices as for any other import.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import chain

from euterpes.core.duration import Duration
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.notate import note_values
from euterpes.core.importers.partwise import Bar, Part, Sounding, Tempo, to_musicxml
from euterpes.core.model import Clef, Score
from euterpes.core.pitch import C_MAJOR, Key, Pitch
from euterpes.core.text import N_, MarkedError

LARGEST_FILE = 5_000_000
"""The largest ABC text the importer reads, in characters."""

MOST_BARS = 10_000
"""The most bars a voice of a tune may have. A few characters can ask for millions (``Z99999999``),
far beyond any piece, and building them would take minutes and all the memory there is."""

LONGEST_NOTE = 16
"""The longest a single note may last, in whole notes. A note is written as tied breves, so
``C99999999`` would otherwise ask for millions of them."""

_STEPS = "CDEFGAB"
_MODES = {
    "": "major",
    "maj": "major",
    "ion": "major",
    "m": "minor",
    "min": "minor",
    "aeo": "minor",
    "mix": "mixolydian",
    "dor": "dorian",
    "phr": "phrygian",
    "lyd": "lydian",
    "loc": "locrian",
}
_CLEFS = {
    "treble": Clef.TREBLE,
    "bass": Clef.BASS,
    "alto": Clef.ALTO,
    "tenor": Clef.TENOR,
    "treble-8": Clef.TREBLE_8VB,
    "treble8": Clef.TREBLE_8VB,
    "treble_8": Clef.TREBLE_8VB,
    "bass3": Clef.BASS,
    "bass4": Clef.BASS,
    "alto1": Clef.SOPRANO,
    "alto2": Clef.MEZZOSOPRANO,
    "alto3": Clef.ALTO,
    "alto4": Clef.TENOR,
}
_ACCIDENTALS = {"^^": 2, "^": 1, "=": 0, "_": -1, "__": -2}
_DECORATIONS = {
    ".": "staccato",
    "~": "turn",
    "H": "fermata",
    "T": "trill",
    "L": "accent",
    "M": "mordent",
    "P": "prall",
    "u": "upbow",
    "v": "downbow",
}
"""The decorations written as one character before a note."""
_NAMED = {
    "staccato": "staccato",
    "tenuto": "tenuto",
    "accent": "accent",
    ">": "accent",
    "emphasis": "accent",
    "marcato": "marcato",
    "^": "marcato",
    "fermata": "fermata",
    "trill": "trill",
    "tr": "trill",
    "mordent": "mordent",
    "lowermordent": "mordent",
    "uppermordent": "prall",
    "pralltriller": "prall",
    "turn": "turn",
    "roll": "turn",
    "invertedturn": "reverseturn",
    "upbow": "upbow",
    "downbow": "downbow",
    "open": "open",
    "arpeggio": "arpeggio",
    "breath": "breathe",
    "wedge": "staccatissimo",
}
"""The decorations written ``!name!``, by the program's name for them."""
_DYNAMICS = frozenset(
    {"pppp", "ppp", "pp", "p", "mp", "mf", "f", "ff", "fff", "ffff", "sfz", "sf", "fp", "sfp"}
    | {"rfz", "fz"}
)
_HAIRPINS = {
    "crescendo(": "crescendo",
    "<(": "crescendo",
    "diminuendo(": "diminuendo",
    ">(": "diminuendo",
    "crescendo)": "stop",
    "<)": "stop",
    "diminuendo)": "stop",
    ">)": "stop",
}
_WORDS = {"D.C.": "D.C.", "D.S.": "D.S.", "fine": "Fine", "dacapo": "Da capo"}

_NOTE = re.compile(r"(\^\^|\^|__|_|=)?([A-Ga-g])([',]*)(\d*)(/*)(\d*)")
_REST = re.compile(r"([zx])(\d*)(/*)(\d*)")
_BAR_REST = re.compile(r"([ZX])(\d*)")
_BAR = re.compile(r":*(?:\[\||\|\]|\|\||\|)(?::(?!\|))*|::")
_ENDING = re.compile(r"\[?(\d+(?:[,-]\d+)*)")
_TUPLET = re.compile(r"\((\d+)(?::(\d*))?(?::(\d*))?")
_FIELD = re.compile(r"([A-Za-z+]):(.*)")
_INLINE = re.compile(r"\[([A-Za-z]):([^\]]*)\]")
_TEMPO = re.compile(r"(\d+)/(\d+)")


class AbcError(MarkedError, ValueError):
    """The text is not ABC the importer can read. The message is marked for translation."""


def read_abc(text: str) -> list[Score]:
    """Read every tune of an ABC file, each into a score model of its own.

    Raises:
        AbcError: If it holds no tune, a tune holds no notes, or is far too long.
    """
    if len(text) > LARGEST_FILE:
        raise AbcError(N_("the file is too large"))
    scores = [read_musicxml(xml) for xml in abc_to_musicxml(text)]
    if not scores:
        raise AbcError(N_("no ABC tune was found"))
    return scores


def abc_to_musicxml(text: str) -> list[bytes]:
    """Each tune of an ABC file as a MusicXML file.

    Raises:
        AbcError: If a tune holds no notes, or is far too long.
    """
    return [_Tune(lines).musicxml() for lines in _tunes(text)]


def _tunes(text: str) -> list[list[str]]:
    """The lines of each tune: from an ``X:`` line to the blank line or the next ``X:``."""
    tunes: list[list[str]] = []
    current: list[str] | None = None
    lines = text.lstrip("﻿").splitlines()
    if not any(line.startswith("X:") for line in lines) and any(
        line.startswith("K:") for line in lines
    ):
        return [lines]  # a fragment without its number
    for line in lines:
        if line.startswith("X:"):
            current = [line]
            tunes.append(current)
        elif current is not None:
            if not line.strip():
                current = None
            else:
                current.append(line)
    return tunes


def _meter(text: str) -> tuple[int, int, str] | None:
    """A metre as (beats, beat value, symbol), or None for free time."""
    text = text.strip()
    if text == "C":
        return (4, 4, "common")
    if text == "C|":
        return (2, 2, "cut")
    found = re.fullmatch(r"\(?([\d+ ]+)\)?\s*/\s*(\d+)", text)
    if not found:
        return None
    beats = sum(int(part) for part in found.group(1).replace(" ", "").split("+") if part)
    value = int(found.group(2))
    return (beats, value, "") if beats > 0 and value > 0 else None


def _fraction(text: str) -> Fraction | None:
    found = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*", text)
    if not found or int(found.group(2)) == 0 or int(found.group(1)) == 0:
        return None
    return Fraction(int(found.group(1)), int(found.group(2)))


def _clef(words: list[str]) -> Clef | None:
    for word in words:
        name = word.split("=", 1)[1] if word.startswith("clef=") else word
        if name.lower() in _CLEFS:
            return _CLEFS[name.lower()]
    return None


@dataclass
class _KeyState:
    key: Key = C_MAJOR
    alters: dict[int, int] = field(default_factory=dict)
    clef: Clef | None = None


def _key(text: str) -> _KeyState:
    """A ``K:`` field: the signature, the alterations it gives each step, and a clef."""
    words = text.split()
    state = _KeyState(clef=_clef(words))
    found = re.match(r"\s*([A-G])([#b]?)\s*([A-Za-z]*)", text)
    rest = words
    if found and not text.strip().lower().startswith(("none", "hp")):
        mode_word = found.group(3).lower()
        mode = "minor" if mode_word == "m" else _MODES.get(mode_word[:3], "major")
        alter = {"#": 1, "b": -1}.get(found.group(2), 0)
        state.key = Key.from_tonic(Pitch(_STEPS.index(found.group(1)), alter, 4), mode)
        rest = text[found.end() :].split()
    state.alters = {step: state.key.alteration(step) for step in range(7)}
    explicit = [w for w in rest if re.fullmatch(r"(\^\^|\^|__|_|=)[A-Ga-g]", w)]
    if "exp" in words:
        state.alters = dict.fromkeys(range(7), 0)
    for word in explicit:
        state.alters[_STEPS.index(word[-1].upper())] = _ACCIDENTALS[word[:-1]]
    return state


def _tempo(text: str, unit: Fraction) -> Tempo | None:
    """A ``Q:`` field: ``1/4=120``, ``"Allegro" 3/8=60``, or a number of unit lengths."""
    words = " ".join(re.findall(r'"([^"]*)"', text)).strip()
    bare = re.sub(r'"[^"]*"', " ", text)
    speed = re.search(r"=\s*(\d+(?:\.\d+)?)", bare)
    beats = [Fraction(int(n), int(d)) for n, d in _TEMPO.findall(bare.split("=")[0]) if int(d)]
    if speed is not None:
        beat = sum(beats, Fraction(0)) or unit
        return Tempo(beat, float(speed.group(1)), words)
    alone = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", bare)
    if alone:
        return Tempo(unit, float(alone.group(1)), words)
    return Tempo(Fraction(1, 4), 0, words) if words else None


def _multiplier(digits: str, slashes: str, under: str) -> Fraction:
    """How many unit lengths a note lasts: ``2``, ``/``, ``//``, ``3/2``."""
    top = int(digits) if digits else 1
    if not slashes:
        return Fraction(top)
    if under:
        return Fraction(top, int(under) or 1)
    return Fraction(top, 2 ** len(slashes))


@dataclass
class _Voice:
    """A voice being read: its finished bars and the bar being filled."""

    name: str = ""
    key: _KeyState = field(default_factory=_KeyState)
    meter: tuple[int, int, str] | None = (4, 4, "")
    unit: Fraction = Fraction(1, 8)
    bars: list[Bar] = field(default_factory=list)
    bar: Bar = field(default_factory=Bar)
    notes: list[Sounding] = field(default_factory=list)
    accidentals: dict[tuple[int, int], int] = field(default_factory=dict)
    marks: list[str] = field(default_factory=list)
    dynamic: str = ""
    hairpin: str = ""
    words: list[tuple[str, bool]] = field(default_factory=list)
    slurs: int = 0
    tuplet: tuple[int, int, int] | None = None
    """The tuplet running: (notes, in the time of, notes still to come)."""
    tuplet_first: bool = False
    broken: Fraction = Fraction(1)
    """What the next note's length is multiplied by, after a broken rhythm."""
    ending_open: bool = False
    next_ending: str = ""
    next_repeat: bool = False
    overlay: bool = False
    """Whether notes after ``&`` are being passed over, until the bar line."""
    line: list[Sounding] = field(default_factory=list)
    """The notes of the music line just read, for the lyrics under it."""
    continued: set[int] = field(default_factory=set)
    """The notes tied from the note before, which take no syllable."""
    verse: int = 0
    started: bool = False

    @property
    def last(self) -> Sounding | None:
        return self.notes[-1] if self.notes else (self._previous_last())

    def _previous_last(self) -> Sounding | None:
        for bar in reversed(self.bars):
            notes = bar.voices.get("1", [])
            if notes:
                return notes[-1]
        return None

    def tied(self, step: int, octave: int, otherwise: int) -> int:
        """The alteration of the note tied to here on this line or space, or ``otherwise``."""
        finished = self.bars[-1].voices.get("1", []) if self.bars else []
        before = chain(reversed(self.notes), reversed(finished))
        last = next((note for note in before if not note.grace), None)
        if last is None:
            return otherwise
        return next(
            (
                pitch.alter
                for pitch, tie in zip(last.pitches, last.ties, strict=False)
                if tie and (pitch.step, pitch.octave) == (step, octave)
            ),
            otherwise,
        )


class _Tune:
    """One tune, read line by line."""

    def __init__(self, lines: list[str]) -> None:
        self.header: dict[str, str] = {}
        self.voices: dict[str, _Voice] = {}
        self.default = _Voice()
        self.meter_seen = False
        self.unit_seen = False
        self.tempo: Tempo | None = None
        self.voice: _Voice | None = None
        self.in_body = False
        self._signs = self._sign_readers()
        for line in lines:
            self._line(line)

    # Fields --------------------------------------------------------------------------------

    def _line(self, line: str) -> None:
        if line.startswith("%"):
            return
        field_found = _FIELD.fullmatch(line.rstrip())
        if field_found and (not self.in_body or field_found.group(1) in "KLMQVwWTPNRZIrs+"):
            self._field(field_found.group(1), _strip_comment(field_found.group(2)).strip())
            return
        if not self.in_body:
            return
        self._music(line)

    def _field(self, name: str, value: str) -> None:
        if not self.in_body and name in "TC":
            self._credit(name, value)
            return
        handler = {
            "M": lambda: self._set_meter(_meter(value)),
            "L": lambda: self._set_unit(_fraction(value)),
            "Q": lambda: self._set_tempo(_tempo(value, self._current().unit)),
            "K": lambda: self._set_key(_key(value)),
            "V": lambda: self._choose_voice(value),
            "w": lambda: self._lyrics(value) if self.in_body else None,
        }.get(name)
        if handler is not None:
            handler()

    def _credit(self, name: str, value: str) -> None:
        """A title (the second is the subtitle) or a composer, of whom there may be several."""
        if name == "T":
            self.header.setdefault("subtitle" if "title" in self.header else "title", value)
        else:
            have = self.header.get("composer")
            self.header["composer"] = f"{have}, {value}" if have else value

    def _set_unit(self, unit: Fraction | None) -> None:
        if unit is not None:
            self.unit_seen = True
            for voice in self._affected():
                voice.unit = unit

    def _set_tempo(self, tempo: Tempo | None) -> None:
        if tempo is not None and not self.in_body:
            self.tempo = tempo
        elif tempo is not None:
            self._current().bar.tempo = tempo

    def _affected(self) -> list[_Voice]:
        """The voices a field changes: every voice in the header, the current one after."""
        if not self.in_body:
            return [self.default, *self.voices.values()]
        return [self._current()]

    def _set_meter(self, meter: tuple[int, int, str] | None) -> None:
        if not self.in_body:
            self.meter_seen = True
        for voice in self._affected():
            voice.meter = meter
            if self.in_body and meter is not None:
                voice.bar.time = meter

    def _set_key(self, state: _KeyState) -> None:
        """A key, and a clef with it; the first ``K:`` ends the header."""
        for voice in self._affected():
            clef = state.clef or voice.key.clef
            voice.key = replace(state, clef=clef)
            if self.in_body:
                voice.bar.key = state.key
                if state.clef is not None:
                    voice.bar.clefs[1] = state.clef
        if not self.in_body:
            self._begin_body()

    def _begin_body(self) -> None:
        self.in_body = True
        if not self.unit_seen:
            meter = self.default.meter
            short = meter is not None and Fraction(meter[0], meter[1]) < Fraction(3, 4)
            unit = Fraction(1, 16) if short else Fraction(1, 8)
            for voice in [self.default, *self.voices.values()]:
                voice.unit = unit

    def _choose_voice(self, value: str) -> None:
        words = value.split()
        if not words:
            return
        name = words[0]
        voice = self.voices.get(name)
        if voice is None:
            voice = replace(
                self.default,
                bars=[],
                bar=Bar(),
                notes=[],
                accidentals={},
                marks=[],
                words=[],
                line=[],
                continued=set(),
                key=replace(self.default.key),
            )
            voice.name = name
            self.voices[name] = voice
        named = re.search(r'(?:name|nm)\s*=\s*"([^"]*)"', value)
        if named:
            voice.name = named.group(1)
        clef = _clef(re.sub(r'"[^"]*"', "", value).split()[1:])
        if clef is not None:
            voice.key = replace(voice.key, clef=clef)
            if voice.started:
                voice.bar.clefs[1] = clef
        if self.in_body:
            self.voice = voice

    def _current(self) -> _Voice:
        if self.voice is not None:
            return self.voice
        if self.in_body and self.voices:
            self.voice = next(iter(self.voices.values()))
            return self.voice
        if self.in_body:
            self.voices["1"] = self.default
            self.voice = self.default
            return self.voice
        return self.default

    # Music ---------------------------------------------------------------------------------

    def _music(self, line: str) -> None:
        voice = self._current()
        voice.line = []
        voice.verse = 0
        index = 0
        while index < len(line):
            index = self._token(line, index)

    def _token(self, line: str, at: int) -> int:
        """Read the sign at ``at`` and return where the next one begins."""
        if line[at] == "%":
            return len(line)
        found = self._structure(line, at)
        if found is not None:
            return found
        voice = self._current()
        if voice.overlay:
            return at + 1
        sign = self._signs.get(line[at])
        if sign is not None:
            return sign(line, at)
        if line[at] in _DECORATIONS:
            voice.marks.append(_DECORATIONS[line[at]])
            return at + 1
        return self._sounding(line, at)

    def _sign_readers(self) -> dict[str, Callable[[str, int], int]]:
        """What reads each sign that begins with one character of its own: built once a tune."""
        return {
            "&": self._overlay,
            '"': self._quoted,
            "!": self._named,
            "+": self._named,
            "(": self._opening,
            ")": self._slur_end,
            "{": self._grace_group,
            "-": self._tie,
            "<": self._broken_sign,
            ">": self._broken_sign,
            "[": self._chord,
        }

    def _structure(self, line: str, at: int) -> int | None:
        """An inline field, a bar line or a numbered ending; None for anything else."""
        inline = _INLINE.match(line, at)
        if inline:
            self._field(inline.group(1), inline.group(2).strip())
            return inline.end()
        bar = _BAR.match(line, at)
        if bar:
            end = bar.end()
            ending = _ENDING.match(line, end) if line[end : end + 1] not in ("", " ") else None
            if ending and (line[end] == "[" or line[end].isdigit()):
                end = ending.end()
            self._bar_line(bar.group(), ending.group(1) if ending else "")
            return end
        ending = _ENDING.match(line, at) if line[at : at + 2].startswith("[") else None
        if ending and line[at + 1 : at + 2].isdigit():
            self._bar_line("", ending.group(1))
            return ending.end()
        return None

    def _overlay(self, line: str, at: int) -> int:
        self._current().overlay = True
        return at + 1

    def _quoted(self, line: str, at: int) -> int:
        end = line.find('"', at + 1)
        end = len(line) if end < 0 else end
        self._annotation(line[at + 1 : end])
        return end + 1

    def _named(self, line: str, at: int) -> int:
        end = line.find(line[at], at + 1)
        if end < 0:
            return at + 1
        self._decoration(line[at + 1 : end])
        return end + 1

    def _opening(self, line: str, at: int) -> int:
        """A tuplet, ``(3``, or the start of a slur."""
        tuplet = _TUPLET.match(line, at)
        if tuplet:
            self._start_tuplet(*tuplet.groups())
            return tuplet.end()
        self._current().slurs += 1
        return at + 1

    def _slur_end(self, line: str, at: int) -> int:
        last = self._current().last
        if last is not None:
            last.slur_stops += 1
        return at + 1

    def _grace_group(self, line: str, at: int) -> int:
        end = line.find("}", at)
        end = len(line) if end < 0 else end
        self._graces(line[at + 1 : end])
        return end + 1

    def _tie(self, line: str, at: int) -> int:
        last = self._current().last
        if last is not None and last.pitches:
            last.ties = (True,) * len(last.pitches)
        return at + 1

    def _broken_sign(self, line: str, at: int) -> int:
        count = len(line[at:]) - len(line[at:].lstrip(line[at]))
        self._broken(line[at], count)
        return at + count

    def _sounding(self, line: str, at: int) -> int:
        """A note, a rest or bar rests; anything else is passed over."""
        voice = self._current()
        note = _NOTE.match(line, at)
        if note:
            pitch = self._pitch(note.group(1), note.group(2), note.group(3))
            self._add(voice.unit * _multiplier(*note.group(4, 5, 6)), (pitch,))
            return note.end()
        rest = _REST.match(line, at)
        if rest:
            self._add(voice.unit * _multiplier(*rest.group(2, 3, 4)), ())
            return rest.end()
        bar_rest = _BAR_REST.match(line, at)
        if bar_rest:
            self._bar_rests(int(bar_rest.group(2) or 1))
            return bar_rest.end()
        return at + 1

    def _annotation(self, text: str) -> None:
        """Words in quotes: above or below with ``^`` and ``_``; chord symbols are left out."""
        if text[:1] in "^<>@":
            self._current().words.append((text[1:], False))
        elif text[:1] == "_":
            self._current().words.append((text[1:], True))

    def _decoration(self, name: str) -> None:
        voice = self._current()
        if name in _DYNAMICS:
            voice.dynamic = name
        elif name in _HAIRPINS:
            voice.hairpin = _HAIRPINS[name]
        elif name in _NAMED:
            voice.marks.append(_NAMED[name])
        elif name in _WORDS:
            voice.words.append((_WORDS[name], False))

    def _start_tuplet(self, notes: str, time: str | None, count: str | None) -> None:
        voice = self._current()
        p = int(notes)
        if p < 2:
            return
        compound = voice.meter is not None and voice.meter[0] % 3 == 0 and voice.meter[0] > 3
        q = int(time) if time else {2: 3, 3: 2, 4: 3, 6: 2, 8: 3}.get(p, 3 if compound else 2)
        if q < 1:
            return  # notes in the time of none: read as plain notes
        voice.tuplet = (p, q, int(count) if count else p)
        voice.tuplet_first = True

    def _broken(self, sign: str, count: int) -> None:
        voice = self._current()
        last = voice.last
        if last is None:
            return
        shorter = Fraction(1, 2**count)
        longer = 2 - shorter
        first, second = (longer, shorter) if sign == ">" else (shorter, longer)
        last.length *= first
        voice.broken = second

    def _pitch(self, accidental: str | None, letter: str, marks: str) -> Pitch:
        voice = self._current()
        step = _STEPS.index(letter.upper())
        octave = (5 if letter.islower() else 4) + marks.count("'") - marks.count(",")
        if accidental is not None:
            alter = _ACCIDENTALS[accidental]
            voice.accidentals[(step, octave)] = alter
        else:
            alter = voice.accidentals.get((step, octave), voice.key.alters.get(step, 0))
            # A note tied to is the same note: its accidental goes with it over a bar line.
            alter = voice.tied(step, octave, alter)
        return Pitch(step, alter, octave)

    def _chord(self, line: str, at: int) -> int:
        end = line.find("]", at)
        if end < 0:
            return at + 1
        voice = self._current()
        pitches: list[Pitch] = []
        ties: list[bool] = []
        length: Fraction | None = None
        for found in re.finditer(
            r"(\^\^|\^|__|_|=)?([A-Ga-g])([',]*)(\d*)(/*)(\d*)(-?)", line[at + 1 : end]
        ):
            pitches.append(self._pitch(*found.group(1, 2, 3)))
            ties.append(bool(found.group(7)))
            if length is None:
                length = _multiplier(*found.group(4, 5, 6))
        after = re.match(r"(\d*)(/*)(\d*)", line[end + 1 :])
        assert after is not None
        if not pitches:
            return end + 1 + after.end()
        self._add(voice.unit * (length or 1) * _multiplier(*after.groups()), tuple(pitches))
        last = voice.last
        if last is not None and any(ties):
            last.ties = tuple(ties)
        return end + 1 + after.end()

    def _graces(self, text: str) -> None:
        voice = self._current()
        slash = text.startswith("/")
        for found in _NOTE.finditer(text):
            pitch = self._pitch(*found.group(1, 2, 3))
            shown = Duration.from_length(voice.unit * _multiplier(*found.group(4, 5, 6)))
            voice.notes.append(
                Sounding(
                    Fraction(0),
                    (pitch,),
                    shown=shown or Duration(3),
                    grace=True,
                    grace_slash=slash,
                )
            )

    def _add(self, length: Fraction, pitches: tuple[Pitch, ...]) -> None:
        """A note, a chord or a rest, with what waits for it."""
        voice = self._current()
        voice.started = True
        last = voice.last
        length *= voice.broken
        voice.broken = Fraction(1)
        note = Sounding(
            length,
            pitches,
            marks=tuple(voice.marks),
            dynamic=voice.dynamic,
            hairpin=voice.hairpin,
            words=tuple(voice.words),
            slur_starts=voice.slurs,
        )
        if voice.tuplet is not None:
            p, q, left = voice.tuplet
            note.length = length * Fraction(q, p)
            note.tuplet = (p, q)
            note.tuplet_start = voice.tuplet_first
            voice.tuplet_first = False
            note.tuplet_stop = left == 1
            voice.tuplet = (p, q, left - 1) if left > 1 else None
        if max(length, note.length) > LONGEST_NOTE:
            raise AbcError(
                N_("a note longer than {count} whole notes cannot be read"), count=LONGEST_NOTE
            )
        voice.marks, voice.words = [], []
        voice.dynamic, voice.hairpin, voice.slurs = "", "", 0
        voice.notes.append(note)
        if last is not None and last.pitches and last.ties and all(last.ties):
            voice.continued.add(id(note))
        voice.line.append(note)

    def _bar_rests(self, count: int) -> None:
        voice = self._current()
        meter = voice.meter
        length = Fraction(meter[0], meter[1]) if meter else Fraction(1)
        if len(voice.bars) + count > MOST_BARS:
            raise AbcError(N_("a tune longer than {count} bars cannot be read"), count=MOST_BARS)
        for number in range(count):
            if number:
                self._close(voice)
            voice.notes.append(Sounding(length, (), whole_bar=True))
            voice.started = True

    def _bar_line(self, sign: str, ending: str) -> None:
        voice = self._current()
        voice.overlay = False
        start = sign.endswith(":") or sign == "::"
        end = sign.startswith(":")
        thick = sign not in ("", "|") or ending
        if voice.notes:
            voice.bar.repeat_end = end
            voice.bar.style = {"||": "light-light", "|]": "light-heavy"}.get(sign.strip(":"), "")
            if voice.ending_open and thick:
                voice.bar.ending_stop = True
                voice.ending_open = False
            self._close(voice)
        elif end and voice.bars:
            voice.bars[-1].repeat_end = True
            if voice.ending_open:
                voice.bars[-1].ending_stop = True
                voice.ending_open = False
        elif voice.ending_open and ending and voice.bars:
            voice.bars[-1].ending_stop = True
            voice.ending_open = False
        if start:
            voice.bar.repeat_start = True
        if ending:
            voice.bar.ending = ending.replace("-", ",")
            voice.ending_open = True

    def _close(self, voice: _Voice) -> None:
        """End the bar being filled and begin the next."""
        if len(voice.bars) >= MOST_BARS:
            raise AbcError(N_("a tune longer than {count} bars cannot be read"), count=MOST_BARS)
        bar = voice.bar
        if not voice.bars:
            bar.key = bar.key or voice.key.key
            bar.time = bar.time or voice.meter
            if voice.key.clef is not None:
                bar.clefs.setdefault(1, voice.key.clef)
            if self.tempo is not None and voice is next(iter(self.voices.values()), None):
                bar.tempo = bar.tempo or self.tempo
            meter = voice.meter
            played = sum((note.length for note in voice.notes), Fraction(0))
            bar.pickup = meter is not None and 0 < played < Fraction(meter[0], meter[1])
        bar.voices = {"1": _notated(voice.notes)}
        voice.bars.append(bar)
        voice.bar = Bar()
        voice.notes = []
        voice.accidentals = {}

    def _lyrics(self, text: str) -> None:
        """A ``w:`` line: syllables under the notes of the music line above it."""
        voice = self._current()
        voice.verse += 1
        sung = [
            note
            for note in voice.line
            if note.pitches and not note.grace and id(note) not in voice.continued
        ]
        place = 0
        previous: tuple[Sounding, int] | None = None
        for token, hyphen_before, hyphen_after in _syllables(text):
            if token == "|":
                continue
            if place >= len(sung):
                break
            note = sung[place]
            place += 1
            if token == "*":
                continue
            if token == "_":
                if previous is not None:
                    owner, index = previous
                    verse, words, syllabic, _extend = owner.lyrics[index]
                    lyrics = list(owner.lyrics)
                    lyrics[index] = (verse, words, syllabic, True)
                    owner.lyrics = tuple(lyrics)
                continue
            syllabic = {
                (False, False): "single",
                (False, True): "begin",
                (True, True): "middle",
                (True, False): "end",
            }[(hyphen_before, hyphen_after)]
            note.lyrics = (*note.lyrics, (voice.verse, token, syllabic, False))
            previous = (note, len(note.lyrics) - 1)

    def musicxml(self) -> bytes:
        if not self.in_body:
            raise AbcError(N_("the tune has no K: line"))
        parts = []
        for voice in self.voices.values() or [self.default]:
            if voice.notes:
                self._close(voice)
            if voice.ending_open and voice.bars:
                voice.bars[-1].ending_stop = True
            if voice.bars:
                name = voice.name if voice.name not in self.voices else ""
                _keep_first_endings_inside(voice.bars)
                parts.append(Part(name=name, bars=voice.bars))
        if not parts:
            title = self.header.get("title", "")
            if not title:
                raise AbcError(N_("the tune holds no notes"))
            raise AbcError(N_("the tune {title} holds no notes"), title=repr(title))
        return to_musicxml(parts, self.header)


def _keep_first_endings_inside(bars: list[Bar]) -> None:
    """Read ``:|[1 ... :|[2`` as ``|[1 ... :|[2``.

    Some tunes also mark a repeat just before the first ending, which would close the
    repeat that the ending belongs to.
    """
    for index in range(1, len(bars)):
        if bars[index - 1].repeat_end and bars[index].ending.split(",")[0] == "1":
            last = next((bar for bar in bars[index:] if bar.ending_stop), None)
            if last is not None and last.repeat_end:
                bars[index - 1].repeat_end = False
                bars[index].repeat_start = False  # written "::[1"


def _strip_comment(text: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", text)


def _syllables(text: str) -> list[tuple[str, bool, bool]]:
    """The syllables of a ``w:`` line, each with whether a hyphen stands before and after it."""
    text = _strip_comment(text).replace("\\-", "\x00")
    found: list[tuple[str, bool, bool]] = []
    for match in re.finditer(r"[^\s\-_*|]+|[_*|]|-+", text):
        token = match.group()
        if token.startswith("-"):
            if found and found[-1][0] not in "_*|":
                words, before, _after = found[-1]
                found[-1] = (words, before, True)
            # each hyphen after the first skips a note
            for _extra in range(len(token) - 1):
                found.append(("*", False, False))
            continue
        before = bool(found) and found[-1][2]
        found.append((token.replace("~", " ").replace("\x00", "-"), before, False))
    return found


def _notated(notes: list[Sounding]) -> list[Sounding]:
    """The notes, those lasting no note value cut into tied ones that do."""
    found: list[Sounding] = []
    for note in notes:
        plain = note.length * (Fraction(*note.tuplet) if note.tuplet else 1)
        if note.grace or note.whole_bar or Duration.from_length(plain) is not None:
            found.append(note)
            continue
        values = note_values(plain) or [Duration(7)]
        for index, value in enumerate(values):
            last = index == len(values) - 1
            ratio = Fraction(note.tuplet[1], note.tuplet[0]) if note.tuplet else Fraction(1)
            piece = replace(
                note,
                length=value.length * ratio,
                shown=value,
                ties=note.ties if last else (True,) * len(note.pitches),
                tuplet_start=note.tuplet_start and index == 0,
                tuplet_stop=note.tuplet_stop and last,
                slur_stops=note.slur_stops if last else 0,
                slur_starts=note.slur_starts if index == 0 else 0,
                lyrics=note.lyrics if index == 0 else (),
            )
            if index:
                piece = replace(piece, marks=(), dynamic="", hairpin="", words=())
            found.append(piece)
    return found


__all__ = ["AbcError", "abc_to_musicxml", "read_abc"]
