"""A PDF read a page at a time: its pages drawn as pictures, and the readings joined."""

import struct
import zipfile
from xml.etree import ElementTree

from euterpes.adapters.omr_pages import draw_pages, join_pages, png, score_of


def _page(measures: int, parts: int = 1) -> str:
    body = "".join(
        f'<part id="P{p}">'
        + "".join(
            f'<measure number="{m}"><note><rest/></note></measure>'
            for m in range(1, measures + 1)
        )
        + "</part>"
        for p in range(1, parts + 1)
    )
    return f'<?xml version="1.0"?><score-partwise version="4.0">{body}</score-partwise>'


def test_pages_are_joined_in_order_with_their_measures_numbered_on(tmp_path):
    first, second = tmp_path / "a.musicxml", tmp_path / "b.musicxml"
    first.write_text(_page(2), encoding="utf-8")
    second.write_text(_page(3), encoding="utf-8")
    joined = score_of(join_pages([first, second], tmp_path / "out" / "all.musicxml"))
    numbers = [m.get("number") for m in joined.find("part").findall("measure")]
    assert numbers == ["1", "2", "3", "4", "5"]


def test_a_page_with_another_number_of_parts_is_left_out(tmp_path):
    first, title = tmp_path / "a.musicxml", tmp_path / "b.musicxml"
    first.write_text(_page(2, parts=2), encoding="utf-8")
    title.write_text(_page(4, parts=1), encoding="utf-8")
    joined = score_of(join_pages([first, title], tmp_path / "all.musicxml"))
    assert [len(part.findall("measure")) for part in joined.findall("part")] == [2, 2]


def test_a_compressed_file_is_read_like_a_plain_one(tmp_path):
    packed = tmp_path / "page.mxl"
    with zipfile.ZipFile(packed, "w") as archive:
        archive.writestr(
            "META-INF/container.xml",
            '<container><rootfiles><rootfile full-path="score.xml"/></rootfiles></container>',
        )
        archive.writestr("score.xml", _page(2))
    assert len(score_of(packed).find("part").findall("measure")) == 2


def test_the_picture_of_a_page_is_a_png_of_the_right_size():
    data = png(bytes(range(256)) * 2, 16, 32)
    assert data[1:4] == b"PNG"
    width, height, depth, kind = struct.unpack(">IIBB", data[16:26])
    assert (width, height, depth, kind) == (16, 32, 8, 0)


def test_a_pdf_is_drawn_a_picture_to_a_page(tmp_path):
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument.new()
    document.new_page(200, 100)
    document.new_page(200, 100)
    pdf = tmp_path / "two.pdf"
    document.save(str(pdf))
    pictures = draw_pages(pdf, tmp_path / "pages", dpi=72.0)
    assert sorted(pictures) == [0, 1] and all(path.is_file() for path in pictures.values())
    assert list(draw_pages(pdf, tmp_path / "one", dpi=72.0, only=1)) == [1]


def test_xml_is_still_xml_after_joining(tmp_path):
    first = tmp_path / "a.musicxml"
    first.write_text(_page(1), encoding="utf-8")
    out = join_pages([first], tmp_path / "all.musicxml")
    assert ElementTree.parse(out).getroot().tag == "score-partwise"
