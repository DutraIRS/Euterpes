"""A page's picture opened: any path, a turned photo, clear paper."""

import os
import tracemalloc

import pytest

from euterpes.omr_picture import closed, grey_picture, ink_of, opened, picture_of

cv2 = pytest.importorskip("cv2")
numpy = pytest.importorskip("numpy")
Image = pytest.importorskip("PIL.Image")


def _saved(path, picture, **how):
    Image.fromarray(picture).save(path, **how)
    return path


def test_a_picture_in_a_folder_with_letters_of_any_alphabet_is_opened(tmp_path):
    folder = tmp_path / "José Иван 楽譜"
    folder.mkdir()
    page = _saved(folder / "página.png", numpy.full((3, 5, 3), (10, 20, 30), "uint8"))
    assert picture_of(page).tolist() == [[[30, 20, 10]] * 5] * 3, "OpenCV's order"
    assert grey_picture(page).shape == (3, 5)


def test_a_photo_is_turned_as_its_camera_says(tmp_path):
    turned = Image.Exif()
    turned[274] = 6  # held upright: the top of the page is at the right of what was seen
    page = _saved(tmp_path / "photo.jpg", numpy.full((30, 40, 3), 255, "uint8"), exif=turned)
    assert picture_of(page).shape == (40, 30, 3) and grey_picture(page).shape == (40, 30)


@pytest.mark.parametrize("kind", ["uint8", "uint16"])
def test_clear_paper_is_white_and_its_ink_black(tmp_path, kind):
    page = numpy.zeros((4, 4, 4), kind)
    page[1, :, 3] = numpy.iinfo(kind).max  # one line of ink; all the rest is clear, and black too
    path = tmp_path / "clear.png"
    path.write_bytes(cv2.imencode(".png", page)[1].tobytes())
    assert grey_picture(path)[:, 0].tolist() == [255, 0, 255, 255]
    assert picture_of(path)[:, 0].tolist() == [[255] * 3, [0] * 3, [255] * 3, [255] * 3]
    assert (ink_of(grey_picture(path))[:, 0] > 0).tolist() == [False, True, False, False]


def test_a_long_score_on_clear_paper_takes_little_more_room_than_its_picture(tmp_path):
    """A score saved as one long picture: worked out all at once it took thirty times the room."""
    page = numpy.zeros((20_000, 200, 4), "uint8")
    page[5_000:15_000, :, 3] = 128
    path = tmp_path / "long.png"
    path.write_bytes(cv2.imencode(".png", page)[1].tobytes())
    tracemalloc.start()
    try:
        opened_ = picture_of(path)
        _now, most = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert most < 3 * page.nbytes
    assert numpy.unique(opened_[:5_000]).tolist() == [255]
    assert numpy.unique(opened_[5_000:15_000]).tolist() == [127]


def test_what_is_no_picture_is_none_and_its_grey_says_so(tmp_path):
    path = tmp_path / "page.png"
    path.write_bytes(b"words")
    assert picture_of(path) is None
    with pytest.raises(ValueError, match=r"page\.png is no picture"):
        grey_picture(path)


def test_a_file_is_opened_once_until_it_is_changed(tmp_path):
    path = _saved(tmp_path / "page.png", numpy.zeros((2, 2), "uint8"))
    first = grey_picture(path)
    assert grey_picture(path) is first and not first.flags.writeable
    _saved(path, numpy.full((2, 2), 200, "uint8"))
    os.utime(path, (1, 1))
    assert grey_picture(path).tolist() == [[200, 200]] * 2


@pytest.mark.parametrize("size", [(1, 4), (4, 1), (4, 4), (5, 5), (3, 1), (6, 5)])
def test_what_is_opened_or_closed_stays_where_it_was(size):
    """OpenCV's own moves it by a pixel down or to the right where a side is even."""
    shape = numpy.ones(size, numpy.uint8)
    ink = numpy.zeros((40, 40), numpy.uint8)
    ink[10:18, 12:21] = 255
    assert (opened(ink, shape) == ink).all()
    assert (closed(ink, shape) == ink).all()
    cut = ink.copy()
    cut[13:15, :] = 0
    assert (closed(cut, numpy.ones((4, 1), numpy.uint8)) == ink).all()
    ink[30, 5] = 255
    assert opened(ink, numpy.ones((2, 2), numpy.uint8))[30, 5] == 0


def test_a_shape_that_is_not_the_same_turned_round_opens_what_it_fits_into():
    corner = numpy.array([[1, 1, 1], [1, 0, 0], [1, 0, 0]], numpy.uint8)
    ink = numpy.zeros((12, 12), numpy.uint8)
    ink[4:7, 5:8] = 255 * corner
    assert (opened(ink, corner) == ink).all()


def test_a_page_written_again_within_a_tick_of_the_clock_is_read_again(tmp_path):
    page = _saved(tmp_path / "page.png", numpy.full((4, 4), 255, "uint8"))
    assert grey_picture(page).shape == (4, 4)
    before = page.stat()
    _saved(page, numpy.zeros((40, 40), "uint8"))
    os.utime(page, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert page.stat().st_size != before.st_size
    assert grey_picture(page).shape == (40, 40)
