"""Ties and slurs that share their notes are drawn apart."""

import pytest

from euterpes.core.engraving import Curve, LayoutOptions, layout_score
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
