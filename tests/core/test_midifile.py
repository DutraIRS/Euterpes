"""The MIDI writer checked by reading the bytes back: by hand with struct, then with mido."""

from __future__ import annotations

import struct

import pytest
from mido import MidiFile  # type: ignore[import-untyped]

from euterpes.core.midifile import DEFAULT_TICKS_PER_QUARTER, channel_for_staff, midi_bytes
from euterpes.core.playback import PlayedNote


def note(start: float, end: float, pitch: int, velocity: int = 64, staff: int = 0) -> PlayedNote:
    return PlayedNote(
        start=start, end=end, pitch=pitch, velocity=velocity, staff=staff, voice=0, event_id=0
    )


def chunks(data: bytes) -> tuple[bytes, bytes, bytes, bytes]:
    """Split the file into header and one track chunk, asserting the magic strings."""
    assert data[:4] == b"MThd"
    header_len = struct.unpack(">I", data[4:8])[0]
    assert header_len == 6
    header = data[8:14]
    assert data[14:18] == b"MTrk"
    track_len = struct.unpack(">I", data[18:22])[0]
    track = data[22:]
    assert len(track) == track_len
    return data[:4], header, data[14:18], track


def read_vlq(track: bytes, i: int) -> tuple[int, int]:
    """Read one variable-length quantity starting at ``i``; return (value, next index)."""
    value = 0
    while True:
        byte = track[i]
        i += 1
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, i


def parse_track(track: bytes) -> list[tuple[int, int, int, int]]:
    """Parse a track of full-status events into (delta, status, data1, data2) tuples."""
    events: list[tuple[int, int, int, int]] = []
    i = 0
    while i < len(track):
        delta, i = read_vlq(track, i)
        status = track[i]
        i += 1
        if status == 0xFF:
            kind = track[i]
            i += 1
            length, i = read_vlq(track, i)
            data = track[i : i + length]
            i += length
            events.append((delta, 0xFF, kind, data[0] if data else 0))
        else:
            events.append((delta, status, track[i], track[i + 1]))
            i += 2
    return events


def test_header_is_format_1() -> None:
    _, header, _, _ = chunks(midi_bytes([], bpm=120.0))
    fmt, ntracks, division = struct.unpack(">HHH", header)
    assert fmt == 1
    assert ntracks == 1
    assert division == DEFAULT_TICKS_PER_QUARTER


def test_tempo_meta_event() -> None:
    _, _, _, track = chunks(midi_bytes([], bpm=120.0))
    events = parse_track(track)
    # delta 0, meta, kind 0x51, first payload byte of 500000 usec = 0x07A120
    assert events[0] == (0, 0xFF, 0x51, 0x07)


def test_tempo_value_exact() -> None:
    _, _, _, track = chunks(midi_bytes([], bpm=120.0))
    i = track.index(b"\xff\x51\x03") + 3
    assert struct.unpack(">I", b"\x00" + track[i : i + 3])[0] == 500_000


def test_time_signature_meta_event() -> None:
    _, _, _, track = chunks(midi_bytes([], bpm=60.0, time_signature=(3, 8)))
    events = parse_track(track)
    # delta 0, meta, kind 0x58, numerator 3
    assert events[1] == (0, 0xFF, 0x58, 3)


def test_note_deltas_and_order() -> None:
    # At 120 bpm, 480 tpq: one tick is 1/480 s... 60/120/480 = 1/960 s per tick.
    # Starts: 0.0 and 0.5 s -> ticks 0 and 240; ends 0.25 and 1.0 -> 120 and 480.
    notes = [note(0.0, 0.25, 60), note(0.5, 1.0, 64, velocity=100, staff=1)]
    _, _, _, track = chunks(midi_bytes(notes, bpm=120.0))
    events = [e for e in parse_track(track) if e[1] != 0xFF]
    # order: off@120, on@240 (pitch 64, channel 1 from staff 1), off@480 — offs before ons
    deltas = [e[0] for e in events]
    statuses = [e[1] for e in events]
    pitches = [e[2] for e in events]
    velocities = [e[3] for e in events]
    assert statuses == [0x90, 0x80, 0x91, 0x81]
    # ticks: 0.25 s -> 240, 0.5 s -> 480, 1.0 s -> 960 (120 bpm, 480 tpq)
    assert deltas == [0, 240, 240, 480]
    assert pitches == [60, 60, 64, 64]
    assert velocities == [64, 64, 100, 100]


def test_note_off_before_note_on_at_equal_ticks() -> None:
    # Adjacent notes with no gap: the off of the first and the on of the second share a tick.
    notes = [note(0.0, 0.5, 60), note(0.5, 1.0, 62)]
    _, _, _, track = chunks(midi_bytes(notes, bpm=60.0))  # 60 bpm: 0.5 s = 240 ticks
    events = [e for e in parse_track(track) if e[1] != 0xFF]
    assert [e[1] for e in events] == [0x90, 0x80, 0x90, 0x80]


def test_velocities_clamped() -> None:
    notes = [note(0.0, 0.1, 60, velocity=200), note(0.2, 0.3, 61, velocity=0)]
    _, _, _, track = chunks(midi_bytes(notes, bpm=60.0))
    events = [e for e in parse_track(track) if e[1] != 0xFF]
    ons = [e[3] for e in events if e[1] == 0x90]
    assert ons == [127, 1]


def test_channel_for_staff_skips_nine() -> None:
    assert [channel_for_staff(s) for s in range(9)] == [0, 1, 2, 3, 4, 5, 6, 7, 8]
    assert channel_for_staff(9) == 10  # 9 itself is skipped
    assert channel_for_staff(15) == 0
    assert channel_for_staff(10) == 11


def test_channels_written_from_staff() -> None:
    notes = [note(0.0, 0.25, 60, staff=1), note(0.0, 0.25, 67, staff=9)]
    _, _, _, track = chunks(midi_bytes(notes, bpm=60.0))
    events = [e for e in parse_track(track) if e[1] != 0xFF]
    assert events[0][1] == 0x90 | 1  # staff 1 -> channel 1
    assert events[1][1] == 0x90 | 10  # staff 9 -> channel 10, drums skipped


def test_bad_bpm_rejected() -> None:
    with pytest.raises(ValueError):
        midi_bytes([], bpm=0.0)


def test_mido_reads_pitches_and_tempo(tmp_path) -> None:  # type: ignore[no-untyped-def]
    notes = [note(0.0, 0.5, 60), note(0.5, 1.0, 64, velocity=100)]
    path = tmp_path / "out.mid"
    path.write_bytes(midi_bytes(notes, bpm=120.0))
    parsed = MidiFile(str(path))
    msgs = [m for m in parsed.tracks[0] if m.type == "note_on" and m.velocity > 0]
    assert [m.note for m in msgs] == [60, 64]
    assert msgs[1].velocity == 100
    tempos = [m for m in parsed.tracks[0] if m.type == "set_tempo"]
    assert tempos[0].tempo == 500_000
    assert parsed.ticks_per_beat == DEFAULT_TICKS_PER_QUARTER
