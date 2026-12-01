r"""``\scaleDurations`` changes how long notes last without marking them as a tuplet."""

from fractions import Fraction

import pytest

from euterpes.core.lilypond import parse


@pytest.mark.parametrize("factor", ["#'(4 . 5)", "4/5"])
def test_notes_take_the_scaled_length_and_print_no_number(factor):
    result = parse(rf"{{ \time 2/4 \scaleDurations {factor} {{ c'8 d' e' f' g' }} | a'2 }}")
    events = list(result.score.events())
    assert [event.length for event in events[:5]] == [Fraction(1, 10)] * 5
    assert events[5].onset == Fraction(1, 2)
    assert not events[0].tuplets[0].number and not events[0].tuplets[0].bracket
    assert not result.diagnostics


def test_a_factor_that_is_not_one_is_reported_and_the_notes_kept():
    result = parse(r"{ \scaleDurations 0/5 { c'4 } }")
    assert [event.length for event in result.score.events()] == [Fraction(1, 4)]
    assert result.diagnostics
