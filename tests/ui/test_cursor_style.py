"""The cursor looks as Options says, in playback and in practice, from the moment it is chosen."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.score_view import load_music_font
from euterpes.ui.settings_dialog import OptionsDialog
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


def _window(qt):
    from euterpes.ui.main_window import MainWindow

    clock = FakeClock(10.0)
    shown = MainWindow(Session(minuet()), Player(clock, RecordingSynth()), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    return shown, clock


def test_a_stored_style_shows_from_the_start(qt):
    settings.put(settings.PRACTICE_CURSOR_STYLE, "emoji")
    settings.put(settings.PRACTICE_CURSOR_EMOJI, "⭐")
    shown, _clock = _window(qt)
    try:
        assert shown._view._cursor_style == "emoji"
        assert shown._view._cursor_emoji == "⭐"
    finally:
        shown.close()


def test_each_style_chosen_in_options_shows_on_the_write_page_on_apply(qt):
    shown, _clock = _window(qt)
    seen = []
    before = []

    def choose():
        dialog = next(w for w in QApplication.topLevelWidgets() if isinstance(w, OptionsDialog))
        dialog.cursor_style.setCurrentIndex(dialog.cursor_style.findData("dot"))
        before.append(shown._view._cursor_style)  # chosen, not applied yet
        for style in ("dot", "bounce", "emoji", "bar"):
            dialog.cursor_style.setCurrentIndex(dialog.cursor_style.findData(style))
            dialog.apply_button.click()
            seen.append(shown._view._cursor_style)
        dialog.cursor_emoji.setCurrentText("🔥")
        dialog.accept()  # OK applies too

    try:
        QTimer.singleShot(0, choose)
        shown.show_options()
        assert before != ["dot"], "a choice waits for Apply"
        assert seen == ["dot", "bounce", "emoji", "bar"]
        assert shown._view._cursor_emoji == "🔥"
    finally:
        shown.close()


def test_the_practice_page_keeps_the_chosen_style(qt):
    from euterpes.ui.main_window import PRACTICE, WRITE

    settings.put(settings.PRACTICE_CURSOR_STYLE, "bounce")
    shown, _clock = _window(qt)
    try:
        shown.show_page(PRACTICE)
        assert shown._view._cursor_style == "bounce"
        shown.show_page(WRITE)
        assert shown._view._cursor_style == "bounce"
    finally:
        shown.close()


def test_the_size_chosen_in_options_applies_on_apply_and_the_bouncing_emoji_is_offered(qt):
    shown, _clock = _window(qt)
    seen = []

    def choose():
        dialog = next(w for w in QApplication.topLevelWidgets() if isinstance(w, OptionsDialog))
        dialog.cursor_style.setCurrentIndex(dialog.cursor_style.findData("bounce_emoji"))
        dialog.apply_button.click()
        seen.append(shown._view._cursor_style)
        seen.append(dialog._cursor_form.isRowVisible(dialog.cursor_size))
        dialog.cursor_size.setValue(180)
        dialog.apply_button.click()
        seen.append(shown._view._cursor_size)
        dialog.cursor_style.setCurrentIndex(dialog.cursor_style.findData("bar"))
        seen.append(dialog._cursor_form.isRowVisible(dialog.cursor_size))
        dialog.accept()

    try:
        QTimer.singleShot(0, choose)
        shown.show_options()
        assert seen == ["bounce_emoji", True, 180, False]
    finally:
        shown.close()


def test_the_bouncing_emoji_and_a_bigger_cursor_paint_without_error(qt):
    shown, _clock = _window(qt)
    try:
        view = shown._view
        stops = view.layout.systems[0].stops
        view.set_cursor(stops[1].position)
        for style in ("dot", "bounce", "emoji", "bounce_emoji"):
            for size in (40, 100, 300):
                view.set_cursor_style(style, "🎵", size)
                assert not view.grab().isNull()
        view.set_cursor_style("dot", "", 9999)
        assert view._cursor_size == 300  # kept within its range
    finally:
        shown.close()
