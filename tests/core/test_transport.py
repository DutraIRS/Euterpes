"""The transport: positions from a clock, loops, gates and the near future."""

from fractions import Fraction

import pytest

from euterpes.core.transport import Stretch, StretchEnd, Transport, TransportState
from tests.fakes import FakeClock

F = Fraction


@pytest.fixture
def clock():
    return FakeClock(100.0)


@pytest.fixture
def transport(clock):
    return Transport(clock, duration=10.0)


def test_a_new_transport_is_stopped_at_the_start(transport, clock):
    clock.advance(3)
    assert transport.state is TransportState.STOPPED
    assert transport.position() == 0.0
    assert transport.rate == 1.0
    assert transport.upcoming(1.0) == ()


def test_playing_follows_the_clock(transport, clock):
    transport.play()
    clock.advance(2.5)
    assert transport.state is TransportState.PLAYING
    assert transport.position() == 2.5


def test_pause_freezes_and_play_resumes(transport, clock):
    transport.play()
    clock.advance(2)
    transport.pause()
    clock.advance(5)
    assert transport.state is TransportState.PAUSED
    assert transport.position() == 2.0
    transport.play()
    clock.advance(1)
    assert transport.position() == 3.0


def test_play_and_pause_twice_change_nothing(transport, clock):
    transport.play()
    generation = transport.generation
    transport.play()
    assert transport.generation == generation
    transport.pause()
    generation = transport.generation
    transport.pause()
    assert transport.generation == generation


def test_stop_goes_back_to_the_start(transport, clock):
    transport.play()
    clock.advance(4)
    transport.stop()
    assert transport.state is TransportState.STOPPED
    assert transport.position() == 0.0


def test_seek_jumps_in_any_state(transport, clock):
    transport.seek(6)
    assert transport.position() == 6.0
    transport.play()
    clock.advance(1)
    transport.seek(2)
    clock.advance(0.5)
    assert transport.position() == 2.5


def test_seek_before_the_start_leaves_room_for_a_count_in_and_never_past_the_end(transport, clock):
    transport.seek(-3)
    assert transport.position() == -3.0
    transport.seek(50)
    assert transport.position() == 10.0


def test_reaching_the_end_stops_the_transport_there(transport, clock):
    transport.play()
    clock.advance(12)
    assert transport.position() == 10.0
    assert transport.state is TransportState.STOPPED


def test_play_at_the_end_starts_again(transport, clock):
    transport.play()
    clock.advance(12)
    transport.play()
    clock.advance(1)
    assert transport.position() == 1.0


def test_a_slower_rate_keeps_the_position_and_slows_from_there(transport, clock):
    transport.play()
    clock.advance(2)
    transport.set_rate(0.5)
    assert transport.position() == 2.0
    clock.advance(2)
    assert transport.position() == 3.0
    assert transport.rate == 0.5


@pytest.mark.parametrize("rate", [0, -1])
def test_a_rate_must_be_positive(transport, rate):
    with pytest.raises(ValueError, match="positive"):
        transport.set_rate(rate)


def test_a_loop_jumps_back_to_its_start(transport, clock):
    transport.set_loop(2, 4)
    transport.play()
    clock.advance(4.5)
    assert transport.position() == 2.5
    clock.advance(2)
    assert transport.position() == 2.5
    assert transport.loop == (2.0, 4.0)


def test_stop_goes_to_the_loop_start(transport, clock):
    transport.set_loop(2, 4)
    transport.play()
    clock.advance(3)
    transport.stop()
    assert transport.position() == 2.0


def test_a_loop_behind_the_play_head_does_not_pull_it_back(transport, clock):
    transport.seek(5)
    transport.set_loop(1, 3)
    transport.play()
    clock.advance(3)
    assert transport.position() == 8.0


def test_a_loop_past_the_end_lets_the_piece_end(transport, clock):
    transport.set_loop(8, 12)
    transport.seek(9)
    transport.play()
    clock.advance(2)
    assert transport.state is TransportState.STOPPED


def test_clearing_the_loop_goes_on_from_where_it_is(transport, clock):
    transport.set_loop(2, 4)
    transport.play()
    clock.advance(4.5)
    transport.clear_loop()
    clock.advance(2)
    assert transport.position() == 4.5
    assert transport.loop is None


@pytest.mark.parametrize(("start", "end"), [(-1, 2), (3, 3), (3, 3.01), (4, 2)])
def test_a_loop_region_must_make_sense(transport, start, end):
    with pytest.raises(ValueError, match="loop"):
        transport.set_loop(start, end)


def test_the_gate_holds_playing_and_releasing_it_goes_on_at_once(transport, clock):
    transport.hold_at(3)
    transport.play()
    clock.advance(5)
    assert transport.position() == 3.0
    assert transport.state is TransportState.PLAYING
    transport.hold_at(6)
    clock.advance(1)
    assert transport.position() == 4.0
    transport.hold_at(None)
    clock.advance(1)
    assert transport.position() == 5.0
    assert transport.gate is None


def test_a_gate_behind_the_play_head_is_reached_after_the_loop_jumps_back(transport, clock):
    transport.set_loop(2, 6)
    transport.seek(5)
    transport.hold_at(3)
    transport.play()
    clock.advance(1.5)
    assert transport.position() == 2.5
    clock.advance(3)
    assert transport.position() == 3.0


def test_a_gate_the_loop_never_reaches_is_ignored(transport, clock):
    transport.set_loop(2, 6)
    transport.seek(3)
    transport.hold_at(1)
    transport.play()
    clock.advance(4)
    assert transport.position() == 3.0  # wrapped once: 3 -> 6 -> 2 -> 3


def test_pausing_while_held_stays_held_after_play(transport, clock):
    transport.hold_at(2)
    transport.play()
    clock.advance(3)
    transport.pause()
    transport.play()
    clock.advance(3)
    assert transport.position() == 2.0


def test_upcoming_is_one_stretch_within_the_horizon(transport, clock):
    transport.play()
    clock.advance(1)
    assert transport.upcoming(0.5, since=F(101)) == (
        Stretch(F(1), F(3, 2), F(101), F(1), StretchEnd.HORIZON),
    )


def test_upcoming_without_since_starts_where_the_motion_began(transport, clock):
    transport.play()
    clock.advance(0.25)
    (stretch,) = transport.upcoming(0.1)
    assert stretch.start == 0
    assert stretch.clock_start == 100
    assert float(stretch.end) == pytest.approx(0.35)


def test_upcoming_follows_the_rate(transport, clock):
    transport.set_rate(2)
    transport.play()
    (stretch,) = transport.upcoming(1)
    assert (stretch.start, stretch.end, stretch.rate) == (0, 2, 2)
    assert stretch.clock_of(1.5) == F(403, 4)  # 1.5 seconds of music at double speed


def test_upcoming_wraps_at_the_loop(transport, clock):
    transport.set_loop(2, 4)
    transport.seek(3.5)
    transport.play()
    first, second = transport.upcoming(1.0)
    assert first == Stretch(F(7, 2), F(4), F(100), F(1), StretchEnd.WRAP)
    assert second == Stretch(F(2), F(5, 2), F(201, 2), F(1), StretchEnd.HORIZON)


def test_upcoming_stops_at_the_gate_and_holds_nothing_more(transport, clock):
    transport.hold_at(0.5)
    transport.play()
    (stretch,) = transport.upcoming(1.0)
    assert (stretch.start, stretch.end, stretch.stop) == (0, F(1, 2), StretchEnd.GATE)
    clock.advance(1)
    assert transport.upcoming(1.0, since=stretch.clock_end) == ()


def test_upcoming_stops_at_the_end_of_the_piece(transport, clock):
    transport.seek(9.5)
    transport.play()
    (stretch,) = transport.upcoming(1.0)
    assert (stretch.start, stretch.end, stretch.stop) == (F(19, 2), F(10), StretchEnd.END)


def test_upcoming_after_a_release_starts_at_the_gate(transport, clock):
    transport.hold_at(1)
    transport.play()
    (first,) = transport.upcoming(2.0)
    clock.advance(5)
    transport.hold_at(4)
    (second,) = transport.upcoming(0.5, since=first.clock_end)
    assert second.start == 1
    assert second.clock_start == 105


def test_upcoming_since_a_later_time_than_the_horizon_is_empty(transport, clock):
    transport.play()
    assert transport.upcoming(0.1, since=F(200)) == ()


@pytest.mark.parametrize(
    "change",
    [
        lambda t: t.pause(),
        lambda t: t.stop(),
        lambda t: t.seek(4),
        lambda t: t.set_rate(1.5),
        lambda t: t.set_loop(1, 2),
        lambda t: t.clear_loop(),
        lambda t: t.hold_at(1),
        lambda t: setattr(t, "duration", 20.0),
    ],
)
def test_every_change_of_the_future_raises_the_generation(transport, clock, change):
    transport.play()
    clock.advance(0.5)
    before = transport.generation
    change(transport)
    assert transport.generation > before


def test_moving_the_gate_further_along_or_clearing_it_keeps_the_generation(transport, clock):
    transport.hold_at(2)
    transport.play()
    clock.advance(1)
    before = transport.generation
    transport.hold_at(3)
    transport.hold_at(None)
    assert transport.generation == before
    transport.hold_at(5)  # a gate where there was none may cut what was promised
    assert transport.generation == before + 1
    transport.hold_at(4)  # backwards: what was promised up to 5 is no longer true
    assert transport.generation == before + 2


def test_reaching_the_gate_or_the_end_keeps_the_generation(transport, clock):
    transport.hold_at(2)
    transport.play()
    before = transport.generation
    clock.advance(3)
    assert transport.position() == 2.0
    transport.hold_at(None)
    clock.advance(20)
    assert transport.state is TransportState.STOPPED
    assert transport.generation == before


def test_a_new_duration_keeps_the_position_inside_the_piece(transport, clock):
    transport.seek(8)
    transport.duration = 5.0
    assert transport.duration == 5.0
    assert transport.position() == 5.0


def test_the_position_at_a_recent_clock_time_is_where_playback_was(transport, clock):
    transport.play()
    clock.advance(2.0)
    assert transport.position_at(clock.now() - 0.5) == pytest.approx(1.5)
    assert transport.position_at(clock.now() + 1.0) == pytest.approx(3.0)


def test_the_position_at_a_time_before_the_last_change_is_where_that_change_left_it(
    transport, clock
):
    transport.play()
    clock.advance(1.0)
    transport.seek(5.0)
    clock.advance(1.0)
    assert transport.position_at(clock.now() - 1.5) == pytest.approx(5.0)


def test_laps_count_the_jumps_back_to_the_loop_start(transport, clock):
    transport.set_loop(2.0, 4.0)
    transport.seek(2.0)
    transport.play()
    assert transport.laps == 0
    clock.advance(1.9)
    assert transport.laps == 0
    clock.advance(0.2)
    assert transport.laps == 1
    clock.advance(4.0)
    assert transport.laps == 3


def test_laps_survive_a_change_of_rate_and_restart_with_a_seek(transport, clock):
    transport.set_loop(2.0, 4.0)
    transport.seek(2.0)
    transport.play()
    clock.advance(2.5)
    transport.set_rate(0.5)
    clock.advance(4.0)
    assert transport.laps == 2
    transport.seek(2.0)
    assert transport.laps == 0


def test_no_loop_means_no_laps(transport, clock):
    transport.play()
    clock.advance(3)
    assert transport.laps == 0
