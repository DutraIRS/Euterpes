"""The recorder over a real player, with a fake clock and a recording synthesiser."""

import pytest

from euterpes.core.model import TimeSignature
from euterpes.core.recording import MAX_SECONDS
from euterpes.services.player import Player
from euterpes.services.recorder import Recorder
from tests.fakes import FakeClock, RecordingSynth

FOUR_FOUR = TimeSignature(4, 4)


@pytest.fixture
def clock():
    return FakeClock(10.0)


@pytest.fixture
def synth():
    return RecordingSynth()


@pytest.fixture
def player(clock, synth):
    return Player(clock, synth, lookahead=0.1)


@pytest.fixture
def recorder(player):
    return Recorder(player)


def run(player, recorder, clock, seconds, step=1 / 60):
    for _ in range(round(seconds / step)):
        player.tick()
        recorder.tick()
        clock.advance(step)


def test_notes_are_timed_from_the_first_beat_after_the_count_in(player, recorder, clock):
    recorder.start(120, FOUR_FOUR, count_in=1)
    origin = player.pulse_origin + 2.0
    recorder.note(60, 90, origin + 0.5)
    recorder.note(60, 0, origin + 0.9)
    recorder.note(64, 90, origin + 1.0)
    recorder.note(64, 0, origin + 1.5)
    clock.advance(5)
    take = recorder.stop()
    assert [(n.pitch, round(n.start, 3), round(n.end, 3)) for n in take.notes] == [
        (60, 0.5, 0.9),
        (64, 1.0, 1.5),
    ]
    assert not take.truncated


def test_the_count_in_clicks_and_then_the_metronome(player, recorder, clock, synth):
    recorder.start(120, FOUR_FOUR, count_in=1)
    assert recorder.tick().counting_in
    run(player, recorder, clock, 3.0)
    clicks = synth.of("click")
    assert [accent for _, accent, _ in clicks][:5] == [True, False, False, False, True]
    assert not recorder.tick().counting_in
    recorder.stop()
    assert not player.pulse_running


def test_progress_counts_bars_and_beats(player, recorder, clock):
    recorder.start(120, FOUR_FOUR, count_in=1)
    clock.advance(0.05 + 2.0 + 2.6)
    progress = recorder.tick()
    assert (progress.bar, progress.beat) == (2, 2)
    assert progress.seconds == pytest.approx(2.6)


def test_notes_during_the_count_in_are_dropped_but_a_slightly_early_one_is_kept(player, recorder):
    recorder.start(120, FOUR_FOUR, count_in=1)
    origin = player.pulse_origin + 2.0
    recorder.note(60, 90, origin - 1.0)
    recorder.note(60, 0, origin - 0.9)
    recorder.note(62, 90, origin - 0.1)
    take = recorder.stop()
    assert [(n.pitch, n.start) for n in take.notes] == [(62, 0.0)]


def test_without_the_metronome_the_first_note_is_the_first_beat(player, recorder, clock, synth):
    recorder.start(120, FOUR_FOUR, metronome=False)
    recorder.note(60, 80, 12.0)
    recorder.note(60, 0, 12.4)
    recorder.note(62, 80, 12.5)
    clock.advance(3)
    take = recorder.stop()
    assert [(n.pitch, round(n.start, 3)) for n in take.notes] == [(60, 0.0), (62, 0.5)]
    assert not player.pulse_running and not synth.of("click")


def test_a_single_voice_note_ends_where_the_next_begins(player, recorder):
    recorder.start(120, FOUR_FOUR, count_in=0, single_voice=True)
    origin = player.pulse_origin
    recorder.note(60, 80, origin)
    recorder.note(62, 80, origin + 0.5)
    take = recorder.stop()
    assert round(take.notes[0].end, 3) == 0.5
    assert take.notes[1].end >= take.notes[1].start


def test_notes_still_held_are_ended_by_stop(player, recorder, clock):
    recorder.start(120, FOUR_FOUR, count_in=0)
    recorder.note(60, 80, player.pulse_origin)
    clock.advance(1.05)
    take = recorder.stop()
    assert take.notes[0].end == pytest.approx(1.0, abs=0.1)


def test_playing_stops_at_the_limit_and_the_take_says_so(player, recorder, clock):
    recorder.start(120, FOUR_FOUR, count_in=0)
    recorder.note(60, 80, player.pulse_origin + 1)
    clock.advance(MAX_SECONDS + 5)
    recorder.tick()
    assert not recorder.active and recorder.truncated
    assert not player.pulse_running
    assert recorder.stop().truncated


def test_notes_when_not_recording_are_ignored(recorder):
    recorder.note(60, 80, 1.0)
    assert recorder.stop().notes == ()


def test_the_inbox_is_bounded(player, recorder):
    recorder.start(120, FOUR_FOUR, count_in=0)
    for number in range(10_000):
        recorder.note(60 + number % 20, 80, player.pulse_origin + number * 0.001)
    assert len(recorder.stop().notes) <= 4096
