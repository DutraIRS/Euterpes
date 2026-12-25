"""Staves, systems and bar lines found in a page of symbols."""

from dataclasses import replace
from pathlib import Path

import pytest

from euterpes.core.reading.page import Box, Glyph, Page, Stroke, from_json
from euterpes.core.reading.staves import (
    Upright,
    chained,
    find_staves,
    find_systems,
    nearest,
)

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pdf"


def _page(name: str) -> Page:
    return from_json((FIXTURES / f"{name}.page.json").read_text(encoding="utf-8"))


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _staff_lines(top, left=20.0, right=180.0, gap=1.75):
    return [_line(left, top + n * gap, right, top + n * gap) for n in range(5)]


def _bar(x, top, bottom, width=0.33):
    return _line(x, top, x, bottom, width)


def _two_systems():
    strokes = [
        *_staff_lines(40.0),
        *_staff_lines(70.0),
        _bar(100, 40.0, 47.0),
        _bar(100, 70.0, 77.0),
    ]
    return Page(0, 210, 297, strokes=tuple(strokes))


def test_the_fixture_has_one_staff_where_lilypond_drew_it():
    staves = find_staves(_page("glyphs"))
    assert len(staves) == 1
    staff = staves[0]
    assert staff.lines == pytest.approx((32.495, 34.252, 36.009, 37.767, 39.524), abs=0.01)
    assert staff.left == pytest.approx(30.088, abs=0.01)
    assert staff.right == pytest.approx(99.383, abs=0.01)
    assert staff.space == pytest.approx(1.757, abs=0.002)


def test_a_staff_tells_positions_from_heights():
    staff = find_staves(_page("glyphs"))[0]
    assert staff.position(36.009) == pytest.approx(0, abs=0.05)
    assert staff.position(37.767) == pytest.approx(-2, abs=0.05)
    assert staff.position(33.373) == pytest.approx(3, abs=0.05)
    assert staff.distance(36.0) == 0
    assert staff.distance(30.495) == pytest.approx(2.0, abs=0.01)


def test_the_fixture_has_four_bars_and_a_final_bar_line():
    systems = find_systems(_page("glyphs"))
    assert len(systems) == 1 and len(systems[0].staves) == 1
    bounds = systems[0].boundaries
    assert [b.left for b in bounds] == pytest.approx([60.285, 74.420, 85.525, 97.723], abs=0.01)
    assert all(b.count == 1 and not b.thick for b in bounds[:3])
    assert bounds[3].count == 2 and bounds[3].thick
    assert bounds[3].right == pytest.approx(98.944, abs=0.01)


def test_stems_are_not_bar_lines():
    bounds = find_systems(_page("glyphs"))[0].boundaries
    assert not any(45 < b.left < 59 for b in bounds)


def test_the_piano_fixture_is_one_system_of_two_staves():
    systems = find_systems(_page("piano"))
    assert len(systems) == 1 and len(systems[0].staves) == 2
    assert systems[0].staves[0].top == pytest.approx(25.640, abs=0.01)
    assert systems[0].staves[1].bottom == pytest.approx(48.485, abs=0.01)
    bounds = systems[0].boundaries
    assert [b.left for b in bounds] == pytest.approx(
        [69.875, 91.355, 120.552, 146.401, 164.971], abs=0.01
    )
    assert bounds[-1].thick and bounds[-1].count == 2


def test_bar_line_pieces_that_touch_are_one_line():
    made = chained(
        [
            Upright(50, 10, 17, 0.3),
            Upright(50, 17.05, 25, 0.3),
            Upright(50, 25, 32, 0.3),
            Upright(80, 10, 17, 0.3),
        ]
    )
    assert [(u.x, u.top, u.bottom) for u in made] == [(50, 10, 32), (80, 10, 17)]


def test_older_bar_lines_drawn_as_boxes_are_found():
    strokes = _staff_lines(40.0)
    for x in (100.0, 179.7):
        strokes.append(
            Stroke(
                "MLLLL",
                ((x, 47.0), (x + 0.33, 47.0), (x + 0.33, 40.0), (x, 40.0), (x, 47.0)),
                filled=True,
            )
        )
    systems = find_systems(Page(0, 210, 297, strokes=tuple(strokes)))
    assert len(systems) == 1
    assert [b.left for b in systems[0].boundaries] == pytest.approx([100.165, 179.865], abs=0.01)


def test_staves_with_no_line_across_them_are_systems_apart():
    systems = find_systems(_two_systems())
    assert [len(system.staves) for system in systems] == [1, 1]


def test_a_brace_joins_staves_without_a_common_bar_line():
    page = _two_systems()
    brace = Glyph("brace150", Box(17.5, 39.0, 19.5, 78.0), 17.5, 60.0, 20.0, "Emmentaler-Brace")
    joined = Page(0, 210, 297, (brace,), strokes=page.strokes)
    systems = find_systems(joined)
    assert len(systems) == 1 and len(systems[0].staves) == 2


def test_the_line_that_opens_a_system_is_no_bar_line():
    strokes = [*_staff_lines(40.0), _bar(20.0, 40.0, 47.0), _bar(100.0, 40.0, 47.0)]
    systems = find_systems(Page(0, 210, 297, strokes=tuple(strokes)))
    assert [b.left for b in systems[0].boundaries] == [100.0]


def test_a_point_belongs_to_the_nearest_staff():
    systems = find_systems(_two_systems())
    assert nearest(systems, 50, 52) == (0, 0)
    assert nearest(systems, 50, 66) == (1, 0)
    assert nearest(systems, 500, 52) is None


def test_a_page_without_staves_has_no_systems():
    assert find_systems(Page(0, 210, 297)) == []


def _drum_line(bar_top, bar_bottom):
    strokes = [*_staff_lines(40.0), _line(20.0, 60.0, 180.0, 60.0), _bar(20.0, 40.0, 63.5)]
    strokes += [_bar(100, 40.0, 47.0), _bar(100, bar_top, bar_bottom)]
    return Page(0, 210, 297, strokes=tuple(strokes))


@pytest.mark.parametrize("spaces", [1, 1.5, 2])
def test_a_line_with_bar_lines_of_its_own_is_a_staff_of_one_line(spaces):
    system = find_systems(_drum_line(60 - 1.75 * spaces, 60 + 1.75 * spaces))[0]
    assert [staff.rhythm for staff in system.staves] == [False, True]
    drum = system.staves[1]
    assert (drum.lines[2], drum.space) == (60.0, 1.75)


def test_a_line_no_bar_line_stands_on_is_no_staff():
    assert len(find_staves(_drum_line(50.0, 57.0))) == 1


def test_a_bar_line_may_stand_between_the_staves_alone():
    """As editions of old music draw it: from the last line of a staff to the next one's first."""
    strokes = [*_staff_lines(40.0), *_staff_lines(60.0), *_staff_lines(80.0)]
    strokes += [_bar(20, 40.0, 87.0), _bar(100, 47.0, 60.0), _bar(100, 67.0, 80.0)]
    strokes.append(_bar(130, 48.5, 58.5))  # touches neither staff
    systems = find_systems(Page(0, 210, 297, strokes=tuple(strokes)))
    assert [len(system.staves) for system in systems] == [3]
    assert [boundary.left for boundary in systems[0].boundaries] == [100]


def test_the_thick_line_of_a_final_bar_drawn_as_a_box_is_a_line_on_a_small_staff_too():
    """Its lines are nearly as thick as on a large one, and stand nearer to one another."""
    lines = _staff_lines(40.0, gap=1.14)
    box = Stroke("MLLLL", ((100, 40), (100.93, 40), (100.93, 44.6), (100, 44.6), (100, 40)))
    systems = find_systems(Page(0, 210, 297, strokes=(*lines, replace(box, filled=True))))
    assert [line.thick for line in systems[0].boundaries] == [True]


def test_the_bar_lines_of_a_staff_may_go_on_through_its_tablature():
    strings = [_line(20, 60 + n * 2.6, 180, 60 + n * 2.6) for n in range(6)]
    bars = [_bar(x, 40.0, 73.0) for x in (100, 180)]
    systems = find_systems(Page(0, 210, 297, strokes=(*_staff_lines(40.0), *strings, *bars)))
    assert [len(system.staves) for system in systems] == [1]
    assert [boundary.left for boundary in systems[0].boundaries] == [100, 180]


def test_staff_lines_drawn_as_thin_filled_boxes_are_lines():
    """So TeX draws its rules; a beam is thicker."""

    def rule(y, thick):
        corners = ((20.0, y), (180.0, y), (180.0, y + thick), (20.0, y + thick))
        return Stroke("MLLLL", (*corners, corners[0]), filled=True)

    for thick, count in ((0.18, 1), (0.8, 0)):
        page = Page(0, 210, 297, strokes=tuple(rule(40 + n * 1.75, thick) for n in range(5)))
        assert len(find_staves(page)) == count
