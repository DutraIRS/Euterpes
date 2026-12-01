"""Where a click on the staff puts the playback cursor, and how the pointer says so (A23).

The rule, as the docs give it: stopped or paused, a click on a note, or on the bare staff when it
does not write, moves the playback cursor there and Play starts from it.
"""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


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


def _bare(view, stop_index=4):
    """A point on the first line of music, above the treble staff, beside a moment."""
    system = view.layout.systems[0]
    stop = system.stops[stop_index]
    return view.view_point(stop.x + 0.6, system.staff_tops[0] - 2.5).toPoint(), stop.position


def _note(view):
    event_id, box = next(iter(view.layout.boxes.items()))
    centre = view.view_point((box.left + box.right) / 2, (box.top + box.bottom) / 2)
    return event_id, centre.toPoint()


def test_a_click_on_the_bare_staff_moves_where_play_starts(window, qt):
    view = window._view
    point, position = _bare(view)
    assert position > 0
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
    window._tick()  # the cursor used to snap back here, to where the player was
    qt.processEvents()
    assert float(window._player.written_position()) == pytest.approx(float(position))
    assert float(view._cursor) == pytest.approx(float(position))


def test_a_click_on_a_note_selects_it_and_moves_the_cursor_to_it(window, qt):
    view = window._view
    event_id, point = _note(view)
    onset = next(e.onset for e in window._document.score.events() if e.id == event_id)
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
    window._tick()
    assert window._staff_editor.chosen == [event_id]
    assert float(window._player.written_position()) == pytest.approx(float(onset))


def test_playing_a_click_on_the_bare_staff_does_not_jump(window, qt):
    view = window._view
    window._player_toggle()
    point, position = _bare(view)
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
    window._tick()
    assert window._player.written_position() < position
    window._player_stop()


def test_the_pointer_shows_what_a_click_will_do(window):
    view = window._view
    window.toggle_edit_state()  # the cross is an Edit-state pointer (ED1)
    point, _position = _bare(view)
    _event, on_note = _note(view)
    assert view.hover_shape(point) is None  # the arrow, never a text cursor: moves Play
    assert view.hover_shape(on_note) is None  # the arrow: selects
    window._staff_editor.command("value 4")  # an armed value tool writes
    assert view.hover_shape(point) is Qt.CursorShape.CrossCursor  # writes a note

    # Wayland does not let QtTest warp the real pointer; deliver the move to the widget.
    def move_pointer(position):
        event = QMouseEvent(
            QEvent.Type.MouseMove,
            QPointF(position),
            QPointF(view.mapToGlobal(position)),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(view, event)

    move_pointer(point)
    assert view.cursor().shape() is Qt.CursorShape.CrossCursor
    window._staff_editor.command("disarm")
    move_pointer(point + QPoint(1, 0))
    assert view.cursor().shape() is Qt.CursorShape.ArrowCursor
