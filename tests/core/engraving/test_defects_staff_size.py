"""The recorded staff-size faults (E0-5): one test for each, marked while the fault holds.

Each fixture is ``tests/fixtures/defects/F###.ly``; ``status-staff-size.json`` says what was seen
and what LilyPond draws. A test marked ``xfail(strict=True)`` fails today; when the fault is
fixed it starts to pass and the file complains until the mark is removed.
"""

from __future__ import annotations

from itertools import pairwise
from pathlib import Path

import pypdfium2 as pdfium
import pytest

from euterpes import cli

DEFECTS = Path(__file__).resolve().parents[2] / "fixtures" / "defects"
POINT_MM = 25.4 / 72


def _exported(source: Path, folder: Path) -> pdfium.PdfPage:
    """Page 0 of the PDF Euterpes writes for a file."""
    target = folder / f"{source.stem}.pdf"
    assert cli.export(source, target, False, copy=False) == 0
    return pdfium.PdfDocument(str(target))[0]


def _staff_lines(page: pdfium.PdfPage) -> list[tuple[float, float, float]]:
    """Each long level stroke of the page as (y, left, right) in millimetres, top of page first."""
    found = []
    for item in page.get_objects():
        left, bottom, right, top = item.get_bounds()
        if item.type == 2 and right - left > 20 and top - bottom < 3:
            found.append((-(bottom + top) / 2 * POINT_MM, left * POINT_MM, right * POINT_MM))
    return sorted(found)


def _spaces(page: pdfium.PdfPage) -> list[float]:
    """The distances between neighbouring staff lines of each staff, in millimetres."""
    lines = _staff_lines(page)
    steps = [two[0] - one[0] for one, two in pairwise(lines)]
    return [step for step in steps if step < 3.0]


def test_f006_a_global_staff_size_sets_the_staff_space_in_proportion(tmp_path):
    smaller = _spaces(_exported(DEFECTS / "F006.ly", tmp_path))
    plain = tmp_path / "plain.ly"
    text = (DEFECTS / "F006.ly").read_text(encoding="utf-8")
    plain.write_text(text.replace("21.9", "20"), encoding="utf-8")
    default = _spaces(_exported(plain, tmp_path))
    assert smaller[0] / default[0] == pytest.approx(21.9 / 20, rel=0.01)


@pytest.mark.xfail(strict=True, reason="F212")
def test_f212_magnify_staff_on_one_staff_of_two_shrinks_that_staff_alone(tmp_path):
    spaces = _spaces(_exported(DEFECTS / "F212.ly", tmp_path))
    assert min(spaces) / max(spaces) == pytest.approx(0.8, rel=0.02)


def _indent_and_word(source: Path, folder: Path) -> tuple[float, float]:
    """Where the staff begins and where the word "avant" begins, in millimetres."""
    page = _exported(source, folder)
    text = page.get_textpage()
    found = text.search("avant").get_next()
    assert found is not None
    left = text.get_charbox(found[0])[0] * POINT_MM
    return _staff_lines(page)[0][1], left


def test_f210_magnify_staff_does_not_shrink_the_indent_or_the_words_around_the_score(tmp_path):
    magnified = _indent_and_word(DEFECTS / "F210.ly", tmp_path)
    plain = tmp_path / "plain.ly"
    text = (DEFECTS / "F210.ly").read_text(encoding="utf-8")
    plain.write_text(text.replace(r"\with { \magnifyStaff #1/2 }", ""), encoding="utf-8")
    assert _indent_and_word(plain, tmp_path) == pytest.approx(magnified, abs=1.0)


@pytest.mark.xfail(strict=True, reason="F258")
def test_f258_a_short_last_line_on_a_magnified_staff_is_spread_when_ragged_last_is_off(tmp_path):
    lines = _staff_lines(_exported(DEFECTS / "F258.ly", tmp_path))
    rights = {round(y): right for y, _left, right in lines}
    first, last = rights[min(rights)], rights[max(rights)]
    assert last == pytest.approx(first, abs=1.0)
