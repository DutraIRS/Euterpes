"""From a score to the notes that sound.

The score is written time: a repeat appears once, and a tied note is two events. Playback needs
performance time: every note with the second it starts and the second it stops, repeats played
out and ties joined. :func:`performance` makes that list. The synthesiser plays it, the practice
tools take their expected notes from it, and the MIDI export writes it to a file.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.model import Event, EventKind, GroupKind, Score, Staff, Voice
from euterpes.core.timing import Timeline

VELOCITIES = {"ppp": 20, "pp": 33, "p": 49, "mp": 64, "mf": 80, "f": 96, "ff": 112, "fff": 127}
"""The loudness of each dynamic, as a MIDI velocity."""

ACCENTS = {"sf": 115, "sfz": 115, "fp": 100}
"""Dynamics that accent their own note only, and leave the level of what follows."""

DEFAULT_VELOCITY = VELOCITIES["mf"]
"""The loudness of music before its first dynamic."""

LENGTH_FACTORS = {"staccato": 0.5, "staccatissimo": 0.25}
"""How much of its written length a detached note sounds."""

GRACE_SECONDS = 0.07
"""How long a grace note sounds. Grace notes are played just before their main note."""


@dataclass(frozen=True, slots=True)
class PlayedNote:
    """One sounding note of a performance.

    Times are seconds from the start of the performance at the written tempo. A slower or faster
    practice tempo is applied later, by the transport.

    Attributes:
        start: When the note begins.
        end: When it is released.
        pitch: The MIDI note number.
        velocity: Loudness, 1 to 127.
        staff: The number of the staff it is written on.
        voice: The number of its voice on that staff.
        event_id: The written event it comes from. For tied notes, the first event of the tie.
    """

    start: float
    end: float
    pitch: int
    velocity: int
    staff: int
    voice: int
    event_id: int


@dataclass(frozen=True, slots=True)
class _Sound:
    """One pitch of the written music as it sounds, before it is placed in time.

    Attributes:
        event: The event it starts in.
        pitch: The MIDI number.
        length: The written length with its ties joined. Zero for a grace note.
        grace_rank: For a grace note, 1 if it comes right before the main note, 2 before that.
    """

    event: Event
    pitch: int
    length: Fraction
    grace_rank: int = 0


def performance(score: Score, timeline: Timeline) -> tuple[PlayedNote, ...]:
    """Every note that sounds, in every pass of the play order, sorted by start then pitch."""
    pedals = _pedals(score)
    notes = [
        note
        for staff in score.staves
        for note in _staff_notes(staff, timeline, pedals.get(staff.number, []))
    ]
    notes.sort(key=lambda note: (note.start, note.pitch, note.staff, note.voice))
    return tuple(notes)


Pedalled = list[tuple[Fraction, Fraction]]
"""When the sustain pedal is down, as written positions from and to."""


def _pedals(score: Score) -> dict[int, Pedalled]:
    """When the pedal is down for each staff: one instrument's braced staves share a pedal."""
    own = {staff.number: _pedal_down(staff) for staff in score.staves}
    shared = dict(own)
    for group in score.groups:
        if group.kind is GroupKind.BRACE:
            spans = sorted(span for number in group.staves for span in own.get(number, []))
            for number in group.staves:
                shared[number] = spans
    return shared


def _pedal_down(staff: Staff) -> Pedalled:
    r"""The stretches between each ``\sustainOn`` and the ``\sustainOff`` after it."""
    moves = sorted((e.onset, e.pedal) for v in staff.voices for e in v.events if e.pedal)
    spans: Pedalled = []
    down: Fraction | None = None
    for onset, pedal in moves:
        for move in pedal:
            if move == "up" and down is not None:
                spans.append((down, onset))
                down = None
            elif move == "down" and down is None:
                down = onset
    if down is not None:  # never lifted: it holds to the end of the staff
        spans.append((down, max(e.end for v in staff.voices for e in v.events)))
    return spans


def _held_until(end: Fraction, pedalled: Pedalled) -> Fraction:
    """Where a note released at ``end`` stops sounding: when the pedal lifts, if it is down."""
    return next((up for down, up in pedalled if down < end < up), end)


def _staff_notes(staff: Staff, timeline: Timeline, pedalled: Pedalled) -> Iterator[PlayedNote]:
    """The notes of one staff, placed in performance time."""
    loudness = _Loudness(staff)
    for voice in staff.voices:
        for sound in _sounds(voice):
            velocity = loudness.at(sound.event)
            for section in timeline.sections_playing(sound.event.onset):
                start, end = _times(sound, section, timeline)
                if pedalled and not sound.grace_rank:
                    written_end = sound.event.onset + sound.length
                    held = _held_until(written_end, pedalled)
                    if held != written_end:
                        end = max(end, timeline.seconds_in(section, held))
                pitch = sound.pitch + staff.sounding
                yield PlayedNote(
                    start, end, pitch, velocity, staff.number, voice.number, sound.event.id
                )


def _times(sound: _Sound, section: int, timeline: Timeline) -> tuple[float, float]:
    """When a sound starts and stops while a section plays."""
    onset = timeline.seconds_in(section, sound.event.onset)
    if sound.grace_rank:
        start = max(0.0, onset - sound.grace_rank * GRACE_SECONDS)
        return start, start + GRACE_SECONDS
    end = timeline.seconds_in(section, sound.event.onset + sound.length)
    factor = min((LENGTH_FACTORS.get(name, 1.0) for name in sound.event.articulations), default=1.0)
    return onset, onset + (end - onset) * factor


def _sounds(voice: Voice) -> Iterator[_Sound]:
    """The sounds of one voice: one per pitch, ties joined, rests and skips silent."""
    events = voice.events
    consumed: set[tuple[int, int]] = set()
    for index, event in enumerate(events):
        if event.kind is not EventKind.NOTE:
            continue
        if event.grace:
            rank = _grace_rank(events, index)
            yield from (_Sound(event, note.pitch.midi, Fraction(0), rank) for note in event.notes)
            continue
        for note_index, note in enumerate(event.notes):
            if (index, note_index) not in consumed:
                length = _tied_length(events, (index, note_index), consumed)
                yield _Sound(event, note.pitch.midi, length)


def _grace_rank(events: Sequence[Event], index: int) -> int:
    """1 for the grace note right before a main note, 2 for the one before it, and so on."""
    rank = 1
    for later in events[index + 1 :]:
        if not later.grace:
            break
        rank += 1
    return rank


def _tied_length(
    events: Sequence[Event], place: tuple[int, int], consumed: set[tuple[int, int]]
) -> Fraction:
    """The length of a note and the notes it is tied to. Marks the tied notes as consumed."""
    index, note_index = place
    length = events[index].length
    while events[index].notes[note_index].tie:
        follower = _tie_follower(events, index, note_index)
        if follower is None:
            break
        consumed.add(follower)
        index, note_index = follower
        length += events[index].length
    return length


def _tie_follower(events: Sequence[Event], index: int, note_index: int) -> tuple[int, int] | None:
    """Where a tie from a note lands: the same pitch in the next main event, if it touches."""
    current = events[index]
    pitch = current.notes[note_index].pitch.midi
    following = next(
        (later for later in range(index + 1, len(events)) if not events[later].grace), None
    )
    if following is None:
        return None
    candidate = events[following]
    if candidate.kind is not EventKind.NOTE or candidate.onset != current.end:
        return None
    for later_index, note in enumerate(candidate.notes):
        if note.pitch.midi == pitch:
            return following, later_index
    return None


class _Loudness:
    """The velocity of each event of a staff, from the dynamics written on it."""

    def __init__(self, staff: Staff) -> None:
        marks = sorted(
            (event.onset, VELOCITIES[event.dynamic])
            for voice in staff.voices
            for event in voice.events
            if event.dynamic in VELOCITIES
        )
        self._positions = [position for position, _ in marks]
        self._levels = [level for _, level in marks]

    def at(self, event: Event) -> int:
        """The velocity of an event: its own accent, or the last dynamic at or before it."""
        if event.dynamic in ACCENTS:
            return ACCENTS[event.dynamic]
        index = bisect_right(self._positions, event.onset) - 1
        return self._levels[index] if index >= 0 else DEFAULT_VELOCITY
