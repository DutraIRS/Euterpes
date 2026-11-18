"""Loop regions: bars to written positions to seconds, and the tempo ramp."""

from fractions import Fraction

import pytest

from euterpes.core.looping import LoopRegion, Ramp, bars_region, loop_seconds, ramp_rate
from euterpes.core.timing import Timeline
from tests.builders import simple_score

F = Fraction
# Four bars of four crotchets at 120 crotchets a minute: every bar lasts two seconds.
FOUR_BARS = simple_score(" ".join(["C4:1/4"] * 16), tempo=120)


def test_bars_are_chosen_by_their_printed_number_in_either_order():
    region = bars_region(FOUR_BARS.bars, 3, 2)
    assert region == LoopRegion(F(1), F(3))


def test_one_bar_is_a_region():
    assert bars_region(FOUR_BARS.bars, 4, 4) == LoopRegion(F(3), F(4))


def test_a_bar_that_does_not_exist_gives_no_region():
    assert bars_region(FOUR_BARS.bars, 2, 9) is None
    assert bars_region((), 1, 1) is None


def test_an_empty_region_is_refused():
    with pytest.raises(ValueError, match="loop region"):
        LoopRegion(F(1), F(1))


def test_a_region_becomes_exact_seconds_through_the_timeline():
    region = bars_region(FOUR_BARS.bars, 2, 3)
    assert region is not None
    assert loop_seconds(Timeline(FOUR_BARS), region) == (2.0, 6.0)


def test_the_last_bar_ends_at_the_end_of_the_piece():
    region = bars_region(FOUR_BARS.bars, 4, 4)
    assert region is not None
    assert loop_seconds(Timeline(FOUR_BARS), region) == (6.0, 8.0)


def test_a_region_beyond_the_piece_is_never_played():
    assert loop_seconds(Timeline(FOUR_BARS), LoopRegion(F(5), F(6))) is None


def test_the_ramp_climbs_each_pass_and_stops_at_the_written_tempo():
    ramp = Ramp(start=60, step=15)
    assert [ramp_rate(ramp, lap) for lap in range(5)] == [0.6, 0.75, 0.9, 1.0, 1.0]


def test_without_a_ramp_every_pass_is_at_full_speed():
    assert ramp_rate(None, 7) == 1.0


def test_the_ramp_never_goes_below_the_slowest_tempo():
    assert ramp_rate(Ramp(start=5, step=0), 3) == 0.25
