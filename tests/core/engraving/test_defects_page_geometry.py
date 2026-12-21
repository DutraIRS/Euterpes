r"""The recorded faults of the group "page-geometry": where lines, pages and margins stand.

Each test belongs to one fault of ``tests/fixtures/defects`` (its id leads the test's name).
A fault marked ``xfail`` still holds; ``strict`` makes this file complain when it is fixed, so
the mark is then removed. A test without the mark guards a fault that was fixed.
"""

from __future__ import annotations

import itertools
import re
from pathlib import Path

import pypdfium2
import pytest
from pypdfium2 import raw

from euterpes import cli
from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.document import book

DEFECTS = Path(__file__).resolve().parents[2] / "fixtures" / "defects"
SPACE_MM = 20 * 25.4 / 72 / 4
"""A staff space of the usual 20-point staff, in mm."""


def _text(name: str) -> str:
    return (DEFECTS / f"{name}.ly").read_text(encoding="utf-8")


def _staves(text: str, tmp_path: Path) -> list[tuple[int, float, float]]:
    """Export ``text`` as a PDF; each staff as (page, top line's y, left x), in mm."""
    source = tmp_path / "score.ly"
    source.write_text(text, encoding="utf-8")
    target = tmp_path / "score.pdf"
    assert cli.main(["export", str(source), "-o", str(target)]) == 0
    document = pypdfium2.PdfDocument(str(target))
    found: list[tuple[int, float, float]] = []
    for number, page in enumerate(document):
        height = page.get_height()
        rows = []
        for item in page.get_objects():
            if item.type != raw.FPDF_PAGEOBJ_PATH:
                continue
            left, bottom, right, top = item.get_bounds()
            if top - bottom < 1.6 and right - left > 40:
                rows.append(((height - (top + bottom) / 2) * 25.4 / 72, left * 25.4 / 72))
        rows.sort()
        groups: list[list[tuple[float, float]]] = []
        for row in rows:
            if groups and abs(row[0] - groups[-1][-1][0]) < 2.2:
                groups[-1].append(row)
            else:
                groups.append([row])
        found += [(number, group[0][0], group[0][1]) for group in groups if len(group) >= 5]
    document.close()
    return found


def _with_offset(text: str, offset: float) -> str:
    return re.sub(r"Y-offset \. [\d.]+", f"Y-offset . {offset}", text)


def test_f001_consecutive_scores_stand_one_below_the_other(tmp_path):
    staves = _staves(_text("F001"), tmp_path)
    assert len(staves) == 2
    assert staves[1][1] - staves[0][1] > 4 * SPACE_MM  # the second under the first, not over it


@pytest.mark.xfail(strict=True, reason="F012")
def test_f012_the_even_page_footer_is_kept():
    footer = parse(_text("F012")).score.footer
    assert {line.text for line in footer} >= {"odd page footer", "even page footer"}


@pytest.mark.xfail(strict=True, reason="F023")
def test_f023_a_system_offset_in_x_moves_the_line_right(tmp_path):
    plain = _staves(_text("F023").replace("(X-offset . 20)", "(X-offset . 0)"), tmp_path)
    moved = _staves(_text("F023"), tmp_path)
    assert moved[0][2] - plain[0][2] == pytest.approx(20 * SPACE_MM, abs=0.5)


@pytest.mark.xfail(strict=True, reason="F076")
def test_f076_a_system_offset_in_x_moves_the_line_right(tmp_path):
    plain = _staves(_text("F076").replace("(X-offset . 20)", "(X-offset . 0)"), tmp_path)
    moved = _staves(_text("F076"), tmp_path)
    assert moved[0][2] - plain[0][2] == pytest.approx(20 * SPACE_MM, abs=0.5)


@pytest.mark.xfail(strict=True, reason="F199")
def test_f199_a_system_offset_in_x_moves_the_line_right(tmp_path):
    plain = _staves(_text("F199").replace("(X-offset . 20)", "(X-offset . 0)"), tmp_path)
    moved = _staves(_text("F199"), tmp_path)
    assert moved[0][2] - plain[0][2] == pytest.approx(20 * SPACE_MM, abs=0.5)


def _line_lengths(text: str, tmp_path: Path) -> list[float]:
    source = tmp_path / "score.ly"
    source.write_text(text, encoding="utf-8")
    target = tmp_path / "score.pdf"
    assert cli.main(["export", str(source), "-o", str(target)]) == 0
    lengths = []
    for page in pypdfium2.PdfDocument(str(target)):
        widths = []
        for item in page.get_objects():
            if item.type == raw.FPDF_PAGEOBJ_PATH:
                left, bottom, right, top = item.get_bounds()
                if top - bottom < 1.6 and right - left > 40:
                    widths.append((right - left) * 25.4 / 72)
        lengths.append(max(widths, default=0.0))
    return lengths


@pytest.mark.xfail(strict=True, reason="F028")
def test_f028_a_score_with_its_own_line_width_is_set_to_it(tmp_path):
    first, second = _line_lengths(_text("F028"), tmp_path)
    assert first - second == pytest.approx(50.0, abs=3.0)


def test_f036_a_y_offset_of_a_second_score_is_measured_from_the_page_top(tmp_path):
    near = _staves(_with_offset(_text("F036"), 60), tmp_path)[-1]
    far = _staves(_with_offset(_text("F036"), 80), tmp_path)[-1]
    assert far[1] - near[1] == pytest.approx(20 * SPACE_MM, abs=0.2)


def test_f043_the_y_offset_does_not_depend_on_what_stands_above_it(tmp_path):
    text = _text("F043")
    alone = _staves(text, tmp_path)[-1]
    taller = text.replace(
        r"\score { \new Staff { c'1 } }", r"\score { \new Staff { c'1 \break c' } }"
    )
    assert taller != text
    below = _staves(taller, tmp_path)[-1]
    assert below[1] == pytest.approx(alone[1], abs=0.2)


def test_f103_the_alignment_distance_of_the_first_system_is_kept(tmp_path):
    upper, lower = _staves(_text("F103"), tmp_path)
    assert (lower[1] - upper[1]) / SPACE_MM == pytest.approx(12.0, abs=0.2)


@pytest.mark.xfail(strict=True, reason="F149")
def test_f149_a_text_and_a_line_may_start_left_of_the_margin(tmp_path):
    source = tmp_path / "score.ly"
    source.write_text(_text("F149"), encoding="utf-8")
    target = tmp_path / "score.pdf"
    assert cli.main(["export", str(source), "-o", str(target)]) == 0
    page = pypdfium2.PdfDocument(str(target))[0]
    page_text = page.get_textpage()
    first = page_text.get_text_range().index("s")
    text_left = page_text.get_charbox(first)[0] * 25.4 / 72
    plain = _staves(_text("F149").replace("(X-offset . -10)", "(X-offset . 0)"), tmp_path)
    staff_left = _staves(_text("F149"), tmp_path)[0][2]
    assert text_left < plain[0][2] and staff_left < plain[0][2]


@pytest.mark.xfail(strict=True, reason="F183")
def test_f183_the_plate_number_of_a_left_item_is_set_at_the_left():
    (line,) = parse(_text("F183")).score.footer
    assert line.text == "15538" and line.side == "left"


@pytest.mark.xfail(strict=True, reason="F190")
def test_f190_a_header_number_on_the_outer_edges_is_set_there():
    assert parse(_text("F190")).score.page_number_place == "top-outer"


def test_f198_the_same_y_offset_moves_the_first_line_by_the_same_height(tmp_path):
    near = _staves(_with_offset(_text("F198"), 20), tmp_path)[0]
    far = _staves(_with_offset(_text("F198"), 40), tmp_path)[0]
    assert far[1] - near[1] == pytest.approx(20 * SPACE_MM, abs=0.5)


@pytest.mark.xfail(strict=True, reason="F200")
def test_f200_a_page_break_between_markups_ends_the_page():
    first, second = book(_text("F200"))
    assert not first.paragraphs  # "two" begins a page of its own, not under the first score
    assert [p.text for p in second.paragraphs] == ["three"]


@pytest.mark.xfail(strict=True, reason="F209")
def test_f209_the_bar_edges_decide_the_line_with_no_break_in_the_score():
    score = parse(_text("F209")).score
    layout = layout_score(score, LayoutOptions(width=150.0), None)
    assert [len(system.bars) for system in layout.systems] == [3]


@pytest.mark.xfail(strict=True, reason="F239")
def test_f239_six_bars_of_eighths_fit_a_line_as_they_do_in_lilypond():
    score = parse(_text("F239")).score
    layout = layout_score(score, LayoutOptions(width=94.0), None)
    assert len(layout.systems) == 1


@pytest.mark.xfail(strict=True, reason="F240")
def test_f240_a_markup_that_does_not_fit_leaves_the_last_system_where_it_is(tmp_path):
    staves = _staves(_text("F240"), tmp_path)
    assert [page for page, _y, _x in staves] == [0] * 9


def test_f259_a_y_offset_places_the_top_of_the_ink_as_lilypond_does(tmp_path):
    low = _staves(_text("F259"), tmp_path)[0]
    high = _staves(_text("F259").replace("c'1", "c''''1"), tmp_path)[0]
    assert high[1] - low[1] > 4 * SPACE_MM  # a higher note pushes the staff down


@pytest.mark.xfail(strict=True, reason="F298")
def test_f298_a_y_offset_on_a_magnified_staff_is_in_the_page_spaces(tmp_path):
    magnified = _staves(_text("F298"), tmp_path)[-1]
    plain_text = _text("F298").replace(r"\with { \magnifyStaff #7/10 } ", "")
    plain = _staves(plain_text, tmp_path)[-1]
    assert magnified[1] == pytest.approx(plain[1], abs=3.0)


def test_f300_a_y_offset_moves_the_first_line_in_even_steps(tmp_path):
    rows = [_staves(_with_offset(_text("F300"), o), tmp_path)[0][1] for o in (20, 20.5, 21, 22)]
    steps = [(b - a) / SPACE_MM for a, b in itertools.pairwise(rows)]
    assert steps == pytest.approx([0.5, 0.5, 1.0], abs=0.03)
