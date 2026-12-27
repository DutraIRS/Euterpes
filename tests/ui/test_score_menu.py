"""The menu a right-click opens on the score while no tool is in hand."""

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QContextMenuEvent, QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMenu

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.nav_rail import PRACTICE
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

MELODY = "\\relative c' {\n  c4 d e f | g a b c | r2 d2 | e1 |\n}\n"
MOUSE = QContextMenuEvent.Reason.Mouse
KEYBOARD = QContextMenuEvent.Reason.Keyboard

PLAYING = ["Play from here", "Loop from here", "Loop to here"]
WRITING = ["Transpose…", "Lyrics", "Make a rest", "Duplicate"]


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(MELODY), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _point(shown, index: int) -> QPoint:
    """The middle of a note or rest."""
    event = list(shown._document.score.events())[index]
    return shown._view.event_rect(event.id).center().toPoint()


def _open_menus(shown) -> list[QMenu]:
    return [menu for menu in shown._view.findChildren(QMenu) if menu.isVisible()]


def _menu(shown, point: QPoint, reason=MOUSE) -> dict[str, object]:
    """What a right-click, or the menu key, offers there: each item by its words."""
    view = shown._view
    where = view.mapToGlobal(point)
    for old in _open_menus(shown):
        old.close()
    if reason is MOUSE:
        right = Qt.MouseButton.RightButton
        for kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
            event = QMouseEvent(
                kind, QPointF(point), QPointF(where), right, right, Qt.KeyboardModifier.NoModifier
            )
            QApplication.sendEvent(view, event)
    QApplication.sendEvent(view, QContextMenuEvent(reason, point, where))
    items = [i for menu in _open_menus(shown) for i in menu.actions() if not i.isSeparator()]
    return {item.text().split("\t")[0].replace("&", ""): item for item in items}


def test_in_read_it_plays_loops_and_goes_to_practice(window):
    offered = _menu(window, _point(window, 5))
    assert list(offered) == [*PLAYING, "Practice this piece"]
    offered["Practice this piece"].trigger()
    assert window._page == PRACTICE
    assert list(_menu(window, _point(window, 5))) == PLAYING, "it is open already"


def test_in_edit_it_works_on_the_note_clicked(window):
    window.toggle_edit_state()
    offered = _menu(window, _point(window, 1))
    assert list(offered) == [*PLAYING, *WRITING]
    offered["Make a rest"].trigger()
    assert "c4 r e f" in window._document.text


def test_play_starts_at_the_note_and_goes_on_from_another(window):
    bars = window._document.score.bars
    events = list(window._document.score.events())
    _menu(window, _point(window, 5))["Play from here"].trigger()
    assert window._player.playing
    assert window._player.written_position() == events[5].onset
    _menu(window, _point(window, 10))["Play from here"].trigger()
    assert window._player.playing
    assert window._player.written_position() == bars[3].start


def test_a_loop_is_made_of_a_start_and_an_end(window):
    bars = window._document.score.bars

    def loop() -> tuple[int, int]:
        start, end = window._view.loop
        return (
            next(bar.number for bar in bars if bar.start == start),
            next(bar.number for bar in bars if bar.end == end),
        )

    _menu(window, _point(window, 5))["Loop from here"].trigger()
    assert loop() == (2, 4), "to the end of the piece"
    _menu(window, _point(window, 9))["Loop to here"].trigger()
    assert loop() == (2, 3)
    _menu(window, _point(window, 10))["Loop from here"].trigger()
    assert loop() == (4, 4), "past its end the loop goes to the end of the piece again"
    _menu(window, _point(window, 5))["Loop to here"].trigger()
    assert loop() == (1, 2), "before its start it begins with the piece"


def test_the_click_that_puts_a_tool_down_opens_nothing(window):
    window.toggle_edit_state()
    editor = window._staff_editor
    editor.tool("mark staccato")
    assert editor.armed == "mark staccato"
    assert _menu(window, _point(window, 1)) == {}
    assert editor.armed is None
    assert list(_menu(window, _point(window, 1))) == [*PLAYING, *WRITING]
    window._view.set_annotation_mode("ink")
    assert _menu(window, _point(window, 1)) == {}
    assert window._view.annotation_mode is None


def test_the_notes_selected_stay_so_when_the_click_is_on_one(window):
    window.toggle_edit_state()
    editor = window._staff_editor
    ids = [event.id for event in window._document.score.events()]
    editor._choose(ids[:3])
    offered = _menu(window, _point(window, 1))
    assert editor.chosen == ids[:3]
    offered["Make a rest"].trigger()
    assert "r4 r r f" in window._document.text
    _menu(window, _point(window, 5))
    assert editor.chosen == [ids[5]]


def test_a_bar_selected_is_not_taken_out_by_make_a_rest(window):
    window.toggle_edit_state()
    editor = window._staff_editor
    bars = len(window._document.score.bars)
    editor.bars.select_of(next(iter(window._document.score.events())).id, this_staff=True)
    assert editor.bars.scope is not None
    _menu(window, _point(window, 1))["Make a rest"].trigger()
    assert len(window._document.score.bars) == bars


def test_a_rest_is_only_repeated_and_the_blank_of_a_bar_only_played(window):
    window.toggle_edit_state()
    offered = _menu(window, _point(window, 8))
    assert [words for words in WRITING if offered[words].isEnabled()] == ["Duplicate"]
    blank = _point(window, 10) + QPoint(60, 0)
    assert list(_menu(window, blank)) == PLAYING
    assert _menu(window, QPoint(3, 3)) == {}


def test_the_menu_key_opens_it_at_the_note_selected(window):
    window.toggle_edit_state()
    assert _menu(window, QPoint(3, 3), KEYBOARD) == {}
    window._staff_editor._choose([list(window._document.score.events())[1].id])
    offered = _menu(window, QPoint(3, 3), KEYBOARD)
    offered["Make a rest"].trigger()
    assert "c4 r e f" in window._document.text


def test_a_menu_is_freed_once_it_closes(window, qt):
    for index in (0, 1, 2):
        _menu(window, _point(window, index))
        QTest.keyClick(_open_menus(window)[0], Qt.Key.Key_Escape)
        qt.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert window._view.findChildren(QMenu) == []


def test_nothing_is_offered_during_a_practice_run(window):
    window._staff_editor.locked = True
    assert _menu(window, _point(window, 1)) == {}
