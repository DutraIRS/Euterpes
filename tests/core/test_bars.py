"""Cutting written time into bars."""

from fractions import Fraction

from hypothesis import given
from hypothesis import strategies as st

from euterpes.core.bars import build_bars
from euterpes.core.model import Barline, TimeChange, TimeSignature

FOUR_FOUR = (TimeChange(Fraction(0), TimeSignature(4, 4)),)
THREE_FOUR = (TimeChange(Fraction(0), TimeSignature(3, 4)),)


def test_full_bars_are_numbered_from_one():
    bars = build_bars(FOUR_FOUR, Fraction(3))
    assert [(bar.index, bar.number, bar.start, bar.length) for bar in bars] == [
        (0, 1, 0, 1),
        (1, 2, 1, 1),
        (2, 3, 2, 1),
    ]


def test_no_music_means_no_bars():
    assert build_bars(FOUR_FOUR, Fraction(0)) == ()


def test_a_pickup_bar_is_short_and_has_number_zero():
    bars = build_bars(THREE_FOUR, Fraction(7, 4), partial=Fraction(1, 4))
    assert [(bar.number, bar.start, bar.length) for bar in bars] == [
        (0, 0, Fraction(1, 4)),
        (1, Fraction(1, 4), Fraction(3, 4)),
        (2, Fraction(1), Fraction(3, 4)),
    ]


def test_the_last_bar_stops_where_the_music_stops():
    bars = build_bars(FOUR_FOUR, Fraction(5, 2))
    assert bars[-1].length == Fraction(1, 2)
    assert bars[-1].end == Fraction(5, 2)


def test_a_change_of_time_signature_changes_the_bar_length():
    times = (*FOUR_FOUR, TimeChange(Fraction(2), TimeSignature(3, 4)))
    bars = build_bars(times, Fraction(7, 2))
    assert [bar.length for bar in bars] == [1, 1, Fraction(3, 4), Fraction(3, 4)]


def test_the_same_time_signature_again_inside_a_bar_cuts_it_nowhere():
    times = (*FOUR_FOUR, TimeChange(Fraction(3, 2), TimeSignature(4, 4)))
    assert build_bars(times, Fraction(5, 2)) == build_bars(FOUR_FOUR, Fraction(5, 2))


def test_a_change_after_the_same_one_printed_again_cuts_the_bar_it_is_in():
    same = TimeChange(Fraction(1), TimeSignature(4, 4))
    times = (*FOUR_FOUR, same, TimeChange(Fraction(3, 2), TimeSignature(3, 4)))
    assert [bar.length for bar in build_bars(times, Fraction(9, 4))] == [
        1,
        Fraction(1, 2),
        Fraction(3, 4),
    ]


def test_a_change_inside_a_bar_cuts_that_bar_short():
    times = (*FOUR_FOUR, TimeChange(Fraction(3, 2), TimeSignature(2, 4)))
    bars = build_bars(times, Fraction(5, 2))
    assert [(bar.start, bar.length) for bar in bars] == [
        (0, 1),
        (1, Fraction(1, 2)),
        (Fraction(3, 2), Fraction(1, 2)),
        (Fraction(2), Fraction(1, 2)),
    ]


def test_requested_barlines_land_on_the_bars_that_end_there():
    bars = build_bars(
        FOUR_FOUR, Fraction(3), barlines={Fraction(1): Barline.DOUBLE, Fraction(3): Barline.FINAL}
    )
    assert [bar.barline for bar in bars] == [Barline.DOUBLE, Barline.NORMAL, Barline.FINAL]


@given(
    numerator=st.integers(1, 12),
    denominator=st.sampled_from([2, 4, 8, 16]),
    sixteenths=st.integers(0, 400),
    pickup_sixteenths=st.integers(0, 8),
)
def test_bars_cover_the_music_exactly_with_no_gaps(
    numerator, denominator, sixteenths, pickup_sixteenths
):
    times = (TimeChange(Fraction(0), TimeSignature(numerator, denominator)),)
    length = Fraction(sixteenths, 16)
    partial = Fraction(pickup_sixteenths, 16) or None

    bars = build_bars(times, length, partial)

    assert sum((bar.length for bar in bars), Fraction(0)) == length
    position = Fraction(0)
    for index, bar in enumerate(bars):
        assert bar.index == index
        assert bar.start == position
        assert bar.length > 0
        position = bar.end
