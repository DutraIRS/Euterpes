"""A PDF drawn a picture to a page, for homr to read."""

import struct

from euterpes.adapters.omr_pages import draw_pages, png


def test_the_picture_of_a_page_is_a_png_of_the_right_size():
    data = png(bytes(range(256)) * 2, 16, 32)
    assert data[1:4] == b"PNG"
    width, height, depth, kind = struct.unpack(">IIBB", data[16:26])
    assert (width, height, depth, kind) == (16, 32, 8, 0)
    assert b"pHYs" not in data


def test_the_picture_of_a_page_says_its_resolution(tmp_path):
    from PIL import Image

    from euterpes.omr_geometry import picture_dpi

    picture = tmp_path / "page.png"
    picture.write_bytes(png(bytes(range(256)) * 2, 16, 32, dpi=300.0))
    with Image.open(picture) as opened:
        assert tuple(round(each) for each in opened.info["dpi"]) == (300, 300)
    assert picture_dpi(picture) == 300.0 or abs(picture_dpi(picture) - 300.0) < 0.01
    picture.write_bytes(png(bytes(range(256)) * 2, 16, 32))
    assert picture_dpi(picture) is None


def test_a_pdf_is_drawn_a_picture_to_a_page(tmp_path):
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument.new()
    document.new_page(200, 100)
    document.new_page(200, 100)
    pdf = tmp_path / "two.pdf"
    document.save(str(pdf))
    pictures = draw_pages(pdf, tmp_path / "pages", dpi=72.0)
    assert sorted(pictures) == [0, 1] and all(path.is_file() for path in pictures.values())
