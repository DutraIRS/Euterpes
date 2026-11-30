"""A window opened over the main one is freed when closed, not kept as long as the program."""

import pytest
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QDialog

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt, monkeypatch):
    monkeypatch.setattr(QDialog, "exec", lambda _self: QDialog.DialogCode.Rejected)
    made = MainWindow(Session(minuet()), Player(FakeClock(), RecordingSynth()), load_music_font())
    yield made
    made.close()


@pytest.mark.parametrize("name", ["options", "titles", "transpose"])
def test_a_closed_dialog_is_gone(window, name):
    def dialogs():
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        return len(window.findChildren(QDialog))

    before = dialogs()
    for _ in range(3):
        getattr(window.dialogs, name)()
    assert dialogs() == before
