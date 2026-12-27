"""The real main window, offscreen: reading the text, clicking notes, playing, files."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QLabel, QMenu, QPushButton

from euterpes import app as application
from euterpes import settings
from euterpes.adapters.updates import Update
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.export_checks import ask_save_path
from euterpes.ui.main_window import MainWindow
from euterpes.ui.nav_rail import LIBRARY, PAGES, WRITE
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    clock = FakeClock(10.0)
    synth = RecordingSynth()
    shown = MainWindow(Session(minuet()), Player(clock, synth), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    yield shown, clock, synth
    shown._session.set_text(shown._session._saved)  # nothing unsaved: close without asking
    shown.close()


def test_the_welcome_score_is_read_and_laid_out(window):
    shown, _clock, _synth = window
    assert len(shown._document.score.staves) == 2
    assert shown._view.layout is not None
    assert shown._view.layout.systems


def test_the_solo_menu_hears_one_staff_until_another_piece_is_opened(window):
    shown, _clock, _synth = window
    menu = next(menu for menu in shown.findChildren(QMenu) if menu.title() == "S&olo")

    def listed():
        menu.aboutToShow.emit()
        return {action.text(): action for action in menu.actions()}

    assert list(listed()) == ["All parts", "Right hand", "Left hand"]
    listed()["Left hand"].trigger()
    assert shown._player.solo == 1
    assert listed()["Left hand"].isChecked()
    listed()["All parts"].trigger()
    assert shown._player.solo is None
    listed()["Right hand"].trigger()
    shown.files.show_text(minuet())
    assert shown._player.solo is None


def test_the_view_menu_ticks_what_is_shown_however_it_came_to_be(window):
    """The ticks were set once, so a click could turn off the view it then ticked."""
    shown, _clock, _synth = window
    menus = {menu.title(): menu for menu in shown.findChildren(QMenu)}

    def ticked(title):
        menus[title].aboutToShow.emit()
        return [action.text() for action in menus[title].actions() if action.isChecked()]

    shown.display.set_page_mode(True)  # as startup, the ribbon and Options do
    assert ticked("&View") == ["Show one &page at a time"]
    shown.display.set_follow_mode(True)
    assert ticked("&View") == ["&Follow the cursor on one line"]
    shown.display.set_follow_mode(False)
    assert ticked("&View") == []

    first = ticked("Theme of the &score")
    settings.put(settings.SCORE_THEME, "black")
    assert ticked("Theme of the &score") != first


def test_an_export_is_offered_under_the_name_of_an_unsaved_piece(window):
    shown, _clock, _synth = window
    shown._session.new(minuet(), title="AC/DC: what?")
    assert shown.files.exported().name == "AC DC what"
    shown._session.new("{ c'4 }")
    assert shown.files.exported().name == "score"


def test_the_same_spacing_again_does_not_engrave_the_score_anew(window):
    shown, _clock, _synth = window
    laid = shown._view.layout
    shown.display.apply_preferences()  # what closing Options does, Cancel included
    assert shown._view.layout is laid
    shown._view.set_constant_speed(True)
    assert shown._view.layout is not laid


def test_typing_changes_the_score(window, qt):
    shown, _clock, _synth = window
    shown._editor.setPlainText(r"\relative c'' { c4 d e f g1 }")
    shown._reread_now()
    assert len(shown._document.score.staves) == 1
    assert "*" in shown.windowTitle()


def test_the_text_slides_away_and_comes_back_and_is_remembered(window, qt):
    shown, _clock, _synth = window
    assert shown._editor.isVisible()
    shown.show_text_panel(None)
    qt.processEvents()
    assert not shown._editor.isVisible()
    assert settings.get(settings.TEXT_PANEL) is False
    shown.show_text_panel(True)
    qt.processEvents()
    assert shown._editor.isVisible()
    assert shown._side.splitter.sizes()[0] >= 80


def test_the_text_comes_back_at_the_width_it_left_with(window, qt):
    shown, _clock, _synth = window
    sizes = shown._side.splitter.sizes()
    shown._side.splitter.setSizes([300, sum(sizes[:2]) - 300, *sizes[2:]])
    qt.processEvents()
    left_with = shown._side.splitter.sizes()[0]
    shown.show_text_panel(False)
    qt.processEvents()
    shown.show_text_panel(True)
    qt.processEvents()
    assert abs(shown._side.splitter.sizes()[0] - left_with) <= 2


def test_the_window_shrinks_below_any_page_the_tuner_asks_for(window, qt):
    """The regression: the tuner's 726px minimum flowed through the stack into the window.

    The pages ride in scroll areas now, so the window's floor sits below its tallest
    page: that page scrolls instead of sizing the window.
    """
    shown, _clock, _synth = window
    floor = shown.minimumSizeHint().height()
    needed = floor + 400  # taller than the window needs, whatever the fonts make of it
    shown._tuner.setMinimumHeight(needed)
    qt.processEvents()
    assert shown.minimumSizeHint().height() == floor
    shown.resize(900, 1)  # as small as it goes
    qt.processEvents()
    assert shown.height() < needed


def test_each_rail_button_opens_its_own_page_and_composition_is_on_the_ribbon(window):
    shown, _clock, _synth = window
    names = [name for name, _glyph, _tip in PAGES]
    assert "Composition" not in names  # its tools are in the Score tab's Instruments group
    shown._nav.button_for(LIBRARY).click()
    assert shown.page == LIBRARY


def test_the_instruments_window_follows_the_score_while_open_and_catches_up_when_opened(window):
    shown, _clock, _synth = window
    staves = shown._instruments._staff
    shown.instruments_dialog()
    assert staves.count() == len(shown._document.score.staves)
    shown.staves.insert_staff("Cello")  # while it is open
    assert staves.count() == len(shown._document.score.staves)
    shown._instruments.close()
    before = staves.count()
    shown.staves.insert_staff("Flute")
    assert staves.count() == before  # a window nobody sees is not rebuilt at each edit
    shown.instruments_dialog()
    assert staves.count() == len(shown._document.score.staves) == before + 1
    shown._instruments.close()


def test_adding_an_instrument_adds_a_staff_beside_the_piano(window):
    shown, _clock, _synth = window
    shown.staves.insert_staff("Cello")
    score = shown._document.score
    assert len(score.staves) == 3
    assert [group.staves for group in score.groups] == [(0, 1)]
    assert shown.page == WRITE
    shown._editor.undo()
    shown._reread_now()
    assert len(shown._document.score.staves) == 2  # one step, taken back by Undo


def test_clicking_a_range_result_selects_its_note_on_the_write_page(window):
    shown, _clock, _synth = window
    first = next(shown._document.score.events())
    shown.staves.show_note(first.id)
    assert shown.page == WRITE
    selected = shown._editor.textCursor()
    assert selected.selectionStart() == first.span.start


def test_opening_a_library_piece_loads_it_as_a_new_unsaved_score(window):
    shown, _clock, _synth = window
    shown.files.open_from_library(r"\relative c'' { c4 d e f g1 }", "A Piece")
    assert len(shown._document.score.staves) == 1
    assert shown.page == WRITE
    assert shown._session.path is None
    assert not shown._session.dirty  # the piece is safe in the library until it is edited
    assert shown.windowTitle().startswith("A Piece")


@pytest.mark.parametrize(("answer", "opened"), [("Cancel", False), ("Discard", True)])
def test_opening_a_library_piece_over_unsaved_changes_asks_first(
    window, monkeypatch, answer, opened
):
    from PySide6.QtWidgets import QMessageBox

    shown, _clock, _synth = window
    asked = []

    def question(*_args, **_kwargs):
        asked.append(True)
        return getattr(QMessageBox.StandardButton, answer)

    monkeypatch.setattr(QMessageBox, "question", question)
    shown._editor.setPlainText(shown._editor.toPlainText() + " % edited")
    shown.files.open_from_library(r"\relative c'' { c4 d e f g1 }", "A Piece")
    assert asked == [True]
    assert shown.windowTitle().startswith("A Piece") is opened
    assert ("% edited" in shown._editor.toPlainText()) is not opened


def test_clicking_a_note_selects_its_text(window):
    shown, _clock, _synth = window
    first = next(shown._document.score.events())
    shown._note_clicked(first.id)
    selected = shown._editor.textCursor()
    assert selected.selectionStart() == first.span.start
    assert selected.selectionEnd() == first.span.end


def test_clicking_a_note_of_an_included_file_leaves_the_text_cursor(window, tmp_path):
    shown, _clock, _synth = window
    (tmp_path / "notes.ily").write_text("melody = { c'4 d' }\n", encoding="utf-8")
    (tmp_path / "main.ly").write_text('\\include "notes.ily"\n{ \\melody }\n', encoding="utf-8")
    shown._session.open(tmp_path / "main.ly")
    shown._editor.setPlainText(shown._session.text)
    shown._reread_now()
    before = shown._editor.textCursor().position()
    second = list(shown._document.score.events())[1]
    shown._note_clicked(second.id)  # raised OverflowError: its text is past the score's own
    assert shown._editor.textCursor().position() == before
    assert shown._view._selected == {second.id}


def test_moving_the_text_cursor_highlights_the_note(window):
    shown, _clock, _synth = window
    first = next(shown._document.score.events())
    cursor = shown._editor.textCursor()
    cursor.setPosition(first.span.start)
    shown._editor.setTextCursor(cursor)
    assert shown._view._selected == {first.id}


def test_play_sends_notes_and_moves_the_cursor(window):
    shown, clock, synth = window
    shown._player_toggle()
    for _ in range(30):
        shown._tick()
        clock.advance(1 / 60)
    assert synth.of("on")
    assert shown._view._cursor is not None and shown._view._cursor > 0
    shown._player_stop()


def test_an_emoji_before_a_problem_moves_neither_its_line_nor_the_way_to_the_next(window):
    shown, _clock, _synth = window
    shown._editor.setPlainText("{ %{ 🎵🎵🎵🎵🎵 %} x y c'4 }")
    shown._reread_now()
    marked = [each.cursor.selectedText() for each in shown._editor.extraSelections()]
    assert marked == ["x", "y"]
    visited = []
    for _again in range(3):
        shown.next_problem()
        visited.append(shown._editor.textCursor().selectedText())
    assert visited == ["x", "y", "x"]


def test_the_problems_are_walked_backwards_with_shift_and_from_their_window(window, qt):
    shown, _clock, _synth = window
    shown._editor.setPlainText("{ x c4 y d z }")
    shown._reread_now()
    qt.processEvents()
    visited = []

    def click(modifier=Qt.KeyboardModifier.NoModifier):
        QTest.mouseClick(shown._bar._problems, Qt.MouseButton.LeftButton, modifier)
        visited.append(shown._editor.textCursor().selectedText())

    shown._editor.moveCursor(QTextCursor.MoveOperation.Start)
    click(Qt.KeyboardModifier.ShiftModifier)
    click(Qt.KeyboardModifier.ShiftModifier)
    click()
    click()
    assert visited == ["z", "y", "z", "x"]
    before, after = shown.dialogs._problem.others
    before.click()
    assert shown._editor.textCursor().selectedText() == "z"
    before.click()
    assert shown._editor.textCursor().selectedText() == "y"
    after.click()
    assert shown._editor.textCursor().selectedText() == "z"
    shown._editor.setPlainText("{ x c4 }")
    shown._reread_now()
    shown.next_problem()
    assert not before.isEnabled() and not after.isEnabled(), "there is no other"


def test_problems_are_underlined_counted_and_visited(window):
    shown, _clock, _synth = window
    shown._editor.setPlainText("{ c4 x d }")
    shown._reread_now()
    assert shown._bar.problems == 1
    offset = shown._editor.toPlainText().index("x")
    assert "x is not a note name" in shown._editor.problem_at(offset).text()
    shown.next_problem()
    cursor = shown._editor.textCursor()
    assert (cursor.selectionStart(), cursor.selectionEnd()) == (offset, offset + 1)
    assert "x is not a note name" in shown._bar.message
    shown._editor.setPlainText("{ c4 d }")
    shown._reread_now()
    assert shown._bar.problems == 0


def test_saving_and_opening(window, tmp_path):
    shown, _clock, _synth = window
    target = tmp_path / "piece.ly"
    assert shown.files.write(target)
    assert target.read_text(encoding="utf-8") == shown._editor.toPlainText()
    target.write_text(r"\relative { a'4 b c2 }", encoding="utf-8")
    shown.open_path(target)
    assert shown._editor.toPlainText() == r"\relative { a'4 b c2 }"


@pytest.mark.parametrize(
    "data",
    [
        b"{ c'4 }\r\n% x\r\n",
        b'\xef\xbb\xbf\\version "2.24.0"\n{ c\'4 }\n',
        "{ c'4 } % a b\n".encode(),
        "﻿% keep together\r\n{ c'4 }\r\n".encode(),
    ],
    ids=["crlf", "bom", "no-break-space", "all"],
)
def test_opening_and_saving_leave_the_file_as_it_was_written(window, tmp_path, data):
    shown, _clock, _synth = window
    path = tmp_path / "score.ly"
    path.write_bytes(data)
    shown.files.open_path(path)
    assert not shown._session.dirty
    assert shown.files.save()
    assert path.read_bytes() == data


def test_an_edit_keeps_the_rest_of_a_windows_file_as_it_was(window, tmp_path):
    shown, _clock, _synth = window
    path = tmp_path / "score.ly"
    path.write_bytes("﻿% a b\r\n{ c'4 }\r\n".encode())
    shown.files.open_path(path)
    cursor = shown._editor.textCursor()
    cursor.movePosition(cursor.MoveOperation.End)
    cursor.insertText("% c\n")
    shown._reread_now()
    assert shown.files.save()
    assert path.read_bytes() == "﻿% a b\r\n{ c'4 }\r\n% c\r\n".encode()


def _save_dialog(monkeypatch, *names):
    """Answer the save dialog with these names in turn; returns what it offered each time."""
    offered, waiting = [], [str(name) for name in names]

    def ask(_parent, _title, start="", *_args, **_kwargs):
        offered.append(start)
        return waiting.pop(0), ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", ask)
    return offered


def test_a_name_typed_without_its_extension_does_not_replace_a_score_unasked(
    window, tmp_path, monkeypatch
):
    shown, _clock, _synth = window
    existing = tmp_path / "piece.ly"
    existing.write_text("PRECIOUS", encoding="utf-8")
    offered = _save_dialog(monkeypatch, tmp_path / "piece", "")
    assert not shown.files.save_as()
    assert existing.read_text(encoding="utf-8") == "PRECIOUS"
    # Asked again with the whole name, so that the dialog itself asks about replacing it.
    assert offered[1] == str(existing)

    _save_dialog(monkeypatch, tmp_path / "piece", existing)
    assert shown.files.save_as()
    assert existing.read_text(encoding="utf-8") == shown._editor.toPlainText()


def test_a_new_name_typed_without_its_extension_is_saved_at_once(window, tmp_path, monkeypatch):
    shown, _clock, _synth = window
    offered = _save_dialog(monkeypatch, tmp_path / "fresh")
    assert shown.files.save_as()
    assert (tmp_path / "fresh.ly").is_file() and len(offered) == 1


def test_the_dots_of_a_title_are_not_its_extension(window, tmp_path, monkeypatch):
    shown, _clock, _synth = window
    for title in ("Nocturne Op. 9 No. 2", "Sonata K.545", "Op."):
        _save_dialog(monkeypatch, tmp_path / title)
        assert shown.files.save_as()
    saved = sorted(path.name for path in tmp_path.glob("*.ly"))
    assert saved == ["Nocturne Op. 9 No. 2.ly", "Op.ly", "Sonata K.545.ly"]
    _save_dialog(monkeypatch, tmp_path / "words.txt")  # another ending, meant
    assert shown.files.save_as() and (tmp_path / "words.txt").is_file()


def test_a_name_without_an_extension_gets_that_of_the_filter_chosen(tmp_path, monkeypatch):
    chosen = "MP3 audio (*.mp3)"
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", lambda *_args, **_kwargs: (str(tmp_path / "take"), chosen)
    )
    filters = f"WAV audio (*.wav);;{chosen}"
    assert ask_save_path(None, "?", "", filters, ".wav") == tmp_path / "take.mp3"
    chosen = "All files (*)"
    assert ask_save_path(None, "?", "", filters, ".wav") == tmp_path / "take.wav"


def test_an_export_named_without_its_extension_does_not_replace_a_file_unasked(
    window, tmp_path, monkeypatch
):
    shown, _clock, _synth = window
    existing = tmp_path / "piece.mid"
    existing.write_bytes(b"PRECIOUS")
    offered = _save_dialog(monkeypatch, tmp_path / "piece", "")
    monkeypatch.setattr("euterpes.ui.export_controller.confirm_losses", lambda *_args: True)
    shown.files.export("midi")
    assert existing.read_bytes() == b"PRECIOUS"
    assert offered[1] == str(existing)


def test_the_self_test_passes(qt):
    assert application.self_test() == 0


def test_update_notice_is_shown_only_once_for_a_version(window, monkeypatch):
    shown, _clock, _synth = window
    values = {settings.UPDATE_CHECK: True, settings.UPDATE_NOTIFIED: ""}
    monkeypatch.setattr(settings, "get", lambda key: values.get(key, False))
    monkeypatch.setattr(settings, "put", lambda key, value: values.__setitem__(key, value))

    shown.updates.show_notice(Update("0.1.1"))
    notice = shown.updates.notice
    assert notice is not None and notice.isVisible()
    assert values[settings.UPDATE_NOTIFIED] == "0.1.1"
    assert notice.findChild(QLabel, "UpdateSummary") is None

    notice.hide()
    shown.updates.show_notice(Update("0.1.1"))
    assert shown.updates.notice is notice
    assert not notice.isVisible()


@pytest.mark.parametrize(("code", "expected"), [("fr", "Du neuf."), ("de", "<b>What is new.</b>")])
def test_the_update_notice_says_what_is_new_in_the_interface_language(
    window, monkeypatch, qt, code, expected
):
    shown, _clock, _synth = window
    values = {settings.UPDATE_CHECK: True, settings.UPDATE_NOTIFIED: ""}
    monkeypatch.setattr(settings, "get", lambda key: values.get(key, False))
    monkeypatch.setattr(settings, "put", lambda key, value: values.__setitem__(key, value))
    monkeypatch.setattr("euterpes.ui.update_notice.language", lambda: code)

    summary = {"en": "<b>What is new.</b>", "fr": "Du neuf."}  # German falls back to English
    shown.updates.show_notice(Update("9.0.0", summary))
    qt.processEvents()
    notice = shown.updates.notice
    news = notice.findChild(QLabel, "UpdateSummary")
    assert news.text() == expected
    assert news.textFormat() == Qt.TextFormat.PlainText  # what the network says is never markup
    assert notice.accessibleDescription() == expected
    assert news.height() >= news.heightForWidth(news.width())  # no line of it cut off
    buttons = notice.findChild(QPushButton, "UpdateDownload")
    assert buttons.geometry().bottom() < notice.height()


def test_the_practice_panel_comes_back_after_the_divide_was_dragged(window, qt):
    """A divide dragged, or the text hidden and shown, on Write kept the panel at no width."""
    from PySide6.QtCore import QPoint

    from euterpes.ui.nav_rail import PRACTICE

    shown, _clock, _synth = window
    shown.resize(1500, 820)
    qt.processEvents()
    sash = shown._side.sash
    sash.drag_to(sash.mapToParent(QPoint(-100, 50)))
    sash.finish_drag()
    shown.show_text_panel(False)
    shown.show_text_panel(True)
    shown.show_page(PRACTICE)
    qt.processEvents()
    assert shown._side.splitter.sizes()[0] >= 250, (
        "the panel stands at the left, where the text was"
    )
    assert shown._panel.isVisible()
    shown.show_page(WRITE)
