"""Cutting written time into bars."""

from fractions import Fraction

from hypothesis import given
from hypothesis import strategies as st

from euterpes.core.bars import build_bars, is_continuation, is_counted, renumbered, split_bars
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


def _numbers(bars):
    return [bar.number for bar in bars]


def test_bars_count_on_from_a_number_that_is_set():
    bars = build_bars(FOUR_FOUR, Fraction(5))
    assert _numbers(renumbered(bars, {})) == [1, 2, 3, 4, 5]
    assert _numbers(renumbered(bars, {Fraction(2): 10})) == [1, 2, 10, 11, 12]
    assert _numbers(renumbered(bars, {Fraction(1): 7, Fraction(3): 1})) == [1, 7, 8, 1, 2]


def test_a_number_set_inside_a_bar_counts_from_the_next():
    """As LilyPond 2.26 does: the bar's own number is printed by then."""
    bars = build_bars(FOUR_FOUR, Fraction(4))
    assert _numbers(renumbered(bars, {Fraction(3, 2): 10})) == [1, 2, 11, 12]


def test_a_number_set_in_a_pickup_is_that_of_the_first_whole_bar():
    bars = build_bars(FOUR_FOUR, Fraction(9, 4), partial=Fraction(1, 4))
    for at in (Fraction(0), Fraction(1, 8), Fraction(1, 4)):
        assert _numbers(renumbered(bars, {at: 5})) == [0, 5, 6]


def test_the_rest_of_a_bar_that_a_line_break_cuts_goes_on_with_its_number():
    signs = {Fraction(3, 2): Barline.REPEAT_START}
    bars = split_bars(build_bars(FOUR_FOUR, Fraction(3)), [Fraction(3, 2)], signs)
    assert [(bar.number, bar.goes_on) for bar in bars] == [
        (1, False),
        (2, False),
        (2, True),
        (3, False),
    ]
    again = renumbered(bars, {Fraction(3, 2): 9})
    assert _numbers(again) == [1, 2, 9, 10]
    assert [is_continuation(again, index) for index in range(4)] == [False, False, True, False]
    assert [is_counted(bars, index) for index in range(4)] == [True, True, False, True]


def test_a_bar_cut_twice_goes_on_twice():
    signs = {Fraction(1, 4): Barline.DOUBLE, Fraction(1, 2): Barline.DOUBLE}
    bars = split_bars(build_bars(FOUR_FOUR, Fraction(1)), signs, signs)
    assert [bar.goes_on for bar in bars] == [False, True, True]


def test_two_bars_of_one_number_are_two_bars():
    """The first and the second ending of a repeat, as many editions number them."""
    bars = renumbered(build_bars(FOUR_FOUR, Fraction(3)), {Fraction(2): 2})
    assert _numbers(bars) == [1, 2, 2]
    assert not is_continuation(bars, 2)
