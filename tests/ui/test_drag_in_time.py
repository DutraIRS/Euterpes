"""Dragging a note sideways moves it to another beat; the bar still adds up (A19)."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

TEXT = "\\version \"2.26.0\"\n\\relative c'' { \\time 3/4 d4 g, g | a2. | b4 c d | e2. }\n"


@pytest.fixture
def window(qt):
    settings.put(settings.SCORE_PAGE_MODE, False)
    shown = MainWindow(Session(TEXT), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    shown.resize(1300, 700)
    shown.show()
    qt.processEvents()
    shown.toggle_edit_state()
    shown._staff_editor.tool("move")  # the grabby hand carries notes (ADR 9 §3)
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _centre(view, event_id):
    box = view.layout.boxes[event_id]
    return view.view_point((box.left + box.right) / 2, (box.top + box.bottom) / 2).toPoint()


def _drag(window, qt, index, onto):
    view = window._view
    events = list(window._document.score.events())
    start = _centre(view, events[index].id)
    end = _centre(view, events[onto].id)
    end.setY(start.y())  # straight across
    QTest.mousePress(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    QTest.mouseMove(view, end)
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    window._reread_now()
    qt.processEvents()


def _shape(window):
    score = window._document.score
    for bar in score.bars:
        inside = sum(e.length for e in score.events() if bar.start <= e.onset < bar.end)
        assert inside == bar.end - bar.start, f"bar {bar.number} does not add up"
    return ["+".join(n.pitch.name() for n in e.notes) or "r" for e in score.events()]


def test_a_note_dragged_one_beat_right_then_left_moves_and_the_bars_add_up(window, qt):
    assert _shape(window)[:3] == ["D5", "G4", "G4"]
    _drag(window, qt, 0, 1)  # D one beat right, onto the first G
    assert _shape(window)[:3] == ["r", "D5", "G4"]
    _drag(window, qt, 1, 0)  # and back one beat left, onto the rest it left
    assert _shape(window)[:3] == ["D5", "r", "G4"]
    window._editor.undo()
    window._reread_now()
    assert _shape(window)[:3] == ["r", "D5", "G4"], "one Undo takes back one move"


def test_a_drag_up_or_down_still_changes_the_pitch(window, qt):
    view = window._view
    first = next(iter(window._document.score.events()))
    start = _centre(view, first.id)
    end = start + type(start)(3, -round(view.zoom * 2))  # two spaces up, barely across
    QTest.mousePress(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    QTest.mouseMove(view, end)
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    window._reread_now()
    assert _shape(window)[0] not in ("D5", "r")


def test_one_diagonal_drag_moves_a_note_in_time_and_pitch(window, qt):
    view = window._view
    events = list(window._document.score.events())
    start = _centre(view, events[0].id)
    end = _centre(view, events[1].id)
    end.setY(start.y() - round(view.zoom * 1.5))
    QTest.mousePress(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    QTest.mouseMove(view, end)
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    window._reread_now()
    assert _shape(window)[0] == "r"
    assert _shape(window)[1] not in ("D5", "G4", "r")


def test_a_selection_dragged_across_moves_as_a_block(window, qt):
    events = list(window._document.score.events())
    window._staff_editor._choose([events[0].id, events[1].id])
    _drag(window, qt, 0, 1)
    assert _shape(window)[:3] == ["r", "D5", "G4"]
    assert len(window._staff_editor.chosen) == 2
