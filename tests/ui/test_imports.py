"""Bringing music in: a file read at once is handed over as LilyPond text."""

from pathlib import Path

from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QMessageBox

from euterpes.services.importing import Imported, Importer
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.imports import Imports
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_a_musicxml_file_is_opened_as_a_new_score(qt):
    imports = Imports(None, Importer())
    opened = []
    imports.opened.connect(lambda text, name: opened.append((text, name)))
    imports.read(FIXTURES / "musicxml" / "minuet.musicxml")
    assert len(opened) == 1
    text, name = opened[0]
    assert r"\score" in text
    assert name


def test_an_abc_tune_is_opened_and_a_broken_svg_says_why(qt, tmp_path, monkeypatch):
    imports = Imports(None, Importer())
    opened, told = [], []
    imports.opened.connect(lambda text, name: opened.append(name))
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: told.append(args[2]))
    tune = tmp_path / "reel.abc"
    tune.write_text("X:1\nT:Reel\nK:G\nGABc|\n", encoding="utf-8")
    imports.read(tune)
    assert opened == ["reel"]
    broken = tmp_path / "broken.svg"
    broken.write_text("no drawing here", encoding="utf-8")
    imports.read(broken)
    assert opened == ["reel"] and told and "not a picture" in told[0]


def test_sentences_above_scanned_music_open_as_text_blocks_over_it(qt):
    """An instruction printed over the music is set above it as text blocks, not as a title."""
    window = MainWindow(
        Session(r"{ c'1 }"), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.resize(1200, 800)
    window.show()
    qt.processEvents()
    try:
        words = ("Play this with feeling, not as a machine would, and mind the rhythm.", "Lento.")
        window._parts.imports._done(Imported((r"{ d'4 e' f' g' }",), "scan", words=words), False)
        qt.processEvents()
        blocks = [item for item in window._session.annotations if item.kind == "text"]
        assert [item.text for item in blocks] == list(reversed(words))
        system = next(s for s in window._view._layout.systems if s.staff_tops)
        first, second = sorted(blocks, key=lambda item: item.points[0][1])
        assert first.text == words[0], "the first sentence stands on top"
        assert second.points[0][1] < system.staff_tops[0], "both stand above the staff"
        assert all(item.points[0][0] == system.left for item in blocks)
    finally:
        window._session.set_text(window._session._saved)
        window.close()


def test_a_file_for_the_library_goes_to_the_library(qt):
    imports = Imports(None, Importer())
    wanted = []
    imports.for_library.connect(lambda text, name, _pictures: wanted.append(name))
    imports.read(FIXTURES / "musicxml" / "minuet.musicxml", to_library=True)
    assert len(wanted) == 1


def _drop(window, path: Path) -> None:
    """A file dragged from a file manager and let go over the window."""
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(path))])
    point = QPointF(window.width() / 2, window.height() / 2)
    enter = QDragEnterEvent(
        point.toPoint(),
        Qt.DropAction.CopyAction,
        data,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    window.dragEnterEvent(enter)
    assert enter.isAccepted(), "the window takes a dragged file"
    drop = QDropEvent(
        point,
        Qt.DropAction.CopyAction,
        data,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    window.dropEvent(drop)


def test_a_file_dropped_on_the_window_is_imported_or_opened(qt, tmp_path, monkeypatch):
    """Dragging a file onto the window used to do nothing at all."""
    window = MainWindow(
        Session(r"{ c'1 }"), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    told: list[str] = []
    monkeypatch.setattr(QMessageBox, "information", lambda _p, _t, text, *_a: told.append(text))
    window.show()
    qt.processEvents()
    try:
        _drop(window, FIXTURES / "musicxml" / "minuet.musicxml")
        qt.processEvents()
        assert "c'1" not in window._session.text, "the minuet took the score's place"
        score = tmp_path / "mine.ly"
        score.write_text("{ e'2 f' }", encoding="utf-8")
        _drop(window, score)
        qt.processEvents()
        assert window._session.path == score, "a LilyPond file opens as itself"
        _drop(window, tmp_path / "list.docx")
        qt.processEvents()
        assert told and "list.docx" in told[0]
    finally:
        window._session.set_text(window._session._saved)
        window.close()
