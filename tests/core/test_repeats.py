"""Repeats found again in their signs: bar lines and volta brackets."""

from fractions import Fraction

import pytest

from euterpes.core.exporters import write_musicxml
from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.lilypond import parse
from euterpes.core.repeats import from_signs, play_order, volta_label, volta_numbers

REPEATS = [
    r"{ c'1 | \repeat volta 2 { d'1 | } \alternative { { e'1 | } { f'1 | } } g'1 }",
    r"{ \repeat volta 3 { c'1 } \alternative { { d'1 } { e'1 } } f'1 }",
    r"{ \repeat volta 2 { c'1 d' } e'1 \repeat volta 2 { f'1 } g' }",
    r"{ \repeat volta 2 { c'1 } \repeat volta 2 { d'1 } e'1 }",
    r"{ \repeat volta 3 { c'1 } \alternative { { d'1 } { e'1 } { f'1 } } g'1 }",
]


@pytest.mark.parametrize("text", REPEATS)
def test_the_signs_give_back_the_repeats_the_text_wrote(text):
    score = parse(text).score
    repeats = from_signs(score.bars, score.voltas)
    assert play_order(repeats, score.length) == score.play_order
    assert tuple(v for r in repeats for v in r.voltas()) == score.voltas


@pytest.mark.parametrize("text", REPEATS)
def test_repeats_come_back_through_musicxml_and_through_text(text):
    original = parse(text).score
    through = read_musicxml(write_musicxml(original).encode("utf-8"))
    back = parse(write_score(through)).score
    for result in (through, back):
        assert result.voltas == original.voltas
        assert result.play_order == original.play_order
        assert [bar.barline for bar in result.bars] == [bar.barline for bar in original.bars]


def test_volta_labels_and_the_passes_they_name():
    assert volta_numbers("1.") == [1]
    assert volta_numbers("1.–3.") == [1, 2, 3]
    assert volta_numbers("1, 2") == [1, 2]
    assert volta_label([1, 2]) == "1.–2."
    assert volta_label([1, 3]) == "1., 3."


def test_a_repeat_with_no_end_sign_is_no_repeat():
    score = parse(r"""{ c'1 \bar ".|:" d'1 }""").score
    assert from_signs(score.bars, score.voltas) == []
    assert play_order([], Fraction(2)) == score.play_order
