"""To text: freehand writing read and put as a text block, with the reader replaced."""

import pytest
from PySide6.QtWidgets import QInputDialog

from euterpes.adapters.omr import InkReader
from euterpes.core.annotations import Annotation
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.background import wait_for_background
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from euterpes.ui.window_parts import Outside
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


class Reader:
    """A handwriting reader that says what it is told to, and keeps what it was shown."""

    def __init__(self, words="dolce"):
        self.words = words
        self.shown = []

    def available(self):
        return True

    def read(self, lines):
        self.shown = [line.read_bytes()[:4] for line in lines]
        return self.words


STROKES = [
    Annotation(0, "ink", ((5.0, 2.0), (6.0, 4.0), (7.0, 2.0))),
    Annotation(1, "ink", ((8.0, 2.0), (8.0, 4.0))),
]


@pytest.fixture
def made(qt):
    windows = []

    def window(reader):
        shown = MainWindow(
            Session(minuet()),
            Player(FakeClock(10.0), RecordingSynth()),
            load_music_font(),
            Outside(handwriting=reader),
        )
        windows.append(shown)
        shown.resize(1200, 800)
        shown.show()
        shown._view.set_annotations(list(STROKES))
        shown._session.annotations = list(STROKES)
        qt.processEvents()
        return shown

    yield window
    for shown in windows:
        shown.close()


def _read(window, qt):
    window.arm_annotation("read")
    window._view._ask_to_read(0)
    assert wait_for_background()
    qt.processEvents()


def test_writing_becomes_a_text_block_that_undo_turns_back(made, qt, monkeypatch):
    reader = Reader()
    window = made(reader)
    monkeypatch.setattr(
        QInputDialog, "getMultiLineText", lambda _w, _t, _l, text: (text + " e piano", True)
    )
    _read(window, qt)
    assert reader.shown == [b"\x89PNG"]  # one line of writing, one picture
    block = window._session.annotations
    assert [(item.kind, item.text) for item in block] == [("text", "dolce e piano")]
    assert window._undo_annotation()
    assert window._session.annotations == STROKES


def test_the_writing_stays_when_the_words_are_refused(made, qt, monkeypatch):
    window = made(Reader())
    monkeypatch.setattr(QInputDialog, "getMultiLineText", lambda *_args: ("", False))
    _read(window, qt)
    assert window._session.annotations == STROKES


@pytest.mark.parametrize("reader", [Reader(words=""), InkReader(), None])
def test_nothing_is_asked_when_nothing_can_be_read(made, qt, monkeypatch, reader):
    window = made(reader)
    monkeypatch.setattr(QInputDialog, "getMultiLineText", pytest.fail)
    _read(window, qt)
    assert window._session.annotations == STROKES


def test_ink_to_text_reads_what_was_written_since_the_pen_was_armed(made, qt, monkeypatch):
    reader = Reader()
    window = made(reader)
    monkeypatch.setattr(QInputDialog, "getMultiLineText", lambda _w, _t, _l, text: (text, True))
    view = window._view
    view.set_annotation_mode("ink")
    view._written = {1}  # stroke 0 was there before the pen was armed
    view.read_written()
    assert wait_for_background()
    qt.processEvents()
    assert [item.number for item in window._session.annotations if item.kind == "ink"] == [0]
    assert [item.text for item in window._session.annotations if item.kind == "text"] == ["dolce"]


def test_ink_to_text_with_nothing_written_asks_for_writing_first(made, qt, monkeypatch):
    window = made(Reader())
    monkeypatch.setattr(QInputDialog, "getMultiLineText", pytest.fail)
    window._view.set_annotation_mode("ink")
    window._view.read_written()
    assert window._session.annotations == STROKES
