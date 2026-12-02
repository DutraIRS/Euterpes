"""A dragged note registers the moment the mouse is let go, with no further click."""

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


def _open(qt, paged=False):
    settings.put(settings.SCORE_PAGE_MODE, paged)
    shown = MainWindow(Session(TEXT), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    shown.resize(1300, 700)
    shown.show()
    qt.processEvents()
    shown.toggle_edit_state()  # these drags change the score: Edit state, not Read
    shown._staff_editor.tool("move")  # the grabby hand carries notes (ADR 9 §3)
    return shown


def _start(shown):
    view = shown._view
    first = next(iter(shown._document.score.events()))
    box = view.layout.boxes[first.id]
    return view.view_point((box.left + box.right) / 2, (box.top + box.bottom) / 2).toPoint()


def _release(shown, *points):
    view = shown._view
    QTest.mousePress(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, points[0])
    for point in points[1:]:
        QTest.mouseMove(view, point)
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, points[-1])


def _names(shown):
    return [e.notes[0].pitch.name() for e in shown._document.score.events() if e.notes]


def _close(shown):
    shown._session.set_text(shown._session._saved)
    shown.close()


@pytest.mark.parametrize("paged", [False, True])
def test_the_dragged_note_is_written_on_release_without_another_click(qt, paged):
    shown = _open(qt, paged)
    try:
        start = _start(shown)
        end = start + type(start)(2, -round(shown._view.zoom * 2))
        assert _names(shown)[0] == "D5"
        _release(shown, start, end)  # no _reread_now(): this is all the mouse did
        assert _names(shown)[0] != "D5"
        assert shown._view._drag is None
        assert shown._staff_editor.chosen, "the dragged note stays selected"
    finally:
        _close(shown)


def test_a_drag_that_ends_mostly_across_moves_in_time_and_keeps_the_pitch_if_level(qt):
    shown = _open(qt)
    try:
        start = _start(shown)
        zoom = shown._view.zoom
        climb = start + type(start)(0, -round(zoom * 1.5))  # the ghost climbs three steps
        drift = start + type(start)(round(zoom * 4), -round(zoom * 0.5))  # then drifts sideways
        _release(shown, start, climb, drift)
        events = [e for e in shown._document.score.events() if e.notes]
        assert events[0].notes[0].pitch.name() == "D5"  # half a space is no change of pitch
        assert events[0].onset > 0  # the note went to a later beat
    finally:
        _close(shown)
