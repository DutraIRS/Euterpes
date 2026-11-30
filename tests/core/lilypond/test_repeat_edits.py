"""Repeats made from a selection: written as LilyPond repeats, in every staff, played twice."""

from fractions import Fraction

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import EditError, make_repeat


def _ids(text, *indexes):
    events = [e for e in parse(text).score.events()]
    return [events[i].id for i in indexes]


def _repeat(text, *indexes, endings=False):
    return make_repeat(parse(text), _ids(text, *indexes), endings).apply(text)


def test_the_selection_is_repeated_and_played_twice():
    text = r"\relative c' { c4 d e f | g1 }"
    edited = _repeat(text, 0, 3)
    assert edited == r"\relative c' { \repeat volta 2 { c4 d e f } | g1 }"
    score = parse(edited).score
    assert sum(s.end - s.start for s in score.play_order) == Fraction(3)  # c d e f c d e f g


def test_endings_take_the_last_selected_bar_and_the_bar_after():
    text = r"\relative c' { c1 | d1 | e1 | f1 }"
    edited = _repeat(text, 0, 1, endings=True)
    assert edited == (
        r"\relative c' { \repeat volta 2 { c1 } \alternative { { d1 } { e1 } } | f1 }"
    )
    score = parse(edited).score
    assert [v.label for v in score.voltas] == ["1.", "2."]
    assert sum(s.end - s.start for s in score.play_order) == Fraction(5)  # c d c e f


def test_a_repeat_goes_into_every_staff():
    text = r"<< \new Staff { c'2 d'2 | e'1 } \new Staff { \clef bass c1 | c1 } >>"
    edited = _repeat(text, 0, 1)
    assert edited.count(r"\repeat volta 2") == 2
    assert r"\repeat volta 2 { c'2 d'2 }" in edited
    assert r"\repeat volta 2 { c1 }" in edited


def test_one_selected_note_repeats_its_whole_bar_in_every_staff():
    text = r"<< \new Staff { c'4 d'4 e'2 | f'1 } \new Staff { c1 | d1 } >>"
    edited = _repeat(text, 1)
    assert r"\repeat volta 2 { c'4 d'4 e'2 }" in edited
    assert r"\repeat volta 2 { c1 }" in edited


def test_endings_need_a_bar_after_the_selection():
    text = r"{ c'1 | d'1 }"
    with pytest.raises(EditError):
        _repeat(text, 0, 1, endings=True)
