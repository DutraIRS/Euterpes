"""Reading Standard MIDI Files, such as recordings from a keyboard, into a score model.

A recording has no notation: just keys pressed and released at moments in time. The importer
places those moments on a grid (semiquavers by default), joins notes that start together into
chords, splits a piano recording into two staves at middle C, cuts notes at bar lines with ties
and fills the gaps with rests. Tempo, time and key signatures come from the file when it has
them, and so do the title, each track's name (the instrument of its staff) and the lyrics.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction

from euterpes.core.bars import build_bars
from euterpes.core.general_midi import program_for_name
from euterpes.core.importers.notate import pieces
from euterpes.core.importers.untrusted import MOST_BARS, too_long
from euterpes.core.model import (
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
    TimeChange,
    TimeSignature,
    Voice,
)
from euterpes.core.pitch import Key, Pitch
from euterpes.core.text import N_, MarkedError

GRID = Fraction(1, 16)
"""The finest position the importer places notes on, in whole notes."""

LEGATO = Fraction(3, 4)
"""A note held for this share of the time to the next one or more, and let go less than
:data:`EARLY` before it, is notated as lasting until it: a player lets go a little early, and a
crotchet so played is still a crotchet."""

EARLY = Fraction(1, 8)
"""The longest silence before the next note still read as letting go early: under a quaver."""

MIDDLE_C = 60
_BASS_BELOW = 55
_PERCUSSION = 9
_LONGEST_FILE = 20_000_000
_SHARP_SPELLING = (
    (0, 0),
    (0, 1),
    (1, 0),
    (1, 1),
    (2, 0),
    (3, 0),
    (3, 1),
    (4, 0),
    (4, 1),
    (5, 0),
    (5, 1),
    (6, 0),
)
_FLAT_SPELLING = (
    (0, 0),
    (1, -1),
    (1, 0),
    (2, -1),
    (2, 0),
    (3, 0),
    (4, -1),
    (4, 0),
    (5, -1),
    (5, 0),
    (6, -1),
    (6, 0),
)


class MidiError(MarkedError, ValueError):
    """The file is not a MIDI file the importer can read. The message is marked for translation."""


@dataclass(frozen=True, slots=True)
class RawNote:
    """A key held in a recording, in ticks.

    Attributes:
        start: When it was pressed.
        end: When it was released.
        pitch: The MIDI number.
        velocity: How hard it was pressed.
        track: The track it is in.
        channel: Its MIDI channel.
    """

    start: int
    end: int
    pitch: int
    velocity: int
    track: int
    channel: int


@dataclass
class MidiFile:
    """What a MIDI file holds, as far as notation is concerned."""

    ticks_per_beat: int
    notes: list[RawNote]
    tempo: float | None = None
    time: TimeSignature | None = None
    fifths: int = 0
    minor: bool = False
    name: str = ""
    track_names: dict[int, str] = field(default_factory=dict)
    lyrics: list[tuple[int, int, str]] = field(default_factory=list)
    """Each lyric event as its track, its tick and its text."""
    programs: dict[tuple[int, int], int] = field(default_factory=dict)
    """The first sound (General MIDI program, from 0) each track sets on each channel."""
    tempos: dict[int, float] = field(default_factory=dict)
    """The tempo from each tick that sets one; ``tempo`` is the first the file names."""
    times: dict[int, TimeSignature] = field(default_factory=dict)
    """The time signature from each tick that sets one."""
    keys: dict[int, Key] = field(default_factory=dict)
    """The key from each tick that sets one; ``fifths`` and ``minor`` are the first."""


def read_midi(data: bytes, grid: Fraction = GRID) -> Score:
    """Read a Standard MIDI File into a score model.

    Raises:
        MidiError: If it is not a MIDI file, or one timed in SMPTE frames.
    """
    return notate(parse_midi(data), grid)


def parse_midi(data: bytes) -> MidiFile:
    """The notes and settings of a Standard MIDI File.

    Raises:
        MidiError: If the data is not a MIDI file the importer understands.
    """
    if len(data) > _LONGEST_FILE or data[:4] != b"MThd" or len(data) < 14:
        raise MidiError(N_("this is not a MIDI file"))
    length = int.from_bytes(data[4:8], "big")
    tracks = int.from_bytes(data[10:12], "big")
    division = int.from_bytes(data[12:14], "big")
    if division & 0x8000:
        raise MidiError(N_("MIDI files timed in SMPTE frames are not supported"))
    found = MidiFile(division or 480, [])
    offset = 8 + length
    for track in range(tracks):
        if data[offset : offset + 4] != b"MTrk":
            break
        size = int.from_bytes(data[offset + 4 : offset + 8], "big")
        _Track(data[offset + 8 : offset + 8 + size], track, found).read()
        offset += 8 + size
    return found


class _Track:
    """Reads the events of one track chunk."""

    def __init__(self, data: bytes, number: int, into: MidiFile) -> None:
        self._data = data
        self._number = number
        self._into = into
        self._offset = 0
        self._tick = 0
        self._status = 0
        self._held: dict[tuple[int, int], list[tuple[int, int]]] = {}

    def read(self) -> None:
        while self._offset < len(self._data):
            self._tick += self._number_of_bytes()
            self._event()

    def _number_of_bytes(self) -> int:
        """A variable-length quantity: seven bits per byte."""
        value = 0
        while self._offset < len(self._data):
            byte = self._data[self._offset]
            self._offset += 1
            value = (value << 7) | (byte & 0x7F)
            if not byte & 0x80:
                break
        return value

    def _byte(self) -> int:
        byte = self._data[self._offset] if self._offset < len(self._data) else 0
        self._offset += 1
        return byte

    def _event(self) -> None:
        status = self._data[self._offset] if self._offset < len(self._data) else 0
        if status & 0x80:
            self._offset += 1
        else:
            status = self._status  # running status
        if status == 0xFF:
            kind = self._byte()
            size = self._number_of_bytes()
            self._meta(kind, self._data[self._offset : self._offset + size])
            self._offset += size
        elif status in (0xF0, 0xF7):
            self._offset += self._number_of_bytes()
        else:
            self._status = status
            self._channel_message(status)

    def _channel_message(self, status: int) -> None:
        kind, channel = status & 0xF0, status & 0x0F
        first = self._byte()
        second = self._byte() if kind not in (0xC0, 0xD0) else 0
        if kind == 0xC0:
            self._into.programs.setdefault((self._number, channel), first)
        if kind == 0x90 and second > 0:
            self._held.setdefault((channel, first), []).append((self._tick, second))
        elif kind == 0x80 or (kind == 0x90 and second == 0):
            starts = self._held.get((channel, first))
            if starts:
                start, velocity = starts.pop(0)
                self._into.notes.append(
                    RawNote(start, self._tick, first, velocity, self._number, channel)
                )

    def _meta(self, kind: int, data: bytes) -> None:
        into = self._into
        if kind == 0x51 and len(data) == 3:
            tempo = 60_000_000 / max(int.from_bytes(data, "big"), 1)
            into.tempos[self._tick] = tempo
            into.tempo = tempo if into.tempo is None else into.tempo
        elif kind == 0x58 and len(data) >= 2 and data[0] and data[1] <= 7:  # to 1/128
            time = TimeSignature(data[0], 2 ** data[1])
            into.times[self._tick] = time
            into.time = time if into.time is None else into.time
        elif kind == 0x59 and len(data) == 2:
            fifths = int.from_bytes(data[:1], "big", signed=True)
            if not into.keys:
                into.fifths, into.minor = fifths, bool(data[1])
            into.keys[self._tick] = Key(fifths, "minor" if data[1] else "major")
        elif kind == 0x03 and self._number == 0 and not into.name:
            into.name = _decoded(data)
        elif kind == 0x03:
            into.track_names.setdefault(self._number, _decoded(data))
        elif kind == 0x05 and data.strip():
            into.lyrics.append((self._number, self._tick, _decoded(data)))


def _decoded(data: bytes) -> str:
    """Text in a MIDI file: UTF-8 when it reads as such, else Latin-1, as older files have it."""
    try:
        return data.decode("utf-8").strip()
    except UnicodeDecodeError:
        return data.decode("latin-1").strip()


def notate(midi: MidiFile, grid: Fraction = GRID) -> Score:
    """Put the recorded notes on staves, in bars.

    Shared by the file reader and by recording live, so both notate alike.
    """
    time = midi.time or TimeSignature(4, 4)
    key = Key(midi.fifths, "minor" if midi.minor else "major")
    keys = tuple(KeyChange(at, new) for at, new in _changes(midi.keys, key, midi, grid))
    metres = _changes(midi.times, time, midi, grid)
    hands = [
        (hand, _chords(hand, midi.ticks_per_beat, grid, flats=midi.fifths < 0))
        for part in _parts(midi.notes)
        for hand in _split_hands(part)
    ]
    end = max(
        (chord.onset + chord.length for _, chords in hands for chord in chords), default=Fraction(0)
    )
    times = tuple(TimeChange(at, new) for at, new in metres if at < end or not at)
    since = times[-1].position
    length = since + _whole_bars(end - since, times[-1].time.bar_length)
    if too_long(times, length):
        raise MidiError(N_("a tune longer than {count} bars cannot be read"), count=MOST_BARS)
    bars = build_bars(times, length)
    lines = [bar.end for bar in bars]
    counter = iter(range(1_000_000_000))
    staves = tuple(
        Staff(
            number,
            "",
            (Voice(0, _sung(tuple(_notated(chords, lines, counter)), hand, midi, grid)),),
            (ClefChange(Fraction(0), _clef(hand)),),
            keys,
            instrument=_track_name(hand, hands, midi),
            program=_sound_of(hand, midi),
        )
        for number, (hand, chords) in enumerate(hands)
    )
    first = round(midi.tempo) if midi.tempo else None
    changed: dict[int, int | None] = {tick: round(rate) for tick, rate in midi.tempos.items()}
    tempo = tuple(
        TempoMark(at, Fraction(1, 4), rate)
        for at, rate in _changes(changed, first, midi, grid)
        if rate and (at < length or not at)
    )
    return Score(
        staves=staves,
        groups=_piano_groups(midi.notes),
        times=times,
        tempos=tempo,
        bars=bars,
        play_order=(Section(Fraction(0), length),) if length else (),
        header=(("title", midi.name),) if midi.name else (),
    )


def _changes[T](
    found: dict[int, T], first: T, midi: MidiFile, grid: Fraction
) -> list[tuple[Fraction, T]]:
    """A setting's value from the start and each place on the grid where it changes."""
    placed = {Fraction(0): first}
    for tick, value in sorted(found.items()):
        placed[round(Fraction(tick, midi.ticks_per_beat * 4) / grid) * grid] = value
    changes: list[tuple[Fraction, T]] = []
    for at, value in sorted(placed.items(), key=lambda item: item[0]):
        if not changes or changes[-1][1] != value:
            changes.append((at, value))
    return changes


def _sound_of(hand: list[RawNote], midi: MidiFile) -> int | None:
    """The sound a staff plays: the program its track set for its channel, else its name's.

    A piano, the sound that plays when none is asked for, is none.
    """
    if not hand:
        return None
    program = midi.programs.get((hand[0].track, hand[0].channel))
    if program is None:
        program = program_for_name(midi.track_names.get(hand[0].track, ""))
    return program or None  # 0, the piano, is the sound that plays when none is asked for


def _track_name(
    hand: list[RawNote], hands: Sequence[tuple[list[RawNote], object]], midi: MidiFile
) -> str:
    """The name of the track a staff comes from, unless the track was split between hands."""
    track = hand[0].track if hand else -1
    shared = sum(1 for other, _chords in hands if other and other[0].track == track)
    return midi.track_names.get(track, "") if shared == 1 else ""


def _sung(
    events: tuple[Event, ...], hand: list[RawNote], midi: MidiFile, grid: Fraction
) -> tuple[Event, ...]:
    """The events of a staff, each note given the lyric of its track sung where it starts."""
    track = hand[0].track if hand else -1
    words: dict[Fraction, str] = {}
    for lyric_track, tick, text in midi.lyrics:
        if lyric_track == track:
            onset = round(Fraction(tick, midi.ticks_per_beat * 4) / grid) * grid
            words.setdefault(onset, text)
    if not words:
        return events
    found = []
    for event in events:
        sung = words.pop(event.onset, None) if event.notes else None
        if sung is not None:
            hyphen = sung.endswith("-") and len(sung) > 1
            event = replace(event, lyrics=(Syllable(sung[:-1] if hyphen else sung, 0, hyphen),))
        found.append(event)
    return tuple(found)


@dataclass(frozen=True, slots=True)
class _Chord:
    """Notes that start together on the grid, and how long the chord lasts."""

    onset: Fraction
    length: Fraction
    pitches: tuple[Pitch, ...]


def _whole_bars(length: Fraction, bar: Fraction) -> Fraction:
    """A length rounded up to whole bars, so the last bar is complete."""
    return -(-length // bar) * bar


def _parts(notes: Sequence[RawNote]) -> list[list[RawNote]]:
    """The notes per track, or per channel when the file has a single track of notes."""
    pitched = [note for note in notes if note.channel != _PERCUSSION]
    tracks = sorted({note.track for note in pitched})
    if len(tracks) > 1:
        return [[note for note in pitched if note.track == track] for track in tracks]
    channels = sorted({note.channel for note in pitched})
    return [[note for note in pitched if note.channel == channel] for channel in channels]


def _split_hands(notes: list[RawNote]) -> list[list[RawNote]]:
    """Two staves at middle C when notes above and below it sound together, otherwise one.

    Both hands at once is what a piano recording looks like; a single line that crosses middle
    C stays on one staff.
    """
    upper = [note for note in notes if note.pitch >= MIDDLE_C]
    lower = [note for note in notes if note.pitch < MIDDLE_C]
    return [upper, lower] if upper and lower and _overlap(upper, lower) else [notes]


def _overlap(first: Sequence[RawNote], second: Sequence[RawNote]) -> bool:
    """Whether a note of one group sounds while a note of the other does."""
    changes = sorted(
        [(note.start, 1, side) for side, group in enumerate((first, second)) for note in group]
        + [(note.end, -1, side) for side, group in enumerate((first, second)) for note in group]
    )
    sounding = [0, 0]
    for _tick, change, side in changes:
        sounding[side] += change
        if sounding[0] > 0 and sounding[1] > 0:
            return True
    return False


def _piano_groups(notes: Sequence[RawNote]) -> tuple[StaffGroup, ...]:
    """A brace for every part that was split into two hands, by staff numbers."""
    groups = []
    number = 0
    for part in _parts(notes):
        hands = len(_split_hands(part))
        if hands == 2:
            groups.append(StaffGroup(GroupKind.BRACE, (number, number + 1)))
        number += hands
    return tuple(groups)


def _clef(notes: Sequence[RawNote]) -> Clef:
    pitches = sorted(note.pitch for note in notes)
    return Clef.BASS if pitches and pitches[len(pitches) // 2] < _BASS_BELOW else Clef.TREBLE


def _chords(
    notes: Sequence[RawNote], quarter_ticks: int, grid: Fraction, flats: bool
) -> list[_Chord]:
    """One voice of chords on the grid, each lasting until its shortest note or the next chord."""

    def snap(tick: int) -> Fraction:
        return round(Fraction(tick, quarter_ticks * 4) / grid) * grid

    starts: dict[Fraction, list[tuple[int, Fraction]]] = {}
    for note in notes:
        onset = snap(note.start)
        starts.setdefault(onset, []).append((note.pitch, max(snap(note.end), onset + grid)))
    onsets = sorted(starts)
    chords = []
    for index, onset in enumerate(onsets):
        end = min(end for _, end in starts[onset])
        if index + 1 < len(onsets):
            following = onsets[index + 1]
            if following - end < EARLY and end - onset >= LEGATO * (following - onset):
                end = following  # let go a little early, as players do: held until the next
            end = min(end, following)
        pitches = tuple(
            _spell(pitch, flats) for pitch in sorted({pitch for pitch, _ in starts[onset]})
        )
        chords.append(_Chord(onset, end - onset, pitches))
    return chords


def _spell(midi: int, flats: bool) -> Pitch:
    step, alter = (_FLAT_SPELLING if flats else _SHARP_SPELLING)[midi % 12]
    return Pitch(step, alter, midi // 12 - 1)


def _notated(
    chords: Sequence[_Chord], bar_lines: Sequence[Fraction], ids: Iterator[int]
) -> Iterator[Event]:
    """The chords as events, cut at bar lines into note values tied together."""
    for chord in chords:
        parts = pieces(chord.onset, chord.length, bar_lines)
        for number, piece in enumerate(parts):
            tied = number < len(parts) - 1
            notes = tuple(Note(pitch, tie=tied) for pitch in chord.pitches)
            yield Event(next(ids), EventKind.NOTE, piece.onset, piece.length, piece.duration, notes)
