"""Every mouse pointer says the truth: the text cursor appears only where text is typed."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPointF, Qt
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QComboBox,
    QLineEdit,
    QPlainTextEdit,
    QTextEdit,
    QWidget,
)

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.nav_rail import PAGES
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth

TEXT_INPUTS = (QLineEdit, QPlainTextEdit, QTextEdit, QAbstractSpinBox, QComboBox)


@pytest.fixture
def window(qt):
    settings.put(settings.SCORE_PAGE_MODE, False)
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1300, 800)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _is_typed_into(widget: QWidget) -> bool:
    """Whether a widget, or the one it is the viewport or line edit of, takes typed text."""
    parent = widget
    while parent is not None:
        if isinstance(parent, TEXT_INPUTS):
            return True
        parent = parent.parentWidget()
    return False


def test_no_widget_shows_the_text_cursor_unless_text_is_typed_into_it(window, qt):
    for index in range(len(PAGES)):
        window.show_page(index)
        qt.processEvents()
        for widget in window.findChildren(QWidget):
            if widget.cursor().shape() is Qt.CursorShape.IBeamCursor:
                assert _is_typed_into(widget), f"{type(widget).__name__} shows a text cursor"


@pytest.mark.parametrize("armed", [None, "value 4", "move"])
def test_no_point_of_the_score_shows_the_text_cursor_whatever_is_armed(window, armed):
    if armed is not None:
        window.toggle_edit_state()
        window._staff_editor.command(armed)  # the armed tool shows what a click does
    view = window._view
    seen = set()
    for x in range(0, view.width(), 23):
        for y in range(0, min(view.height(), 700), 17):
            seen.add(view.hover_shape(QPointF(x, y)))
    assert Qt.CursorShape.IBeamCursor not in seen
    assert seen <= {
        None,
        Qt.CursorShape.CrossCursor,
        Qt.CursorShape.PointingHandCursor,
        Qt.CursorShape.OpenHandCursor,
    }
    if armed != "value 4":
        assert Qt.CursorShape.CrossCursor not in seen, "nothing is written here"


def test_the_metronome_stick_shows_an_open_hand_and_a_closed_one_while_held(window, qt):
    from PySide6.QtCore import QPoint
    from PySide6.QtTest import QTest

    stick = window._metronome.pendulum
    assert stick.cursor().shape() is Qt.CursorShape.OpenHandCursor
    window.show_page(3)
    qt.processEvents()
    centre = stick.rect().center() + QPoint(0, -20)
    QTest.mousePress(stick, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, centre)
    assert stick.cursor().shape() is Qt.CursorShape.ClosedHandCursor
    QTest.mouseRelease(stick, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, centre)
    assert stick.cursor().shape() is Qt.CursorShape.OpenHandCursor
    window._metronome.stop()
