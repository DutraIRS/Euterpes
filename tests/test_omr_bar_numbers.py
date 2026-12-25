"""Whether the lines of a scanned page begin with bar numbers, and how those are printed."""

import pytest

numpy = pytest.importorskip("numpy")
pytest.importorskip("cv2")

from euterpes.omr_bar_numbers import read_bar_numbers  # noqa: E402
from euterpes.omr_words import Staff  # noqa: E402

SPACE, LEFT, DPI = 20.0, 200, 300.0
SIZE = 1.75 * SPACE
"""LilyPond's size of a bar number, in pixels."""


def _page(lines=4):
    """A page of staves, each with a clef whose top reaches over it, and the staves."""
    page = numpy.full((200 + 300 * lines, 1600), 255, numpy.uint8)
    staves = []
    for number in range(lines):
        top = 200 + 300 * number
        for line in range(5):
            page[round(top + line * SPACE) - 1 : round(top + line * SPACE) + 1, LEFT:1500] = 0
        page[top - 28 : top + 100, LEFT + 40 : LEFT + 46] = 0
        staves.append([Staff(LEFT, top, 1500, round(top + 4 * SPACE))])
    return page, staves


def _figures(page, line, count=1, end=-0.1, start=None, over=1.0, size=SIZE, stroke=0.1, lean=0.0):
    """So many figures over a line: where they end or start from the staff's end, in spaces."""
    base = round(200 + 300 * line - over * SPACE)
    wide, each = round(stroke * size), round(0.5 * size)
    left = LEFT + (end * SPACE - count * each if start is None else start * SPACE)
    for number in range(count):
        for y in range(round(base - 0.71 * size), base):
            x = round(left + number * each + (base - y) * numpy.tan(numpy.radians(lean)))
            page[y, x : x + wide] = 0
        foot = round(left + number * each)
        page[base - wide : base, foot : foot + round(0.4 * size)] = 0


def _read(page, staves, first=True):
    return read_bar_numbers(page, staves, SPACE, DPI, first)


@pytest.mark.parametrize("counts", [(1, 1, 2), (2, 2, 2), (2, 3, 3)])
def test_numbers_before_the_staff_are_lilyponds_own(counts):
    page, staves = _page()
    for line, count in enumerate(counts, 1):
        _figures(page, line, count)
    found = _read(page, staves)
    assert (found.shown, found.side, found.bold, found.italic) == (True, "right", False, False)
    assert found.size == pytest.approx(SIZE * 72 / DPI, rel=0.05)
    assert found.over == pytest.approx(1.0, abs=0.1)


def test_numbers_over_the_clef_keep_their_style():
    page, staves = _page()
    for line in (1, 2, 3):
        _figures(page, line, 2, start=0.1, over=2.4, size=44, stroke=0.16, lean=14)
    found = _read(page, staves)
    assert (found.side, found.bold, found.italic) == ("left", True, True)
    assert found.over == pytest.approx(2.4, abs=0.1)


def test_a_page_without_any_is_not_numbered_whatever_its_clefs_reach():
    assert _read(*_page()).shown is False


def test_some_lines_may_have_none_but_not_most():
    page, staves = _page(5)
    _figures(page, 1)
    _figures(page, 3)
    assert _read(page, staves).shown
    page, staves = _page(6)
    _figures(page, 2)
    assert _read(page, staves).shown is False, "one figure is no numbering"
    _figures(page, 4)
    assert _read(page, staves) is None


def test_the_pieces_first_line_has_no_number_and_a_later_pages_has():
    page, staves = _page(1)
    _figures(page, 0)
    assert _read(page, staves) is None
    assert _read(page, staves, first=False).shown


def test_words_and_marks_over_the_clef_are_no_numbers():
    page, staves = _page()
    for line in (1, 2, 3):
        _figures(page, line, 5, start=-2.0)  # a word
    assert _read(page, staves).shown is False
    page, staves = _page()
    for line in (1, 2, 3):
        _figures(page, line, 1, end=-0.9)
        _figures(page, line, 1, start=0.0, over=2.0)  # not on one line: two signs
    assert _read(page, staves).shown is False
    page, staves = _page()
    for line in (1, 2, 3):
        _figures(page, line, 1, size=12)  # a dot or a speck
    assert _read(page, staves).shown is False
    page, staves = _page()
    for line in (1, 2, 3):
        _figures(page, line, 1, end=-2.5)
        _figures(page, line, 1, start=0.2)  # far from each other
    assert _read(page, staves).shown is False


def test_the_tip_of_a_brace_before_the_staff_is_no_number():
    page, staves = _page()
    for ((staff,),) in zip(staves, strict=True):
        page[staff.top - 10 : staff.bottom, LEFT - 26 : LEFT - 18] = 0
    assert _read(page, staves).shown is False
