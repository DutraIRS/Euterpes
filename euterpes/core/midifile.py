"""A minimal Standard MIDI File writer.

One format-1 header, one track chunk: a tempo meta event, a time-signature meta event,
the note on/off pairs of the performance, and the end-of-track meta event. Stdlib only;
the tests read the bytes back by hand and, with ``mido`` installed in the virtual
environment, again through a real parser.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from euterpes.core.playback import PlayedNote

DEFAULT_TICKS_PER_QUARTER = 480
"""Ticks per quarter note when the caller does not say."""

_META_TEMPO = 0x51
_META_TIME_SIGNATURE = 0x58
_META_END_OF_TRACK = 0x2F


def channel_for_staff(staff: int) -> int:
    """The MIDI channel of a staff: staff number modulo 16, with channel 9 skipped."""
    number = staff % 16
    return (number + 1) % 16 if number >= 9 else number


def midi_bytes(
    notes: Sequence[PlayedNote],
    *,
    bpm: float,
    time_signature: tuple[int, int] = (4, 4),
    ticks_per_quarter: int = DEFAULT_TICKS_PER_QUARTER,
) -> bytes:
    """Render a performance as a format-1 Standard MIDI File in memory.

    Args:
        notes: The notes of the performance, in performance seconds.
        bpm: Crotchets per minute of the performance.
        time_signature: The metre, numerator over denominator.
        ticks_per_quarter: The division of the file.

    Returns:
        The bytes of the whole file: one header chunk and one track chunk.
    """
    track = b"".join(
        (
            _tempo_event(bpm),
            _time_signature_event(time_signature),
            _note_events(notes, bpm, ticks_per_quarter),
            _end_of_track(),
        )
    )
    header = b"MThd" + (6).to_bytes(4, "big") + (1).to_bytes(2, "big")
    header += (1).to_bytes(2, "big") + ticks_per_quarter.to_bytes(2, "big")
    return header + b"MTrk" + len(track).to_bytes(4, "big") + track


def write_midi(
    path: str | Path,
    notes: Sequence[PlayedNote],
    *,
    bpm: float,
    time_signature: tuple[int, int] = (4, 4),
    ticks_per_quarter: int = DEFAULT_TICKS_PER_QUARTER,
) -> None:
    """Write a performance to ``path`` as a Standard MIDI File."""
    Path(path).write_bytes(
        midi_bytes(
            notes,
            bpm=bpm,
            time_signature=time_signature,
            ticks_per_quarter=ticks_per_quarter,
        )
    )


def _vlq(value: int) -> bytes:
    """Encode a non-negative integer as a MIDI variable-length quantity."""
    if value == 0:
        return b"\x00"
    parts = [value & 0x7F]
    value >>= 7
    while value:
        parts.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(parts))


def _meta(kind: int, data: bytes) -> bytes:
    """A meta event at tick 0 of the track, where the setup events live."""
    return b"\x00\xff" + bytes([kind]) + _vlq(len(data)) + data


def _tempo_event(bpm: float) -> bytes:
    """One tempo meta event: microseconds per quarter note, from crotchets per minute."""
    if bpm <= 0.0:
        raise ValueError(f"bpm must be positive, not {bpm}")
    usec = round(60_000_000.0 / bpm)
    return _meta(_META_TEMPO, usec.to_bytes(3, "big"))


def _time_signature_event(time_signature: tuple[int, int]) -> bytes:
    """One time-signature meta event with the usual MIDI metronome defaults."""
    numerator, denominator = time_signature
    data = bytes([numerator, denominator.bit_length() - 1, 24, 8])
    return _meta(_META_TIME_SIGNATURE, data)


def _end_of_track() -> bytes:
    """The end-of-track meta event, after the last event."""
    return _meta(_META_END_OF_TRACK, b"")


def _tick(seconds: float, bpm: float, ticks_per_quarter: int) -> int:
    """Performance seconds to ticks: a quarter note lasts ``60 / bpm`` seconds."""
    return round(seconds * bpm / 60.0 * ticks_per_quarter)


def _note_events(notes: Sequence[PlayedNote], bpm: float, ticks_per_quarter: int) -> bytes:
    """Every note on and note off, with delta times, offs before ons at equal ticks."""
    events: list[tuple[int, int, int, int, int]] = []
    for note in notes:
        channel = channel_for_staff(note.staff)
        pitch = min(127, max(0, note.pitch))
        velocity = min(127, max(1, note.velocity))
        start = _tick(note.start, bpm, ticks_per_quarter)
        end = max(start, _tick(note.end, bpm, ticks_per_quarter))
        events.append((end, 0, pitch, velocity, channel))  # off sorts first
        events.append((start, 1, pitch, velocity, channel))
    events.sort()
    out = bytearray()
    previous = 0
    for tick, is_on, pitch, velocity, channel in events:
        status = 0x90 if is_on else 0x80
        out += _vlq(tick - previous)
        out += bytes([status | channel, pitch, velocity])
        previous = tick
    return bytes(out)
