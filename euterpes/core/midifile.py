"""Writing a performance as a Standard MIDI File.

The file has one tempo track at 120 crotchets a minute and one track of notes per staff. At that
tempo a second is exactly two beats, so the times of the performance, where the tempo changes of
the score are already applied, carry over without any tempo map.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import BinaryIO

from euterpes.core.playback import PlayedNote

TICKS_PER_BEAT = 480
"""The time resolution of the file: ticks per crotchet."""

_MICROSECONDS_PER_BEAT = 500_000  # 120 beats a minute
_BEATS_PER_SECOND = 2
_PERCUSSION_CHANNEL = 9
_MELODIC_CHANNELS = 15
_END_OF_TRACK = b"\x00\xff\x2f\x00"


def write_midi(
    notes: Sequence[PlayedNote], target: BinaryIO, ticks_per_beat: int = TICKS_PER_BEAT
) -> None:
    """Write a performance to an open binary file as a format 1 Standard MIDI File.

    Raises:
        ValueError: If ``ticks_per_beat`` is not between 1 and 32767.
    """
    if not 0 < ticks_per_beat < 0x8000:
        raise ValueError(f"ticks per beat must be 1 to 32767, got {ticks_per_beat}")
    staves = sorted({note.staff for note in notes})
    tracks = [_tempo_track()]
    for index, staff in enumerate(staves):
        staff_notes = [note for note in notes if note.staff == staff]
        tracks.append(_note_track(staff_notes, channel_for(index), ticks_per_beat))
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


def _tempo_track() -> bytes:
    tempo = b"\x00\xff\x51\x03" + _MICROSECONDS_PER_BEAT.to_bytes(3, "big")
    return tempo + _END_OF_TRACK


def _note_track(notes: Sequence[PlayedNote], channel: int, ticks_per_beat: int) -> bytes:
    """The note events of one staff, each with the time since the previous one."""
    events: list[tuple[int, int, int, int]] = []  # tick, 1 for on and 0 for off, pitch, velocity
    for note in notes:
        pitch = min(max(note.pitch, 0), 127)
        start = _tick(note.start, ticks_per_beat)
        end = max(_tick(note.end, ticks_per_beat), start + 1)  # released after it starts
        events.append((start, 1, pitch, min(max(note.velocity, 1), 127)))
        events.append((end, 0, pitch, 0))
    events.sort()
    data = bytearray()
    previous = 0
    for tick, is_on, pitch, velocity in events:
        status = (0x90 if is_on else 0x80) | channel
        data += variable_length(tick - previous) + bytes((status, pitch, velocity))
        previous = tick
    return bytes(data) + _END_OF_TRACK


def _tick(seconds: float, ticks_per_beat: int) -> int:
    return round(max(seconds, 0.0) * _BEATS_PER_SECOND * ticks_per_beat)
