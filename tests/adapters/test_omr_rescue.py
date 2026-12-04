"""The rescue of a picture Audiveris could not read: drawn again bigger and binarised."""

import itertools

import pytest

from euterpes.adapters import omr_rescue
from euterpes.adapters.omr_pages import png

WIDTH, HEIGHT, SPACING = 64, 40, 7


def staff_picture() -> bytes:
    """A small cut-out: five grey staff lines, seven pixels apart."""
    grey = bytearray(WIDTH * HEIGHT)
    for row in range(HEIGHT):
        for x in range(WIDTH):
            grey[row * WIDTH + x] = 255
    for y in range(5):
        line = 10 + y * SPACING
        for x in range(WIDTH):
            grey[line * WIDTH + x] = 150
    return png(bytes(grey), WIDTH, HEIGHT)


def wide_picture() -> bytes:
    """Three grey staff lines, eighteen pixels apart."""
    height = 60
    grey = bytearray(WIDTH * height)
    for row in range(height):
        for x in range(WIDTH):
            grey[row * WIDTH + x] = 255
    for y in range(3):
        line = 10 + y * 18
        for x in range(WIDTH):
            grey[line * WIDTH + x] = 120
    return png(bytes(grey), WIDTH, height)


def test_the_lines_stand_seven_pixels_apart():
    grey, width, height = omr_rescue.grey_of(staff_picture())
    assert (width, height) == (WIDTH, HEIGHT)
    assert omr_rescue.interline_of(grey, width, height) == SPACING


def test_the_picture_is_drawn_again_bigger_and_as_pure_ink(tmp_path):
    page = tmp_path / "cut.png"
    page.write_bytes(staff_picture())
    drawn = omr_rescue.rescues(page, tmp_path / "rescued")
    assert [path.stem for path in drawn] == ["rescue5", "rescue6"]
    grey, width, height = omr_rescue.grey_of(drawn[0].read_bytes())
    assert (width, height) == (WIDTH * 5, HEIGHT * 5)
    assert set(grey) <= {0, 255}


def test_a_picture_of_a_size_already_read_is_drawn_to_a_wider_spacing(tmp_path):
    page = tmp_path / "wide.png"
    page.write_bytes(wide_picture())
    assert [path.stem for path in omr_rescue.rescues(page, tmp_path / "rescued")] == [
        "rescue2",
        "rescue3",
    ]


def test_a_file_that_is_not_a_readable_picture_is_refused(tmp_path):
    page = tmp_path / "cut.png"
    page.write_bytes(b"not a picture")
    with pytest.raises(ValueError):
        omr_rescue.rescues(page, tmp_path / "rescued")


def test_what_the_picture_is_drawn_at_matches_what_was_read():
    grey, width, height = omr_rescue.grey_of(staff_picture())
    again = omr_rescue.resampled(grey, width, height, 2)
    lines = [y for y in range(height * 2) if again[y * width * 2] < omr_rescue.INK_BELOW]
    starts = [y for i, y in enumerate(lines) if i == 0 or y - lines[i - 1] > 1]
    steps = [b - a for a, b in itertools.pairwise(starts)]
    assert steps == [SPACING * 2] * 4
