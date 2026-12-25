"""Where the five lines of a staff stand, measured in the page's ink."""

import numpy
import pytest

from euterpes import omr_lines
from euterpes.omr_lines import lines_of, nearest_height, with_thin_lines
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


def _spread(thick: int, slope: float = 0.0):
    """The same page as a coarse scan has it: every line ``thick`` pixels thick."""
    page = _page(slope=slope)
    out = page.copy()
    for down in range(thick - 1):
        out[down + 1 :] |= page[: -down - 1]
    return out


def test_lines_whose_ink_has_spread_are_made_as_thin_as_they_are_printed():
    """A beam, a stem and what else stands on them stay as they are."""
    ink = _spread(5, slope=0.01)
    ink[246:258, 300:400] = True  # a beam that lies on the fourth line
    ink[190:300, 500:503] = True  # a bar line
    thin = with_thin_lines(ink, lines_of(ink, [Staff(50, 190, 950, 300)], SPACE))
    assert {int(run) for run in thin[:, 600:900].sum(axis=0)} == {15}  # five lines, three each
    assert thin[246:258, 300:400].all()
    assert thin[190:300, 500:503].all()
    assert not (thin & ~ink).any()


def test_a_line_that_wavers_is_made_thin_there_too():
    ink = _spread(5)
    for left, off in ((600, -3), (610, 3)):
        ink[190:300, left : left + 10] = numpy.roll(ink[190:300, left : left + 10], off, axis=0)
    thin = with_thin_lines(ink, lines_of(ink, [Staff(50, 190, 950, 300)], SPACE))
    assert {int(run) for run in thin[:, 600:620].sum(axis=0)} == {15}


def test_lines_as_thin_as_they_are_printed_stay_as_they_are():
    ink = _page()
    ink[195:202, 300:320] = True  # a head's edge, or a flag, on the first line
    assert (with_thin_lines(ink, lines_of(ink, [Staff(50, 190, 950, 291)], SPACE)) == ink).all()


def test_a_line_at_the_edge_of_the_page_stays_as_it_is():
    ink = _spread(5)[196:]
    thin = with_thin_lines(ink, lines_of(ink, [Staff(50, 0, 950, 95)], SPACE))
    assert (thin[:12] == ink[:12]).all()
    assert thin[12:, 600].sum() == 12  # the other four, three each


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


def test_a_staff_is_measured_once_until_its_ink_changes(monkeypatch):
    """Each reader of a page asks for the lines of its staves: they are looked for once."""
    searched = []
    search = omr_lines._in_slices
    monkeypatch.setattr(omr_lines, "_kept", {})
    monkeypatch.setattr(
        omr_lines, "_in_slices", lambda *asked: searched.append(1) or search(*asked)
    )
    page, moved = _page(), _page(top=206)
    staff = Staff(100, 195, 900, 290)
    first = lines_of(page, [staff], SPACE)
    assert lines_of(page.copy(), [staff], SPACE) == first
    assert len(searched) == 1
    assert lines_of(moved, [staff], SPACE)[0].tops[0] == pytest.approx(first[0].tops[0] + 6, abs=1)
    assert len(searched) == 2


def test_only_so_many_staves_are_kept(monkeypatch):
    monkeypatch.setattr(omr_lines, "_kept", {})
    monkeypatch.setattr(omr_lines, "KEPT", 2)
    page = _page()
    for left in range(100, 140, 10):
        lines_of(page, [Staff(left, 195, 900, 290)], SPACE)
    assert len(omr_lines._kept) == 2
