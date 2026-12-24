"""A TIFF file of several pages is taken apart by the worker, a PNG picture to a page."""

from __future__ import annotations

import pytest

cv2 = pytest.importorskip("cv2")
Image = pytest.importorskip("PIL.Image")
np = pytest.importorskip("numpy")

from euterpes.omr_geometry import picture_dpi  # noqa: E402 - after the libraries it needs
from euterpes.omr_picture import grey_picture  # noqa: E402
from euterpes.picture_pages import part, with_resolution  # noqa: E402


def _book(path, pages, **how):
    pages[0].save(path, save_all=True, append_images=pages[1:], **how)
    return path


def test_a_tiff_file_is_taken_apart_a_picture_to_a_page(tmp_path):
    pages = [Image.new(mode, size) for mode, size in (("1", (50, 60)), ("CMYK", (70, 80)))]
    book = _book(tmp_path / "book.tif", pages, dpi=(200, 200))
    pictures = part(book, tmp_path / "pages")
    assert [picture.name for picture in pictures] == ["page0.png", "page1.png"]
    found = []
    for picture in pictures:
        with Image.open(picture) as opened:
            found.append((opened.format, opened.size, round(opened.info["dpi"][0])))
        assert picture_dpi(picture) == pytest.approx(200.0, abs=0.01)
    assert found == [("PNG", (50, 60), 200), ("PNG", (70, 80), 200)]


def test_each_page_keeps_what_was_drawn_on_it(tmp_path):
    first, second = np.zeros((40, 60), np.uint8), np.full((30, 50, 3), 255, np.uint8)
    first[10:20, 5:55] = 255
    second[5:25, 20:30] = (255, 0, 0)  # red
    book = _book(tmp_path / "book.tiff", [Image.fromarray(first), Image.fromarray(second)])
    one, two = (cv2.imread(str(picture), cv2.IMREAD_UNCHANGED) for picture in part(book, tmp_path))
    assert (one == first).all()
    assert (two[:, :, ::-1] == second).all(), "OpenCV keeps blue first"


def test_a_page_of_sixteen_bits_keeps_its_greys(tmp_path):
    book = tmp_path / "book.tif"
    Image.fromarray(np.full((40, 40), 0x8000, np.uint16)).save(book)
    assert 126 <= grey_picture(part(book, tmp_path / "pages")[0]).mean() <= 129


def test_a_file_named_in_other_letters_is_read(tmp_path):
    book = _book(
        tmp_path / "Partição 樂譜.tif", [Image.new("L", (20, 30)), Image.new("L", (20, 30))]
    )
    assert len(part(book, tmp_path / "pages")) == 2


def test_a_page_that_says_no_resolution_gets_none(tmp_path):
    book = tmp_path / "book.tif"
    Image.new("L", (20, 30)).save(book)
    [picture] = part(book, tmp_path / "pages")
    assert b"pHYs" not in picture.read_bytes() and picture_dpi(picture) is None


@pytest.mark.parametrize("words", [b"", b"words", b"II*\x00" + bytes(40)])
def test_a_file_that_is_no_picture_has_no_pages(tmp_path, words):
    book = tmp_path / "book.tif"
    book.write_bytes(words)
    assert part(book, tmp_path / "pages") == []


def test_a_file_cut_off_gives_the_pages_that_are_whole(tmp_path):
    rng = np.random.default_rng(7)
    pages = [Image.fromarray(rng.integers(0, 256, (80, 90), dtype=np.uint8)) for _ in range(3)]
    book = _book(tmp_path / "book.tif", pages)  # as Pillow writes it: each page, then its directory
    whole = book.read_bytes()
    book.write_bytes(whole[: len(whole) * 55 // 100])
    pictures = part(book, tmp_path / "pages")
    assert [picture.name for picture in pictures] == ["page0.png"]
    assert (cv2.imread(str(pictures[0]), cv2.IMREAD_UNCHANGED) == np.array(pages[0])).all()


@pytest.mark.parametrize(
    ("kind", "white"),
    [(np.float32, 1.0), (np.float32, 255.0), (np.int32, 255), (np.int32, 2**31 - 1)],
    ids=["shares", "floats", "whole numbers", "the largest whole numbers"],
)
def test_a_page_of_other_numbers_keeps_black_and_white(tmp_path, kind, white):
    page = np.full((30, 40), white, kind)
    page[10:20, 5:35] = 0
    book = tmp_path / "book.tif"
    Image.fromarray(page).save(book)
    [picture] = part(book, tmp_path / "pages")
    read = cv2.imread(str(picture), cv2.IMREAD_UNCHANGED)
    assert read.dtype == np.uint8 and read.shape == (30, 40)
    assert (read[10:20, 5:35] == 0).all() and read[0, 0] == 255 and read[-1, -1] == 255


def test_numbers_that_are_none_do_not_break_a_page():
    from euterpes.picture_pages import _for_png

    page = np.array([[np.nan, np.inf, -np.inf, 0.5, 1.0, -2.0]], np.float32)
    assert _for_png(page).tolist() == [[0, 0, 0, 128, 255, 0]]
    assert _for_png(np.zeros((2, 3), np.float32)).tolist() == [[0, 0, 0], [0, 0, 0]]
    seen_through = _for_png(
        np.dstack([np.full((2, 2), 9, np.uint8), np.full((2, 2), 200, np.uint8)])
    )
    assert seen_through.shape == (2, 2, 4) and seen_through[0, 0].tolist() == [9, 9, 9, 200]


def test_the_resolution_is_written_once_and_the_picture_stays(tmp_path):
    coded, png = cv2.imencode(".png", np.arange(256, dtype=np.uint8).reshape(16, 16))
    assert coded
    plain = png.tobytes()
    told = with_resolution(plain, 300.0)
    assert told.count(b"pHYs") == 1 and len(told) == len(plain) + 21
    picture = tmp_path / "told.png"
    picture.write_bytes(told)
    assert picture_dpi(picture) == pytest.approx(300.0, abs=0.01)
    assert (cv2.imread(str(picture), cv2.IMREAD_UNCHANGED) == np.arange(256).reshape(16, 16)).all()
    for nothing in (None, 0.0, -5.0, float("inf"), float("nan"), 1e12):
        assert with_resolution(plain, nothing) == plain


def test_the_worker_takes_a_file_apart_when_asked_to(tmp_path):
    from euterpes.omr_worker import NOTHING_READ, PAGES_SWITCH, main

    book = _book(tmp_path / "book.tif", [Image.new("L", (20, 30)), Image.new("L", (20, 30))])
    assert main([PAGES_SWITCH, str(book), str(tmp_path / "pages")]) == 0
    assert sorted(each.name for each in (tmp_path / "pages").iterdir()) == [
        "page0.png",
        "page1.png",
    ]
    book.write_bytes(b"words")
    assert main([PAGES_SWITCH, str(book), str(tmp_path / "none")]) == NOTHING_READ
