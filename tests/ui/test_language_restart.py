"""Choosing another language in Options offers to start the program again, which uses it."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QMessageBox

from euterpes import i18n, settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    yield window
    window.close()


def _answer(monkeypatch, button):
    asked = []

    def question(_parent, _title, text, *_args, **_kwargs):
        asked.append(text)
        return button

    monkeypatch.setattr(QMessageBox, "question", question)
    return asked


def test_the_language_in_use_asks_nothing(window, monkeypatch):
    asked = _answer(monkeypatch, QMessageBox.StandardButton.Yes)
    settings.put(settings.UI_LANGUAGE, i18n.language())
    assert not window.dialogs._offer_new_language()
    assert not asked
    assert not window.restarting


def test_another_language_offers_to_start_again(window, monkeypatch):
    asked = _answer(monkeypatch, QMessageBox.StandardButton.Yes)
    settings.put(settings.UI_LANGUAGE, "pt_BR")
    assert window.dialogs._offer_new_language()
    assert len(asked) == 1
    assert window.restarting


def test_later_leaves_the_window_as_it_was(window, monkeypatch):
    _answer(monkeypatch, QMessageBox.StandardButton.No)
    settings.put(settings.UI_LANGUAGE, "pt_BR")
    assert not window.dialogs._offer_new_language()
    assert not window.restarting
