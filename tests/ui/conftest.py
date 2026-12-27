"""Fixtures for the tests of the interface: one Qt application, drawing offscreen."""

import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication

if sys.platform == "win32":
    # Offscreen Qt on Windows finds no fonts unless told where they are, and would draw no words:
    # set before the application is made, so that a file run alone draws as the whole run does.
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    os.environ.setdefault("QT_QPA_FONTDIR", str(fonts))


@pytest.fixture(scope="session")
def qt():
    """The application every widget needs."""
    return QApplication.instance() or QApplication(["test"])


@pytest.fixture(autouse=True)
def no_leftover_windows():
    """Delete the windows and dialogs a test leaves behind, and put the font back.

    Left alive, they pile up: each later theme change restyles all of them, and a test looking
    for "the" open dialog may find an old one. A larger font left by a test makes the bars of
    every later window taller.
    """
    app = QApplication.instance()
    font = app.font() if app is not None else None
    yield
    app = QApplication.instance()
    if app is None:
        return
    if font is not None and app.font() != font:
        app.setFont(font)
    for widget in app.topLevelWidgets():
        widget.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


@pytest.fixture(autouse=True)
def no_modal_questions(monkeypatch):
    """A question box left unanswered would block the run: closing a window discards changes.

    New takes the empty score it offers first. Tests of a question patch it themselves, over this.
    """
    from PySide6.QtWidgets import QDialog, QMessageBox

    from euterpes.ui.new_score_dialog import NewScoreDialog

    monkeypatch.setattr(NewScoreDialog, "exec", lambda _self: QDialog.DialogCode.Accepted)

    monkeypatch.setattr(
        QMessageBox, "question", lambda *_args, **_kwargs: QMessageBox.StandardButton.Discard
    )


@pytest.fixture(autouse=True)
def no_modal_messages(monkeypatch):
    """A message nobody can close would block the run: the test fails with its words instead.

    Tests of a message patch ``QMessageBox`` themselves, over this.
    """
    from PySide6.QtWidgets import QMessageBox

    def refuse(_parent, _title, text, *_args, **_kwargs):
        raise AssertionError(f"a message box would block the tests: {text}")

    for kind in ("warning", "critical", "information"):
        monkeypatch.setattr(QMessageBox, kind, refuse)


@pytest.fixture(autouse=True)
def no_loss_warning(monkeypatch):
    """Exports go ahead without the modal list of what a format loses; tested on its own."""
    monkeypatch.setattr("euterpes.ui.export_controller.confirm_losses", lambda *_args: True)
