"""An annotation stays with its note through edits of the text."""

from itertools import pairwise

import pytest

from euterpes.core.anchors import Places, mover
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.token_reader import INCLUDED_AT

BARS = "\\relative {\n  c'4 d e f |\n  g4 a b c |\n  d4 e f g |\n}\n"


def _steps(text: str) -> list[int]:
    return [event.notes[0].pitch.step for event in parse(text).score.events()]


def _follow(index: int, *texts: str) -> int:
    """Which event, counted from 0, the mark on event ``index`` is on after these texts."""
    events = sorted(parse(texts[0]).score.events(), key=lambda e: e.id)
    place = Places(parse(texts[0]).score).of(events[index].id)
    assert place is not None
    for before, after in pairwise(texts):
        place = (mover(before, after)(place[0]), place[1])
    last = parse(texts[-1]).score
    number = Places(last).number(place)
    return [e.id for e in sorted(last.events(), key=lambda e: e.id)].index(number)


@pytest.mark.parametrize(
    ("after", "expected"),
    [
        (BARS.replace("  c'4 d", "  a'8 b c'4 d"), 7),  # two notes before it on its first line
        (BARS.replace("  c'4", "  r1 |\n  c'4"), 6),  # a line before
        (BARS.replace("  c'4 d e f |\n", ""), 1),  # a line taken away
        (BARS.replace("c'4 d e", "c'4 e"), 4),  # one note taken away before it
        (BARS.replace("g4 a b c", "g4 a b2"), 5),  # a note after it taken away
        (BARS.replace("f g |", "f g | c4 d e f |"), 5),  # music added after it
        (BARS + "% a comment\n", 5),
        ("% a comment\n" + BARS, 5),
    ],
)
def test_the_mark_on_the_second_note_of_the_second_bar_stays_on_it(after, expected):
    assert _follow(5, BARS, after) == expected


def test_a_transposition_moves_no_mark():
    after = "\\relative {\n  d'4 e fis g |\n  a4 b cis d |\n  e4 fis g a |\n}\n"
    for index in range(12):
        assert _follow(index, BARS, after) == index


def test_text_half_typed_does_not_lose_the_note():
    broken = BARS.replace("  g4", "  \\tuplet 3/2 {\n  g4")
    typed = BARS.replace("  g4", "  c8 c c c\n  g4")
    assert _follow(5, BARS, broken, typed) == 9


def test_the_mark_of_a_note_taken_away_goes_to_the_next_one():
    assert _follow(5, BARS, BARS.replace("g4 a b", "g4 b")) == 5


def test_one_text_used_twice_keeps_the_mark_on_the_same_time_round():
    twice = "tune = { c'4 d' }\n{ \\tune \\tune }\n"
    assert _steps(twice) == [0, 1, 0, 1]
    assert _follow(3, twice, "tune = { b4 c'4 d' }\n{ \\tune \\tune }\n") == 5


def test_a_place_in_an_included_file_stays_where_it_is():
    moved = mover("{ c'1 }", "{ c'1 d'1 }")
    assert moved(INCLUDED_AT + 12) == INCLUDED_AT + 12  # an edit of the score moves nothing there


def test_there_is_no_place_for_a_score_without_notes():
    assert Places(parse("").score).number((0, 0)) is None
    assert Places(parse("{ c'4 }").score).of(None) is None
