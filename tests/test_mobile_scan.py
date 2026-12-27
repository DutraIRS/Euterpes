"""The phone reads a page's music with homr in its own process, as the desktop's worker does."""

import json
from pathlib import Path

import pytest

from euterpes import mobile, mobile_scan, omr_worker
from euterpes.core.exporters.musicxml import write_musicxml
from euterpes.core.lilypond import parse
from tests.builders import minuet


@pytest.fixture
def models(tmp_path):
    folder = tmp_path / "homr"
    folder.mkdir()
    for pattern in omr_worker.MODEL_PATTERNS:
        name = pattern.replace("*", "1")
        (folder / name).write_bytes(b"model")
    return folder


@pytest.fixture
def homr_reads(monkeypatch):
    """homr, faked: it reads the minuet from any picture, in two staves, but none that is empty."""
    pictures = []

    def read_pages(given, which, progress, stopped, by_page):
        assert by_page, "each page says its number: the share is of all of them"
        for number in which:
            for share in (0.5, 1.0):  # the worker tells after each staff, then asks
                if stopped():
                    raise omr_worker.StoppedError("the reading was stopped")
                progress.write(f"page {number} {share:.3f}\n")
            picture = Path(given[number])
            pictures.append(picture)
            if not picture.read_bytes():
                progress.write(f"failed {picture.name}: No noteheads found\n")
                continue
            music = write_musicxml(parse(minuet()).score)
            omr_worker.picture_result(given[number]).write_text(music, encoding="utf-8")

    monkeypatch.setattr(omr_worker, "read_pages", read_pages)
    monkeypatch.setattr(omr_worker, "point_homr_at", lambda folder: None)
    monkeypatch.setattr(mobile_scan, "_pointed", [])
    return pictures


class Waiting:
    """The window that waits for a reading, whose player taps Cancel once ``until`` is read."""

    def __init__(self, until=2.0):
        self.shares = []
        self._until = until

    def reached(self, share):
        self.shares.append(share)
        return share < self._until


@pytest.fixture
def book(tmp_path):
    """A PDF of three pages, and the folder Android drew them into."""
    pdf = tmp_path / "book.pdf"
    pdf.write_bytes(b"%PDF")
    drawn = tmp_path / "pages"
    drawn.mkdir()
    for number in range(3):
        (drawn / f"page{number:04}.png").write_bytes(b"picture")
    return pdf, drawn


def test_a_photographed_page_is_read_as_an_import_is(tmp_path, models, homr_reads, monkeypatch):
    from homr import number_recognition, staff_parsing_tromr, staff_relations
    from homr.segmentation import inference_segnet

    monkeypatch.setattr(inference_segnet, "_segnet_inference", object())  # loaded by the reading
    monkeypatch.setattr(number_recognition, "_reader", object())
    monkeypatch.setattr(staff_relations, "_models", {"staff_relations": object()})
    monkeypatch.setattr(staff_parsing_tromr, "inference", object())
    photo = tmp_path / "photo.jpg"
    photo.write_bytes(b"picture")

    read = json.loads(mobile.scan_picture(str(photo), str(models)))

    assert read["error"] == ""
    assert any(event.notes for event in parse(read["text"]).score.events()), "the notes came back"
    assert read["pieces"][0]["text"] == read["text"]
    assert homr_reads[0].name == "page.jpg", "a copy is read: homr writes beside it"
    assert inference_segnet._segnet_inference is None, "the models are let go of after a page"
    assert staff_parsing_tromr.inference is None
    assert number_recognition._reader is None
    assert staff_relations._models == {}


def test_a_page_read_without_one_of_its_parts_says_so(tmp_path, models, homr_reads, monkeypatch):
    usual = omr_worker.read_pages

    def read_pages(given, which, progress, stopped, by_page):
        progress.write("left out page.jpg: hairpins not read: no lines\n")
        return usual(given, which, progress, stopped, by_page)

    photo = tmp_path / "photo.jpg"
    photo.write_bytes(b"picture")
    assert json.loads(mobile.scan_picture(str(photo), str(models)))["note"] == ""
    monkeypatch.setattr(omr_worker, "read_pages", read_pages)
    note = json.loads(mobile.scan_picture(str(photo), str(models)))["note"]
    assert "Page 1 of" in note and "read only in part" in note


def test_a_pdf_is_read_page_after_page_into_one_score(models, homr_reads, book):
    pdf, drawn = book
    waiting = Waiting()
    read = json.loads(mobile.scan_picture(str(pdf), str(models), str(drawn), waiting))
    assert read["error"] == "" and len(read["pieces"]) == 1
    assert [picture.name for picture in homr_reads] == [
        "page0000.png",
        "page0001.png",
        "page0002.png",
    ]
    assert len(parse(read["text"]).score.bars) == 3 * len(parse(minuet()).score.bars)
    # Two staves, then the page's words: only with those is a page read.
    pages = [0, 0.4, 0.8, 1, 1.4, 1.8, 2, 2.4, 2.8, 3]
    assert waiting.shares == pytest.approx([read / 3 for read in pages])


def test_the_models_are_let_go_of_between_the_pages_of_a_pdf(models, homr_reads, book, monkeypatch):
    from homr import staff_parsing_tromr

    held = []
    usual = omr_worker.read_pages

    def read_pages(*given, **how):
        held.append(staff_parsing_tromr.inference)
        staff_parsing_tromr.inference = object()  # loaded by the reading
        return usual(*given, **how)

    monkeypatch.setattr(staff_parsing_tromr, "inference", None)
    monkeypatch.setattr(omr_worker, "read_pages", read_pages)
    pdf, drawn = book
    mobile.scan_picture(str(pdf), str(models), str(drawn))
    assert held == [None, None, None]


def test_a_page_of_a_pdf_with_no_music_is_named(models, homr_reads, book):
    pdf, drawn = book
    (drawn / "page0001.png").write_bytes(b"")
    read = json.loads(mobile.scan_picture(str(pdf), str(models), str(drawn)))
    assert read["error"] == ""
    assert "No music was read from page 2 of" in read["note"]


def test_a_pdf_that_android_could_not_draw_says_so(tmp_path, models, homr_reads, book):
    pdf, _drawn = book
    error = json.loads(mobile.scan_picture(str(pdf), str(models), str(tmp_path / "none")))["error"]
    assert "book.pdf could not be drawn" in error
    assert homr_reads == []


def test_only_pictures_and_pdfs_are_read(tmp_path, models, homr_reads):
    page = tmp_path / "page.tif"
    page.write_bytes(b"II")
    assert "PNG and JPEG" in json.loads(mobile.scan_picture(str(page), str(models)))["error"]
    assert homr_reads == []


def test_without_the_models_it_says_so(tmp_path, homr_reads):
    photo = tmp_path / "photo.png"
    photo.write_bytes(b"picture")
    error = json.loads(mobile.scan_picture(str(photo), str(tmp_path / "none")))["error"]
    assert "models" in error
    assert homr_reads == []


def test_a_picture_with_no_music_says_so(tmp_path, models, homr_reads):
    photo = tmp_path / "photo.png"
    photo.write_bytes(b"")
    error = json.loads(mobile.scan_picture(str(photo), str(models)))["error"]
    assert "No noteheads" in error


@pytest.mark.parametrize(
    ("until", "read"),
    [
        (0.0, 0),  # called off while the models were copied: no page is begun
        (0.4, 1),  # after the first staff of the second page of three
    ],
)
def test_a_cancelled_scan_stops_reading_and_lets_its_models_go(
    models, homr_reads, book, monkeypatch, until, read
):
    from homr import staff_parsing_tromr

    monkeypatch.setattr(staff_parsing_tromr, "inference", object())
    pdf, drawn = book
    waiting = Waiting(until)
    error = json.loads(mobile.scan_picture(str(pdf), str(models), str(drawn), waiting))["error"]
    assert "stopped" in error
    assert len(homr_reads) == read
    assert staff_parsing_tromr.inference is None


def test_what_the_phone_lacks_lets_homr_load_and_refuses_any_download(monkeypatch):
    import sys

    for name in ("requests", "tqdm", "pypdfium2"):
        monkeypatch.setitem(sys.modules, name, None)  # not importable, as on the phone
    mobile_scan._refusing_what_the_phone_lacks()
    requests = sys.modules["requests"]
    with pytest.raises(OSError):
        requests.get("https://example.com/model.onnx")
    with pytest.raises(requests.exceptions.RequestException):
        requests.get("https://example.com/model.onnx")
    with pytest.raises(requests.RequestException):
        requests.get("https://example.com/model.onnx")
    assert isinstance(requests.Response, type)  # RapidOCR names it in an annotation
    with pytest.raises(OSError):
        sys.modules["tqdm"].tqdm(total=100)
    with pytest.raises(OSError):
        sys.modules["pypdfium2"].PdfDocument("page.pdf")


def test_where_the_packages_are_they_are_left_alone():
    import sys

    import requests

    mobile_scan._refusing_what_the_phone_lacks()
    assert sys.modules["requests"] is requests


def test_the_word_reader_lives_for_one_page_only(monkeypatch, models):
    built = []
    monkeypatch.setattr(
        omr_worker, "_words_reader", lambda folder: built.append(folder) or "reader"
    )
    monkeypatch.setattr(omr_worker, "_words", None)
    for _page in range(2):
        with mobile_scan._homr_as_it_was(models):
            assert omr_worker._words == "reader"
        assert omr_worker._words is None  # its memory is the phone's again
    assert built == [models, models]
