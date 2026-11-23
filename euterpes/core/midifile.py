"""Writing a performance as a Standard MIDI File.

The file has one tempo track and one track of notes per staff. Given the score, the tempo track
holds its tempo marks and time signatures where the performance reaches them, repeats
included, and the notes are placed in beats under that tempo map: another program, or Euterpes
reading the file back, finds the metre, the tempo and the written lengths again. Without the
score the file runs at 120 crotchets a minute, where a second is exactly two beats.
"""

from __future__ import annotations

import itertools
from bisect import bisect_right
from collections.abc import Callable, Sequence
from typing import BinaryIO

from euterpes.core.model import DEFAULT_TEMPO, Score
from euterpes.core.playback import PlayedNote
from euterpes.core.timing import Timeline

TICKS_PER_BEAT = 480
"""The time resolution of the file: ticks per crotchet."""

_PLAIN_TEMPO = 120.0  # crotchets a minute when the score is not given
_PERCUSSION_CHANNEL = 9
_MELODIC_CHANNELS = 15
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
        """The tempo map of a score as it is performed, each repeat at its own moment."""
        marks = [mark for mark in score.tempos if mark.per_minute is not None] or [DEFAULT_TEMPO]
        changes = [
            (seconds, float(mark.per_minute or 0) * float(mark.beat) * 4)
            for mark in marks
            for seconds in timeline.occurrences(mark.position) or (0.0,)
        ]
        return TempoMap(changes)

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
) -> None:
    """Write a performance to an open binary file as a format 1 Standard MIDI File.

    With the ``score`` the notes were played from, its tempo marks and time signatures are
    written too, and the notes keep their written lengths in beats.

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
        meta += _time_events(score, timeline, tick)
    tracks = [_meta_track(meta)]
    for index, staff in enumerate(staves):
        staff_notes = [note for note in notes if note.staff == staff]
        tracks.append(_note_track(staff_notes, channel_for(index), tick))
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


def _time_events(score: Score, timeline: Timeline, tick: Ticks) -> list[tuple[int, bytes]]:
    """A time-signature event wherever the performance reaches a change of metre."""
    events = []
    for change in score.times:
        time = change.time
        power = time.denominator.bit_length() - 1
        if 2**power != time.denominator or time.numerator > 255:
            continue  # a metre MIDI cannot write, such as 3/10
        data = b"\xff\x58\x04" + bytes((time.numerator, power, 24, 8))
        events += [(tick(seconds), data) for seconds in timeline.occurrences(change.position)]
    return events


def _meta_track(events: list[tuple[int, bytes]]) -> bytes:
    data = bytearray()
    previous = 0
    for at, event in sorted(events, key=lambda item: item[0]):
        data += variable_length(at - previous) + event
        previous = at
    return bytes(data) + _END_OF_TRACK


def _note_track(notes: Sequence[PlayedNote], channel: int, tick: Ticks) -> bytes:
    """The note events of one staff, each with the time since the previous one."""
    events: list[tuple[int, int, int, int]] = []  # tick, 1 for on and 0 for off, pitch, velocity
    for note in notes:
        pitch = min(max(note.pitch, 0), 127)
        start = tick(note.start)
        end = max(tick(note.end), start + 1)  # released after it starts
        events.append((start, 1, pitch, min(max(note.velocity, 1), 127)))
        events.append((end, 0, pitch, 0))
    events.sort()
    data = bytearray()
    previous = 0
    for at, is_on, pitch, velocity in events:
        status = (0x90 if is_on else 0x80) | channel
        data += variable_length(at - previous) + bytes((status, pitch, velocity))
        previous = at
    return bytes(data) + _END_OF_TRACK


__all__ = ["TICKS_PER_BEAT", "TempoMap", "channel_for", "variable_length", "write_midi"]
