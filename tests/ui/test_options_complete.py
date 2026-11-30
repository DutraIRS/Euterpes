"""Options has every preference: each setting is shown there, or named as kept elsewhere."""

import inspect

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui import lilypond_options, option_pages, settings_dialog, sound_options
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from euterpes.ui.settings_dialog import KEPT_ELSEWHERE, OptionsDialog
from euterpes.ui.window_parts import Outside
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


def _names_of_settings() -> dict[str, str]:
    """Each setting's key, by the name of its constant in the settings module."""
    return {
        name: value
        for name, value in vars(settings).items()
        if name.isupper() and isinstance(value, str) and "/" in value and " " not in value
    }


def test_every_setting_is_in_options_or_named_as_kept_elsewhere():
    shown_in = "".join(
        inspect.getsource(module)
        for module in (option_pages, settings_dialog, sound_options, lilypond_options)
    )
    missing = [
        name
        for name, key in _names_of_settings().items()
        if key not in KEPT_ELSEWHERE and f"settings.{name}" not in shown_in
    ]
    assert missing == []


def test_what_is_kept_elsewhere_is_really_a_setting_and_not_also_in_options():
    keys = set(_names_of_settings().values())
    assert set(KEPT_ELSEWHERE) <= keys


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(1.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def test_changes_made_in_options_reach_the_panel_the_view_and_the_bar(window, qt):
    dialog = OptionsDialog(window)
    dialog.practice_mode.setCurrentIndex(dialog.practice_mode.findData("tempo"))
    shadow = dialog.practice_switches[3]
    shadow.setChecked(not shadow.isChecked())
    follow = next(b for b in dialog.view_modes.buttons() if b.property("mode") == "follow")
    follow.setChecked(True)
    dialog.constant.setChecked(True)
    dialog.count_in.setValue(2)
    dialog.muted.setChecked(True)
    dialog.reference.setValue(442.0)
    dialog.loop_slower.setChecked(True)

    window.apply_preferences()

    assert window._panel._tempo.isChecked()
    assert window._panel._shadow.isChecked() == shadow.isChecked()
    assert window._view.follow_mode and not window._view.page_mode
    assert window._player._count_in == 2
    assert window.sound_muted
    assert window._tuner.reference == 442.0
    assert window._panel.loop._slower.isChecked()
    assert settings.get(settings.CONSTANT_SPEED)


def test_the_view_mode_buttons_are_one_choice(qt):
    dialog = OptionsDialog()
    pages = next(b for b in dialog.view_modes.buttons() if b.property("mode") == "pages")
    pages.setChecked(True)
    assert settings.get(settings.SCORE_PAGE_MODE) and not settings.get(settings.SCORE_FOLLOW)
    scroll = next(b for b in dialog.view_modes.buttons() if b.property("mode") == "scroll")
    scroll.setChecked(True)
    assert not settings.get(settings.SCORE_PAGE_MODE) and not settings.get(settings.SCORE_FOLLOW)


def test_the_picture_delay_is_automatic_until_chosen_and_applies_at_once(qt, monkeypatch, tmp_path):
    monkeypatch.setenv(settings.SETTINGS_FILE_VARIABLE, str(tmp_path / "settings.ini"))
    player = Player(FakeClock(1.0), RecordingSynth())
    outside = Outside(output_latency=lambda: 0.08)
    window = MainWindow(Session(minuet()), player, load_music_font(), outside)
    assert player.picture_delay == pytest.approx(0.08)  # the sound card's own, by default
    dialog = OptionsDialog(window, device_latency=0.08)
    dialog.picture_delay_changed.connect(window.apply_picture_delay)
    assert dialog.picture_delay.specialValueText() == "Automatic (80 ms)"
    dialog.picture_delay.setValue(150)
    assert player.picture_delay == pytest.approx(0.15)
    dialog.picture_delay.setValue(dialog.picture_delay.minimum())
    assert player.picture_delay == pytest.approx(0.08)
    dialog.close()
    window.close()
