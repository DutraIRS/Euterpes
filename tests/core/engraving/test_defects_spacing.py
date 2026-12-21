"""The recorded spacing faults (E0-5): one test for each, marked while the fault holds.

Each fixture is ``tests/fixtures/defects/F###.ly``; ``status-spacing.json`` says what was seen
and what LilyPond draws. A test marked ``xfail(strict=True)`` fails today; when the fault is
fixed it starts to pass and the file complains until the mark is removed.
"""

from __future__ import annotations

from pathlib import Path

import pypdfium2 as pdfium
import pytest

from euterpes import cli
from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Glyph, Line
from euterpes.core.lilypond import parse

DEFECTS = Path(__file__).resolve().parents[2] / "fixtures" / "defects"
POINT_MM = 25.4 / 72


def _exported(fault: str, folder: Path) -> pdfium.PdfPage:
    """Page 0 of the PDF Euterpes writes for a fault's file."""
    target = folder / f"{fault}.pdf"
    assert cli.export(DEFECTS / f"{fault}.ly", target, False, copy=False) == 0
    return pdfium.PdfDocument(str(target))[0]


def _staff_lines(page: pdfium.PdfPage) -> list[tuple[float, float, float]]:
    """Each long level stroke of the page as (y, left, right) in millimetres, top of page first."""
    found = []
    for item in page.get_objects():
        left, bottom, right, top = item.get_bounds()
        if item.type == 2 and right - left > 20 and top - bottom < 3:
            found.append((-(bottom + top) / 2 * POINT_MM, left * POINT_MM, right * POINT_MM))
    return sorted(found)


def _layout(fault: str):
    document = parse((DEFECTS / f"{fault}.ly").read_text(encoding="utf-8"))
    return layout_score(document.score, LayoutOptions(width=120.0, title=False), None)


def test_f034_a_line_with_set_margins_ends_where_lilypond_ends_it(tmp_path):
    page = _exported("F034", tmp_path)
    right = max(line[2] for line in _staff_lines(page))
    assert right == pytest.approx(page.get_width() * POINT_MM - 15.0, abs=0.5)


def test_f037_bar_edges_are_drawn_one_staff_space_to_the_unit(tmp_path):
    page = _exported("F037", tmp_path)
    lines = _staff_lines(page)
    space = (lines[-1][0] - lines[0][0]) / 4
    staff_left = lines[0][1]
    bars = []
    for item in page.get_objects():
        left, bottom, right, top = item.get_bounds()
        if item.type == 2 and top - bottom > 4.2 * space / POINT_MM and right - left < 2:
            bars.append((left * POINT_MM - staff_left) / space)
    assert sorted(bars) == pytest.approx([30.0, 60.0], abs=0.3)


@pytest.mark.xfail(strict=True, reason="F078")
def test_f078_the_last_line_is_spread_to_the_line_width_when_ragged_last_is_off(tmp_path):
    lines = _staff_lines(_exported("F078", tmp_path))
    rights = {round(y): right for y, _left, right in lines}
    first, last = rights[min(rights)], rights[max(rights)]
    assert last == pytest.approx(first, abs=1.0)


@pytest.mark.xfail(strict=True, reason="F235")
def test_f235_whole_heads_in_narrow_bars_stay_between_their_bar_lines():
    system = _layout("F235").systems[0]
    bars = sorted(
        item.x1
        for item in system.items
        if isinstance(item, Line) and item.x1 == item.x2 and item.y2 - item.y1 > 3.5
    )
    heads = [i for i in system.items if isinstance(i, Glyph) and i.name == "noteheadWhole"]
    assert heads
    for head in heads:
        for bar in bars:
            assert not head.x < bar < head.x + 1.0


def test_f262_sixteenths_beside_a_quarter_keep_half_the_quarters_width():
    system = _layout("F262").systems[0]
    heads = sorted(
        i.x for i in system.items if isinstance(i, Glyph) and i.name.startswith("notehead")
    )
    second_bar = heads[6:]
    quarter = second_bar[1] - second_bar[0]
    sixteenth = second_bar[2] - second_bar[1]
    assert sixteenth >= 0.45 * quarter
