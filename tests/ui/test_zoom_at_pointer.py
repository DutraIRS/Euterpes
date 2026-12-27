"""Ctrl and the wheel keep what is under the pointer where it is on the screen."""

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

LONG = (
    '\\version "2.26.0"\n\\header { title = "A long tune" }\n\\score {\n  \\new PianoStaff <<\n'
    "    \\new Staff \\relative c'' { \\time 4/4 " + "c4 d e f | g f e d | " * 40 + "}\n"
    "    \\new Staff \\fixed c { \\clef bass \\time 4/4 " + "c2 g | e2 g | " * 40 + "}\n"
    "  >>\n}\n"
)


@pytest.fixture(params=[("A4", True), ("fit", True), ("A4", False)], ids=["paper", "fit", "scroll"])
def window(qt, request):
    paper, pages = request.param
    settings.put(settings.SCORE_PAPER, paper)
    settings.put(settings.SCORE_PAGE_MODE, pages)
    settings.put(settings.TEXT_PANEL, False)
    shown = MainWindow(Session(LONG), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    shown.resize(1000, 700)
    shown.show()
    qt.processEvents()
    yield shown
    shown.close()


def _on_screen(shown, point: QPointF) -> QPointF:
    return QPointF(shown._view.mapTo(shown._scroll.viewport(), point.toPoint()))


def _note_in_the_middle(shown) -> int:
    """The note drawn nearest the middle of what the window shows."""
    middle = QPointF(shown._view._sight().center())
    view = shown._view
    return min(
        view.layout.boxes,
        key=lambda event: (view.event_rect(event).center() - middle).manhattanLength(),
    )


def _turn_wheel(shown, point: QPointF, up: bool) -> None:
    where = shown._view.mapToGlobal(point)
    turned = QPoint(0, 120 if up else -120)
    kind = Qt.MouseButton.NoButton, Qt.KeyboardModifier.ControlModifier
    event = QWheelEvent(point, where, QPoint(), turned, *kind, Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(shown._view, event)


@pytest.mark.parametrize("up", [True, False], ids=["larger", "smaller"])
def test_the_note_under_the_pointer_stays_there(window, qt, up):
    view = window._view
    bar = window._scroll.verticalScrollBar()
    bar.setValue(bar.maximum() // 2)
    note = _note_in_the_middle(window)
    point = view.event_rect(note).center()
    before, size = _on_screen(window, point), view.zoom
    for _ in range(3):
        _turn_wheel(window, point, up)
    window.display.settle()
    qt.processEvents()
    assert view.zoom == pytest.approx(size * (1.15**3 if up else 1.15**-3))
    after = _on_screen(window, view.event_rect(note).center())
    assert after.y() == pytest.approx(before.y(), abs=3)
    if view.page_mode and settings.get(settings.SCORE_PAPER) == "A4" and up:
        assert after.x() == pytest.approx(before.x(), abs=3)


@pytest.mark.parametrize("window", [("A4", True)], ids=["paper"], indirect=True)
def test_a_sheet_wider_than_the_window_does_not_slip_sideways_as_it_shrinks(window, qt):
    view = window._view
    view.set_zoom(18.0)
    qt.processEvents()
    for bar in (window._scroll.horizontalScrollBar(), window._scroll.verticalScrollBar()):
        bar.setValue(bar.maximum() // 2)
    note = _note_in_the_middle(window)
    point = view.event_rect(note).center()
    before = _on_screen(window, point)
    view.zoom_at(15.0, point)
    qt.processEvents()
    after = _on_screen(window, view.event_rect(note).center())
    assert (after - before).manhattanLength() <= 4


def test_the_buttons_keep_the_middle(window, qt):
    bar = window._scroll.verticalScrollBar()
    bar.setValue(bar.maximum() // 2)
    note = _note_in_the_middle(window)
    before = _on_screen(window, window._view.event_rect(note).center())
    window.display.zoom(1.3)
    window.display.settle()
    qt.processEvents()
    after = _on_screen(window, window._view.event_rect(note).center())
    middle = window._scroll.viewport().height() / 2
    assert after.y() - middle == pytest.approx((before.y() - middle) * 1.3, abs=4)


def test_the_title_stays_under_the_pointer_too(window, qt):
    view = window._view
    top = view.view_point(view.layout.width / 2, 1.0)
    before = _on_screen(window, top)
    _turn_wheel(window, top, True)
    window.display.settle()
    qt.processEvents()
    after = _on_screen(window, view.view_point(view.layout.width / 2, 1.0))
    assert after.y() == pytest.approx(before.y(), abs=3)


def test_a_score_that_ends_above_the_window_s_foot_just_grows(window, qt):
    window._editor.setPlainText("{ c'4 }")
    window._reread_now()
    qt.processEvents()
    size = window._view.zoom
    window._view.zoom_at(size * 1.2, QPointF(5, 5))
    assert window._view.zoom == pytest.approx(size * 1.2)
    window._session.set_text(window._session._saved)
