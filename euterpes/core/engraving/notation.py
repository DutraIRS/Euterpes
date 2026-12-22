"""The rules of conventional notation the engraver follows, as small functions.

Staff positions count half staff spaces above the middle line: 0 is the middle line, 1 the
space above it, -2 the line below it. Lines are at even positions.
"""

from __future__ import annotations

import itertools
from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction

from euterpes.core.bars import is_continuation
from euterpes.core.duration import Duration
from euterpes.core.model import BeamMark, Clef, Event, EventKind, Note, Score, TimeSignature
from euterpes.core.pitch import Key, Pitch
from euterpes.core.timing import beat_unit

STAFF_LINES = 5
TOP_LINE = 4
"""The staff position of the top line."""

MIDDLE_LINE = {
    Clef.TREBLE: Pitch(6, 0, 4).diatonic,
    Clef.TREBLE_8VB: Pitch(6, 0, 3).diatonic,
    Clef.BASS: Pitch(1, 0, 3).diatonic,
    Clef.ALTO: Pitch(0, 0, 4).diatonic,
    Clef.TENOR: Pitch(5, 0, 3).diatonic,
}
"""The diatonic step each clef draws on the middle line."""

CLEF_GLYPHS = {
    Clef.TREBLE: ("gClef", "gClefChange", -2),
    Clef.TREBLE_8VB: ("gClef8vb", "gClefChange", -2),
    Clef.BASS: ("fClef", "fClefChange", 2),
    Clef.ALTO: ("cClef", "cClefChange", 0),
    Clef.TENOR: ("cClef", "cClefChange", 2),
}
"""For each clef: its glyph, its smaller glyph for a change, and the line its origin sits on."""

_TREBLE_KEY = ((4, 1, 5, 2, -1, 3, 0), (0, 3, -1, 2, -2, 1, -3))
_KEY_POSITIONS = {
    Clef.TREBLE: _TREBLE_KEY,
    Clef.TREBLE_8VB: _TREBLE_KEY,
    Clef.BASS: tuple(tuple(position - 2 for position in row) for row in _TREBLE_KEY),
    Clef.ALTO: tuple(tuple(position - 1 for position in row) for row in _TREBLE_KEY),
    Clef.TENOR: ((-2, 2, -1, 3, 0, 4, 1), (1, 4, 0, 3, -1, 2, -2)),
}

ACCIDENTAL_GLYPHS = {
    -2: "accidentalDoubleFlat",
    -1: "accidentalFlat",
    0: "accidentalNatural",
    1: "accidentalSharp",
    2: "accidentalDoubleSharp",
}

_REST_GLYPHS = {
    -2: "restLonga",
    -1: "restDoubleWhole",
    0: "restWhole",
    1: "restHalf",
    2: "restQuarter",
    3: "rest8th",
    4: "rest16th",
    5: "rest32nd",
    6: "rest64th",
    7: "rest128th",
}
_FLAG_NAMES = {3: "8th", 4: "16th", 5: "32nd", 6: "64th", 7: "128th"}


def staff_position(pitch: Pitch, clef: Clef) -> int:
    """Where a pitch sits on a staff in a clef, in half spaces above the middle line."""
    return pitch.diatonic - MIDDLE_LINE[clef]


def pitch_at(position: int, clef: Clef, key: Key) -> Pitch:
    """The pitch on a staff position in a clef, with the accidental of the key signature."""
    diatonic = MIDDLE_LINE[clef] + position
    return Pitch.from_diatonic(diatonic, key.alteration(diatonic % 7))


def y_of(position: float, staff_top: float) -> float:
    """The y of a staff position on a staff whose top line is at ``staff_top``."""
    return staff_top + 2 - position / 2


def key_positions(key: Key, clef: Clef) -> tuple[int, ...]:
    """The staff positions of the accidentals of a key signature, in the order they are written."""
    row = _KEY_POSITIONS[clef][0 if key.fifths > 0 else 1]
    return row[: min(abs(key.fifths), len(row))]


def key_glyph(key: Key) -> str:
    """The accidental a key signature is written with."""
    return ACCIDENTAL_GLYPHS[1 if key.fifths > 0 else -1]


def notehead(duration: Duration) -> str:
    """The note head for a note value."""
    if duration.log2 <= -1:
        return "noteheadDoubleWhole"
    return (
        ("noteheadWhole", "noteheadHalf")[duration.log2] if duration.log2 < 2 else "noteheadBlack"
    )


def head_of(duration: Duration, harmonic: bool, head_log: int | None = None) -> str:
    """The note head of one note: an open diamond for a harmonic, as LilyPond draws it."""
    if not harmonic and head_log is not None:
        return ("noteheadWhole", "noteheadHalf", "noteheadBlack")[min(max(head_log, 0), 2)]
    if not harmonic:
        return notehead(duration)
    return "noteheadDiamondWhole" if duration.log2 <= 0 else "noteheadDiamondHalf"


def has_stem(duration: Duration) -> bool:
    """Whether notes of this value have a stem."""
    return duration.log2 >= 1


def rest_glyph(duration: Duration) -> str:
    """The rest for a note value."""
    return _REST_GLYPHS[min(max(duration.log2, -2), 7)]


def rest_position(duration: Duration) -> int:
    """The staff position a rest's origin sits on: a whole rest hangs from the fourth line."""
    return 2 if duration.log2 == 0 else 0


def flag_glyph(duration: Duration, up: bool) -> str | None:
    """The flag of an unbeamed note, or None for values without one."""
    name = _FLAG_NAMES.get(duration.log2)
    return None if name is None else f"flag{name}{'Up' if up else 'Down'}"


def beam_count(duration: Duration) -> int:
    """How many beams a note of this value takes: one for a quaver, two for a semiquaver."""
    return max(duration.log2 - 2, 0)


def ledger_positions(position: int) -> range:
    """The ledger lines a note at this position needs, outward from the staff."""
    if position > TOP_LINE + 1:
        return range(TOP_LINE + 2, position + 1, 2)
    if position < -TOP_LINE - 1:
        return range(-TOP_LINE - 2, position - 1, -2)
    return range(0)


def stem_up(positions: Sequence[int], voice: int) -> bool:
    """Whether stems point up, by the voice or by the note farthest from the middle line.

    Upper voices of a passage in several voices point up and lower ones down. Otherwise the
    note farthest from the middle line decides, and a tie means down.
    """
    if voice > 0:
        return voice % 2 == 1
    return max(positions) + min(positions) < 0


def second_sides(positions: Sequence[int], up: bool) -> list[bool]:
    """For the notes of a chord, whether each head sits on the far side of the stem.

    Of two notes a second apart, one head goes to the other side, so the heads do not overlap.
    The result follows the order of ``positions``.
    """
    order = sorted(range(len(positions)), key=lambda index: positions[index], reverse=not up)
    far = [False] * len(positions)
    previous: int | None = None
    for index in order:
        if (
            previous is not None
            and abs(positions[index] - positions[previous]) == 1
            and not far[previous]
        ):
            far[index] = True
        previous = index
    return far


def tied_over(events: Sequence[Event], index: int, note: Note) -> bool:
    """Whether a note continues a tie from the event before it in its voice."""
    if index == 0:
        return False
    before = events[index - 1]
    return before.end == events[index].onset and any(
        earlier.tie and earlier.pitch == note.pitch for earlier in before.notes
    )


@dataclass
class Accidentals:
    """Which accidentals to print on one staff, by the usual rule.

    The key signature applies everywhere. An accidental holds for the rest of its bar on its
    line or space and octave. A natural cancels. A note tied over from before prints none.
    """

    key: Key
    _bar: dict[tuple[int, int], int] = field(default_factory=dict)

    def new_bar(self) -> None:
        """Forget the accidentals of the bar that ended."""
        self._bar.clear()

    def new_key(self, key: Key) -> None:
        """Change the key signature, as a key change does."""
        self.key = key
        self._bar.clear()

    def shown(self, note: Note, tied: bool = False) -> int | None:
        """The alteration to print before a note, or None if it needs no accidental."""
        if tied:
            return None
        place = (note.pitch.step, note.pitch.octave)
        current = self._bar.get(place, self.key.alteration(note.pitch.step))
        self._bar[place] = note.pitch.alter
        if note.pitch.alter != current or note.forced_accidental or note.cautionary:
            return note.pitch.alter
        return None


@dataclass
class Reminders:
    """What the piano and modern styles remember to remind the player of.

    A note is reminded when it differs from the last one on its line or space in this bar or
    the one before, or from the last one of its name in any octave of this bar. The piano
    style shares one memory among the staves; the modern style keeps one for each.
    """

    _now: dict[tuple[int, int], int] = field(default_factory=dict)
    _before: dict[tuple[int, int], int] = field(default_factory=dict)
    _names: dict[int, int] = field(default_factory=dict)

    def new_bar(self) -> None:
        """Move on a bar: only the one just ended is still remembered."""
        self._before, self._now, self._names = self._now, {}, {}

    def due(self, note: Note) -> bool:
        """Whether a note needs a reminder, from what sounded before its moment."""
        pitch = note.pitch
        place = (pitch.step, pitch.octave)
        last = self._now.get(place, self._before.get(place))
        named = self._names.get(pitch.step)
        return any(earlier is not None and earlier != pitch.alter for earlier in (last, named))

    def keep(self, note: Note) -> None:
        """Remember a note that sounded."""
        self._now[(note.pitch.step, note.pitch.octave)] = note.pitch.alter
        self._names[note.pitch.step] = note.pitch.alter


def beamable(event: Event) -> bool:
    """Whether an event can be under a beam: a main note shorter than a crotchet."""
    return event.kind is EventKind.NOTE and not event.grace and event.duration.log2 >= 3


def beam_groups(events: Sequence[Event], score: Score) -> list[list[Event]]:
    r"""The groups of notes of one voice that are joined by beams.

    Beams written by hand win, and run on over a rest or a grace note. Under ``\autoBeamOff``
    they are the only beams. Otherwise notes are
    beamed within one beat of the metre (a crotchet in simple time, a dotted crotchet in compound
    time), never across a rest or a bar line. As in LilyPond, plain quavers run on further in 3/4
    (the whole bar) and in 4/4 (each half of it), while the beats they join hold nothing else.
    A group of one note takes a flag instead and is left out.
    """
    groups: list[list[Event]] = []
    current: list[Event] = []
    by_hand = False
    for index, event in enumerate(events):
        if not beamable(event):
            a_rest = event.kind is EventKind.REST and event.beam is not BeamMark.END
            passed = event.grace or a_rest
            if by_hand and passed and _closes(events[index + 1 :]):
                continue  # a beam written by hand runs on over it
            groups.append(current)
            current, by_hand = [], False
            continue
        if event.beam is BeamMark.OFF and not by_hand:
            groups.append(current)  # \autoBeamOff: a note is beamed only by hand
            current = []
            continue
        if event.beam is BeamMark.START:
            groups.append(current)
            current, by_hand = [], True
        elif (
            current
            and not by_hand
            and _beat_of(current[-1], score) != _beat_of(event, score)
            and not _quavers_run_on(current, events[index:], score)
        ):
            groups.append(current)
            current = []
        current.append(event)
        if event.beam is BeamMark.END:
            groups.append(current)
            current, by_hand = [], False
    groups.append(current)
    return [group for group in groups if len(group) > 1]


def _closes(rest: Sequence[Event]) -> bool:
    """Whether a beam written by hand is closed by what follows, before another is opened."""
    hand = (BeamMark.START, BeamMark.END)
    marks = (event.beam for event in rest if not event.grace and event.beam in hand)
    return next(marks, None) is BeamMark.END


_QUAVER_BEATS = {(3, 4): 3, (4, 4): 2}
"""The metres in which plain quavers are beamed over several beats, and over how many."""


def _quavers_run_on(group: Sequence[Event], rest: Sequence[Event], score: Score) -> bool:
    """Whether a beam of plain quavers goes on into the beat that ``rest`` begins."""
    bar, beat = _beat_of(rest[0], score)
    before = _beat_of(group[-1], score)
    if bar < 0 or before[0] != bar:
        return False
    time = score.time_at(score.bars[bar].start)
    beats = _QUAVER_BEATS.get((time.numerator, time.denominator), 1)
    if before[1] // beats != beat // beats:
        return False
    following = itertools.takewhile(
        lambda event: beamable(event) and _beat_of(event, score) == (bar, beat), rest
    )
    return all(event.duration.log2 == 3 and not event.tuplets for event in (*group, *following))


def _beat_of(event: Event, score: Score) -> tuple[int, int]:
    """The bar and the beat within it where an event starts."""
    bar = score.bar_at(event.onset)
    if bar is None:
        return (-1, -1)
    time = score.time_at(bar.start)
    lead = time.bar_length - bar.length if bar.number == 0 else Fraction(0)
    if is_continuation(score.bars, bar.index):  # beats count from where the whole bar began
        lead = bar.start - score.bars[bar.index - 1].start
    return bar.index, _beam_beat(time, event.onset - bar.start + lead)


_EIGHTH_BEATS = {2: (2,), 3: (3,), 4: (2, 2), 5: (3, 2)}
"""How LilyPond's default ``beatStructure`` groups the quavers of an n/8 metre, by n: 3/8 is
one group of three, 5/8 a group of three and one of two."""


def _beam_beat(time: TimeSignature, offset: Fraction) -> int:
    """The beat of a metre that ``offset`` (whole notes from the start of its bar) falls in."""
    shape = _EIGHTH_BEATS.get(time.numerator) if time.denominator == 8 else None
    if shape is None:
        return int(offset // beat_unit(time))
    edge = 0
    for number, size in enumerate(shape):
        edge += size
        if offset * 8 < edge:
            return number
    return len(shape) - 1
