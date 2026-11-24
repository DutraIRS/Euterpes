"""Handing cues to the synthesiser ahead of time, exactly once each."""

from fractions import Fraction

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from euterpes.core.metronome import Click
from euterpes.core.playback import PlayedNote
from euterpes.core.scheduler import Cue, CueKind, Scheduler, cues, voice_channel
from euterpes.core.transport import Transport
from tests.fakes import FakeClock, RecordingSynth


def note(start, end, pitch, staff=0, voice=0, velocity=80):
    return PlayedNote(start, end, pitch, velocity, staff, voice, 0)


SCALE = [note(index * 0.5, index * 0.5 + 0.5, 60 + index) for index in range(8)]


def make(material, duration=4.0, lookahead=0.1):
    clock = FakeClock(1000.0)
    transport = Transport(clock, duration)
    synth = RecordingSynth()
    return clock, transport, synth, Scheduler(transport, synth, material, lookahead)


def run(clock, scheduler, seconds, step=1 / 60):
    for _ in range(round(seconds / step)):
        scheduler.tick()
        clock.advance(step)


def test_cues_put_releases_before_starts_at_one_position():
    found = cues([note(0.0, 0.5, 60), note(0.5, 1.0, 62)], [Click(0.5, True, 0, 1)])
    assert [(cue.position, cue.kind) for cue in found] == [
        (0.0, CueKind.NOTE_ON),
        (0.5, CueKind.NOTE_OFF),
        (0.5, CueKind.CLICK),
        (0.5, CueKind.NOTE_ON),
        (1.0, CueKind.NOTE_OFF),
    ]


def test_each_staff_and_voice_gets_its_own_channel():
    assert (
        len(
            {
                voice_channel(note(0, 1, 60, staff, voice))
                for staff in range(4)
                for voice in range(5)
            }
        )
        == 20
    )
    assert cues([note(0, 1, 60)], channel_of=lambda _: 7)[0].channel == 7


def test_nothing_is_sent_while_stopped():
    clock, _, synth, scheduler = make(cues(SCALE))
    run(clock, scheduler, 1.0)
    assert synth.calls == []


def test_every_cue_is_sent_once_at_its_exact_clock_time():
    clock, transport, synth, scheduler = make(cues(SCALE))
    transport.play()
    run(clock, scheduler, 4.5)
    starts = synth.of("on")
    assert [(pitch, at) for _, pitch, _, _, at in starts] == [
        (60 + index, 1000.0 + index * 0.5) for index in range(8)
    ]
    assert len(synth.of("off")) == 8


def test_notes_are_sent_ahead_of_time_but_not_further_than_the_lookahead():
    clock, transport, synth, scheduler = make(cues(SCALE))
    transport.play()
    clock.advance(0.45)
    scheduler.tick()
    assert [call[1] for call in synth.of("on")] == [60, 61]


def test_clicks_reach_the_synthesiser():
    clock, transport, synth, scheduler = make(
        cues([], [Click(0.0, True, 0, 1), Click(1.0, False, 0, 2)])
    )
    transport.play()
    run(clock, scheduler, 1.5)
    assert synth.of("click") == [("click", True, 1000.0), ("click", False, 1001.0)]


def test_half_speed_doubles_the_clock_times():
    clock, transport, synth, scheduler = make(cues(SCALE))
    transport.set_rate(0.5)
    transport.play()
    run(clock, scheduler, 3.0)
    assert [call[4] for call in synth.of("on")][:3] == [1000.0, 1001.0, 1002.0]


def test_a_seek_silences_and_starts_again_from_the_new_place():
    clock, transport, synth, scheduler = make(cues(SCALE))
    transport.play()
    run(clock, scheduler, 0.6)
    transport.seek(3.0)
    run(clock, scheduler, 0.6)
    assert ("silence",) in synth.calls
    last_silence = len(synth.calls) - 1 - synth.calls[::-1].index(("silence",))
    after = synth.calls[last_silence:]
    assert [call[1] for call in after if call[0] == "on"] == [66, 67]


def test_a_loop_releases_what_sounds_and_plays_its_start_again():
    clock, transport, synth, scheduler = make(cues([note(0.0, 2.0, 60), note(1.0, 1.5, 64)]))
    transport.set_loop(0.0, 1.2)
    transport.play()
    run(clock, scheduler, 2.6)
    starts = [(call[1], round(call[4] - 1000, 6)) for call in synth.of("on")]
    assert starts == [(60, 0.0), (64, 1.0), (60, 1.2), (64, 2.2), (60, 2.4)]
    released = [(call[1], round(call[3] - 1000, 6)) for call in synth.of("off")]
    assert (60, 1.2) in released and (64, 1.2) in released


def test_the_end_of_the_piece_releases_what_still_sounds():
    clock, transport, synth, scheduler = make(cues([note(0.0, 9.0, 60)]), duration=1.0)
    transport.play()
    run(clock, scheduler, 1.5)
    assert synth.of("off") == [("off", 60, 0, 1001.0)]


def test_the_gate_holds_the_cues_after_it_until_it_is_released():
    clock, transport, synth, scheduler = make(cues(SCALE))
    transport.hold_at(1.0)
    transport.play()
    run(clock, scheduler, 3.0)
    assert [call[1] for call in synth.of("on")] == [60, 61]
    transport.hold_at(2.0)
    scheduler.tick()
    on_at_gate = synth.of("on")[2]
    assert on_at_gate[1] == 62
    assert on_at_gate[4] == pytest.approx(clock.time)


def test_set_cues_replaces_the_material_from_now_on():
    clock, transport, synth, scheduler = make(cues(SCALE))
    transport.play()
    run(clock, scheduler, 1.1)
    scheduler.set_cues(cues(SCALE, [Click(1.5, True, 0, 1)]))
    run(clock, scheduler, 0.6)
    assert synth.of("click") == [("click", True, 1001.5)]
    assert [call[1] for call in synth.of("on")].count(62) == 1


def test_a_release_with_no_start_sent_is_not_passed_on():
    clock, transport, synth, scheduler = make(cues(SCALE))
    transport.seek(0.25)
    transport.play()
    run(clock, scheduler, 0.3)
    assert ("off", 60, 0, 1000.25) not in synth.calls


def test_the_lookahead_must_be_positive():
    with pytest.raises(ValueError, match="positive"):
        make(cues(SCALE), lookahead=0)


@settings(max_examples=60, deadline=None)
@given(st.lists(st.floats(min_value=0.001, max_value=0.09), min_size=10, max_size=400))
def test_irregular_ticks_neither_lose_nor_double_a_cue(intervals):
    material = cues(SCALE, [Click(index * 0.25, index % 4 == 0, 0, 1) for index in range(16)])
    clock, transport, synth, scheduler = make(material)
    transport.play()
    for interval in intervals:
        scheduler.tick()
        clock.advance(interval)
    scheduler.tick()
    horizon = min(Fraction(clock.time) + Fraction(0.1) - 1000, Fraction(4))
    expected = [cue for cue in material if cue.position < horizon]
    sent_on = [(call[1], call[4]) for call in synth.of("on")]
    assert sent_on == [
        (cue.pitch, 1000.0 + cue.position) for cue in expected if cue.kind is CueKind.NOTE_ON
    ]
    sent_clicks = [call[2] for call in synth.of("click")]
    assert sent_clicks == [1000.0 + cue.position for cue in expected if cue.kind is CueKind.CLICK]


def test_a_cue_is_a_plain_value():
    assert Cue(1.0, CueKind.CLICK, accent=True) == Cue(1.0, CueKind.CLICK, 0, 0, 0, True)


def test_four_times_the_speed_keeps_every_note_on_time():
    """C15: at 400 % each cue still gets its exact clock time, a quarter of the written one."""
    clock, transport, synth, scheduler = make(cues(SCALE))
    transport.set_rate(4.0)
    transport.play()
    run(clock, scheduler, 1.5)
    starts = [(call[1], call[4]) for call in synth.of("on")]
    assert starts == [(60 + index, pytest.approx(1000.0 + index * 0.125)) for index in range(8)]
    assert len(synth.of("off")) == 8
