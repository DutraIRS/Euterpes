"""Writing a performance as a Standard MIDI File.

The file has one tempo track and one track of notes per staff. Given the score, the tempo track
holds its tempo marks and time signatures where the performance reaches them, repeats
included, and the notes are placed in beats under that tempo map: another program, or Euterpes
reading the file back, finds the metre, the tempo and the written lengths again. The title, the
key signatures, the instrument of each staff (as its track's name) and the lyrics (as lyric
events, a hyphenated syllable ending in ``-``) are written too. Without the
score the file runs at 120 crotchets a minute, where a second is exactly two beats.
"""

from __future__ import annotations

import itertools
from bisect import bisect_right
from collections.abc import Callable, Iterator, Sequence
from fractions import Fraction
from typing import BinaryIO

from euterpes.core.model import Event, Score, Section
from euterpes.core.playback import PlayedNote
from euterpes.core.timing import Timeline

TICKS_PER_BEAT = 480
"""The time resolution of the file: ticks per crotchet."""

_PLAIN_TEMPO = 120.0  # crotchets a minute when the score is not given
_PERCUSSION_CHANNEL = 9
_MELODIC_CHANNELS = 15
_ACCENT_BLOCK, _PLAIN_BLOCK = 76, 77  # General MIDI's high and low wood blocks
CLICK_SECONDS = 0.05
"""How long a metronome click is held in a file."""
_END_OF_TRACK = b"\x00\xff\x2f\x00"
Ticks = Callable[[float], int]
"""Turns a moment of the performance, in seconds, into ticks from its start."""


class TempoMap:
    """Where the performance's tempo changes, in seconds, and how many crotchets a minute.

    Turns the seconds of a performance into beats (crotchets) from its start.
    """

    def __init__(self, changes: Sequence[tuple[float, float]]) -> None:
        ordered = sorted({seconds: rate for seconds, rate in changes}.items())
        if not ordered or ordered[0][0] > 0:
            ordered.insert(0, (0.0, ordered[0][1] if ordered else _PLAIN_TEMPO))
        self.changes = ordered
        self._seconds = [seconds for seconds, _rate in ordered]
        self._beats = [0.0]
        for (start, rate), (end, _next) in itertools.pairwise(ordered):
            self._beats.append(self._beats[-1] + (end - start) * rate / 60)

    @staticmethod
    def of(score: Score, timeline: Timeline) -> TempoMap:
        """The tempo map of a score as it is performed, each repeat at its own moment.

        A fermata is written as a slower tempo while it holds, so its notes keep their written
        lengths.
        """
        marked = [
            (seconds, float(mark.per_minute) * float(mark.beat) * 4)
            for mark in score.tempos
            if mark.per_minute is not None
            for seconds in timeline.occurrences(mark.position) or (0.0,)
        ]
        # Where the performance's speed changes, holds included, it has the last word.
        return TempoMap([*marked, *timeline.tempo_changes()])

    def beats(self, seconds: float) -> float:
        """The crotchets from the start of the performance to a moment of it."""
        index = max(bisect_right(self._seconds, max(seconds, 0.0)) - 1, 0)
        start, rate = self.changes[index]
        return self._beats[index] + (max(seconds, 0.0) - start) * rate / 60


def write_midi(
    notes: Sequence[PlayedNote],
    target: BinaryIO,
    ticks_per_beat: int = TICKS_PER_BEAT,
    score: Score | None = None,
    clicks: Sequence[tuple[float, bool]] = (),
) -> None:
    """Write a performance to an open binary file as a format 1 Standard MIDI File.

    With the ``score`` the notes were played from, its tempo marks and time signatures are
    written too, and the notes keep their written lengths in beats. ``clicks`` are metronome
    clicks as (seconds, accented), written as wood blocks on a percussion track of their own.

    Raises:
        ValueError: If ``ticks_per_beat`` is not between 1 and 32767.
    """
    if not 0 < ticks_per_beat < 0x8000:
        raise ValueError(f"ticks per beat must be 1 to 32767, got {ticks_per_beat}")
    timeline = Timeline(score) if score is not None else None
    tempo = (
        TempoMap.of(score, timeline)
        if score is not None and timeline is not None
        else TempoMap([(0.0, _PLAIN_TEMPO)])
    )

    def tick(seconds: float) -> int:
        return round(tempo.beats(seconds) * ticks_per_beat)

    staves = sorted({note.staff for note in notes})
    meta = _tempo_events(tempo, tick)
    if score is not None and timeline is not None:
        meta += _time_events(score, timeline, tick) + _key_events(score, timeline, tick)
        if score.title:
            meta.append((0, _text_event(0x03, score.title)))
    tracks = [_meta_track(meta)]
    events = {event.id: event for event in score.events()} if score is not None else {}
    for index, staff in enumerate(staves):
        staff_notes = [note for note in notes if note.staff == staff]
        words = _words(staff_notes, events, timeline, tick) if timeline is not None else []
        if score is not None and staff < len(score.staves) and score.staves[staff].instrument:
            words.insert(0, (0, _text_event(0x03, score.staves[staff].instrument)))
        channel, program = channel_for(index), staff_notes[0].program
        if program is not None:  # the sound the staff asks for, set before its first note
            words.insert(0, (0, bytes((0xC0 | channel, program))))
        tracks.append(_note_track(staff_notes, channel, tick, words))
    if clicks:
        tracks.append(_click_track(clicks, tick))
    header = (1).to_bytes(2, "big") + len(tracks).to_bytes(2, "big")
    target.write(_chunk(b"MThd", header + ticks_per_beat.to_bytes(2, "big")))
    for track in tracks:
        target.write(_chunk(b"MTrk", track))


def channel_for(index: int) -> int:
    """The MIDI channel of the n-th staff, skipping the percussion channel."""
    channel = index % _MELODIC_CHANNELS
    return channel + 1 if channel >= _PERCUSSION_CHANNEL else channel


def variable_length(value: int) -> bytes:
    """A non-negative number as a MIDI variable-length quantity: seven bits per byte."""
    groups = [value & 0x7F]
    value >>= 7
    while value:
        groups.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(groups))


def _chunk(kind: bytes, data: bytes) -> bytes:
    return kind + len(data).to_bytes(4, "big") + data


def _tempo_events(tempo: TempoMap, tick: Ticks) -> list[tuple[int, bytes]]:
    """A set-tempo event wherever the performance's tempo changes."""
    events = []
    for seconds, rate in tempo.changes:
        microseconds = min(max(round(60_000_000 / max(rate, 1e-6)), 1), 0xFFFFFF)
        events.append((tick(seconds), b"\xff\x51\x03" + microseconds.to_bytes(3, "big")))
    return events


def _reached[T](
    changes: Sequence[tuple[Fraction, T]], score: Score, timeline: Timeline
) -> Iterator[tuple[float, T]]:
    """Each metre or key, when the performance comes into it.

    A jump, such as back to the start of a repeat, comes into the one in force there.
    """
    sections = score.play_order or ((Section(Fraction(0), score.length),) if score.length else ())
    now: T | None = None
    for index, section in enumerate(sections):
        in_force = [change for change in changes if change[0] <= section.start][-1:]
        inside = [change for change in changes if section.start < change[0] < section.end]
        for position, value in in_force + inside:
            if value != now:
                yield timeline.seconds_in(index, max(position, section.start)), value
                now = value


def _time_events(score: Score, timeline: Timeline, tick: Ticks) -> list[tuple[int, bytes]]:
    """A time-signature event wherever the performance comes into another metre."""
    events = []
    changes = [(change.position, change.time) for change in score.times]
    for seconds, time in _reached(changes, score, timeline):
        power = time.denominator.bit_length() - 1
        if 2**power != time.denominator or time.numerator > 255:
            continue  # a metre MIDI cannot write, such as 3/10
        data = b"\xff\x58\x04" + bytes((time.numerator, power, 24, 8))
        events.append((tick(seconds), data))
    return events


def _text_event(kind: int, text: str) -> bytes:
    """A meta event holding text: a track name (3) or a lyric (5), in UTF-8."""
    data = text.encode("utf-8")
    return bytes((0xFF, kind)) + variable_length(len(data)) + data


def _key_events(score: Score, timeline: Timeline, tick: Ticks) -> list[tuple[int, bytes]]:
    """A key-signature event wherever the performance comes into another key of the first staff."""
    if not score.staves:
        return []
    events = []
    changes = [(change.position, change.key) for change in score.staves[0].keys]
    for seconds, key in _reached(changes, score, timeline):
        fifths = max(min(key.fifths, 7), -7)
        data = b"\xff\x59\x02" + bytes((fifths & 0xFF, 1 if key.mode == "minor" else 0))
        events.append((tick(seconds), data))
    return events


def _words(
    notes: Sequence[PlayedNote], events: dict[int, Event], timeline: Timeline, tick: Ticks
) -> list[tuple[int, bytes]]:
    """The lyric events of a staff: the syllable of each note played, where the note begins.

    The n-th time a passage is played sings its n-th verse, when it has one, else the first. A
    trill or a spread chord is many notes played, and sings its syllable once.
    """
    found: list[tuple[int, bytes]] = []
    for number in sorted({note.event_id for note in notes}):
        event = events.get(number)
        if event is None or not event.lyrics:
            continue
        for time, section in enumerate(timeline.sections_playing(event.onset)):
            syllable = next((s for s in event.lyrics if s.verse == time), event.lyrics[0])
            text = syllable.text + ("-" if syllable.hyphen else "")
            at = tick(timeline.seconds_in(section, event.onset))
            found.append((at, _text_event(0x05, text)))
    return found


def _click_track(clicks: Sequence[tuple[float, bool]], tick: Ticks) -> bytes:
    """The metronome's clicks: a high wood block on a first beat, a low one on the others."""
    knocks = [
        PlayedNote(
            start=at,
            end=at + CLICK_SECONDS,
            pitch=_ACCENT_BLOCK if accent else _PLAIN_BLOCK,
            velocity=120 if accent else 90,
            staff=0,
            voice=0,
            event_id=-1,
        )
        for at, accent in clicks
    ]
    return _note_track(knocks, _PERCUSSION_CHANNEL, tick)


def _meta_track(events: list[tuple[int, bytes]]) -> bytes:
    data = bytearray()
    previous = 0
    for at, event in sorted(events, key=lambda item: item[0]):
        data += variable_length(at - previous) + event
        previous = at
    return bytes(data) + _END_OF_TRACK


def _note_track(
    notes: Sequence[PlayedNote],
    channel: int,
    tick: Ticks,
    words: Sequence[tuple[int, bytes]] = (),
) -> bytes:
    """The events of one staff: its notes, name and lyrics, each after the time since the last."""
    events: list[tuple[int, int, int, int]] = []  # tick, 1 for on and 0 for off, pitch, velocity
    for note in notes:
        pitch = min(max(note.pitch, 0), 127)
        start = tick(note.start)
        end = max(tick(note.end), start + 1)  # released after it starts
        events.append((start, 1, pitch, min(max(note.velocity, 1), 127)))
        events.append((end, 0, pitch, 0))
    events.sort()
    timed: list[tuple[int, int, bytes]] = [
        (at, -1, bytes((0x80 | channel, pitch, velocity)))
        for at, is_on, pitch, velocity in events
        if not is_on
    ]
    timed += [
        (at, 1, bytes((0x90 | channel, pitch, velocity)))
        for at, is_on, pitch, velocity in events
        if is_on
    ]
    timed += [(at, 0, event) for at, event in words]  # words before the note they are sung on
    data = bytearray()
    previous = 0
    for at, _order, event in sorted(timed, key=lambda item: (item[0], item[1])):
        data += variable_length(at - previous) + event
        previous = at
    return bytes(data) + _END_OF_TRACK


__all__ = ["TICKS_PER_BEAT", "TempoMap", "channel_for", "variable_length", "write_midi"]
