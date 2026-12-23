"""Notated durations."""

from fractions import Fraction

import pytest
from hypothesis import given
from hypothesis import strategies as st

from euterpes.core.duration import EIGHTH, HALF, QUARTER, SIXTEENTH, WHOLE, Duration


def test_the_named_values_have_their_lengths():
    assert WHOLE.length == 1
    assert HALF.length == Fraction(1, 2)
    assert QUARTER.length == Fraction(1, 4)
    assert EIGHTH.length == Fraction(1, 8)
    assert SIXTEENTH.length == Fraction(1, 16)


def test_values_longer_than_a_whole_note_use_negative_powers():
    assert Duration(-1).length == 2  # breve
    assert Duration(-2).length == 4  # longa


@pytest.mark.parametrize(
    ("dots", "length"),
    [(0, Fraction(1, 4)), (1, Fraction(3, 8)), (2, Fraction(7, 16)), (3, Fraction(15, 32))],
)
def test_each_dot_adds_half_of_what_the_previous_added(dots, length):
    assert Duration(2, dots).length == length


def test_a_multiplier_changes_the_length_and_not_the_base():
    stretched = Duration(0, multiplier=Fraction(3, 2))
    assert stretched.base == 1
    assert stretched.length == Fraction(3, 2)


def test_impossible_durations_are_refused():
    with pytest.raises(ValueError, match="dots"):
        Duration(2, dots=-1)
    with pytest.raises(ValueError, match="multiplier"):
        Duration(2, multiplier=Fraction(-1))
    assert Duration(0, multiplier=Fraction(0)).length == 0  # s1*0: a moment that takes no time


@given(st.integers(-2, 7), st.integers(0, 3))
def test_from_length_finds_a_duration_of_exactly_that_length(log2, dots):
    length = Duration(log2, dots).length
    found = Duration.from_length(length)
    assert found is not None
    assert found.length == length
    assert found.multiplier == 1


def test_from_length_prefers_the_plain_value_over_a_dotted_one():
    assert Duration.from_length(Fraction(1, 4)) == QUARTER
    assert Duration.from_length(Fraction(3, 8)) == Duration(2, dots=1)


@pytest.mark.parametrize("length", [Fraction(5, 8), Fraction(1, 12), Fraction(1, 3), Fraction(0)])
def test_from_length_gives_none_when_one_note_cannot_last_that_long(length):
    assert Duration.from_length(length) is None


def test_every_note_value_has_a_sign_of_its_own_among_words():
    signs = [Duration(log).sign for log in range(-1, 8)]
    assert len(set(signs)) == len(signs)
    assert (QUARTER.sign, Duration(2, dots=1).sign, EIGHTH.sign) == ("\u2669", "\u2669.", "\u266a")
