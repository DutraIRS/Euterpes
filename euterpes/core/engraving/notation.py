"""The rules of conventional notation the engraver follows, as small functions.

Staff positions count half staff spaces above the middle line: 0 is the middle line, 1 the
space above it, -2 the line below it. Lines are at even positions.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from itertools import groupby

from euterpes.core.duration import Duration
from euterpes.core.engraving.metre_beams import by_the_metre
from euterpes.core.model import BeamMark, Clef, Event, EventKind, Note, Score
from euterpes.core.pitch import Key, Pitch

STAFF_LINES = 5
TOP_LINE = 4
"""The staff position of the top line."""

MIDDLE_LINE = {
    Clef.TREBLE: Pitch(6, 0, 4).diatonic,
    Clef.TREBLE_8VB: Pitch(6, 0, 3).diatonic,
    Clef.BASS: Pitch(1, 0, 3).diatonic,
    Clef.ALTO: Pitch(0, 0, 4).diatonic,
    Clef.TENOR: Pitch(5, 0, 3).diatonic,
    Clef.SOPRANO: Pitch(4, 0, 4).diatonic,
    Clef.MEZZOSOPRANO: Pitch(2, 0, 4).diatonic,
    Clef.BARITONE: Pitch(3, 0, 3).diatonic,
}
"""The diatonic step each clef draws on the middle line."""

CLEF_GLYPHS = {
    Clef.TREBLE: ("gClef", "gClefChange", -2),
    Clef.TREBLE_8VB: ("gClef8vb", "gClefChange", -2),
    Clef.BASS: ("fClef", "fClefChange", 2),
    Clef.ALTO: ("cClef", "cClefChange", 0),
    Clef.TENOR: ("cClef", "cClefChange", 2),
    Clef.SOPRANO: ("cClef", "cClefChange", -4),
    Clef.MEZZOSOPRANO: ("cClef", "cClefChange", -2),
    Clef.BARITONE: ("cClef", "cClefChange", 4),
}
"""For each clef: its glyph, its smaller glyph for a change, and the line its origin sits on."""

_TREBLE_KEY = ((4, 1, 5, 2, -1, 3, 0), (0, 3, -1, 2, -2, 1, -3))
_KEY_POSITIONS = {
    Clef.TREBLE: _TREBLE_KEY,
    Clef.TREBLE_8VB: _TREBLE_KEY,
    Clef.BASS: tuple(tuple(position - 2 for position in row) for row in _TREBLE_KEY),
    Clef.ALTO: tuple(tuple(position - 1 for position in row) for row in _TREBLE_KEY),
    Clef.TENOR: ((-2, 2, -1, 3, 0, 4, 1), (1, 4, 0, 3, -1, 2, -2)),
    Clef.SOPRANO: ((-1, -4, 0, -3, 1, -2, 2), (2, -2, 1, -3, 0, -4, -1)),
    Clef.MEZZOSOPRANO: ((1, -2, 2, -1, -4, 0, -3), (-3, 0, -4, -1, 2, -2, 1)),
    Clef.BARITONE: ((0, -3, 1, -2, 2, -1, 3), (-4, -1, -5, -2, 1, -3, 0)),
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
    """Whether an event can be under a beam: a main note shorter than a crotchet.

    The two notes of a tremolo are joined by strokes of their own instead.
    """
    if event.kind is not EventKind.NOTE or event.grace or event.tremolo_pair:
        return False
    return event.duration.log2 >= 3


Metre = Callable[[Sequence[Event], Score], list[list[Event]]]
"""How notes that follow one another, with no beam written by hand, are parted into beams."""


def beam_groups(
    events: Sequence[Event], score: Score, metre: Metre = by_the_metre
) -> list[list[Event]]:
    r"""The groups of notes of one voice that are joined by beams.

    Beams written by hand win, and run on over a rest, a skip or a grace note. Under
    ``\autoBeamOff`` they are the only beams. Otherwise notes are beamed as LilyPond beams them in
    the metre (:func:`by_the_metre`), never across a rest or a bar line. A group of one note takes
    a flag instead and is left out.
    """
    groups: list[list[Event]] = []
    run: list[Event] = []
    hand: list[Event] | None = None
    for index, event in enumerate(events):
        if beamable(event) and event.beam is BeamMark.START:
            groups += [*metre(run, score), hand or []]
            run, hand = [], [event]
        elif hand is not None:
            if beamable(event):
                hand.append(event)
            elif _passes(event) and _closes(events[index + 1 :]):
                continue  # a beam written by hand runs on over it
            if not beamable(event) or event.beam is BeamMark.END:
                groups.append(hand)
                hand = None
        elif beamable(event):
            run.append(event)
        elif not (event.grace and _single(events, index)):
            groups += metre(run, score)
            run = []
    groups += [*metre(run, score), hand or []]
    return [group for group in groups if len(group) > 1]


def score_beams(score: Score, metre: Metre = by_the_metre) -> list[list[Event]]:
    r"""Every beam of the metre or by hand in a score, each voice followed across the staves.

    A voice that ``\change Staff`` moves is held in parts, one on each staff; its beams join
    notes of both.
    """
    lanes: dict[int, list[tuple[int, Event]]] = {}
    for staff in score.staves:
        for voice in staff.voices:
            for event in voice.events:
                lanes.setdefault(event.slur_voice or id(voice), []).append((staff.number, event))
    beams: list[list[Event]] = []
    joined: set[int] = set()
    for lane in lanes.values():
        beams += (crossing := _crossing(lane, score, metre))
        joined.update(event.id for beam in crossing for event in beam)
    for staff in score.staves:
        for voice in staff.voices:
            for apart, run in groupby(voice.events, key=lambda event: event.id in joined):
                beams += [] if apart else beam_groups(list(run), score, metre)
    return beams


def _crossing(lane: list[tuple[int, Event]], score: Score, metre: Metre) -> list[list[Event]]:
    """The beams of one voice that join notes of two staves."""
    where = {event.id: staff for staff, event in lane if event.kind is not EventKind.SKIP}
    if len(set(where.values())) < 2:
        return []
    events = [event for _staff, event in lane if event.id in where]
    events.sort(key=lambda event: (event.onset, not event.grace))
    moments = [(event.onset, event.grace) for event in events if not event.grace]
    if len(set(moments)) < len(moments):
        return []  # notes at once on both staves: not one voice moving between them
    beams = beam_groups(events, score, metre)
    return [beam for beam in beams if len({where[event.id] for event in beam}) > 1]


def _passes(event: Event) -> bool:
    """Whether a beam written by hand may run on over an event that it does not join."""
    if event.kind is EventKind.REST:
        return event.beam is not BeamMark.END
    return event.grace or event.kind is EventKind.SKIP


def _single(events: Sequence[Event], index: int) -> bool:
    """Whether a grace note stands alone and takes a flag: the metre's beam then runs on over it.

    A beam of grace notes ends the beam before it, and so does a grace note without a flag.
    """
    beside = events[max(0, index - 1) : index + 2]
    return events[index].duration.log2 >= 3 and sum(event.grace for event in beside) == 1


def _closes(rest: Sequence[Event]) -> bool:
    """Whether a beam written by hand is closed by what follows, before another is opened."""
    hand = (BeamMark.START, BeamMark.END)
    marks = (event.beam for event in rest if not event.grace and event.beam in hand)
    return next(marks, None) is BeamMark.END
