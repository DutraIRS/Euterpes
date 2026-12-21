"""Tests of the scan damage tool. Run: ``python -m pytest tools/accuracy/check_scan_damage.py``."""

import numpy
import pypdfium2
import pytest

from tools.accuracy import scan_damage


def _page():
    page = numpy.full((400, 300), 255, numpy.uint8)
    for row in (100, 110, 120, 130, 140):
        page[row : row + 2, 20:280] = 0
    return page


def test_a_clean_page_is_unchanged():
    page = _page()
    made = scan_damage.damaged(page, "clean", 300, numpy.random.default_rng(1))
    assert numpy.array_equal(made, page) and made is not page


def test_damage_is_the_same_for_the_same_seed():
    page = _page()
    first = scan_damage.damaged(page, "heavy", 300, numpy.random.default_rng(5))
    again = scan_damage.damaged(page, "heavy", 300, numpy.random.default_rng(5))
    other = scan_damage.damaged(page, "heavy", 300, numpy.random.default_rng(6))
    assert numpy.array_equal(first, again) and not numpy.array_equal(first, other)


@pytest.mark.parametrize("level", ["light", "heavy"])
def test_damage_keeps_the_size_and_the_type(level):
    page = _page()
    made = scan_damage.damaged(page, level, 300, numpy.random.default_rng(1))
    assert made.shape == page.shape and made.dtype == numpy.uint8


def test_heavy_damage_leaves_only_black_and_white():
    made = scan_damage.damaged(_page(), "heavy", 300, numpy.random.default_rng(1))
    assert set(numpy.unique(made).tolist()) <= {0, 255}


def test_light_damage_keeps_the_lines_readable():
    made = scan_damage.damaged(_page(), "light", 300, numpy.random.default_rng(1))
    assert made[100:142, 60:240].mean() < 215
    assert made[200:300].mean() > 235


def test_an_unknown_level_is_refused():
    with pytest.raises(ValueError):
        scan_damage.damaged(_page(), "awful", 300, numpy.random.default_rng(1))


def test_a_picture_pdf_holds_pictures_only_at_their_size(tmp_path):
    path = tmp_path / "two.pdf"
    scan_damage.write_picture_pdf([_page(), _page()], 150, path)
    document = pypdfium2.PdfDocument(str(path))
    try:
        assert len(document) == 2
        for page in document:
            width, height = page.get_size()
            assert abs(width - 300 * 72 / 150) < 0.01 and abs(height - 400 * 72 / 150) < 0.01
            assert page.get_textpage().count_chars() == 0
    finally:
        document.close()
    back = scan_damage.page_pictures(path, 150)[0]
    assert back.shape == (400, 300)
    assert numpy.abs(back.astype(int) - _page().astype(int)).mean() < 3


def _source(tmp_path):
    folder = tmp_path / "source" / "p"
    folder.mkdir(parents=True)
    (folder / "p.ly").write_text('\\version "2.24.0" { c\' }\n', encoding="utf-8")
    scan_damage.write_picture_pdf([_page()], 150, folder / "p.pdf")
    return tmp_path / "source", folder


def test_a_piece_is_written_with_its_truth(tmp_path):
    _source_root, folder = _source(tmp_path)
    out = tmp_path / "out"
    pages, size = scan_damage.damage_piece(folder, out, 150, "light", 1)
    assert pages == 1 and size > 0
    assert (out / "p" / "p.pdf").is_file()
    assert (out / "p" / "p.ly").read_bytes() == (folder / "p.ly").read_bytes()


def test_an_unknown_piece_is_an_error(tmp_path, capsys):
    source, _folder = _source(tmp_path)
    assert scan_damage.main(source, tmp_path / "out", 150, "clean", ["nope"], 1) == 1
    assert "nope" in capsys.readouterr().err
