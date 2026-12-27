"""In Edit, the note the mouse rests on is named, with its bar and its beat."""

import pytest
from PySide6.QtCore import QEvent, QPoint
from PySide6.QtGui import QHelpEvent
from PySide6.QtWidgets import QApplication, QToolTip

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

MELODY = r"\relative c' { \time 4/4 \partial 4 c4 | <d fis>4. e8 r2 | \time 6/8 g8 a b c4. }"


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(MELODY), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    shown.toggle_edit_state()
    yield shown
    QToolTip.hideText()
    shown._session.set_text(shown._session._saved)
    shown.close()


def _rest_on(shown, monkeypatch, point: QPoint) -> str:
    """What is shown once the mouse has rested on a point of the score."""
    said = [""]
    monkeypatch.setattr(QToolTip, "showText", lambda _at, words, *_rest: said.append(words))
    monkeypatch.setattr(QToolTip, "hideText", lambda: said.append(""))
    where = shown._view.mapToGlobal(point)
    QApplication.sendEvent(shown._view, QHelpEvent(QEvent.Type.ToolTip, point, where))
    return said[-1]


def _head(shown, index: int, note: int = 0) -> QPoint:
    """A point on a head of an event, or on a rest."""
    view = shown._view
    event = list(shown._document.score.events())[index]
    boxes = [
        box
        for box, event_id, number in view.layout.targets
        if event_id == event.id and number in (note, None)
    ]
    box = boxes[0]
    return view.view_point((box.left + box.right) / 2, box.middle).toPoint()


@pytest.mark.parametrize(
    ("index", "note", "words"),
    [
        (0, 0, "C4 · bar 0, beat 4"),
        (1, 1, "F♯4 · bar 1, beat 1"),
        (2, 0, "E4 · bar 1, beat 2 1/2"),
        (3, 0, "Rest · bar 1, beat 3"),
        (5, 0, "A4 · bar 2, beat 1 1/3"),
        (7, 0, "C5 · bar 2, beat 2"),
    ],
)
def test_the_note_the_mouse_rests_on_is_named(window, monkeypatch, index, note, words):
    assert _rest_on(window, monkeypatch, _head(window, index, note)) == words


def test_nothing_is_said_in_read_off_the_notes_or_when_switched_off(window, monkeypatch):
    note = _head(window, 1)
    assert _rest_on(window, monkeypatch, QPoint(3, 3)) == ""
    window.toggle_edit_state()
    assert _rest_on(window, monkeypatch, note) == "", "in Read a click is about Play"
    window.toggle_edit_state()
    settings.put(settings.TELL_NOTE, False)
    assert _rest_on(window, monkeypatch, note) == ""
