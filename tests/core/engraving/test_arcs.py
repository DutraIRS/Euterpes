"""Ties and slurs that share their notes are drawn apart."""

import pytest

from euterpes.core.engraving import Curve, LayoutOptions, layout_score
from euterpes.core.engraving.analysis import analyse
from euterpes.core.engraving.arcs import along, outside
from euterpes.core.lilypond import parse


def _arcs(music):
    """The arcs a line of music is drawn with, narrowest first."""
    drawn = layout_score(parse(music).score, LayoutOptions(width=120, title=False))
    found = [item for system in drawn.systems for item in system.items if isinstance(item, Curve)]
    return sorted(found, key=lambda curve: curve.end[0] - curve.start[0])


def _room(inner, outer):
    """The least distance by which ``outer`` stands above ``inner``, over its whole length."""
    line = along(outer, 80)
    return min(
        y - next(here for there, here in line if there >= x)
        for x, y in along(inner)
        if outer.start[0] <= x <= outer.end[0]
    )


def test_a_slur_goes_round_the_tie_it_starts_on():
    tie, slur = _arcs(r"\relative c'' { \time 3/4 e4~( e4 d4) }")
    assert _room(tie, slur) >= 0.35


def test_a_phrasing_slur_goes_round_a_slur_on_the_same_notes():
    inner, outer = _arcs(r"\relative c'' { e4(\( f4)\) r2 }")
    assert _room(inner, outer) >= 0.35


def test_a_slur_that_starts_where_another_ends_does_not_touch_it():
    first, second = sorted(_arcs(r"\relative c'' { e4( f4)( e4 f4) }"), key=lambda c: c.start[0])
    assert second.start[0] - first.end[0] >= 0.25


def test_the_ties_of_a_chord_stay_by_their_heads():
    alone = _arcs(r"{ <c'' e'' g''>2~ <c'' e'' g''>2 }")
    slurred = _arcs(r"{ <c'' e'' g''>2~( <c'' e'' g''>2) }")
    down = slurred[0].start[1] - alone[0].start[1]  # the line moves to make room for the slur
    for tie, before in zip(slurred, alone, strict=False):
        moved = before.moved(0.0, down)
        for point in ("start", "control1", "control2", "end"):
            assert getattr(tie, point) == pytest.approx(getattr(moved, point))


def test_an_arc_on_the_other_side_is_left_where_it_is():
    above = Curve((0.0, 0.0), (1.0, -1.0), (2.0, -1.0), (3.0, 0.0), 0.2, None)
    below = Curve((0.0, 0.0), (1.0, 1.0), (2.0, 1.0), (3.0, 0.0), 0.2, None)
    assert outside(above, [below]) == above


@pytest.mark.parametrize(
    ("music", "above"),
    [
        ("a'4( b') r2", True),  # one of its stems points down
        ("a'4( g' b' a')", True),  # as does that of a note it passes over
        ("a'4( g' e' a')", False),  # all point up
        ("b'4( c'' d'' b')", True),
        ("\\voiceTwo a'4( b') r2", False),  # a voice's slurs lie on its own side
        ("\\voiceOne \\stemDown d''4( e'') r2", True),
        ("\\voiceOne \\slurNeutral d''4( e'') r2", False),
        ("\\acciaccatura e''8 d''4 r2.", False),  # below, though the stem goes down
        ("\\voiceOne \\acciaccatura e''8 d''4 r2.", True),
    ],
)
def test_a_slur_lies_on_the_side_that_lilypond_gives_it(music, above):
    score = parse(f'\\version "2.24.0"\n{{ {music} }}\n').score
    (slur,) = (
        item
        for system in layout_score(score, LayoutOptions(width=90)).systems
        for item in system.items
        if isinstance(item, Curve)
    )
    assert (slur.control1[1] < slur.start[1]) == above


@pytest.mark.parametrize(
    ("music", "ups"),
    [
        ("\\voiceOne d''4 \\stemNeutral d'' d''8 d'' r4", [True, False, False]),
        ("\\voiceTwo g'4 \\stemNeutral g' g'8 g' r4", [False, True, True]),
        ("\\stemDown g'4 \\voiceOne g' \\oneVoice g'8 g' r4", [False, True, True]),
    ],
)
def test_a_freed_stem_goes_by_its_pitch(music, ups):
    r"""``\\stemNeutral`` in a voice: its side no longer has a say."""
    analysis = analyse(parse(f'\\version "2.24.0"\n{{ {music} }}\n').score)
    notes = [item.event for item in analysis.placed if item.event.notes]
    assert [analysis.up[event.id] for event in notes[:3]] == ups
