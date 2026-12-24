"""Writing a performance as a Standard MIDI File, checked byte by byte."""

import io
from fractions import Fraction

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


SIX_EIGHT = r"""\relative c'' { \time 6/8 \tempo 4. = 50 a8 e'4 e4. | cis8 d e d4. |
  \repeat volta 2 { \time 3/4 \tempo 4 = 90 c4 b a } }"""


def _round_trip(text):
    from euterpes.core.importers import read_midi
    from euterpes.core.lilypond import parse
    from euterpes.core.playback import performance
    from euterpes.core.timing import Timeline

    score = parse(text).score
    target = io.BytesIO()
    write_midi(performance(score, Timeline(score)), target, score=score)
    return score, read_midi(target.getvalue())


def test_with_its_score_a_file_keeps_the_metre_the_tempo_and_the_written_lengths():
    score, back = _round_trip(SIX_EIGHT)
    assert (back.times[0].time.numerator, back.times[0].time.denominator) == (6, 8)
    assert back.tempos[0].per_minute == 75  # a dotted crotchet at 50 is 75 crotchets
    first_bars = [
        (event.onset, note.pitch.midi)
        for event in back.staves[0].voices[0].events
        for note in event.notes
        if event.onset < 1
    ]
    written = [
        (event.onset, note.pitch.midi)
        for event in score.staves[0].voices[0].events
        for note in event.notes
        if event.onset < 1
    ]
    assert first_bars == written


def test_tempo_and_metre_changes_are_written_each_time_the_performance_reaches_them():
    from euterpes.core.lilypond import parse
    from euterpes.core.midifile import TempoMap
    from euterpes.core.timing import Timeline

    score = parse(SIX_EIGHT).score
    tempo = TempoMap.of(score, Timeline(score))
    rates = [rate for _seconds, rate in tempo.changes]
    assert rates == [75.0, 90.0, 90.0]  # the repeat reaches the second mark twice
    assert tempo.beats(60 / 75 * 3) == pytest.approx(3.0)


def _written(text: str) -> bytes:
    import io

    from euterpes.core.lilypond import parse
    from euterpes.core.playback import performance
    from euterpes.core.timing import Timeline

    score = parse(text).score
    target = io.BytesIO()
    write_midi(performance(score, Timeline(score)), target, score=score)
    return target.getvalue()


def test_the_title_key_instrument_and_lyrics_come_back_through_midi():
    from euterpes.core.importers import read_midi

    back = read_midi(
        _written(
            r'\header { title = "Canção — 歌" }'
            "\n"
            r'\new Staff \with { instrumentName = "Flute" } '
            r"{ \key d \major d'4 e' fis'2 | a'1 } \addlyrics { Ma -- ria sol __ dó }"
        )
    )
    assert back.title == "Canção — 歌"
    assert back.staves[0].instrument == "Flute"
    assert back.staves[0].keys[0].key.fifths == 2
    sung = [(s.text, s.hyphen) for e in back.events() for s in e.lyrics]
    assert sung == [("Ma", True), ("ria", False), ("sol", False), ("dó", False)]


def test_a_repeat_goes_back_to_the_metre_and_the_key_of_its_start():
    _score, back = _round_trip(
        r"{ \time 4/4 g'1 \repeat volta 2 { g'1 \time 3/4 \key d \major d'2. } }"
    )
    assert [change.time.numerator for change in back.times] == [4, 3, 4, 3]
    assert [change.position for change in back.times] == [0, 2, Fraction(11, 4), Fraction(15, 4)]
    assert [change.key.fifths for change in back.staves[0].keys] == [0, 2, 0, 2]


@pytest.mark.parametrize("sung", [r"c'1\trill", r"<c' e' g'>1\arpeggio", r"c'1:16", r"c'1\turn"])
def test_a_note_played_as_many_sings_its_syllable_once(sung):
    from euterpes.core.importers.midi import parse_midi

    text = rf"\repeat volta 2 {{ {sung} }} \addlyrics {{ one }} \addlyrics {{ two }}"
    words = [text for _track, _tick, text in parse_midi(_written(text)).lyrics]
    assert words == ["one", "two"]


def test_a_staffs_midi_instrument_is_set_on_its_channel():
    text = r"""<< \new Staff { c'1 }
      \new Staff \with { midiInstrument = "cello" } { c1 } >>"""
    data = _written(text)
    assert data.count(bytes((0x00, 0xC1, 42))) == 1  # at the start, on the second channel
    assert bytes((0x00, 0xC0)) not in data


def test_a_repeated_passage_sings_its_second_verse_the_second_time():
    from euterpes.core.importers.midi import parse_midi

    data = _written(r"\repeat volta 2 { c'2 d' } \addlyrics { one two } \addlyrics { three four }")
    words = [text for _track, _tick, text in parse_midi(data).lyrics]
    assert words == ["one", "two", "three", "four"]
