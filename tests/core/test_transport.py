"""The transport checked against a fake clock, hand-advanced, with exact times expected."""

from __future__ import annotations

import pytest

from euterpes.core.transport import State, Transport


class FakeClock:
    """A clock with a settable now(), for tests that advance time by hand."""

    def __init__(self) -> None:
        self._now = 0.0

    def now(self) -> float:
        return self._now

    def advance(self, seconds: float) -> None:
        self._now += seconds


def make(clock: FakeClock, duration: float = 100.0) -> Transport:
    transport = Transport(clock, duration)
    transport.play()
    return transport


def test_play_advances_with_the_clock() -> None:
    clock = FakeClock()
    transport = make(clock)
    assert transport.state is State.PLAYING
    clock.advance(5.0)
    assert transport.performance_time() == 5.0


def test_pause_then_resume_does_not_lose_time() -> None:
    clock = FakeClock()
    transport = make(clock)
    clock.advance(3.0)
    transport.pause()
    assert transport.state is State.PAUSED
    clock.advance(4.0)  # paused: no progress
    assert transport.performance_time() == 3.0
    transport.play()
    clock.advance(2.0)
    assert transport.performance_time() == 5.0


def test_stop_returns_to_zero() -> None:
    clock = FakeClock()
    transport = make(clock)
    clock.advance(7.0)
    transport.stop()
    assert transport.state is State.STOPPED
    clock.advance(1.0)
    assert transport.performance_time() == 0.0


def test_seek_in_any_state() -> None:
    clock = FakeClock()
    transport = make(clock)
    clock.advance(2.0)
    transport.seek(10.0)
    assert transport.performance_time() == 10.0
    clock.advance(3.0)
    assert transport.performance_time() == 13.0
    transport.pause()
    transport.seek(4.0)
    assert transport.performance_time() == 4.0
    clock.advance(5.0)
    assert transport.performance_time() == 4.0  # still paused


def test_tempo_scale_doubles_apparent_speed() -> None:
    clock = FakeClock()
    transport = make(clock)
    clock.advance(1.0)
    transport.set_tempo_scale(2.0)
    assert transport.performance_time() == 1.0  # folded at the change
    clock.advance(4.0)
    assert transport.performance_time() == 9.0  # 1 + 4 * 2
    transport.set_tempo_scale(0.5)
    clock.advance(2.0)
    assert transport.performance_time() == 10.0  # 9 + 2 * 0.5


def test_tempo_scale_must_be_positive() -> None:
    clock = FakeClock()
    transport = make(clock)
    with pytest.raises(ValueError):
        transport.set_tempo_scale(0.0)


def test_loop_wraps_from_end_back_to_start() -> None:
    clock = FakeClock()
    transport = make(clock)
    transport.seek(8.0)
    transport.set_loop(8.0, 10.0)
    clock.advance(4.0)  # raw 12: 8 + (12 - 8) % 2 = 8, back at the loop start
    assert transport.performance_time() == 8.0
    clock.advance(0.5)  # running on from the loop start
    assert transport.performance_time() == 8.5


def test_loop_wrap_modulo_over_many_passes() -> None:
    clock = FakeClock()
    transport = make(clock)
    transport.set_loop(10.0, 12.0)
    clock.advance(9.0)  # raw 9, before the loop: unchanged
    assert transport.performance_time() == 9.0
    clock.advance(5.0)  # raw 14: 10 + (14 - 10) % 2 = 10, back at the loop start
    assert transport.performance_time() == 10.0
    clock.advance(1.5)  # raw 15.5: 10 + 5.5 % 2 = 11.5
    assert transport.performance_time() == 11.5


def test_clear_loop_stops_wrapping() -> None:
    clock = FakeClock()
    transport = make(clock)
    clock.advance(3.0)
    transport.set_loop(2.0, 4.0)
    clock.advance(10.0)  # raw 13 wraps to 3
    assert transport.performance_time() == 3.0
    transport.clear_loop()
    clock.advance(5.0)  # no wrapping anymore
    assert transport.performance_time() == 8.0


def test_loop_region_must_be_ordered() -> None:
    transport = Transport(FakeClock())
    with pytest.raises(ValueError):
        transport.set_loop(4.0, 4.0)
    with pytest.raises(ValueError):
        transport.set_loop(5.0, 2.0)


def test_hold_freezes_while_the_clock_runs() -> None:
    clock = FakeClock()
    transport = make(clock)
    clock.advance(2.0)
    transport.hold()
    assert transport.holding
    clock.advance(6.0)  # the clock runs, the performance does not
    assert transport.performance_time() == 2.0
    clock.advance(1.0)
    assert transport.performance_time() == 2.0
    transport.release()
    assert not transport.holding
    clock.advance(3.0)
    assert transport.performance_time() == 5.0  # the 7 held seconds are discarded


def test_hold_across_a_seek_resumes_from_the_new_place() -> None:
    clock = FakeClock()
    transport = make(clock)
    clock.advance(2.0)
    transport.hold()
    clock.advance(1.0)
    transport.seek(20.0)  # a seek releases the hold
    assert not transport.holding
    clock.advance(2.0)
    assert transport.performance_time() == 22.0


def test_position_is_a_fraction_of_the_duration() -> None:
    clock = FakeClock()
    transport = make(clock, duration=50.0)
    clock.advance(10.0)
    assert transport.position() == pytest.approx(0.2)


def test_position_without_duration() -> None:
    transport = Transport(FakeClock())
    assert transport.position() == 0.0


def test_seek_past_the_end_stops() -> None:
    clock = FakeClock()
    transport = make(clock, duration=30.0)
    transport.seek(30.0)
    assert transport.state is State.STOPPED
    assert transport.performance_time() == 30.0


def test_seek_is_clamped_to_zero() -> None:
    transport = make(FakeClock())
    transport.seek(-5.0)
    assert transport.performance_time() == 0.0


def test_play_from_stopped_after_stop() -> None:
    clock = FakeClock()
    transport = make(clock)
    clock.advance(4.0)
    transport.stop()
    clock.advance(2.0)
    transport.play()
    clock.advance(1.0)
    assert transport.performance_time() == 1.0
