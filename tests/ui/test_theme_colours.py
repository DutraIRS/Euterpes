"""Colours of one's own over any theme, as ZettelApp has them (G22)."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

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


@pytest.mark.parametrize("name", list(theme.THEMES))
def test_a_chosen_accent_and_text_go_over_every_theme_and_stay_readable(name, qt):
    for accent in ("#ffd400", "#1a237e", "#2e7d32"):
        custom = theme.build_theme(name, {"accent": accent, "text": "#7a1f1f"})
        assert custom.accent == accent and custom.text == "#7a1f1f"
        assert _contrast(custom.on_accent, custom.accent) >= 4.5, "text on the accent reads"
        assert custom.accent_hover != custom.accent and custom.accent_subtle != custom.accent
    assert theme.build_theme(name, {"accent": "not a colour", "text": ""}) == theme.build_theme(
        name
    )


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
    shown.set_theme("light")
    shown._session.set_text(shown._session._saved)
    shown.close()


def test_a_custom_colour_is_made_kept_and_applied(window, qt):
    window.set_theme("sepia")
    dialog = OptionsDialog(window)
    dialog.theme_changed.connect(window.set_theme)
    accent = next(choice for choice in dialog.colours if choice.name == "accent")
    accent.choose("#2e7d32")
    assert settings.theme_colours() == {"accent": "#2e7d32"}
    assert theme.current().accent == "#2e7d32" and theme.current().name == "sepia"
    assert "#2e7d32" in QApplication.instance().styleSheet()
    dialog.close()
    window.set_theme("dark")  # another theme keeps the colour over it
    assert theme.current().accent == "#2e7d32" and theme.current().dark
    again = OptionsDialog(window)  # kept: shown when Options opens again
    again.nav.setCurrentRow(1)  # the Appearance page, where the colours are
    kept = next(choice for choice in again.colours if choice.name == "accent")
    assert kept.value == "#2e7d32" and kept.reset.isVisibleTo(again)
    again.theme_changed.connect(window.set_theme)
    kept.reset.click()  # back to the theme's own
    assert settings.theme_colours() == {}
    assert theme.current().accent == theme.build_theme("dark", {}).accent
    again.close()
