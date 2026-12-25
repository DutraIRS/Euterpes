"""The lines of a staff, whole or drawn piece by piece."""

from dataclasses import replace
from itertools import pairwise
from pathlib import Path

import pytest

from euterpes.core.reading.level_lines import with_whole_lines
from euterpes.core.reading.page import Stroke, from_json
from euterpes.core.reading.staves import find_systems

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pdf"


def _level(left, right, y=40.0, width=0.18, dashed=False):
    return Stroke("ML", ((left, y), (right, y)), width=width, dashed=dashed)


@pytest.mark.parametrize("name", ["piano", "smallstaff"])
def test_a_staff_drawn_bar_by_bar_is_the_staff(name):
    """The pieces go from bar line to bar line; a short bar's are no longer than other lines."""
    page = from_json((FIXTURES / f"{name}.page.json").read_text(encoding="utf-8"))
    systems = find_systems(page)
    strokes = []
    for stroke in page.strokes:
        y = stroke.box.middle_y
        cuts = [
            line.left
            for system in systems
            for line in system.boundaries
            if any(abs(y - each) < 0.02 for staff in system.staves for each in staff.lines)
        ]
        (first, *_), last = stroke.corners, stroke.corners[-1]
        if stroke.shape != "line" or first[1] != last[1] or last[0] - first[0] < 50:
            strokes.append(stroke)
            continue
        inside = [x for x in cuts if first[0] + 1 < x < last[0] - 1]
        ends = sorted({first[0], *inside, first[0] + 4.0, last[0]})
        strokes += [replace(stroke, points=((a, y), (b, y))) for a, b in pairwise(ends)]
    cut = replace(page, strokes=tuple(strokes))
    assert find_systems(cut) != systems
    assert find_systems(replace(cut, strokes=tuple(with_whole_lines(strokes)))) == systems


def test_only_pieces_that_meet_make_one_line():
    apart = [_level(20, 40), _level(41, 60)]  # the halves of a tuplet's bracket
    assert with_whole_lines(apart) == apart
    short = [_level(20 + 3 * n, 23 + 3 * n) for n in range(6)]  # the ledger lines of a run
    assert with_whole_lines(short) == short
    others = [_level(20, 40), _level(40, 60, y=41.0), _level(40, 60, width=0.5)]
    assert with_whole_lines(others) == others
    dashed = [_level(20, 40, dashed=True), _level(40, 60, dashed=True)]
    assert with_whole_lines(dashed) == dashed
    upright = Stroke("ML", ((40, 40), (40, 47)), width=0.3)
    lines = [_level(40, 60), upright, _level(20, 40.3), _level(60, 65)]  # in any order
    assert with_whole_lines(lines) == [upright, _level(20, 65)]
