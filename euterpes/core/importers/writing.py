r"""Writing a score model as LilyPond text.

Importers build a score model; this writes it out, so an imported piece becomes plain LilyPond
that the user can read and edit like anything typed by hand. Pitches are written in Dutch note
names inside ``\fixed c'`` (a name without marks is in the octave of middle C), one bar per
line with a bar check at its end.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.importers.notate import pieces
from euterpes.core.model import (
    Barline,
    Clef,
    Event,
    EventKind,
    GroupKind,
    Note,
    Score,
    Staff,
    TempoMark,
    Voice,
)
from euterpes.core.pitch import Key, Pitch

FIXED_OCTAVE = 4
"""The octave of a note name without marks inside ``\\fixed c'``."""

_STEP_NAMES = "cdefgab"
_SUFFIXES = {-2: "eses", -1: "es", 0: "", 1: "is", 2: "isis"}
_SHORT = {(2, -1): "es", (2, -2): "eses", (5, -1): "as", (5, -2): "ases"}
CLEF_NAMES = {
    Clef.TREBLE: "treble",
    Clef.BASS: "bass",
    Clef.ALTO: "alto",
    Clef.TENOR: "tenor",
    Clef.TREBLE_8VB: '"treble_8"',
}
_BARS = {
    Barline.DOUBLE: "||",
    Barline.FINAL: "|.",
    Barline.REPEAT_START: ".|:",
    Barline.REPEAT_END: ":|.",
    Barline.REPEAT_END_START: ":|.|:",
}
_MODES = {0: "major", -3: "minor"}
_ARTICULATIONS = {
    "staccato": "-.",
    "accent": "->",
    "tenuto": "--",
    "marcato": "-^",
    "staccatissimo": "-!",
    "portato": "-_",
}


def write_name(pitch: Pitch) -> str:
    """The Dutch name of a pitch without octave marks: ``cis``, ``es``, ``bes``."""
    return _SHORT.get((pitch.step, pitch.alter)) or _STEP_NAMES[pitch.step] + _SUFFIXES[pitch.alter]


def write_pitch(pitch: Pitch) -> str:
    r"""A pitch with its octave marks inside ``\fixed c'``: ``c'`` is C5, ``c,`` C3."""
    marks = pitch.octave - FIXED_OCTAVE
    return write_name(pitch) + ("'" * marks if marks > 0 else "," * -marks)


def write_duration(duration: Duration) -> str:
    r"""A duration as LilyPond writes it: ``4``, ``8.``, ``\breve``, ``1*3/4``."""
    base = {-1: "\\breve", -2: "\\longa", -3: "\\maxima"}.get(
        duration.log2, str(2 ** max(duration.log2, 0))
    )
    text = base + "." * duration.dots
    multiplier = duration.multiplier
    if multiplier != 1:
        text += f"*{multiplier.numerator}" + (
            f"/{multiplier.denominator}" if multiplier.denominator > 1 else ""
        )
    return text


def write_key(key: Key) -> str:
    r"""A key signature: ``\key g \major``."""
    mode = _MODES.get(_mode_offset(key.mode), "major")
    tonic_fifths = key.fifths - (-3 if mode == "minor" else 0)
    tonic = _tonic_of(tonic_fifths)
    return f"\\key {write_name(tonic)} \\{mode}"


def _mode_offset(mode: str) -> int:
    return -3 if mode in ("minor", "aeolian") else 0


def _tonic_of(fifths: int) -> Pitch:
    """The major tonic with this many sharps (positive) or flats (negative)."""
    step = (fifths * 4) % 7  # each fifth up is four steps up
    return Pitch(step, Key(fifths).alteration(step), FIXED_OCTAVE)


def write_score(score: Score) -> str:
    """The whole score as a LilyPond file."""
    lines = ['\\version "2.26.0"', ""]
    fields = [(name, value) for name, value in score.header if value]
    if fields:
        lines.append("\\header {")
        lines.extend(f'  {name} = "{_escape(value)}"' for name, value in fields)
        lines += ["}", ""]
    lines.append("\\score {")
    lines.append("  <<")
    for block in _staff_blocks(score):
        lines.extend("    " + line for line in block)
    lines.append("  >>")
    lines += ["  \\layout { }", "  \\midi { }", "}", ""]
    return "\n".join(lines)


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _staff_blocks(score: Score) -> Iterator[list[str]]:
    """The text of every staff, groups wrapped in a piano staff or a staff group."""
    grouped = {staff: group for group in score.groups for staff in group.staves}
    done: set[int] = set()
    for staff in score.staves:
        if staff.number in done:
            continue
        group = grouped.get(staff.number)
        if group is None:
            done.add(staff.number)
            yield _staff_text(score, staff)
            continue
        kind = "PianoStaff" if group.kind is GroupKind.BRACE else "StaffGroup"
        block = [f"\\new {kind} <<"]
        for number in group.staves:
            done.add(number)
            block.extend("  " + line for line in _staff_text(score, score.staves[number]))
        block.append(">>")
        yield block


def _staff_text(score: Score, staff: Staff) -> list[str]:
    voices = [voice for voice in staff.voices if voice.events] or [Voice(0, ())]
    name = f' = "{_escape(staff.name)}"' if staff.name else ""
    first = staff.number == 0
    if len(voices) == 1:
        body = _VoiceWriter(score, staff, voices[0], directives=True, global_marks=first).lines()
        return [f"\\new Staff{name} \\fixed c' {{", *("  " + line for line in body), "}"]
    lines = [f"\\new Staff{name} \\fixed c' <<"]
    for index, voice in enumerate(voices):
        number = voice.number or index + 1
        writer = _VoiceWriter(
            score, staff, voice, directives=index == 0, global_marks=first and index == 0
        )
        command = ("\\voiceOne", "\\voiceTwo", "\\voiceThree", "\\voiceFour")[min(number, 4) - 1]
        lines.append(f"  \\new Voice {{ {command}")
        lines.extend("    " + line for line in writer.lines())
        lines.append("  }")
    lines.append(">>")
    return lines


class _VoiceWriter:
    """Writes one voice, bar by bar, with the staff's changes and the score's marks in place."""

    def __init__(
        self, score: Score, staff: Staff, voice: Voice, directives: bool, global_marks: bool
    ) -> None:
        self.score = score
        self.staff = staff
        self.voice = voice
        self.directives = directives
        self.global_marks = global_marks
        self._bar_lines = [bar.end for bar in self.score.bars]
        self._previous: Duration | None = None
        self._line: list[str] = []
        self._lines: list[str] = []
        self._cursor = Fraction(0)
        self._pending = self._marks()

    def lines(self) -> list[str]:
        """The text of the voice."""
        self._emit_marks(Fraction(0))
        if self.score.bars and self.score.bars[0].number == 0 and self.global_marks:
            self._line.append(
                f"\\partial {write_duration(_as_duration(self.score.bars[0].length))}"
            )
        events = list(self.voice.events)
        index = 0
        while index < len(events):
            event = events[index]
            self._emit_marks(event.onset)
            self._fill(event.onset)
            if event.tuplet is not None and not event.grace:
                index = self._tuplet(events, index)
                continue
            self._write_event(event)
            index += 1
        self._emit_marks(self.score.length)
        self._fill(self.score.length)
        if self._line:
            self._lines.append(" ".join(self._line))
        return self._lines

    def _marks(self) -> list[tuple[Fraction, int, str]]:
        """Changes to write, by position: time, key, clef, tempo and bar lines."""
        found: list[tuple[Fraction, int, str]] = []
        if self.directives:
            found += [
                (change.position, 1, f"\\clef {CLEF_NAMES[change.clef]}")
                for change in self.staff.clefs
            ]
            found += [
                (change.position, 2, write_key(change.key))
                for change in self.staff.keys
                if change.position > 0 or change.key.fifths
            ]
        if self.global_marks:
            found += [
                (change.position, 0, f"\\time {change.time.numerator}/{change.time.denominator}")
                for change in self.score.times
            ]
            found += [(mark.position, 3, _tempo(mark)) for mark in self.score.tempos]
            found += [
                (bar.end, 4, f'\\bar "{_BARS[bar.barline]}"')
                for bar in self.score.bars
                if bar.barline in _BARS
            ]
        return sorted(found)

    def _emit_marks(self, position: Fraction) -> None:
        while self._pending and self._pending[0][0] <= position:
            at, _order, text = self._pending.pop(0)
            if at < position:
                self._fill(at)
            self._line.append(text)

    def _fill(self, position: Fraction) -> None:
        """Rests (in the first voice) or skips (in others) up to a position."""
        if position <= self._cursor:
            return
        word = "r" if self.directives else "s"
        for piece in pieces(self._cursor, position - self._cursor, self._bar_lines):
            self._word(word, piece.duration)
            self._advance(piece.onset + piece.length)
        self._cursor = position

    def _write_event(self, event: Event, check: bool = True) -> None:
        if event.kind is EventKind.NOTE:
            text = _chord_text(event.notes)
        elif event.kind is EventKind.MEASURE_REST:
            text = "R"
        else:
            text = "s" if event.kind is EventKind.SKIP else "r"
        if event.grace:
            self._line.append(f"\\grace {text}{write_duration(event.duration)}")
            self._previous = event.duration  # a grace note's duration is inherited too
            return
        self._word(text, event.duration, _after(event))
        self._advance(event.end, check)

    def _tuplet(self, events: Sequence[Event], start: int) -> int:
        tuplet = events[start].tuplet
        assert tuplet is not None
        self._line.append(f"\\tuplet {tuplet.numerator}/{tuplet.denominator} {{")
        index = start
        while index < len(events) and events[index].tuplet == tuplet:
            self._write_event(events[index], check=False)
            index += 1
        self._line.append("}")
        self._advance(self._cursor)
        return index

    def _word(self, text: str, duration: Duration, after: str = "") -> None:
        written = "" if duration == self._previous else write_duration(duration)
        self._previous = duration
        self._line.append(text + written + after)

    def _advance(self, position: Fraction, check: bool = True) -> None:
        """Move on to a position; at a bar line, end the line with a bar check."""
        self._cursor = max(self._cursor, position)
        if check and position in self._bar_lines:
            self._line.append("|")
            self._lines.append(" ".join(self._line))
            self._line = []


def _chord_text(notes: Sequence[Note]) -> str:
    if len(notes) == 1:
        note = notes[0]
        return write_pitch(note.pitch) + ("!" if note.forced_accidental else "")
    every_tied = all(note.tie for note in notes)
    inner = " ".join(
        write_pitch(note.pitch) + ("~" if note.tie and not every_tied else "") for note in notes
    )
    return f"<{inner}>"


def _after(event: Event) -> str:
    """What follows a note's duration: its tie, articulations and dynamic."""
    text = ""
    if event.notes and (
        all(note.tie for note in event.notes) if len(event.notes) > 1 else event.notes[0].tie
    ):
        text += "~"
    for name in event.articulations:
        text += _ARTICULATIONS.get(name, f"\\{name}")
    if event.dynamic:
        text += f"\\{event.dynamic}"
    return text


def _tempo(mark: TempoMark) -> str:
    words = f'"{_escape(mark.text)}" ' if mark.text else ""
    if mark.per_minute is None:
        return f"\\tempo {words}".rstrip()
    return f"\\tempo {words}{write_duration(_as_duration(mark.beat))} = {round(mark.per_minute)}"


def _as_duration(length: Fraction) -> Duration:
    """A plain or dotted duration for a length, or a whole note with a multiplier."""
    found = Duration.from_length(length)
    return found if found is not None else Duration(0, 0, length)
