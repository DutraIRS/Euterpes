r"""``\stemUp`` and ``\stemDown`` point the stems of the notes after them, as LilyPond does."""

from euterpes.core.engraving import layout_score
from euterpes.core.engraving.analysis import analyse
from euterpes.core.engraving.options import LayoutOptions
from euterpes.core.lilypond import parse


def _ups(text):
    score = parse(text).score
    analysis = analyse(score)
    return [analysis.up[e.id] for e in score.events() if e.notes]


def test_the_commands_are_read_onto_the_notes():
    score = parse("\\relative c'' { c4 \\stemDown d \\stemUp e \\stemNeutral f }").score
    assert [e.stem for e in score.events()] == [0, -1, 1, 0]


def test_a_high_note_asked_up_points_up_and_a_low_one_asked_down_points_down():
    assert _ups("{ \\stemUp c'''4 \\stemDown c4 \\stemNeutral c'''4 c4 }") == [
        True,
        False,
        False,
        True,
    ]


def test_a_beamed_group_asked_down_points_down():
    assert _ups("{ \\stemDown c'8 d' e' f' }") == [False, False, False, False]


def test_the_layout_still_draws():
    assert layout_score(parse("{ \\stemUp c'''4 \\stemDown c4 }").score, LayoutOptions())
