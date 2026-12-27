"""Why a click did nothing is said at the hand, not only in the corner of the window."""

import pytest
from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QWidget

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.pointer_tag import HAND_MS, WIDEST, PointerTag
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

MELODY = r"\relative c' { \time 4/4 c4 d e f | g2 r2 }"
SIGHT = QRect(0, 0, 800, 600)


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


@pytest.fixture
def tag(qt):
    view = QWidget()
    view.resize(800, 600)
    view.show()
    yield PointerTag(view)
    view.close()


def _click(window, index):
    event = list(window._document.score.events())[index]
    point = window._view.event_rect(event.id).center().toPoint()
    QTest.mouseClick(window._view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
    return point


def test_the_first_note_clicked_in_read_is_told_how_to_change_the_score_once(window):
    _click(window, 0)
    tag = window._view._tag
    assert tag.isVisible() and tag.text() == "Read: a click sets where Play starts; E edits"
    _click(window, 1)
    assert not tag.isVisible()


def test_a_refusal_is_told_at_the_notes_chosen_and_in_the_bar(window):
    _click(window, 1)
    window._staff_editor.command("delete")
    tag = window._view._tag
    assert tag.isVisible() and tag.text() == window._bar.message == "Press E to change the score"


def test_a_slur_asks_for_its_last_note_at_the_first(window):
    editor = window._staff_editor
    editor.toggle_edit_state()
    editor.tool("legato")
    point = _click(window, 0)
    tag = window._view._tag
    assert tag.isVisible() and tag.text().startswith("Legato: now click the note it ends on")
    near = tag.geometry().topLeft() - point
    assert max(abs(near.x()), abs(near.y())) < 60
    _click(window, 2)
    assert not tag.isVisible(), "done: the words go with the next click"


def test_the_tag_lets_clicks_through(tag):
    assert tag.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)


def test_the_tag_stands_beside_the_click_just_made(tag):
    tag.hand_at(QPointF(100, 100))
    tag.say("There is no room", SIGHT, QRectF(500, 500, 10, 10))
    assert tag.x() > 100 and tag.y() > 100 and tag.x() < 200


def test_after_a_key_it_stands_beside_the_notes_chosen(tag, monkeypatch):
    tag.hand_at(QPointF(100, 100))
    monkeypatch.setattr(tag._since, "elapsed", lambda: HAND_MS + 1)
    tag.say("There is no room", SIGHT, QRectF(300, 300, 10, 10))
    assert tag.x() > 300 and tag.y() > 300


def test_it_is_not_shown_where_nothing_it_is_about_is_in_sight(tag):
    tag.say("There is no room", SIGHT, None)
    assert not tag.isVisible()
    tag.say("There is no room", SIGHT, QRectF(300, 900, 10, 10))
    assert not tag.isVisible()


def test_it_stays_whole_at_the_edges_and_folds_long_words(tag):
    tag.hand_at(QPointF(790, 590))
    tag.say("words " * 30, SIGHT, None)
    assert SIGHT.contains(tag.geometry())
    assert tag.width() == WIDEST and tag.height() > 2 * tag.fontMetrics().height()
