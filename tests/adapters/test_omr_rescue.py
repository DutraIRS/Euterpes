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
    assert [path.stem for path in drawn] == ["rescue17", "rescue21"]
    grey, width, height = omr_rescue.grey_of(drawn[0].read_bytes())
    assert (width, height) == (round(WIDTH * 17 / SPACING), round(HEIGHT * 17 / SPACING))
    assert set(grey) <= {0, 255}
    # the lines are three pixels thick now: from one's last row to the next's first is less
    assert 14 <= omr_rescue.interline_of(grey, width, height) <= 17


def test_a_picture_already_as_big_as_the_drawings_is_not_drawn_smaller(tmp_path):
    page = tmp_path / "wide.png"
    page.write_bytes(wide_picture())
    assert [path.stem for path in omr_rescue.rescues(page, tmp_path / "rescued")] == ["rescue21"]


def test_only_a_picture_with_lines_too_close_together_is_small(tmp_path):
    small, wide, broken = tmp_path / "cut.png", tmp_path / "wide.png", tmp_path / "x.png"
    small.write_bytes(staff_picture())
    wide.write_bytes(wide_picture())
    broken.write_bytes(b"not a picture")
    assert omr_rescue.is_small(small)
    assert not omr_rescue.is_small(wide)
    assert not omr_rescue.is_small(broken), "what cannot be measured is read as it is"


def test_a_transparent_picture_is_ink_on_white_paper(tmp_path):
    gui = pytest.importorskip("PySide6.QtGui")
    QColor, QImage = gui.QColor, gui.QImage

    image = QImage(4, 2, QImage.Format.Format_ARGB32)
    image.fill(QColor(0, 0, 0, 0))
    image.setPixelColor(1, 1, QColor(0, 0, 0, 255))
    image.save(str(tmp_path / "clear.png"))
    grey, width, height = omr_rescue.picture_of(tmp_path / "clear.png")
    assert (width, height) == (4, 2)
    assert grey[1 * 4 + 1] == 0
    assert grey[0] == 255


def test_a_file_that_is_not_a_readable_picture_is_refused(tmp_path):
    page = tmp_path / "cut.png"
    page.write_bytes(b"not a picture")
    with pytest.raises(ValueError):
        omr_rescue.rescues(page, tmp_path / "rescued")


def test_what_the_picture_is_drawn_at_matches_what_was_read():
    grey, width, height = omr_rescue.grey_of(staff_picture())
    again = omr_rescue.lanczos(grey, width, height, width * 2, height * 2)
    lines = [y for y in range(height * 2) if again[y * width * 2] < omr_rescue.INK_BELOW]
    starts = [y for i, y in enumerate(lines) if i == 0 or y - lines[i - 1] > 1]
    steps = [b - a for a, b in itertools.pairwise(starts)]
    assert steps == [SPACING * 2] * 4
