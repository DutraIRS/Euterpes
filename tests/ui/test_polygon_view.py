"""The beat as a ball going round a figure with a side for each beat of the bar."""

from __future__ import annotations

import math
from itertools import pairwise

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QImage, QPainter

from euterpes.core.metronome import Swing
from euterpes.ui import theme
from euterpes.ui.beat_views import WALL_FLASH, PolygonView, polygon_corners

BOX = QRectF(20, 20, 360, 360)


def _walls(view: PolygonView) -> list[tuple[QPointF, QPointF]]:
    """The sides of the figure a view draws in ``BOX``, the side of the first beat first."""
    corners = view.figure(BOX)[3]
    return list(pairwise([*corners, corners[0]]))


def _away(wall: tuple[QPointF, QPointF], point: QPointF) -> float:
    """How far a point is from the line a side lies on."""
    start, end = wall
    along = end - start
    across = along.x() * (point.y() - start.y()) - along.y() * (point.x() - start.x())
    return abs(across) / math.hypot(along.x(), along.y())


def _ball(view: PolygonView, beats: float, count: int) -> QPointF:
    beat = int(beats) % count + 1
    view.set_swing(Swing(beats, beat, beat == 1, count), count)
    return view.ball_at(BOX)


# The figure ------------------------------------------------------------------------------------


@pytest.mark.parametrize("count", [3, 4, 5, 6, 7, 12])
def test_the_figure_has_a_side_for_each_beat_stands_flat_and_begins_at_the_top(count):
    corners = polygon_corners(count)
    assert len(corners) == count
    sides = [math.dist(a, b) for a, b in pairwise([*corners, corners[0]])]
    assert max(sides) == pytest.approx(min(sides)), "all its sides are as long"
    assert all(math.hypot(x, y) == pytest.approx(1.0) for x, y in corners)
    lowest = sorted(y for _, y in corners)[-2:]
    assert lowest[0] == pytest.approx(lowest[1]), "it stands on a flat side"
    assert corners[0][1] == pytest.approx(min(y for _, y in corners)), "the first corner is on top"
    assert corners[0][0] < 1e-9, "the left one of two"
    turns = [a[0] * b[1] - a[1] * b[0] for a, b in pairwise([*corners, corners[0]])]
    assert all(turn > 0 for turn in turns), "they go round as the hands of a clock do"


def test_two_beats_have_the_ends_of_a_line_and_one_beat_the_top_of_a_circle():
    left, right = polygon_corners(2)
    assert left == pytest.approx((-1.0, 0.0)) and right == pytest.approx((1.0, 0.0))
    assert polygon_corners(1) == [pytest.approx((0.0, -1.0))]


@pytest.mark.parametrize("count", [1, 2, 3, 4, 5, 8])
def test_the_figure_stands_in_the_middle_of_its_box_and_fills_it_one_way(qt, count):
    view = PolygonView()
    view.set_swing(None, count)
    middle, reach, _radius, corners = view.figure(BOX)
    across = (
        [corner.x() for corner in corners]
        if count > 1
        else [middle.x() - reach, middle.x() + reach]
    )
    down = (
        [corner.y() for corner in corners]
        if count > 2
        else [middle.y() - reach, middle.y() + reach]
    )
    assert (min(across) + max(across)) / 2 == pytest.approx(BOX.center().x())
    if count != 2:  # two beats have a line, which has no height
        assert (min(down) + max(down)) / 2 == pytest.approx(BOX.center().y())
        assert max(max(across) - min(across), max(down) - min(down)) == pytest.approx(BOX.width())
    else:
        assert max(across) - min(across) == pytest.approx(BOX.width())


# The ball ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("count", [3, 4, 5, 6, 9])
def test_the_ball_rolls_along_one_side_a_beat_and_is_in_the_corner_on_the_click(qt, count):
    view = PolygonView()
    view.set_swing(None, count)
    walls = _walls(view)
    touching = view.figure(BOX)[2] + PolygonView.WALL / 2
    for beat in range(count):
        on_click = _ball(view, float(beat), count)
        assert _away(walls[beat], on_click) == pytest.approx(touching), "it has run into this side"
        assert _away(walls[beat - 1], on_click) == pytest.approx(touching), "along the one before"
        half_way = _ball(view, beat + 0.5, count)
        assert _away(walls[beat], half_way) == pytest.approx(touching), "it rolls along the side"
        assert _away(walls[beat - 1], half_way) > 1.5 * touching, "and has left the one before"
    start, back = _ball(view, 0.0, count), _ball(view, float(count), count)
    assert (back - start).manhattanLength() < 1e-6, "the bar over, it is where it began"


def test_it_goes_at_one_speed(qt):
    view = PolygonView()
    places = [_ball(view, step / 8, 4) for step in range(33)]
    steps = [math.hypot((b - a).x(), (b - a).y()) for a, b in pairwise(places)]
    assert max(steps) == pytest.approx(min(steps))


def test_at_rest_the_ball_waits_in_the_corner_it_begins_in(qt):
    view = PolygonView()
    view.set_swing(None, 5)
    waiting = view.ball_at(BOX)
    assert (waiting - _ball(view, 0.0, 5)).manhattanLength() < 1e-6


def test_two_beats_go_from_wall_to_wall_and_back(qt):
    view = PolygonView()
    left, half, right, back = (_ball(view, beats, 2) for beats in (0.0, 0.5, 1.0, 1.5))
    middle, reach, radius, _corners = view.figure(BOX)
    touching = radius + PolygonView.WALL / 2
    assert left.x() == pytest.approx(middle.x() - reach + touching)
    assert right.x() == pytest.approx(middle.x() + reach - touching)
    assert half.x() == pytest.approx(middle.x()) and back.x() == pytest.approx(middle.x())
    assert {round(point.y(), 6) for point in (left, half, right, back)} == {round(middle.y(), 6)}


def test_one_beat_goes_round_a_circle_from_the_top_as_a_clock_does(qt):
    view = PolygonView()
    top, quarter, bottom = (_ball(view, beats, 1) for beats in (0.0, 0.25, 0.5))
    middle, reach, radius, _corners = view.figure(BOX)
    assert top.x() == pytest.approx(middle.x()) and top.y() < middle.y()
    assert quarter.x() > middle.x() and quarter.y() == pytest.approx(middle.y())
    assert bottom.x() == pytest.approx(middle.x()) and bottom.y() > middle.y()
    for point in (top, quarter, bottom):
        away = math.hypot(point.x() - middle.x(), point.y() - middle.y())
        assert away == pytest.approx(reach - radius - PolygonView.WALL / 2), "against the rim"


# The side it runs into ---------------------------------------------------------------------------


def _lit(view: PolygonView, beats: float, count: int) -> set[int]:
    """The sides painted in the colour of a click: the bar's first beat has the accent's."""
    beat = int(beats) % count + 1
    view.set_swing(Swing(beats, beat, beat == 1, count), count)
    image = QImage(400, 400, QImage.Format.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    view.draw(painter, BOX)
    painter.end()
    colour = theme.current().q("accent" if beat == 1 else "text").rgb()
    middles = [((start + end) / 2).toPoint() for start, end in _walls(view)]
    return {side for side, point in enumerate(middles) if image.pixelColor(point).rgb() == colour}


@pytest.mark.parametrize("count", [3, 4, 6])
def test_the_side_the_ball_runs_into_lights_on_the_click_then_fades(qt, count):
    view = PolygonView()
    for beat in range(count):
        assert _lit(view, float(beat), count) == {beat}
        assert _lit(view, beat + WALL_FLASH + 0.01, count) == set(), "faded before the next"


def test_with_two_beats_the_end_wall_lights_and_with_one_the_whole_rim(qt):
    view = PolygonView()

    def painted(beats: float, count: int) -> QImage:
        beat = int(beats) % count + 1
        view.set_swing(Swing(beats, beat, beat == 1, count), count)
        image = QImage(400, 400, QImage.Format.Format_ARGB32)
        image.fill(0)
        painter = QPainter(image)
        view.draw(painter, BOX)
        painter.end()
        return image

    accent, text = theme.current().q("accent").rgb(), theme.current().q("text").rgb()
    x, y = round(BOX.center().x()), round(BOX.center().y())
    left, right, foot = round(BOX.left()), round(BOX.right()), round(BOX.bottom())
    first, second = painted(0.0, 2), painted(1.0, 2)
    assert first.pixelColor(left, y).rgb() == accent
    assert first.pixelColor(right, y).rgb() != accent
    assert second.pixelColor(right, y).rgb() == text
    assert second.pixelColor(left, y).rgb() != text
    round_it = painted(0.0, 1)
    assert round_it.pixelColor(left, y).rgb() == accent, "the rim at its left"
    assert round_it.pixelColor(x, foot).rgb() == accent, "and at its foot"
    assert painted(0.5, 1).pixelColor(left, y).rgb() != accent, "faded half a turn later"
