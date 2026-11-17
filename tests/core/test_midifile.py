"""Writing a performance as a Standard MIDI File, checked byte by byte."""

import io

import pytest

from euterpes.core.midifile import channel_for, variable_length, write_midi
from euterpes.core.playback import PlayedNote


def note(start, end, pitch, staff=0, velocity=90):
    return PlayedNote(start, end, pitch, velocity, staff, 0, 0)


def written(notes, ticks_per_beat=480):
    target = io.BytesIO()
    write_midi(notes, target, ticks_per_beat)
    return target.getvalue()


def chunks(data):
    """The (kind, payload) chunks of a MIDI file."""
    found, offset = [], 0
    while offset < len(data):
        kind, size = data[offset : offset + 4], int.from_bytes(data[offset + 4 : offset + 8], "big")
        found.append((kind, data[offset + 8 : offset + 8 + size]))
        offset += 8 + size
    return found


@pytest.mark.parametrize(
    ("value", "encoded"),
    [
        (0, b"\x00"),
        (0x40, b"\x40"),
        (0x7F, b"\x7f"),
        (0x80, b"\x81\x00"),
        (0x2000, b"\xc0\x00"),
        (0x3FFF, b"\xff\x7f"),
        (0x4000, b"\x81\x80\x00"),
        (0x0FFFFFFF, b"\xff\xff\xff\x7f"),
    ],
)
def test_variable_length_quantities_follow_the_standard(value, encoded):
    assert variable_length(value) == encoded


def test_channels_skip_percussion():
    assert [channel_for(index) for index in range(17)] == [
        0,
        1,
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        10,
        11,
        12,
        13,
        14,
        15,
        0,
        1,
    ]


def test_the_header_says_format_one_and_counts_the_tracks():
    data = written([note(0, 1, 60), note(0, 1, 48, staff=1)])
    kind, header = chunks(data)[0]
    assert kind == b"MThd"
    assert header == b"\x00\x01" + b"\x00\x03" + (480).to_bytes(2, "big")


def test_the_tempo_track_sets_120_beats_a_minute():
    tempo = chunks(written([note(0, 1, 60)]))[1][1]
    assert tempo == b"\x00\xff\x51\x03\x07\xa1\x20" + b"\x00\xff\x2f\x00"


def test_a_second_is_two_beats_and_releases_come_before_starts():
    track = chunks(written([note(0.0, 0.5, 60), note(0.5, 1.0, 62, velocity=70)]))[2][1]
    assert track == (
        b"\x00\x90\x3c\x5a"  # at 0: C4 on, velocity 90
        b"\x83\x60\x80\x3c\x00"  # 480 ticks later: C4 off
        b"\x00\x90\x3e\x46"  # same tick: D4 on, velocity 70
        b"\x83\x60\x80\x3e\x00"  # 480 ticks later: D4 off
        b"\x00\xff\x2f\x00"
    )


def test_each_staff_gets_its_own_track_and_channel():
    tracks = chunks(written([note(0, 1, 48, staff=3), note(0, 1, 60, staff=1)]))[2:]
    assert [track[1] for _, track in tracks] == [0x90, 0x91]
    assert [track[2] for _, track in tracks] == [60, 48]


def test_values_out_of_range_are_brought_into_range():
    track = chunks(written([note(-1.0, 0.0, 200, velocity=0)]))[2][1]
    assert track[:8] == b"\x00\x90\x7f\x01\x01\x80\x7f\x00"  # a note lasts a tick at least


def test_an_empty_performance_is_a_file_with_only_the_tempo_track():
    assert [kind for kind, _ in chunks(written([]))] == [b"MThd", b"MTrk"]


def test_the_resolution_must_fit_the_header():
    with pytest.raises(ValueError, match="ticks per beat"):
        written([], ticks_per_beat=0x8000)


def test_a_real_midi_reader_agrees():
    mido = pytest.importorskip("mido")
    notes = [note(0.0, 0.5, 60), note(0.25, 1.0, 64, staff=1), note(1.0, 1.5, 67)]
    parsed = mido.MidiFile(file=io.BytesIO(written(notes)))
    assert parsed.type == 1
    assert parsed.ticks_per_beat == 480
    seconds = 0.0
    starts = []
    for message in parsed:  # iterating a MidiFile yields messages with delta times in seconds
        seconds += message.time
        if message.type == "note_on" and message.velocity:
            starts.append((round(seconds, 6), message.note))
    assert starts == [(0.0, 60), (0.25, 64), (1.0, 67)]
