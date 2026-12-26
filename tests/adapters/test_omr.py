"""The homr adapter, with its worker replaced: no model is run in the tests."""

import logging
import os
import sys
import tempfile
import threading

import pytest

from euterpes.adapters import omr
from euterpes.adapters.omr import HomrEngine
from euterpes.core.ports import Watch
from euterpes.omr_worker import MODEL_PATTERNS


@pytest.fixture(autouse=True)
def own_temp(monkeypatch, tmp_path):
    """A folder for temporary files of the test's own, which a reading sweeps."""
    folder = tmp_path / "temp"
    folder.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(folder))
    return folder


@pytest.fixture(autouse=True)
def one_worker(monkeypatch):
    """One worker, whatever the computer: these tests replace that one."""
    monkeypatch.setenv("EUTERPES_OMR_WORKERS", "1")


@pytest.fixture
def shipped(tmp_path):
    """A folder of what comes with Euterpes, homr's models in it."""
    folder = tmp_path / "engines"
    (folder / "homr").mkdir(parents=True)
    for pattern in MODEL_PATTERNS:
        (folder / "homr" / pattern.replace("*", "2")).write_bytes(b"model")
    return folder


def test_without_its_models_homr_is_not_available(tmp_path, shipped):
    assert not HomrEngine().available()
    assert not HomrEngine(tmp_path / "nothing").available()
    (shipped / "homr" / "decoder_2.onnx").unlink()
    assert not HomrEngine(shipped).available()
    with pytest.raises(RuntimeError, match="models are missing"):
        HomrEngine(shipped).recognise(tmp_path / "page.png", tmp_path / "out")


def test_with_its_models_homr_is_available(shipped):
    assert HomrEngine(shipped).available()


class FakeProcess:
    """A run of the worker: the lines it tells, and whether it writes its MusicXML file."""

    pid = 0

    def __init__(self, told=(), writes=True, code=0, printed=b""):
        self.told, self.writes, self.code, self.printed = told, writes, code, printed
        self.returncode = None

    def start(self, command, options):
        self.command = command
        options["stdout"].write(self.printed)
        options["stdout"].flush()
        progress, output = command[4], command[5]  # after python -m worker MODELS
        with open(progress, "a", encoding="utf-8") as out:
            out.writelines(f"{line}\n" for line in self.told)
        if self.writes:
            with open(output, "w", encoding="utf-8") as out:
                out.write("<score-partwise/>")
        return self

    def poll(self):
        self.returncode = self.code
        return self.code

    def wait(self):
        return self.code

    def kill(self):
        pass


def run_as(monkeypatch, *processes):
    """Replace the worker by these runs, one after another. Returns what each was asked."""
    calls, waiting = [], list(processes)

    def popen(command, **options):
        calls.append((command, options))
        return waiting.pop(0).start(command, options)

    monkeypatch.setattr(omr.subprocess, "Popen", popen)
    monkeypatch.setattr(omr.time, "sleep", lambda seconds: None)
    return calls


def test_a_picture_is_read_by_the_worker_without_a_shell(monkeypatch, tmp_path, shipped):
    page = tmp_path / "Page.PNG"
    page.write_bytes(b"picture")
    calls = run_as(monkeypatch, FakeProcess())
    found = HomrEngine(shipped).recognise(page, tmp_path / "out")
    assert found == tmp_path / "out" / "read.musicxml" and found.is_file()
    [(command, options)] = calls
    assert command[:3] == [sys.executable, "-m", "euterpes.omr_worker"]
    assert command[3] == str(shipped / "homr")
    assert command[-1] == str(tmp_path / "out" / "page.png"), "a copy: homr writes beside it"
    assert (tmp_path / "out" / "page.png").read_bytes() == b"picture"
    assert "shell" not in options


def test_each_page_of_a_pdf_is_drawn_and_read(monkeypatch, tmp_path, shipped):
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument.new()
    document.new_page(200, 100)
    document.new_page(200, 100)
    pdf = tmp_path / "two.pdf"
    document.save(str(pdf))
    calls = run_as(monkeypatch, FakeProcess())
    HomrEngine(shipped).recognise(pdf, tmp_path / "out")
    pages = tmp_path / "out" / "pages"
    assert calls[0][0][-2:] == [str(pages / "page0.png"), str(pages / "page1.png")]


class FakeParting(FakeProcess):
    """A run of the worker that takes a file of several pages apart, as the worker does."""

    def start(self, command, options):
        from euterpes.omr_worker import main

        assert command[:4] == [sys.executable, "-m", "euterpes.omr_worker", omr.PAGES_SWITCH]
        self.code = main(command[3:])
        return self


def test_each_page_of_a_tiff_file_is_read_and_a_broken_one_is_said(monkeypatch, tmp_path, shipped):
    from PIL import Image

    book = tmp_path / "book.TIF"
    Image.new("L", (5, 6)).save(book, save_all=True, append_images=[Image.new("L", (7, 8))])
    calls = run_as(monkeypatch, FakeParting(), FakeProcess())
    HomrEngine(shipped).recognise(book, tmp_path / "out")
    pages = tmp_path / "out" / "pages"
    assert calls[0][0][-2:] == [str(book), str(pages)], (
        "the worker takes it apart: no other opens it"
    )
    assert calls[1][0][-2:] == [str(pages / "page0.png"), str(pages / "page1.png")]
    book.write_bytes(b"words")
    run_as(monkeypatch, FakeParting())
    with pytest.raises(RuntimeError, match=r"book\.TIF could not be drawn"):
        HomrEngine(shipped).recognise(book, tmp_path / "out")


def test_the_packaged_program_runs_its_command_line_as_the_worker(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "Euterpes.exe"))
    command = omr.worker_command()
    assert command[0].startswith(str(tmp_path / "euterpes-cli"))
    assert command[1] == omr.WORKER_SWITCH


def test_how_far_it_is_is_told(monkeypatch, tmp_path, shipped):
    page = tmp_path / "page.png"
    page.write_bytes(b"picture")
    run_as(monkeypatch, FakeProcess(["0.400", "0.700", "1.000"]))
    shares = []
    HomrEngine(shipped).recognise(page, tmp_path / "out", Watch(shares.append))
    assert shares[-1] == 0.99, "the import is not done until the file is read"


def test_a_line_seen_while_it_is_being_written_is_no_fault(tmp_path):
    """The worker's file is read while it writes: a letter of several bytes may be half there."""
    progress = tmp_path / "progress.txt"
    progress.write_bytes("0.400\nfailed page.png: não".encode()[:-2])
    shares = []
    assert omr._heard(progress, Watch(shares.append)) == ["failed page.png: n\ufffd"]
    assert shares == [0.4]


def test_a_worker_that_writes_nothing_says_why(monkeypatch, tmp_path, shipped):
    page = tmp_path / "page.png"
    page.write_bytes(b"picture")
    told = ["failed page.png: No noteheads", "1.000"]
    run_as(monkeypatch, FakeProcess(told, False, omr.NOTHING_READ))
    with pytest.raises(RuntimeError, match="No noteheads"):
        HomrEngine(shipped).recognise(page, tmp_path / "out")


def test_a_worker_that_breaks_leaves_its_traceback_in_the_log(
    monkeypatch, tmp_path, shipped, caplog
):
    page = tmp_path / "page.png"
    page.write_bytes(b"picture")
    traceback = b"Traceback (most recent call last):\nImportError: DLL load failed: onnxruntime\n"
    run_as(monkeypatch, FakeProcess(writes=False, code=1, printed=traceback))
    with caplog.at_level(logging.INFO, logger=omr.__name__), pytest.raises(RuntimeError):
        HomrEngine(shipped).recognise(page, tmp_path / "out")
    [record] = [each for each in caplog.records if each.levelno == logging.WARNING]
    assert "exit code 1" in record.getMessage()
    assert "DLL load failed: onnxruntime" in record.getMessage()


def test_what_was_left_unread_on_a_page_is_logged(monkeypatch, tmp_path, shipped, caplog):
    page = tmp_path / "page.png"
    page.write_bytes(b"picture")
    told = ["0.400", "words not read: model refused", "lengths not mended: no lines", "1.000"]
    run_as(monkeypatch, FakeProcess(told))
    with caplog.at_level(logging.INFO, logger=omr.__name__):
        HomrEngine(shipped).recognise(page, tmp_path / "out")
    said = [record.getMessage() for record in caplog.records]
    assert said == ["homr: words not read: model refused", "homr: lengths not mended: no lines"]


def test_the_pages_nothing_was_read_from_are_told(monkeypatch, tmp_path, shipped):
    pages = {number: tmp_path / f"page{number}.png" for number in range(2)}
    monkeypatch.setattr(omr, "draw_pages", lambda pdf, folder: pages)
    run_as(monkeypatch, FakeProcess(["failed page0.png: No staffs found", "1.000"]))
    watch = Watch()
    HomrEngine(shipped).recognise(tmp_path / "book.pdf", tmp_path / "out", watch)
    assert watch.unread == [1]


def test_what_a_page_was_read_without_is_told(monkeypatch, tmp_path, shipped):
    pages = {number: tmp_path / f"page{number}.png" for number in range(2)}
    monkeypatch.setattr(omr, "draw_pages", lambda pdf, folder: pages)
    told = ["left out page1.png: hairpins not read: no lines", "1.000"]
    run_as(monkeypatch, FakeProcess(told))
    watch = Watch()
    HomrEngine(shipped).recognise(tmp_path / "book.pdf", tmp_path / "out", watch)
    assert watch.unread == []
    assert watch.left_out == [(2, "hairpins not read: no lines")]


def test_a_reading_sweeps_the_folders_a_killed_program_left(
    monkeypatch, tmp_path, shipped, own_temp
):
    stale = own_temp / "euterpes-scan-old"
    (stale / "pages").mkdir(parents=True)
    (stale / "pages" / "page0.png").write_bytes(b"picture")
    day_and_more = 25 * 60 * 60
    for path in (stale / "pages" / "page0.png", stale / "pages", stale):
        os.utime(path, (path.stat().st_mtime - day_and_more,) * 2)
    page = tmp_path / "page.png"
    page.write_bytes(b"picture")
    run_as(monkeypatch, FakeProcess())
    HomrEngine(shipped).recognise(page, own_temp / "euterpes-scan-now")
    assert not stale.exists()
    assert (own_temp / "euterpes-scan-now" / "read.musicxml").is_file()


class Endless(FakeProcess):
    """A run that never ends until it is ended."""

    def __init__(self):
        super().__init__(writes=False)
        self.ended = threading.Event()

    def poll(self):
        return None if not self.ended.is_set() else 0


@pytest.mark.parametrize("why", ["stopped", "too long"])
def test_the_worker_is_ended_when_stopped_or_too_slow(monkeypatch, tmp_path, shipped, why):
    page = tmp_path / "page.png"
    page.write_bytes(b"picture")
    process = Endless()
    run_as(monkeypatch, process)
    monkeypatch.setattr(omr, "_end", lambda ending: ending.ended.set())
    watch = Watch()
    if why == "too long":
        monkeypatch.setattr(omr, "TIMEOUT_SECONDS", -1)
    else:
        watch.reached = lambda share: watch.stop()  # stopped once it has begun
        process.told = ["0.100"]
    with pytest.raises(RuntimeError, match=why):
        HomrEngine(shipped).recognise(page, tmp_path / "out", watch)
    assert process.ended.is_set()


def test_the_worker_is_ended_when_following_it_breaks_down(monkeypatch, tmp_path, shipped):
    """None is left running, with its models in memory, by a program that gave it up."""
    page = tmp_path / "page.png"
    page.write_bytes(b"picture")
    process = Endless()
    process.told = ["0.100"]
    run_as(monkeypatch, process)
    monkeypatch.setattr(omr, "_end", lambda ending: ending.ended.set())

    def interrupted(share):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        HomrEngine(shipped).recognise(page, tmp_path / "out", Watch(interrupted))
    assert process.ended.is_set()


def test_a_reading_stopped_before_it_starts_runs_nothing(monkeypatch, tmp_path, shipped):
    page = tmp_path / "page.png"
    page.write_bytes(b"picture")
    calls = run_as(monkeypatch)
    watch = Watch()
    watch.stop()
    with pytest.raises(RuntimeError, match="stopped"):
        HomrEngine(shipped).recognise(page, tmp_path / "out", watch)
    assert not calls
