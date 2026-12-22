"""A page's picture opened: any path, a turned photo, clear paper."""

import os

import pytest

from euterpes.omr_picture import grey_picture, ink_of, picture_of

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
