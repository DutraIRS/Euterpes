"""Recorded faults of beams and stems (group beam-stem), each shown by a file in fixtures/defects.

A test that fails today carries ``xfail(strict=True)``: when the fault is fixed the file complains
until the mark is removed. The others guard what already works.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Glyph, Line, Polygon
from euterpes.core.lilypond import parse

DEFECTS = Path(__file__).resolve().parents[2] / "fixtures" / "defects"


def _items(name: str):
    score = parse((DEFECTS / f"{name}.ly").read_text(encoding="utf-8")).score
    return [
        item
        for system in layout_score(score, LayoutOptions(width=90)).systems
        for item in system.items
    ]


def _beam_polygons(items, events=None):
    return [
        item
        for item in items
        if isinstance(item, Polygon) and (events is None or item.event_id in events)
    ]


def _merged_spans(polygons):
    spans = []
    for low, high in sorted(
        (min(x for x, _ in p.points), max(x for x, _ in p.points)) for p in polygons
    ):
        if spans and low <= spans[-1][1] + 1e-6:
            spans[-1][1] = max(spans[-1][1], high)
        else:
            spans.append([low, high])
    return spans


def _head(items, event_id):
    return next(
        i for i in items if isinstance(i, Glyph) and i.event_id == event_id and "notehead" in i.name
    )


def _stem_points_down(items, event_id):
    head = _head(items, event_id)
    stem = next(
        i
        for i in items
        if isinstance(i, Line) and i.event_id == event_id and abs(i.x1 - i.x2) < 1e-6
    )
    return stem.y2 > head.y


def _level_beam(name):
    polygons = _beam_polygons(_items(name))
    return abs(polygons[0].points[0][1] - polygons[-1].points[1][1]) < 1e-6


def test_f319_a_beam_runs_across_a_rest_inside_it():
    items = _items("F319")
    rest = next(i for i in items if isinstance(i, Glyph) and "rest" in i.name)
    spans = _merged_spans(_beam_polygons(items))
    assert len(spans) == 1 and spans[0][0] <= rest.x <= spans[0][1]


def test_f337_a_grace_note_inside_a_manual_beam_leaves_the_beam_whole():
    items = _items("F337")
    assert not _beam_polygons(items, {1})
    assert len(_merged_spans(_beam_polygons(items))) == 1


def test_f045_one_stem_down_before_the_first_group_holds_for_both_groups():
    items = _items("F045")
    assert all(_stem_points_down(items, event) for event in range(8))


def test_f252_eighths_in_three_eight_time_beam_in_threes():
    items = _items("F252")
    assert not [i for i in items if isinstance(i, Glyph) and i.name.startswith("flag")]
    assert len(_merged_spans(_beam_polygons(items))) == 2


def test_f254_a_tuplet_of_six_sixteenths_is_beamed_through():
    items = _items("F254")
    assert not [i for i in items if isinstance(i, Glyph) and i.name.startswith("flag")]
    assert len(_merged_spans(_beam_polygons(items, set(range(6))))) == 1


def test_f264_tremolo_strokes_on_beamed_notes_follow_the_beam_not_a_fixed_glyph():
    items = _items("F264")
    assert not [i for i in items if isinstance(i, Glyph) and i.name.startswith("tremolo")]


def _slope(polygon):
    (x1, y1), (x2, y2) = polygon.points[0], polygon.points[1]
    return (y2 - y1) / (x2 - x1)


def test_f264_tremolo_strokes_under_a_beam_are_parallel_to_it_and_as_thick_as_it():
    polygons = _beam_polygons(_items("F264"))
    strokes = [p for p in polygons if p.points[1][0] - p.points[0][0] == pytest.approx(1.0)]
    beams = [p for p in polygons if p not in strokes]
    assert len(strokes) == 4  # one stroke on each of the four notes
    for stroke in strokes:
        centre = (stroke.points[0][0] + stroke.points[1][0]) / 2
        beam = next(b for b in beams if b.points[0][0] <= centre <= b.points[1][0])
        assert _slope(stroke) == pytest.approx(_slope(beam), abs=0.02)
        assert abs(stroke.points[3][1] - stroke.points[0][1]) == pytest.approx(
            abs(beam.points[3][1] - beam.points[0][1]), abs=0.02
        )


def test_f301_a_mixed_beam_takes_the_stem_direction_lilypond_takes():
    items = _items("F301")
    assert not any(_stem_points_down(items, event) for event in range(4))
    assert all(_stem_points_down(items, event) for event in range(4, 8))


def test_f049_a_broken_octave_beam_slopes_with_the_melody():
    polygons = _beam_polygons(_items("F049"))
    assert polygons[-1].points[1][1] < polygons[0].points[0][1]


def test_f269_a_high_first_group_stays_below_the_heading():
    score = parse((DEFECTS / "F269.ly").read_text(encoding="utf-8")).score
    laid = layout_score(score, LayoutOptions(width=90))
    heading_bottom = max(item.y for item in laid.header if hasattr(item, "y"))
    assert laid.systems[0].top > heading_bottom


@pytest.mark.xfail(strict=True, reason="F029")
def test_f029_a_beam_positions_override_makes_a_level_beam():
    assert _level_beam("F029")


@pytest.mark.xfail(strict=True, reason="F033")
def test_f033_a_beam_positions_override_sets_the_beam_slope():
    assert _level_beam("F033")


@pytest.mark.xfail(strict=True, reason="F039")
def test_f039_a_beam_positions_override_sets_the_beam_slope_on_any_page():
    assert _level_beam("F039")


@pytest.mark.xfail(strict=True, reason="F191")
def test_f191_a_beam_positions_override_sets_the_stem_lengths():
    assert _level_beam("F191")
