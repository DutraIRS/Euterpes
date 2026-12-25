"""A staff smaller than the others of its page is kept; five stray lines are not."""

from __future__ import annotations

from types import SimpleNamespace

from euterpes.omr_small import with_small_staves


def _line(row: float) -> SimpleNamespace:
    """A staff line as homr has it: pieces, the first of which says its height at any place."""
    return SimpleNamespace(
        staff_fragments=[SimpleNamespace(get_center_extrapolated=lambda _x: row)]
    )


def _anchor(x: float, top: int, space: float) -> SimpleNamespace:
    return SimpleNamespace(
        symbol=SimpleNamespace(center=(x, top + 2 * space)),
        average_unit_size=space,
        staff_lines=[_line(top + k * space) for k in range(5)],
    )


def _usual(anchors):
    """homr's rule, its measure of the spread left out."""
    return [each for each in anchors if abs(each.average_unit_size - 20) < 4]


PAGE = [_anchor(x, top, 20) for top in range(100, 1100, 200) for x in (60, 400, 800, 1200)]


def test_a_small_staff_seen_at_its_clef_and_bar_lines_is_kept_in_its_place():
    small = [_anchor(x, 1100 + x // 200, 14) for x in (60, 400, 800)]  # the scan is tilted
    page = [*PAGE[:8], *small, *PAGE[8:]]
    assert with_small_staves(_usual)(page) == page


def test_five_lines_seen_in_one_place_are_dropped_as_homr_drops_them():
    """As the beams of a run in hemidemisemiquavers are, looked at a little left and right."""
    beams = [_anchor(400 + shift, 520, 10) for shift in (-10, 0, 10, 30)]
    assert with_small_staves(_usual)([*PAGE, *beams]) == PAGE


def test_five_lines_at_other_heights_or_of_other_sizes_are_no_staff():
    stray = [_anchor(x, top, 12) for x, top in ((60, 200), (400, 600), (800, 1000))]
    uneven = [_anchor(x, 1300, space) for x, space in ((60, 8), (400, 11), (800, 14))]
    assert with_small_staves(_usual)([*PAGE, *stray, *uneven]) == PAGE


def test_a_page_with_nothing_unusual_is_as_homr_has_it():
    assert with_small_staves(_usual)(PAGE) == PAGE
    assert with_small_staves(_usual)([]) == []
