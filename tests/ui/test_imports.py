"""Bringing music in: a file read at once is handed over as LilyPond text."""

from pathlib import Path

from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QInputDialog, QMessageBox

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


def test_the_doubtful_bars_of_a_scan_are_told_after_it_opens(qt):
    window = MainWindow(Session(), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    try:
        read = Imported(("{ c'1 d'1 e'1 }",), "page", doubtful=(2, 3), unread=(4,))
        window.files._parts.imports._done(read, to_library=False)
        assert "bars 2, 3" in window._bar._message.text()
        assert "from page 4 of page" in window._bar._message.text()
        assert "c'1 d'1" in window._session.text
    finally:
        window._session.set_text(window._session._saved)


def test_the_pages_of_a_scan_read_only_in_part_are_told_after_it_opens(qt):
    window = MainWindow(Session(), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    try:
        left_out = ((2, "hairpins not read: no lines"), (2, "words not read: refused"))
        read = Imported(("{ c'1 d'1 e'1 }",), "page", left_out=left_out)
        window.files._parts.imports._done(read, to_library=False)
        assert "Page 2 of page was read only in part" in window._bar._message.text()
        assert "c'1 d'1" in window._session.text
    finally:
        window._session.set_text(window._session._saved)


def test_the_pieces_of_a_file_are_offered_by_their_names(qt, monkeypatch):
    texts = tuple(
        f'\\header {{ title = "{title}" instrument = "{part}" }} {{ c\'4 }}'
        for title, part in (("Bee", "Flute 1"), ("Bee", "Flute 2"), ("", ""))
    )
    offered = []

    def pick(_parent, _title, question, labels, *_more):
        offered.append((question, list(labels)))
        return labels[1], True

    monkeypatch.setattr(QInputDialog, "getItem", pick)
    imports, opened = Imports(None, Importer()), []
    imports.opened.connect(lambda text, _name: opened.append(text))
    imports._done(Imported(texts, "parts"), False)
    ((question, labels),) = offered
    assert "3 pieces" in question
    assert labels == ["1. Bee – Flute 1", "2. Bee – Flute 2", "Piece 3"]
    assert opened == [texts[1]]
