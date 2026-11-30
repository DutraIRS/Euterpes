"""The Bar tools with the mouse: ⊕ on the bar lines, and a bar dragged to another place."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

PIANO = (
    r"\new PianoStaff << \new Staff \relative c' { c1 | d1 | e1 } "
    r"\new Staff { \clef bass c1 | d1 | e1 } >>"
)


@pytest.fixture
def window(qt):
    shown = MainWindow(Session(PIANO), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    shown.resize(1400, 900)
    shown.show()
    qt.processEvents()
    shown.toggle_edit_state()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _upper(window):
    return [e.notes[0].pitch.name() if e.notes else "r" for e in _events(window, 0)]


def _lower(window):
    return [e.notes[0].pitch.name() if e.notes else "r" for e in _events(window, 1)]


def _events(window, staff):
    return [e for v in window._document.score.staves[staff].voices for e in v.events]


def _on_screen(window, x, y):
    """The view's point for a point of the layout."""
    view = window._view
    pane = view._panes[0]
    return QPoint(round(x * view._zoom + pane.dx), round(y * view._zoom + pane.dy))


def _in_bar(window, index, staff=0):
    """A point of the view on the empty end of a bar of a staff."""
    view = window._view
    lines = view._layout.barlines([bar.start for bar in view._score.bars])
    _number, system, right = lines[index + 1]
    top = view._layout.systems[system].staff_tops[staff]
    return _on_screen(window, right - 1.0, top + 2.0)


def test_the_plus_signs_show_only_with_a_bar_tool_one_for_each_bar_line(window):
    view, editor = window._view, window._staff_editor
    assert not view.bar_armed()
    editor.tool("bar all")
    shown = view._bar_handles()
    assert [h.index for h in shown] == [0, 1, 2, 3] and {h.staff for h in shown} == {None}
    assert [h.x for h in shown] == sorted(h.x for h in shown)
    editor.tool("bar one")
    assert [h.staff for h in view._bar_handles()] == [0, 1] * 4


@pytest.mark.parametrize(
    ("tool", "handle", "upper", "lower"),
    [
        ("bar all", (1, None), ["C4", "r", "D4", "E4"], ["C3", "r", "D3", "E3"]),
        ("bar all", (3, None), ["C4", "D4", "E4", "r"], ["C3", "D3", "E3", "r"]),
        ("bar one", (1, 1), ["C4", "D4", "E4", "r"], ["C3", "r", "D3", "E3"]),
    ],
)
def test_a_click_on_a_plus_sign_writes_an_empty_bar_there(window, tool, handle, upper, lower):
    window._staff_editor.tool(tool)
    found = next(h for h in window._view._bar_handles() if (h.index, h.staff) == handle)
    QTest.mouseClick(
        window._view, Qt.MouseButton.LeftButton, pos=_on_screen(window, found.x, found.y)
    )
    window._reread_now()
    assert (_upper(window), _lower(window)) == (upper, lower)
    window._editor.undo()
    window._reread_now()
    assert _upper(window) == ["C4", "D4", "E4"]


def test_a_click_in_a_bar_chooses_it(window):
    window._staff_editor.tool("bar all")
    QTest.mouseClick(window._view, Qt.MouseButton.LeftButton, pos=_in_bar(window, 1))
    assert window._staff_editor.chosen_bars() == (1, 1)


def _drag(window, start, end):
    view = window._view
    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=start)
    for point in (QPointF(start + end) / 2, QPointF(end)):
        QTest.mouseMove(view, point.toPoint())
        view._drag_bar(point)  # offscreen, a held button is not always reported by a move
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=end)
    window._reread_now()


def test_a_bar_dragged_onto_another_takes_its_place_on_every_staff(window):
    window._staff_editor.tool("bar all")
    _drag(window, _in_bar(window, 0), _in_bar(window, 2))
    assert _upper(window) == ["D4", "E4", "C4"] and _lower(window) == ["D3", "E3", "C3"]


def test_with_one_staff_a_dragged_bar_moves_on_that_staff_alone(window):
    window._staff_editor.tool("bar one")
    _drag(window, _in_bar(window, 2, staff=1), _in_bar(window, 0, staff=1))
    assert _upper(window) == ["C4", "D4", "E4"] and _lower(window) == ["E3", "C3", "D3"]


def test_bars_chosen_together_are_dragged_together(window):
    editor = window._staff_editor
    editor.tool("bar all")
    editor._pick_bar(0, None, reach=False)
    editor._pick_bar(1, None, reach=True)
    _drag(window, _in_bar(window, 1), _in_bar(window, 2))
    assert _upper(window) == ["E4", "C4", "D4"]
