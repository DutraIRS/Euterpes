r"""Rests that ``\hide Rest``, ``\omit Rest`` and their overrides take out of sight."""

from fractions import Fraction

import pytest

from euterpes.core.lilypond.document import parse
from euterpes.core.model import EventKind


def _hidden(text):
    score = parse(text).score
    return [e.hidden for e in score.events() if e.kind is not EventKind.NOTE]


@pytest.mark.parametrize(
    "command",
    [
        r"\hide Rest",
        r"\omit Voice.Rest",
        r"\override Rest.transparent = ##t",
        r"\override Rest.stencil = ##f",
        r"\override Rest #'transparent = ##t",
    ],
)
def test_the_rests_after_a_command_that_hides_them_are_hidden(command):
    assert _hidden(f"{{ r4 {command} r4 c'4 r4 }}") == [False, True, True]


def test_once_hides_the_next_rest_alone():
    assert _hidden(r"{ \once \hide Rest r4 r4 c'2 }") == [True, False]


def test_a_note_ends_what_once_said():
    assert _hidden(r"{ \once \hide Rest c'4 r4 r2 }") == [False, False]


@pytest.mark.parametrize("part", ["transparent", "stencil"])
def test_revert_shows_them_again(part):
    value = "##t" if part == "transparent" else "##f"
    text = rf"{{ \override Rest.{part} = {value} r4 \revert Rest.{part} r4 c'2 }}"
    assert _hidden(text) == [True, False]


def test_a_rest_of_a_whole_bar_is_a_rest_of_its_own_kind():
    assert _hidden(r"{ \hide MultiMeasureRest R1 | r1 }") == [True, False]


def test_other_settings_of_rests_hide_nothing():
    assert _hidden(r"{ \override Rest.staff-position = #4 r4 r2. }") == [False, False]


@pytest.mark.parametrize(
    ("text", "lengths"),
    [
        (r"{ \time 5/4 R4*5 c'4 }", [Fraction(5, 4)]),
        (r"{ \time 3/4 R1*3 c'4 }", [Fraction(3, 4)] * 4),
        (r"{ R1*2 c'4 }", [Fraction(1)] * 2),
        (r"{ \time 5/4 R1*5/4 c'4 }", [Fraction(5, 4)]),
    ],
)
def test_a_rest_of_whole_bars_is_one_for_each_bar(text, lengths):
    events = parse(text).score.staves[0].voices[0].events
    assert [event.length for event in events[:-1]] == lengths
