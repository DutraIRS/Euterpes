"""The phone reads a picture's music with homr in its own process, as the desktop's worker does."""

import json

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
    """homr, faked: it reads the minuet from any picture."""
    pictures = []

    def read(given, output, progress, stopped=None):
        if stopped is not None and stopped():
            raise omr_worker.StoppedError("the reading was stopped")
        pictures.extend(given)
        output.write_text(write_musicxml(parse(minuet()).score), encoding="utf-8")
        return True

    monkeypatch.setattr(omr_worker, "read", read)
    monkeypatch.setattr(omr_worker, "point_homr_at", lambda folder: None)
    monkeypatch.setattr(mobile_scan, "_pointed", [])
    return pictures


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
    assert homr_reads[0].endswith("page.jpg"), "a copy is read: homr writes beside it"
    assert inference_segnet._segnet_inference is None, "the models are let go of after a page"
    assert staff_parsing_tromr.inference is None
    assert number_recognition._reader is None
    assert staff_relations._models == {}


def test_a_page_read_without_one_of_its_parts_says_so(tmp_path, models, homr_reads, monkeypatch):
    usual = omr_worker.read

    def read(given, output, progress, stopped=None):
        progress.write("left out page.jpg: hairpins not read: no lines\n")
        return usual(given, output, progress, stopped)

    photo = tmp_path / "photo.jpg"
    photo.write_bytes(b"picture")
    assert json.loads(mobile.scan_picture(str(photo), str(models)))["note"] == ""
    monkeypatch.setattr(omr_worker, "read", read)
    note = json.loads(mobile.scan_picture(str(photo), str(models)))["note"]
    assert "Page 1 of" in note and "read only in part" in note


def test_only_a_picture_is_read(tmp_path, models, homr_reads):
    page = tmp_path / "page.pdf"
    page.write_bytes(b"%PDF")
    assert "PNG and JPEG" in json.loads(mobile.scan_picture(str(page), str(models)))["error"]
    assert homr_reads == []


def test_without_the_models_it_says_so(tmp_path, homr_reads):
    photo = tmp_path / "photo.png"
    photo.write_bytes(b"picture")
    error = json.loads(mobile.scan_picture(str(photo), str(tmp_path / "none")))["error"]
    assert "models" in error
    assert homr_reads == []


def test_a_picture_with_no_music_says_so(tmp_path, models, monkeypatch):
    monkeypatch.setattr(omr_worker, "point_homr_at", lambda folder: None)
    monkeypatch.setattr(mobile_scan, "_pointed", [])

    def finds_nothing(given, output, progress, stopped=None):
        progress.write("failed page.png: No noteheads found\n")
        return False

    monkeypatch.setattr(omr_worker, "read", finds_nothing)
    photo = tmp_path / "photo.png"
    photo.write_bytes(b"picture")
    error = json.loads(mobile.scan_picture(str(photo), str(models)))["error"]
    assert "No noteheads" in error


def test_a_cancelled_scan_stops_reading_and_lets_its_models_go(tmp_path, models, monkeypatch):
    from homr import staff_parsing_tromr

    monkeypatch.setattr(omr_worker, "point_homr_at", lambda folder: None)
    monkeypatch.setattr(mobile_scan, "_pointed", [])
    monkeypatch.setattr(staff_parsing_tromr, "inference", object())
    staves = []

    def reads_until_stopped(given, output, progress, stopped):
        for staff in range(10):  # the worker asks after each staff
            if staff == 2:
                mobile_scan.stop_scan()  # the player taps Cancel, on another thread
            if stopped():
                raise omr_worker.StoppedError("the reading was stopped")
            staves.append(staff)
        return True

    monkeypatch.setattr(omr_worker, "read", reads_until_stopped)
    photo = tmp_path / "photo.png"
    photo.write_bytes(b"picture")
    with pytest.raises(RuntimeError, match="stopped"):
        mobile_scan.PhoneHomr(models).recognise(photo, tmp_path / "out")
    assert staves == [0, 1]
    assert staff_parsing_tromr.inference is None


def test_a_cancel_after_the_page_was_read_does_not_stop_the_next(tmp_path, models, homr_reads):
    mobile_scan.stop_scan()  # tapped as the last page finished: nothing was being read
    photo = tmp_path / "photo.png"
    photo.write_bytes(b"picture")
    assert json.loads(mobile.scan_picture(str(photo), str(models)))["error"] == ""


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
