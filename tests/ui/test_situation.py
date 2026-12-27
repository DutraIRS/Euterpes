"""The bottom bar says what a click on the staff does now, for as long as it does (ADR 9 §3)."""

import pytest

from euterpes.core.symbols import GROUPS
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui import staff_tools
from euterpes.ui.brief_label import BriefLabel
from euterpes.ui.main_window import MainWindow
from euterpes.ui.nav_rail import PRACTICE, TUNER, WRITE
from euterpes.ui.score_view import load_music_font
from euterpes.ui.transport_bar import ROOM_FOR_BOTH, SAME_MOMENT_MS, TransportBar
from tests.fakes import FakeClock, RecordingSynth

MELODY = r"\relative c' { \time 4/4 c4 d e f | g2 r2 }"
READING = "Read: a click sets where Play starts; E edits"
EDITING = "Edit: a click selects; E returns to Read"


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(MELODY), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1440, 800)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


@pytest.fixture
def bar(qt):
    shown = TransportBar()
    shown.resize(ROOM_FOR_BOTH, shown.sizeHint().height())
    shown.show()
    yield shown
    shown.close()


def _said(shown):
    shown._tick()
    return shown._bar.situation


def _events(shown):
    return list(shown._document.score.events())


def test_the_bar_says_read_or_edit_and_the_tool_in_hand_by_name(window):
    editor = window._staff_editor
    assert _said(window) == READING
    editor.toggle_edit_state()
    assert _said(window) == EDITING
    editor.tool("value 2")
    assert _said(window).startswith("Quarter note: click a place to write")
    assert window._bar._situation.property("armed") is True
    editor.tool("value 2")
    assert _said(window) == EDITING, "a second click on the tool puts it down"
    assert window._bar._situation.property("armed") is False


def test_a_span_says_which_of_its_two_notes_it_waits_for(window):
    editor = window._staff_editor
    editor.toggle_edit_state()
    editor.tool("legato")
    assert _said(window).startswith("Legato: click the note it starts on")
    window._view.note_pressed.emit(_events(window)[0].id, 0)
    assert _said(window).startswith("Legato: now click the note it ends on")
    window._view.note_pressed.emit(_events(window)[2].id, 0)
    assert _said(window).startswith("Legato: click the note it starts on"), "ready for another"


def test_chosen_bars_are_said_until_they_are_let_go(window):
    editor = window._staff_editor
    editor.toggle_edit_state()
    editor.tool("bar all")
    assert _said(window).startswith("Bars, every staff armed")
    editor.bars.pick(1, None, reach=False)
    assert _said(window).startswith("Bar 2 of 2")
    editor.command("cancel")  # puts the tool down
    editor.command("cancel")  # lets the bars go
    assert _said(window) == EDITING


def test_the_annotation_tools_are_said_too(window):
    window.arm_annotation("ink")
    assert _said(window).startswith("Freehand: draw on the score")
    window.arm_annotation("select")
    assert _said(window).startswith("Annotations: click one to choose it")


def test_the_words_are_only_where_there_is_a_staff_to_click(window):
    window.show_page(TUNER)
    assert _said(window) == ""
    window.show_page(PRACTICE)
    assert _said(window) == READING
    window._staff_editor.locked = True  # as in a practice run
    assert _said(window) == ""
    window._staff_editor.locked = False
    window.show_page(WRITE)
    assert _said(window) == READING


def test_a_message_stands_beside_the_situation_or_in_its_place(bar):
    bar.show_situation(READING)
    bar.flash("Saved")
    assert bar._message.isVisible() and bar._situation.isVisible()
    bar.resize(ROOM_FOR_BOTH - 1, bar.height())
    assert bar._message.isVisible() and not bar._situation.isVisible()
    bar._message_over()
    assert not bar._message.isVisible() and bar._situation.isVisible()


def test_a_change_of_situation_ends_an_older_message_only(bar, monkeypatch):
    bar.show_situation(READING)
    bar.flash("Press E to change the score")
    bar.show_situation(EDITING)
    assert bar.message, "said in the same moment: still news"
    monkeypatch.setattr(bar._message_age, "elapsed", lambda: SAME_MOMENT_MS + 1)
    bar.show_situation(READING)
    assert bar.message == ""


def test_long_words_take_two_lines_and_never_a_taller_bar(bar):
    height = bar.sizeHint().height()
    bar.show_situation("word " * 80)
    assert bar.sizeHint().height() == height
    assert bar._situation.text().count("\n") == 1 and bar._situation.text().endswith("…")
    assert bar._situation.toolTip() == bar.situation == "word " * 80


def test_words_that_fit_are_left_whole(qt):
    label = BriefLabel()
    label.resize(600, 40)
    label.say("A few words")
    assert label.text() == "A few words"
    label.say("")
    assert label.text() == ""


def test_every_tool_is_named_in_words():
    commands = [s.command for group in GROUPS for s in group if staff_tools.armable(s.command)]
    for command in (*commands, "text dolcissimo", "tempo Andante 4 = 70", "time 7/16"):
        assert staff_tools.tool_name(command) != command
