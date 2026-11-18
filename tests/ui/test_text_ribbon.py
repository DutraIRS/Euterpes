"""The ribbon on the splitter hides the text and brings it back."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.ui.text_ribbon import TextRibbon


@pytest.fixture
def shown(qt):
    from euterpes import app as application  # noqa: F401 - imports set the app up
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow, welcome_text
    from euterpes.ui.score_view import load_music_font
    from tests.fakes import FakeClock, RecordingSynth

    window = MainWindow(
        Session(welcome_text()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.resize(1200, 800)
    window.show()
    qt.processEvents()
    yield window
    window._session.set_text(window._session._saved)
    window.close()


def test_the_ribbon_sits_on_the_splitter(qt, shown):
    ribbon = shown._ribbon
    assert isinstance(ribbon, TextRibbon)
    assert ribbon.isVisible()
    edge = shown._editor.width()
    assert abs(ribbon.geometry().center().x() - edge) <= 8
    shown._splitter.setSizes([600, 500, 290])
    qt.processEvents()
    assert abs(shown._ribbon.geometry().center().x() - shown._editor.width()) <= 8


def test_clicking_the_ribbon_toggles_the_text(qt, shown):
    was = shown._text_toggle.isChecked()
    shown._ribbon.click()
    assert shown._text_toggle.isChecked() is not was
    assert shown._editor.isVisible() is (not was)
    shown._ribbon.click()
    assert shown._text_toggle.isChecked() is was


def test_the_chevron_points_where_the_text_will_go(qt, shown):
    shown._ribbon.set_text_shown(True)
    assert shown._ribbon._shown is True
    assert "Hide" in shown._ribbon.toolTip()
    shown._ribbon.set_text_shown(False)
    assert shown._ribbon._shown is False
    assert "Show" in shown._ribbon.toolTip()
