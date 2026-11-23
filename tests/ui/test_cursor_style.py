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


def test_each_style_chosen_in_options_shows_at_once_on_the_write_page(qt):
    shown, _clock = _window(qt)
    seen = []

    def choose():
        dialog = next(w for w in QApplication.topLevelWidgets() if isinstance(w, OptionsDialog))
        for style in ("dot", "bounce", "emoji", "bar"):
            dialog.cursor_style.setCurrentIndex(dialog.cursor_style.findData(style))
            seen.append(shown._view._cursor_style)
        dialog.cursor_emoji.setCurrentText("🔥")
        seen.append(shown._view._cursor_emoji)
        dialog.accept()

    try:
        QTimer.singleShot(0, choose)
        shown.show_options()
        assert seen == ["dot", "bounce", "emoji", "bar", "🔥"]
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
