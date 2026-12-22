"""Clicks for a score, the stand-alone pulse, and tap tempo."""

from fractions import Fraction
from itertools import pairwise

import pytest
from hypothesis import given
from hypothesis import strategies as st

from euterpes.core.metronome import Click, Pendulum, Pulse, TapTempo, clicks
from euterpes.core.model import Section
from euterpes.core.timing import Timeline
from tests.builders import simple_score

F = Fraction


def clicks_of(built, count_in_bars=0):
    return clicks(built, Timeline(built), count_in_bars)


def test_every_beat_clicks_with_the_first_of_each_bar_accented():
    found = clicks_of(simple_score("C4:3/4 D4:3/4", time=(3, 4), tempo=120))
    assert found == (
        Click(0.0, True, 0, 1, 3),
        Click(0.5, False, 0, 2, 3),
        Click(1.0, False, 0, 3, 3),
        Click(1.5, True, 1, 1, 3),
        Click(2.0, False, 1, 2, 3),
        Click(2.5, False, 1, 3, 3),
    )


def test_compound_metres_click_dotted_beats():
    found = clicks_of(simple_score("C4:3/4", time=(6, 8)))
    assert [(click.time, click.beat) for click in found] == [(0.0, 1), (1.5, 2)]


def test_a_repeat_clicks_again():
    built = simple_score("C4:1/2", time=(2, 4), play_order=(Section(F(0), F(1, 2)),) * 2)
    assert [click.time for click in clicks_of(built)] == [0.0, 1.0, 2.0, 3.0]


def test_a_count_in_adds_whole_bars_before_the_music():
    found = clicks_of(simple_score("C4:3/4", time=(3, 4)), count_in_bars=2)
    count_in = [click for click in found if click.time < 0]
    assert count_in == [
        Click(-6.0, True, -2, 1, 3),
        Click(-5.0, False, -2, 2, 3),
        Click(-4.0, False, -2, 3, 3),
        Click(-3.0, True, -1, 1, 3),
        Click(-2.0, False, -1, 2, 3),
        Click(-1.0, False, -1, 3, 3),
    ]
    assert found[len(count_in)] == Click(0.0, True, 0, 1, 3)


def test_a_count_in_leaves_out_the_beats_of_a_pickup():
    built = simple_score("G3:1/4 C4:1", partial=F(1, 4))
    found = clicks_of(built, count_in_bars=1)
    assert [(click.time, click.beat, click.bar) for click in found[:5]] == [
        (-3.0, 1, -1),
        (-2.0, 2, -1),
        (-1.0, 3, -1),
        (0.0, 4, 0),  # the pickup itself
        (1.0, 1, 1),
    ]


def test_a_count_in_follows_the_tempo_and_metre_of_the_first_bar():
    found = clicks_of(simple_score("C4:3/4", time=(6, 8), tempo=120), count_in_bars=1)
    assert [click.time for click in found if click.time < 0] == [-1.5, -0.75]


def test_a_negative_count_in_is_refused():
    with pytest.raises(ValueError, match="negative"):
        clicks_of(simple_score("C4:1"), count_in_bars=-1)


def test_a_score_of_nothing_but_a_pickup_has_no_count_in():
    built = simple_score("C4:1/4", partial=F(1, 4))
    assert clicks_of(built, count_in_bars=2) == (Click(0.0, False, 0, 4),)


def test_the_pulse_clicks_regularly_with_accents_on_each_bar():
    pulse = Pulse(per_minute=120, beats_per_bar=3)
    assert pulse.period == 0.5
    assert pulse.clicks_between(0.0, 2.0) == (
        Click(0.0, True, 0, 1, 3),
        Click(0.5, False, 0, 2, 3),
        Click(1.0, False, 0, 3, 3),
        Click(1.5, True, 1, 1, 3),
    )
    assert pulse.clicks_between(0.25, 0.5) == ()


@given(
    st.floats(min_value=20, max_value=300),
    st.integers(min_value=1, max_value=12),
    st.lists(st.floats(min_value=0, max_value=30), min_size=2, max_size=12),
)
def test_windows_that_follow_each_other_neither_lose_nor_double_a_click(per_minute, beats, borders):
    pulse = Pulse(per_minute, beats)
    borders = sorted(borders)
    pieces = [
        click for start, end in pairwise(borders) for click in pulse.clicks_between(start, end)
    ]
    assert pieces == list(pulse.clicks_between(borders[0], borders[-1]))


@pytest.mark.parametrize(("per_minute", "beats"), [(0, 4), (-60, 4), (60, 0)])
def test_a_pulse_needs_a_tempo_and_a_beat(per_minute, beats):
    with pytest.raises(ValueError):
        Pulse(per_minute, beats)


def test_tap_tempo_finds_the_tempo_of_steady_taps():
    taps = TapTempo()
    assert taps.tap(10.0) is None
    assert taps.tap(10.5) == pytest.approx(120.0)
    assert taps.tap(11.0) == pytest.approx(120.0)


def test_tap_tempo_ignores_one_stray_tap():
    taps = TapTempo()
    results = [taps.tap(at) for at in (0.0, 0.5, 1.0, 1.2, 2.0, 2.5)]
    assert results[-1] == pytest.approx(120.0)


def test_tap_tempo_starts_again_after_a_pause_or_a_step_back_in_time():
    taps = TapTempo(pause=2.0)
    taps.tap(0.0)
    taps.tap(1.0)
    assert taps.tap(5.0) is None
    assert taps.tap(5.25) == pytest.approx(240.0)
    assert taps.tap(4.0) is None


def test_tap_tempo_remembers_only_its_recent_taps():
    taps = TapTempo(memory=3)
    for at in (0.0, 1.0, 2.0):
        taps.tap(at)
    taps.tap(2.5)
    assert taps.tap(3.0) == pytest.approx(120.0)


def test_tap_tempo_needs_room_for_two_taps():
    with pytest.raises(ValueError):
        TapTempo(memory=1)


def test_the_pendulum_is_at_an_end_on_every_click_and_half_way_between():
    clicks_ = [Click(0.0, True, 0, 1), Click(0.5, False, 0, 2), Click(1.5, False, 0, 3)]
    pendulum = Pendulum(clicks_)
    assert pendulum.at(0.0).beats == 0.0
    assert pendulum.at(0.25).beats == pytest.approx(0.5)
    assert pendulum.at(1.0).beats == pytest.approx(1.5)
    swing = pendulum.at(0.6)
    assert (swing.beat, swing.accent) == (2, False)
    assert pendulum.at(0.0).accent


def test_the_pendulum_keeps_the_nearest_pace_beyond_the_clicks():
    pendulum = Pendulum([Click(0.0, True, 0, 1), Click(1.0, False, 0, 2)])
    assert pendulum.at(-0.5).beats == pytest.approx(-0.5)
    assert pendulum.at(2.5).beats == pytest.approx(2.5)


def test_a_pendulum_needs_two_clicks():
    assert Pendulum([Click(0.0, True, 0, 1)]).at(0.0) is None


def test_the_pulse_swings_with_its_beats():
    pulse = Pulse(120, beats_per_bar=3)
    assert pulse.swing_at(0.75).beats == pytest.approx(1.5)
    assert (pulse.swing_at(0.75).beat, pulse.swing_at(0.75).accent) == (2, False)
    assert pulse.swing_at(1.6).accent
    assert pulse.swing_at(-0.1).beat == 3


@pytest.mark.parametrize(
    ("time", "clicks_a_bar"), [((3, 4), 3), ((4, 4), 4), ((6, 8), 2), ((5, 8), 5)]
)
def test_a_swing_knows_how_many_clicks_its_bar_has(time, clicks_a_bar):
    found = clicks_of(simple_score("C4:3/4 D4:3/4", time=time), count_in_bars=1)
    assert {click.per_bar for click in found} == {clicks_a_bar}
    swing = Pendulum(found).at(0.1)
    assert swing is not None and swing.per_bar == clicks_a_bar
    assert Pulse(90, beats_per_bar=5).swing_at(1.0).per_bar == 5
