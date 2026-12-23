"""Where the five lines of a staff stand, measured in the page's ink."""

import numpy
import pytest

from euterpes.omr_lines import lines_of, nearest_height
from euterpes.omr_words import Staff

SPACE = 20


def _page(top: int = 200, space: int = SPACE, slope: float = 0.0):
    """A page with one staff, its lines two pixels thick from 50 to 950."""
    ink = numpy.zeros((500, 1000), bool)
    for x in range(50, 950):
        for line in range(5):
            y = top + line * space + round(slope * (x - 50))
            ink[y : y + 2, x] = True
    return ink


def test_the_lines_are_where_the_ink_is_however_tall_the_box():
    (lines,) = lines_of(_page(), [Staff(50, 190, 950, 291)], SPACE)
    assert lines.space == pytest.approx(SPACE, abs=0.2)
    assert lines.height(500, 0) == pytest.approx(240.5, abs=0.6)  # the middle line
    assert lines.height(500, 6) == pytest.approx(300.5, abs=1)  # a ledger line under the staff
    assert lines.down(500, 200.5) == pytest.approx(-4, abs=0.1)
    assert lines.down(500, 170.5) == pytest.approx(-7, abs=0.15)


def test_a_beam_level_with_the_staff_is_not_its_top_line():
    ink = _page()
    ink[176:186, 300:620] = True  # a space over the staff, for five slices
    (lines,) = lines_of(ink, [Staff(50, 195, 950, 286)], SPACE)
    assert [lines.height(x, -4) for x in (200, 460, 800)] == pytest.approx([200.5] * 3, abs=0.6)


def test_the_lines_are_followed_down_a_page_scanned_askew():
    (lines,) = lines_of(_page(slope=0.02), [Staff(50, 195, 950, 305)], SPACE)
    assert lines.height(100, -4) == pytest.approx(201.5, abs=1)
    assert lines.height(900, -4) == pytest.approx(217.5, abs=1)


def test_a_small_staff_has_its_own_space():
    (lines,) = lines_of(_page(space=13), [Staff(50, 198, 950, 256)], SPACE)
    assert lines.space == pytest.approx(13, abs=0.2)


def test_where_no_lines_are_seen_they_are_those_of_the_box():
    blank = numpy.zeros((500, 1000), bool)
    (lines,) = lines_of(blank, [Staff(50, 195, 950, 285)], SPACE)
    assert lines.height(500, 0) == 240
    assert lines.space == SPACE  # and not the box's, which is a little too tall


def test_the_staff_a_step_is_nearest_on_is_the_one_whose_own_is():
    staves = lines_of(
        numpy.zeros((500, 1000), bool), [Staff(50, 100, 950, 180), Staff(50, 340, 950, 420)], SPACE
    )
    assert nearest_height(staves, (300, 250), 10) == (240, 0)  # low under the upper staff
    assert nearest_height(staves, (300, 310), -6) == (320, 1)
    assert nearest_height(staves, (980, 310), -6)[0] == float("inf")  # beside both
