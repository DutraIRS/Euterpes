"""A Black theme for OLED screens, and link and selection colours of one's own (G24)."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QEvent
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui import theme
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from euterpes.ui.settings_dialog import OptionsDialog
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


def _contrast(first: str, second: str) -> float:
    light, dark = sorted((theme.luminance(first), theme.luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def test_the_black_theme_is_true_black_and_readable(qt):
    black = theme.build_theme("black")
    assert black.dark and "black" in theme.THEMES and "black" in theme.SCORE_THEMES
    assert {black.window, black.surface, black.sidebar, black.paper} == {"#000000"}
    assert _contrast(black.text, black.window) >= 7
    assert _contrast(black.text_muted, black.window) >= 4.5


def test_links_and_the_selection_follow_the_accent_unless_chosen(qt):
    followed = theme.build_theme("light", {"accent": "#2e7d32"})
    assert followed.link == followed.highlight == "#2e7d32"
    own = theme.build_theme(
        "light", {"accent": "#2e7d32", "link": "#1565c0", "highlight": "#ffd400"}
    )
    assert own.link == "#1565c0" and own.highlight == "#ffd400"
    assert _contrast(own.on_highlight, own.highlight) >= 4.5, "selected text reads"


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.show()
    qt.processEvents()
    yield shown
    for name in settings.THEME_COLOURS:
        settings.put(settings.THEME_COLOUR + name, "")
    shown.set_theme("system")  # the default, which also applies it to the program
    shown.close()


def test_black_and_the_new_colours_are_chosen_kept_and_applied(window, qt):
    dialog = OptionsDialog(window)
    dialog.theme_changed.connect(window.set_theme)
    dialog.theme.setCurrentIndex(dialog.theme.findData("black"))
    assert theme.current().name == "black" and settings.get(settings.THEME) == "black"
    choices = {choice.name: choice for choice in dialog.colours}
    choices["link"].choose("#1565c0")
    choices["highlight"].choose("#ffd400")
    assert settings.theme_colours() == {"link": "#1565c0", "highlight": "#ffd400"}
    app = QApplication.instance()
    assert app.palette().color(QPalette.ColorRole.Link).name() == "#1565c0"
    assert app.palette().color(QPalette.ColorRole.Highlight).name() == "#ffd400"
    assert "selection-background-color: #ffd400" in app.styleSheet()
    window._view.select([1])
    assert window._view.colours().events[1].name() == "#ffd400"
    dialog.close()
    dialog.deleteLater()
    again = OptionsDialog(window)
    again.theme_changed.connect(window.set_theme)
    kept = {choice.name: choice for choice in again.colours}
    assert again.theme.currentData() == "black"
    assert kept["link"].value == "#1565c0" and kept["highlight"].value == "#ffd400"
    kept["highlight"].reset.click()
    assert theme.current().highlight == theme.current().accent
    again.close()
    again.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)  # gone for later tests
