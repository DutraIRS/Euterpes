"""The metronome: click schedules, a stand-alone track and tap tempo."""

from fractions import Fraction
from itertools import islice

import pytest

from euterpes.core.metronome import click_schedule, click_track, standalone, tap_tempo
from euterpes.core.model import TempoMark, TimeChange, TimeSignature
from tests.builders import simple_score

FOUR_FOUR = (TimeChange(Fraction(0), TimeSignature(4, 4)),)
QPM60 = (TempoMark(Fraction(0), Fraction(1, 4), 60.0),)


def times(clicks):
    """The times of a click list."""
    return [click.time for click in clicks]


def accents(clicks):
    """The accent flags of a click list."""
    return [click.accent for click in clicks]


def test_four_four_at_60_crotchets():
    # 4/4, one bar, crotchet = 1 s: clicks at 0, 1, 2, 3 seconds.
    clicks = click_track(FOUR_FOUR, Fraction(1), tempos=QPM60)
    assert times(clicks) == [0.0, 1.0, 2.0, 3.0]
    assert accents(clicks) == [True, False, False, False]


def test_three_four_two_bars():
    # 3/4 at 120 crotchets a minute: crotchet = 0.5 s. Two bars.
    three_four = (TimeChange(Fraction(0), TimeSignature(3, 4)),)
    tempos = (TempoMark(Fraction(0), Fraction(1, 4), 120.0),)
    clicks = click_track(three_four, Fraction(3, 2), tempos=tempos)
    assert times(clicks) == [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]
    assert accents(clicks) == [True, False, False, True, False, False]


def test_six_eight_clicks_in_dotted_crotchets():
    # 6/8 at dotted-crotchet = 90 a minute: beat = 2/3 s. Two bars.
    six_eight = (TimeChange(Fraction(0), TimeSignature(6, 8)),)
    tempos = (TempoMark(Fraction(0), Fraction(3, 8), 90.0),)
    clicks = click_track(six_eight, Fraction(3, 2), tempos=tempos)
    assert times(clicks) == [0.0, 2 / 3, 4 / 3, 2.0]
    assert accents(clicks) == [True, False, True, False]
    assert [click.position for click in clicks] == [
        Fraction(0),
        Fraction(3, 8),
        Fraction(3, 4),
        Fraction(9, 8),
    ]


def test_nine_eight_has_three_beats_per_bar():
    nine_eight = (TimeChange(Fraction(0), TimeSignature(9, 8)),)
    tempos = (TempoMark(Fraction(0), Fraction(3, 8), 60.0),)
    clicks = click_track(nine_eight, Fraction(9, 8), tempos=tempos)
    assert [click.position for click in clicks] == [
        Fraction(0),
        Fraction(3, 8),
        Fraction(6, 8),
    ]
    assert accents(clicks) == [True, False, False]


def test_asymmetric_three_plus_two_over_eight():
    # (3+2)/8: one click per group, the bar's first accented. At bpm 60 the beat unit is
    # the first group, a dotted crotchet: 1 s per group of 3, 2/3 s per group of 2.
    clicks = list(islice(standalone(((3, 2), 8), bpm=60.0), 4))
    assert [click.position for click in clicks] == [
        Fraction(0),
        Fraction(3, 8),
        Fraction(5, 8),
        Fraction(1, 1),
    ]
    assert times(clicks) == pytest.approx([0.0, 1.0, 1.0 + 2 / 3, 2.0 + 2 / 3])
    assert accents(clicks) == [True, False, True, False]


def test_standalone_four_four_qpm():
    clicks = list(islice(standalone(TimeSignature(4, 4), qpm=120.0), 6))
    assert times(clicks) == [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]
    assert accents(clicks) == [True, False, False, False, True, False]


def test_standalone_needs_exactly_one_tempo():
    with pytest.raises(ValueError):
        list(standalone(TimeSignature(4, 4)))
    with pytest.raises(ValueError):
        list(standalone(TimeSignature(4, 4), qpm=60.0, bpm=60.0))


def test_time_signature_change_is_followed():
    times_ = (*FOUR_FOUR, TimeChange(Fraction(1), TimeSignature(3, 4)))
    clicks = click_track(times_, Fraction(7, 4), tempos=QPM60)
    # 60 crotchets a minute throughout: one click a second, positions 0 to 3/2.
    assert times(clicks) == [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    assert accents(clicks) == [True, False, False, False, True, False, False]
    assert [click.position for click in clicks] == [Fraction(i, 4) for i in range(7)]


def test_pickup_bar_sounds_only_its_last_beats():
    clicks = click_track(FOUR_FOUR, Fraction(9, 4), partial=Fraction(1, 4), tempos=QPM60)
    # Pickup of one crotchet: one unaccented click at 0, then two full bars from 1/4.
    assert [click.position for click in clicks] == [
        Fraction(0),
        Fraction(1, 4),
        Fraction(1, 2),
        Fraction(3, 4),
        Fraction(1),
        Fraction(5, 4),
        Fraction(3, 2),
        Fraction(7, 4),
        Fraction(2),
    ]
    assert times(clicks) == [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
    assert accents(clicks) == [False, True, False, False, False, True, False, False, False]


def test_pickup_of_half_a_bar_in_six_eight():
    six_eight = (TimeChange(Fraction(0), TimeSignature(6, 8)),)
    tempos = (TempoMark(Fraction(0), Fraction(3, 8), 60.0),)
    clicks = click_track(six_eight, Fraction(3, 2), partial=Fraction(3, 8), tempos=tempos)
    # The pickup holds the bar's second dotted crotchet: click at 0, unaccented.
    assert [click.position for click in clicks] == [
        Fraction(0),
        Fraction(3, 8),
        Fraction(3, 4),
        Fraction(9, 8),
    ]
    assert accents(clicks) == [False, True, False, True]
    assert times(clicks) == [0.0, 1.0, 2.0, 3.0]


def test_count_in_clicks_are_negative_and_run_into_the_music():
    clicks = click_track(FOUR_FOUR, Fraction(1), tempos=QPM60, count_in=4)
    assert times(clicks) == [-4.0, -3.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0]
    assert accents(clicks) == [True, False, False, False, True, False, False, False]
    assert [click.position for click in clicks] == [
        Fraction(-1),
        Fraction(-3, 4),
        Fraction(-1, 2),
        Fraction(-1, 4),
        Fraction(0),
        Fraction(1, 4),
        Fraction(1, 2),
        Fraction(3, 4),
    ]


def test_count_in_fewer_clicks_than_a_bar():
    clicks = click_track(FOUR_FOUR, Fraction(1), tempos=QPM60, count_in=2)
    assert times(clicks) == [-2.0, -1.0, 0.0, 1.0, 2.0, 3.0]


def test_click_schedule_from_a_score():
    score = simple_score("C4:1/4 D4:1/4 E4:1/4 F4:1/4", time=(4, 4), tempo=60)
    clicks = click_schedule(score)
    assert times(clicks) == [0.0, 1.0, 2.0, 3.0]


def test_click_schedule_from_a_score_with_pickup_and_count_in():
    score = simple_score(
        "C4:1/4 D4:1/4 E4:1/4 F4:1/4", time=(3, 4), tempo=120, partial=Fraction(1, 4)
    )
    clicks = click_schedule(score, count_in=3)
    # A pickup crotchet then full 3/4 bars, crotchet = 0.5 s. The count-in bars run
    # back from the pickup's end, so the middle click lands on a downbeat; the last
    # one runs into the pickup click at 0 and bar 1 at 0.5.
    assert times(clicks) == [-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5]
    assert accents(clicks) == [False, True, False, False, True, False, False]


def test_tap_tempo_is_the_median_interval():
    # Taps 0.5 s apart: 120 bpm.
    taps = [0.0, 0.5, 1.0, 1.5, 2.0]
    assert tap_tempo(taps) == pytest.approx(120.0)


def test_tap_tempo_ignores_one_wild_tap():
    # Mostly 0.5 s apart, but one wild 5 s gap; the median interval stays 0.5.
    taps = [0.0, 0.5, 1.0, 1.5, 6.5, 7.0]
    assert tap_tempo(taps) == pytest.approx(120.0)


def test_tap_tempo_needs_two_taps():
    with pytest.raises(ValueError):
        tap_tempo([1.0])
