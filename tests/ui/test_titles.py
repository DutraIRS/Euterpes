"""Changing the title, the subtitle and the composer from the Score tab or the page."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.score_view import load_music_font
from euterpes.ui.titles_dialog import TitlesDialog
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def opening(qt):
    from euterpes.ui.main_window import MainWindow, welcome_text

    settings.put(settings.SCORE_PAGE_MODE, True)
    shown = MainWindow(
        Session(welcome_text()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1500, 1500)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _answer(values=None):
    """Fill in the dialog when it opens, then press OK (or Cancel with no values)."""
    seen = {}

    def fill():
        dialog = next(w for w in QApplication.topLevelWidgets() if isinstance(w, TitlesDialog))
        seen.update({name: line.text() for name, line in dialog.fields.items()})
        if values is None:
            dialog.reject()
            return
        for name, text in values.items():
            dialog.fields[name].setText(text)
        dialog.accept()

    QTimer.singleShot(0, fill)
    return seen


def _button(window, text):
    return next(b for b, _ in window.ribbon.buttons if b.text() == text)


def test_the_titles_button_changes_each_field_as_one_undo_step(opening, qt):
    before = opening._editor.toPlainText()
    seen = _answer({"title": "A Song", "subtitle": "for a stone", "composer": "Seikilos the Elder"})
    _button(opening, "Titles").click()
    qt.processEvents()
    assert seen["title"] == "The Epitaph of Seikilos"
    assert seen["composer"] == "Seikilos"
    score = opening._session.document.score
    assert score.header_field("title") == "A Song"
    assert score.header_field("subtitle") == "for a stone"
    assert score.header_field("composer") == "Seikilos the Elder"
    assert score.header_field("image:composer"), "the picture stays over the name"
    opening._editor.undo()
    assert opening._editor.toPlainText() == before


def test_cancel_changes_nothing(opening, qt):
    before = opening._editor.toPlainText()
    _answer(None)
    _button(opening, "Titles").click()
    qt.processEvents()
    assert opening._editor.toPlainText() == before


def test_a_double_click_on_the_title_opens_the_dialog(opening, qt):
    view = opening._view
    title = view._layout.header[0]
    pane, z = view._panes[0], view.zoom
    at = QPoint(round(title.x * z + pane.dx), round((title.y - 1.0) * z + pane.dy))
    seen = _answer(None)
    QTest.mouseDClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, at)
    qt.processEvents()
    assert seen.get("title") == "The Epitaph of Seikilos"


def test_the_dialog_asks_for_the_dedication_too(qt):
    dialog = TitlesDialog({"title": "Song"})
    assert list(dialog.fields) == ["dedication", "title", "subtitle", "composer", "opus"]
    assert dialog.fields["dedication"].text() == ""
