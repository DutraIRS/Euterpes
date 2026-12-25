"""Shapes drawn with the round corners a pen leaves."""

import pytest

from euterpes.core.reading.page import Stroke
from euterpes.core.reading.rounded import with_sharp_corners


def _rounded(corners, arc=0.07, **more):
    """A shape of four sides with an arc at each corner, from tangent to tangent."""
    points = []
    for number, (x, y) in enumerate(corners):
        ends = []
        for other in (corners[number - 1], corners[(number + 1) % 4]):
            away = ((other[0] - x) ** 2 + (other[1] - y) ** 2) ** 0.5
            ends.append(tuple(a + arc * (b - a) / away for a, b in zip((x, y), other, strict=True)))
        inner = [tuple((a + b) / 2 for a, b in zip(end, (x, y), strict=True)) for end in ends]
        points += [ends[0], inner[0], inner[1], ends[1]]
    return Stroke("M" + "CCC" + "LCCC" * 3, tuple(points), filled=True, **more)


@pytest.mark.parametrize(
    "corners",
    [
        ((50.0, 40.0), (60.0, 38.0), (60.0, 38.9), (50.0, 40.9)),  # a beam that rises
        ((50.0, 40.0), (50.2, 40.0), (50.2, 46.0), (50.0, 46.0)),  # a stem
    ],
)
def test_a_line_or_a_beam_with_round_corners_is_one_with_sharp_ones(corners):
    made = with_sharp_corners(_rounded(corners))
    assert made.shape == "polygon"
    assert [tuple(round(value, 6) for value in corner) for corner in made.corners] == [*corners]


@pytest.mark.parametrize("turned", [False, True])
def test_a_line_with_wholly_round_ends_is_the_stroke_of_a_pen(turned):
    """A ledger line: it is no beam, however thick. The arcs of each end meet."""
    corners = ((50.0, 40.0), (53.6, 40.0), (53.6, 40.35), (50.0, 40.35))
    if turned:
        corners = (*corners[1:], corners[0])
    made = with_sharp_corners(_rounded(corners, arc=0.175))
    ends = sorted(tuple(round(value, 3) for value in point) for point in made.points)
    assert (made.shape, ends) == ("line", [(50.175, 40.175), (53.425, 40.175)])
    assert made.width == pytest.approx(0.35)


def test_a_disc_a_slur_and_an_outline_stay_as_they_are():
    disc = _rounded(((50.0, 40.0), (50.1, 40.0), (50.1, 40.1), (50.0, 40.1)), arc=0.04)
    dot = _rounded(((50.0, 40.0), (50.7, 40.0), (50.7, 40.7), (50.0, 40.7)), arc=0.35)
    slur = Stroke("MCCCLCCC", tuple((float(n), float(n % 3)) for n in range(8)), filled=True)
    tile = _rounded(((50.0, 40.0), (60.0, 40.0), (60.0, 50.0), (50.0, 50.0)), arc=2.0)
    beam = _rounded(((50.0, 40.0), (60.0, 38.0), (60.0, 38.9), (50.0, 40.9)))
    outline = Stroke(beam.codes, beam.points, width=0.1)
    for stroke in (disc, dot, slur, tile, outline):
        assert with_sharp_corners(stroke) is stroke
