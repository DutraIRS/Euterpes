"""Panning the score with the middle mouse button, in any direction."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth

MIDDLE = Qt.MouseButton.MiddleButton
NONE = Qt.MouseButton.NoButton


@pytest.fixture
def window(qt):
    from euterpes.ui.main_window import MainWindow

    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(900, 700)
    shown.show()
    shown._view.set_zoom(40.0)  # far bigger than the window, so it scrolls both ways
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _send(view, kind, on_screen, button, buttons):
    """A mouse event at a point of the screen, which stays put while the view scrolls."""
    event = QMouseEvent(
        kind,
        QPointF(view.mapFromGlobal(on_screen)),
        QPointF(on_screen),
        button,
        buttons,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(view, event)


def test_the_middle_button_drags_the_score_both_ways(window, qt):
    view = window._view
    area = window._scroll
    across, down = area.horizontalScrollBar(), area.verticalScrollBar()
    assert across.maximum() > 300 and down.maximum() > 300
    across.setValue(200)
    down.setValue(200)
    qt.processEvents()
    before_text = window._session.text
    start = area.viewport().mapToGlobal(QPoint(400, 300))
    _send(view, QEvent.Type.MouseButtonPress, start, MIDDLE, MIDDLE)
    # Mouse up and to the left: the score follows it, so the view scrolls right and down.
    _send(view, QEvent.Type.MouseMove, start - QPoint(120, 80), NONE, MIDDLE)
    assert (across.value(), down.value()) == (320, 280)
    # And back past where it started: the view scrolls left and up.
    _send(view, QEvent.Type.MouseMove, start + QPoint(50, 30), NONE, MIDDLE)
    assert (across.value(), down.value()) == (150, 170)
    _send(view, QEvent.Type.MouseButtonRelease, start, MIDDLE, NONE)
    _send(view, QEvent.Type.MouseMove, start - QPoint(100, 100), NONE, NONE)
    assert (across.value(), down.value()) == (150, 170)
    assert window._session.text == before_text  # panning writes nothing
