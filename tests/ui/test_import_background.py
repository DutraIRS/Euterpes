"""A long import: waited for, sent to the bottom bar, stopped, and taken when it is done."""

import threading
from pathlib import Path

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QApplication, QMessageBox

from euterpes.services.importing import Imported, ImportFailedError
from euterpes.ui.background import wait_for_background
from euterpes.ui.imports import Imports

MUSIC = "{ c''4 }\n"


class SlowImporter:
    """An importer that reads until the test lets it finish."""

    engine = None

    def __init__(self, fail=False):
        self.go = threading.Event()
        self.fail = fail
        self.watch = None

    def read(self, path, watch=None):
        if watch is None:  # not a slow one
            return Imported((MUSIC,), path.stem)
        self.watch = watch
        watch.reached(0.25)
        assert self.go.wait(10), "the test never let the import finish"
        if self.fail:
            raise ImportFailedError("smudged")
        return Imported((MUSIC,), path.stem)

    def finish(self):
        self.go.set()
        assert wait_for_background()
        QApplication.processEvents()


@pytest.fixture
def started(qt):
    """An import of a scan under way: the importer, the window's part and what was opened."""
    made = []

    def start(fail=False, to_library=False):
        importer = SlowImporter(fail)
        imports = Imports(None, importer)
        taken = []
        imports.opened.connect(lambda text, name: taken.append((text, name)))
        imports.for_library.connect(lambda text, name, _p: taken.append(("library", name)))
        imports.read(Path("page.pdf"), to_library)
        made.append(importer)
        return importer, imports, taken

    yield start
    for importer in made:
        importer.finish()


def test_an_import_waited_for_opens_when_it_is_done(started):
    importer, imports, taken = started()
    assert imports.slow.dialog.isVisible() and imports.status.isHidden()
    importer.finish()
    assert taken == [(MUSIC, "page")]
    assert imports.slow is None and imports.status.isHidden()


def test_sent_to_the_background_it_shows_in_the_bar_and_waits(started):
    importer, imports, taken = started()
    imports.slow.dialog.away.click()
    assert imports.slow.dialog is None and not imports.status.isHidden()
    assert not imports.slow.watch.stopped.is_set()
    importer.finish()
    assert taken == [] and not imports.status.open.isHidden()
    imports.status.open.click()
    assert taken == [(MUSIC, "page")] and imports.status.isHidden()


def test_a_scan_for_the_library_does_not_take_the_pictures_of_a_score_imported_meanwhile(
    started, tmp_path
):
    importer, imports, _taken = started(to_library=True)
    handed = []
    imports.for_library.connect(lambda _text, name, pictures: handed.append((name, pictures)))
    imports.slow.dialog.away.click()
    (tmp_path / "logo.png").write_bytes(b"picture")
    score = tmp_path / "song.ly"
    score.write_text('\\markup \\epsfile #X #10 "logo.png" { c4 }', encoding="utf-8")
    imports.read(score)
    importer.finish()
    imports.status.open.click()
    assert handed == [("page", [])]


def test_how_far_it_is_shows_on_the_window_then_on_the_bar(started):
    importer, imports, _taken = started()
    while imports.slow.share is None:
        QApplication.processEvents()
    assert imports.slow.dialog.bar.value() == 250
    imports.slow.dialog.away.click()
    assert imports.status.bar.value() == 250
    importer.finish()


def test_music_refused_by_the_open_score_waits_in_the_bar(started):
    importer, imports, taken = started()
    imports.slow.dialog.away.click()
    importer.finish()
    answers = [False, True]
    imports.may_replace = lambda: answers.pop(0)
    imports.status.open.click()
    assert taken == [] and not imports.status.isHidden()
    imports.status.open.click()
    assert taken == [(MUSIC, "page")]


def test_cancelling_stops_the_reading_and_drops_what_comes(started):
    importer, imports, taken = started()
    watch = imports.slow.watch
    imports.slow.dialog.cancel.click()
    assert watch.stopped.is_set() and imports.slow is None
    importer.finish()
    assert taken == [] and imports.status.isHidden()


def test_the_bar_stops_an_import_too(started):
    importer, imports, taken = started()
    watch = imports.slow.watch
    imports.slow.dialog.away.click()
    imports.status.stop.click()
    assert watch.stopped.is_set() and imports.status.isHidden()
    importer.finish()
    assert taken == []


def test_a_failure_in_the_background_waits_to_be_read(started, monkeypatch):
    said = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *arguments: said.append(arguments[2]))
    importer, imports, taken = started(fail=True)
    imports.slow.dialog.away.click()
    importer.finish()
    assert said == [] and "page.pdf" in imports.status.open.text()
    imports.status.open.click()
    assert "smudged" in said[0] and taken == []


def test_one_slow_import_at_a_time(started, monkeypatch):
    said = []
    monkeypatch.setattr(QMessageBox, "information", lambda *arguments: said.append(arguments[2]))
    importer, imports, _taken = started()
    first = imports.slow
    imports.read(Path("other.pdf"))
    assert imports.slow is first and "page.pdf" in said[0]
    importer.finish()


def test_quitting_asks_before_stopping_a_reading(started, monkeypatch):
    importer, imports, _taken = started()
    watch = imports.slow.watch
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.No)
    assert not imports.confirm_close() and not watch.stopped.is_set()
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Yes)
    assert imports.confirm_close() and watch.stopped.is_set()
    importer.finish()
