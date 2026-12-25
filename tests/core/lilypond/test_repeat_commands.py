r"""Repeat signs and ending brackets that ``\set Score.repeatCommands`` draws."""

from fractions import Fraction

from euterpes.core.lilypond.document import parse
from euterpes.core.model import Barline, Volta


def _score(text):
    return parse(text).score


def test_signs_and_brackets_stand_where_the_commands_are():
    score = _score(r"""{
        \set Score.repeatCommands = #'(start-repeat) c'1
        \set Score.repeatCommands = #'((volta "1.")) d'1
        \set Score.repeatCommands = #'((volta #f) end-repeat (volta "2.")) e'1
        \set Score.repeatCommands = #'((volta #f)) f'1
        \set Score.repeatCommands = #'(end-repeat start-repeat) g'1
    }""")
    assert score.voltas == (Volta(Fraction(1), Fraction(2), "1."), Volta(2, 3, "2."))
    assert [bar.barline for bar in score.bars][1:4] == [
        Barline.REPEAT_END,
        Barline.NORMAL,
        Barline.REPEAT_END_START,
    ]
    assert score.opens_with_repeat


def test_a_slur_opened_twice_at_a_note_is_one():
    score = _score(r"{ c'4(( d') e'2 }")
    assert [event.slur_starts for event in score.events()] == [1, 0, 0]
