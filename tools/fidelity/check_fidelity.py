"""The page-fidelity tool's measurements, on pages drawn for the purpose."""

import json
from dataclasses import asdict

import cv2
import numpy as np
import pytest

from tools.fidelity import page_fidelity as fidelity

DPI = 100.0  # one pixel is 0.254 mm
SPACE = 8  # pixels: 2.03 mm, a 23-point staff
LEFT, RIGHT = 100, 700


def _page(width: int = 1000, height: int = 1400) -> np.ndarray:
    return np.full((height, width), 255, np.uint8)


def _staff(page: np.ndarray, top: int, left: int = LEFT, right: int = RIGHT) -> None:
    for line in range(5):
        y = top + line * SPACE
        page[y : y + 2, left : right + 1] = 0


def _stroke(page: np.ndarray, x: int, top: int, bottom: int, width: int = 2) -> None:
    page[top : bottom + 1, x : x + width] = 0


def _piano_system(page: np.ndarray, top: int, bars: tuple[int, ...]) -> None:
    """Two staves with bar lines from the first's top line to the second's bottom line."""
    _staff(page, top)
    _staff(page, top + 6 * SPACE)
    for x in bars:
        _stroke(page, x, top, top + 6 * SPACE + 4 * SPACE + 1)


def _two_systems() -> np.ndarray:
    page = _page()
    _piano_system(page, 200, (LEFT, 300, 500, RIGHT - 1))
    _piano_system(page, 700, (LEFT, 400, RIGHT - 1))
    return page


def test_staves_systems_and_bar_lines_are_found_in_pixels():
    measured, _ink = fidelity.measure(_two_systems(), DPI)
    assert [len(system.staves) for system in measured.systems] == [2, 2]
    first, second = measured.systems
    assert first.top == pytest.approx(200.5, abs=0.6)
    assert first.bottom == pytest.approx(200 + 10 * SPACE + 0.5, abs=0.6)
    assert first.space == pytest.approx(SPACE, abs=0.3)
    assert (first.left, first.right) == (LEFT, RIGHT)
    assert first.barlines == pytest.approx((LEFT, 300, 500, RIGHT - 1), abs=1.0)
    assert second.barlines == pytest.approx((LEFT, 400, RIGHT - 1), abs=1.0)
    assert measured.skew_degrees == pytest.approx(0.0, abs=0.01)
    assert measured.mm(DPI) == pytest.approx(25.4)


def test_a_beam_along_a_staff_line_hides_no_staff():
    page = _two_systems()
    top = 700 + 6 * SPACE  # the lower staff of the second system
    page[top + 2 * SPACE - 3 : top + 2 * SPACE + 5, 150 : RIGHT - 50] = (
        0  # a beam over its 3rd line
    )
    page[top + 3 * SPACE + 2 : top + 3 * SPACE + 7, 200 : RIGHT - 20] = 0  # one just under its 4th
    measured, _ink = fidelity.measure(page, DPI)
    assert [len(system.staves) for system in measured.systems] == [2, 2]
    lower = measured.systems[1].staves[1]
    assert lower.space == pytest.approx(SPACE, abs=0.4)
    assert lower.top == pytest.approx(top + 0.5, abs=0.6)
    assert measured.systems[1].barlines == pytest.approx((LEFT, 400, RIGHT - 1), abs=1.0)


def test_a_stem_through_the_staff_is_no_bar_line_and_lone_staves_are_their_own_systems():
    page = _page()
    _staff(page, 200)
    _stroke(page, 400, 200 - 2 * SPACE, 200 + 4 * SPACE + 2 * SPACE)  # a stem, well past the lines
    _stroke(page, 500, 200, 200 + 4 * SPACE + 1)  # a bar line
    _staff(page, 500)
    _stroke(page, 300, 500, 500 + 4 * SPACE + 1)
    measured, _ink = fidelity.measure(page, DPI)
    assert [len(system.staves) for system in measured.systems] == [1, 1]
    assert measured.systems[0].barlines == pytest.approx((500,), abs=1.0)
    assert measured.systems[1].barlines == pytest.approx((300,), abs=1.0)


def test_pages_are_compared_in_millimetres_against_the_tolerance():
    scan = _two_systems()
    made = np.full_like(scan, 255)
    made[4:, 4:] = scan[:-4, :-4]  # the same page, 4 pixels (1.016 mm) down and to the right
    one, one_ink = fidelity.measure(scan, DPI)
    two, two_ink = fidelity.measure(made, DPI)
    report = fidelity.compare(one, one_ink, two, two_ink, (3, 1))
    assert (report.scan_page, report.made_page) == (3, 1)
    assert (report.systems_scan, report.systems_made) == (2, 2)
    shift = 4 * 25.4 / DPI
    for system in report.systems:
        assert (system.top, system.bottom) == pytest.approx((shift, shift), abs=0.03)
        assert (system.left, system.right) == pytest.approx((shift, shift), abs=0.03)
        assert system.bars_scan == system.bars_made == len(system.bar_deltas)
        assert system.bar_deltas == pytest.approx([shift] * system.bars_scan, abs=0.03)
        assert 0.0 < system.overlap < 1.0
    assert report.worst() == pytest.approx(shift, abs=0.03)
    assert report.worst() > 1.0
    assert report.worst() <= 1.1
    assert report.scan_mm == report.made_mm == (254.0, 355.6)
    first = report.systems[0]
    assert first.edges_scan == pytest.approx((200 / SPACE, 400 / SPACE, 599 / SPACE), abs=0.15)
    assert first.edges_made == pytest.approx(first.edges_scan, abs=0.15)  # from each left end
    assert json.loads(json.dumps(asdict(report)))["systems"][0]["bars_scan"] == 4


def test_a_missing_system_or_bar_line_is_an_infinite_difference():
    scan = _two_systems()
    fewer = _page()
    _piano_system(fewer, 200, (LEFT, 300, RIGHT - 1))
    one, one_ink = fidelity.measure(scan, DPI)
    two, two_ink = fidelity.measure(fewer, DPI)
    report = fidelity.compare(one, one_ink, two, two_ink, (1, 1))
    assert report.worst() == fidelity.INF
    assert report.systems[0].bars_made == 3 and report.systems[0].bar_deltas == ()
    assert report.systems[0].worst() == fidelity.INF
    assert report.systems[1].top is None


def test_a_tilted_page_is_straightened_before_measuring():
    page = _two_systems()
    centre = (page.shape[1] / 2, page.shape[0] / 2)
    matrix = cv2.getRotationMatrix2D(centre, -0.5, 1.0)
    tilted = cv2.warpAffine(page, matrix, (page.shape[1], page.shape[0]), borderValue=255)
    measured, _ink = fidelity.measure(tilted, DPI)
    assert abs(measured.skew_degrees) == pytest.approx(0.5, abs=0.05)
    assert [len(system.staves) for system in measured.systems] == [2, 2]
    assert len(measured.systems[0].barlines) == 4
    assert measured.systems[0].space == pytest.approx(SPACE, abs=0.3)


def test_the_overlay_paints_the_engraved_ink_red_on_the_scan():
    scan = _two_systems()
    measured, _ink = fidelity.measure(scan, DPI)
    made_ink = np.zeros_like(scan)
    made_ink[600:620, 50:60] = 255
    picture = fidelity.overlay(scan, made_ink, measured)
    assert picture.shape == (*scan.shape, 3)
    assert tuple(picture[610, 55]) == (0, 0, 255)
    assert tuple(picture[10, 10]) == (255, 255, 255)


def test_pages_are_named_as_ranges_and_lists():
    assert fidelity.pages_arg("3-5,8") == [3, 4, 5, 8]
    assert fidelity.pages_arg("7") == [7]
    with pytest.raises(ValueError):
        fidelity.pages_arg("5-3")
    with pytest.raises(ValueError):
        fidelity.pages_arg("0")
    with pytest.raises(ValueError):
        fidelity.pages_arg("")


def test_the_ink_above_a_system_stops_at_a_blank_stretch_and_at_the_line_before():
    page = _two_systems()
    page[200 - 3 * SPACE : 200 - 3 * SPACE + 4, 300:320] = 0  # a fingering over the first
    page[200 - 5 * SPACE : 200 - 5 * SPACE + 4, 300:320] = 0  # a tempo mark over that
    page[200 - 12 * SPACE : 200 - 12 * SPACE + 4, 300:320] = 0  # words: 7 blank spaces away
    first_bottom = 200 + 10 * SPACE
    page[first_bottom + 3 * SPACE : first_bottom + 3 * SPACE + 4, 300:320] = 0  # under it
    page[700 - 2 * SPACE : 700 - 2 * SPACE + 4, 500:520] = 0  # over the second
    measured, ink = fidelity.measure(page, DPI)
    assert fidelity.ink_above(ink, measured, 0) == pytest.approx(5 * SPACE, abs=1.5)
    assert fidelity.ink_above(ink, measured, 1) == pytest.approx(2 * SPACE, abs=1.5)
    clean, clean_ink = fidelity.measure(_two_systems(), DPI)
    assert fidelity.ink_above(clean_ink, clean, 1) == 0.0
    report = fidelity.compare(measured, ink, clean, clean_ink, (1, 1))
    assert report.systems[0].above_scan == pytest.approx(5 * SPACE * 25.4 / DPI, abs=0.4)
    assert report.systems[0].above_made == 0.0
