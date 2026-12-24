"""Frames of chords over a song, left out of its music."""

import pytest

from euterpes.core.reading.frames import without_frames
from euterpes.core.reading.page import Page, Stroke


def _line(x1, y1, x2, y2):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=0.1)


def _frame(left, strings=4):
    """A frame 6 mm high with its strings 1.5 mm apart, on five frets."""
    across = 1.5 * (strings - 1)
    return [
        *(_line(left + 1.5 * n, 20, left + 1.5 * n, 26) for n in range(strings)),
        *(_line(left, 20 + 1.5 * n, left + across, 20 + 1.5 * n) for n in range(5)),
    ]


@pytest.mark.parametrize("strings", [4, 6])
def test_frames_in_a_row_are_each_left_out(strings):
    """A ukulele's have four strings, and none of them is lost to the frame before."""
    upright = _line(40, 20, 40, 26)
    frames = [*_frame(50, strings), *_frame(70, strings), *_frame(100, strings)]
    page = Page(0, 210, 297, strokes=(upright, *frames))
    assert without_frames(page).strokes == (upright,)


def test_three_lines_are_no_frame():
    page = Page(0, 210, 297, strokes=tuple([*_frame(50, 3), *_frame(70, 3)]))
    assert without_frames(page) is page
