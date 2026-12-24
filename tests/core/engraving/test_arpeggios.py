r"""The signs of rolled chords: LilyPond's wave, its arrows, brackets, and one line for a brace."""

from __future__ import annotations

import pytest

from euterpes.core.engraving import Curve, LayoutOptions, Line, Polygon, layout_score, metrics
from euterpes.core.engraving.primitives import Glyph
from euterpes.core.lilypond import parse

_PLACED = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details ="
    r" #'((Y-offset . 5)) "
)


def _drawn(music: str) -> tuple[list[object], list[Glyph], list[float]]:
    """The signs of the arpeggios of a score, its heads, and where its staves begin."""
    score = parse(music).score
    system = layout_score(score, LayoutOptions(width=200.0)).systems[0]
    rolled = {event.id for event in score.events() if "arpeggio" in event.articulations}
    signs = [
        item
        for item in system.items
        if isinstance(item, Curve | Line | Polygon) and item.event_id in rolled
    ]
    heads = [i for i in system.items if isinstance(i, Glyph) and i.name.startswith("notehead")]
    return signs, heads, list(system.staff_tops)


def _wave(chord: str) -> tuple[float, float, float, float]:
    """The box of a wave: its edges from the leftmost head, its ends from the staff's top."""
    signs, heads, (top,) = _drawn(f"{{ {_PLACED} {chord}4*4\\arpeggio }}")
    (wave,) = [each for each in signs if isinstance(each, Polygon)]
    xs, ys = zip(*wave.points, strict=True)
    left = min(head.x + metrics.box(head.name).left for head in heads)
    return min(xs) - left, max(xs) - left, min(ys) - top, max(ys) - top


@pytest.mark.parametrize(
    ("chord", "top", "foot"),
    [  # as LilyPond 2.26 prints them
        ("<c' e' g'>", 2.28, 5.72),
        ("<c' e' g' c''>", 1.28, 5.72),
        ("<e' g'>", 2.28, 4.72),
        ("<e' a'>", 2.28, 4.72),
        ("<e' g''>", -0.72, 4.72),
        ("<e' f'>", 2.78, 5.22),
        ("<c'>", 3.78, 6.22),
    ],
)
def test_a_wave_runs_in_whole_turns_from_under_the_lowest_head(chord, top, foot):
    assert _wave(chord)[2:] == pytest.approx((top, foot), abs=0.02)


def test_a_wave_stands_half_a_space_before_the_chord():
    left, right, *_ends = _wave("<c' e' g'>")
    assert (left, right) == pytest.approx((-1.30, -0.50), abs=0.03)


@pytest.mark.parametrize("command", ["Normal", "ArrowUp", "Bracket"])
def test_the_house_draws_its_own_wave_whatever_the_sign(command):
    signs, _heads, _tops = _drawn(rf"{{ \arpeggio{command} <c' e' g'>1\arpeggio }}")
    assert len(signs) == 7
    assert all(isinstance(sign, Line) and sign.width == 0.16 for sign in signs)


@pytest.mark.parametrize(("command", "at"), [("Up", 2.28), ("Down", 5.72)])
def test_an_arrow_points_from_an_end_of_the_wave(command, at):
    signs, _heads, (top,) = _drawn(
        f"{{ {_PLACED} \\arpeggioArrow{command} <c' e' g'>4*4\\arpeggio }}"
    )
    head = min((s for s in signs if isinstance(s, Polygon)), key=lambda each: len(each.points))
    tip = head.points[0]
    xs = [x for x, _y in head.points]
    assert tip[1] - top == pytest.approx(at, abs=0.02)
    assert max(xs) - min(xs) == pytest.approx(1.28, abs=0.02)


def test_a_bracket_has_two_ends_that_point_to_the_chord():
    signs, heads, (top,) = _drawn(rf"{{ {_PLACED} \arpeggioBracket <c' e' g'>4*4\arpeggio }}")
    left = min(head.x + metrics.box(head.name).left for head in heads)
    lines = [each for each in signs if isinstance(each, Line) and each.x1 < left]
    (upright,) = [each for each in lines if each.x1 == each.x2]
    assert (upright.y1 - top, upright.y2 - top) == pytest.approx((2.3, 5.7))
    assert upright.x1 - left == pytest.approx(-0.95)
    ends = [each for each in lines if each.y1 == each.y2 and each.x1 == upright.x1]
    assert [each.x2 - left for each in ends] == pytest.approx([-0.55, -0.55])


def test_a_parenthesis_bows_away_from_the_chord():
    signs, heads, (top,) = _drawn(rf"{{ {_PLACED} \arpeggioParenthesis <c' g'>4*4\arpeggio }}")
    (curve,) = [each for each in signs if isinstance(each, Curve)]
    left = min(head.x + metrics.box(head.name).left for head in heads)
    assert (curve.start[1] - top, curve.end[1] - top) == pytest.approx((3.13, 5.13))
    assert curve.start[0] - left == pytest.approx(-0.55)
    assert curve.control1[0] - left == pytest.approx(-1.13, abs=0.02)


_TWO = r"""
\new PianoStaff << %s
  \new Staff { %s <c' e' g'>1\arpeggio }
  \new Staff { \clef bass <cis e g>1\arpeggio }
>>
"""


def test_the_arpeggios_of_a_brace_are_one_line_where_they_are_joined():
    apart, _heads, _tops = _drawn(_TWO % ("", _PLACED))
    joined, heads, tops = _drawn(_TWO % (r"\set PianoStaff.connectArpeggios = ##t", _PLACED))
    assert len({sign.event_id for sign in apart}) == 2
    assert len({sign.event_id for sign in joined}) == 1
    points = [point for sign in joined for point in _points(sign)]
    assert min(y for _x, y in points) < tops[0] + 3
    assert max(y for _x, y in points) > tops[1] + 2.5
    # Before the accidental of the lower staff, though the upper one has none.
    assert max(x for x, _y in points) < min(head.x for head in heads) - 1


def test_a_joined_line_has_a_turn_more_where_half_a_space_is_left():
    placed = _PLACED.replace("5))", "5) (alignment-distances . (11.2)))")
    joined, _heads, (top, _lower) = _drawn(
        _TWO % (r"\set PianoStaff.connectArpeggios = ##t", placed)
    )
    ys = [y for sign in joined for _x, y in _points(sign)]
    assert max(ys) - min(ys) == pytest.approx(12.44, abs=0.02), "of 10.7 between the outer heads"
    assert max(ys) - top == pytest.approx(11.2 + 2.5 + 0.72, abs=0.02)


def _points(sign: object) -> list[tuple[float, float]]:
    if isinstance(sign, Polygon):
        return list(sign.points)
    assert isinstance(sign, Line)
    return [(sign.x1, sign.y1), (sign.x2, sign.y2)]


@pytest.mark.parametrize("placed", ["", _PLACED])
def test_a_wave_keeps_clear_of_the_note_before(placed):
    signs, heads, _tops = _drawn(rf"{{ {placed} c''64 <c'' g''>64\arpeggio r32 r4 r2 }}")
    before = min(heads, key=lambda head: head.x)
    right = before.x + metrics.box(before.name).right
    assert min(x for sign in signs for x, _y in _points(sign)) > right + 0.1
