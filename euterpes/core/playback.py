"""From a score to the notes that sound.

The score is written time: a repeat appears once, a tied note is two events. Playback needs
performance time: every note with the second it starts and the second it stops, repeats played
out and ties joined. :func:`performance` makes that list. The synthesiser plays it, the practice
tools take their expected notes from it, and the MIDI export writes it to a file.

:func:`timeline` gives the transport the same performance as a sorted stream of
:class:`ScheduleEvent` items, ready for scheduling ahead of the play head.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.model import Event, EventKind, Note, Score, Voice
from euterpes.core.timing import PlayOrder, TempoMap

DEFAULT_VELOCITY = 90
"""Loudness of a note the composer did not mark."""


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
class ScheduleEvent:
    """One moment of the performance the transport must act on.

    Attributes:
        time: When it happens, in seconds from the start of the performance.
        kind: ``"note_on"`` or ``"note_off"``.
        note: The sounding note it belongs to.
    """

    time: float
    kind: str
    note: PlayedNote


@dataclass(frozen=True, slots=True)
class _Chain:
    """One sounding note inside its voice: a pitch tied across events.

    Attributes:
        event: The first event of the tie chain. Its id becomes the played note's ``event_id``.
        pitch: The MIDI number of the tied pitch.
        onset: The written position where the chain starts.
        length: The tied total length, in whole notes.
    """

    event: Event
    pitch: int
    onset: Fraction
    length: Fraction


def performance(score: Score) -> tuple[PlayedNote, ...]:
    """Every note that sounds in a plain reading of the score.

    Every voice of every staff, repeats played out following ``score.play_order``, ties joined
    (a chain of tied notes of the same pitch in a voice becomes one note whose ``event_id`` is
    the first event), grace notes skipped, rests and skips silent. Times are floats of seconds
    at the written tempo, the velocity is :data:`DEFAULT_VELOCITY`, and the notes are sorted by
    start time.
    """
    return tuple(_play_notes(score))


def timeline(score: Score) -> Iterator[ScheduleEvent]:
    """Walk the performance positions in time order, for the transport.

    Yields one ``note_on`` and one ``note_off`` per played note, sorted by time, so a scheduler
    can hand each to the synthesiser as the play head approaches. A release at the very moment
    another note of the same pitch starts comes first, so the new note is not cut off.
    """
    notes = list(_play_notes(score))
    events = [ScheduleEvent(note.start, "note_on", note) for note in notes] + [
        ScheduleEvent(note.end, "note_off", note) for note in notes
    ]
    events.sort(key=lambda item: (item.time, item.kind != "note_off"))
    yield from events


def _play_notes(score: Score) -> Iterator[PlayedNote]:
    """The sounding notes of every voice, in every pass of the play order."""
    tempos = TempoMap(score)
    order = PlayOrder(score.play_order)
    notes = [
        played
        for staff in score.staves
        for voice in staff.voices
        for chain in _chains(voice)
        for played in _chain_per_passes(chain, tempos, order, staff.number, voice.number)
    ]
    notes.sort(key=lambda note: (note.start, note.pitch, note.staff, note.voice))
    yield from notes


def _chains(voice: Voice) -> Iterator[_Chain]:
    """The sounding notes of one voice: a chain per pitch, ties joined.

    Events that do not sound (rests, skips, grace notes) are dropped. A tie continues while a
    note is tied and the next event of the voice starts exactly where this one ends and repeats
    the pitch; the notes a chain consumes are not yielded again, so a tied note never sounds
    twice. Chords tie per pitch.
    """
    events = voice.events
    pending = {
        (index, note_index)
        for index, event in enumerate(events)
        if event.kind is EventKind.NOTE and not event.grace
        for note_index in range(len(event.notes))
    }
    for start in sorted(pending):
        if start not in pending:
            continue  # already consumed by an earlier chain
        chain, consumed = _tie_chain(events, start)
        pending -= consumed
        yield chain


def _tie_chain(
    events: tuple[Event, ...], start: tuple[int, int]
) -> tuple[_Chain, set[tuple[int, int]]]:
    """Follow one pitch through its ties from the event and note at ``start``.

    Returns the chain and the ``(event, note)`` places it consumed beyond its first note.
    """
    cursor = start
    event_index, note_index = cursor
    event = events[event_index]
    note = event.notes[note_index]
    length = event.length
    consumed: set[tuple[int, int]] = set()
    while note.tie and event_index + 1 < len(events):
        nxt = events[event_index + 1]
        follower = _tie_follower_index(nxt, event, note)
        if follower is None:
            break
        length += nxt.length
        cursor = (event_index + 1, follower)
        consumed.add(cursor)
        event_index, note_index = cursor
        event, note = nxt, nxt.notes[follower]
    return _Chain(events[start[0]], note.pitch.midi, events[start[0]].onset, length), consumed


def _tie_follower_index(nxt: Event, current: Event, note: Note) -> int | None:
    """The index in ``nxt`` of the note that continues ``note``, or None if none does.

    A tie only joins notes that touch: the next event must begin exactly where the current one
    ends, must sound (a grace note does not receive a tie) and must hold the same pitch.
    """
    if nxt.kind is not EventKind.NOTE or nxt.grace or nxt.onset != current.end:
        return None
    return next(
        (index for index, candidate in enumerate(nxt.notes) if candidate.pitch == note.pitch),
        None,
    )


def _chain_per_passes(
    chain: _Chain, tempos: TempoMap, order: PlayOrder, staff: int, voice: int
) -> Iterator[PlayedNote]:
    """One played note for every pass of the play order that reaches the chain."""
    for performance_start, page_start, page_end in order.passages():
        if not page_start <= chain.onset < page_end:
            continue
        written = performance_start + (chain.onset - page_start)
        yield PlayedNote(
            start=float(tempos.written_to_seconds(written)),
            end=float(tempos.written_to_seconds(written + chain.length)),
            pitch=chain.pitch,
            velocity=DEFAULT_VELOCITY,
            staff=staff,
            voice=voice,
            event_id=chain.event.id,
        )
