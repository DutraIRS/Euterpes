"""Where things are on the Practice page: what each run needs first, what is set once folded."""

import pytest

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.nav_rail import PRACTICE, WRITE
from euterpes.ui.score_view import load_music_font
from euterpes.ui.window_ribbon import PRACTICE_TAB
from tests.builders import minuet, score, staff
from tests.fakes import FakeClock, RecordingSynth


def _opened(qt, height: int = 860) -> MainWindow:
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1100, height)
    shown.show()
    shown.show_page(PRACTICE)
    qt.processEvents()
    return shown


@pytest.fixture
def window(qt):
    shown = _opened(qt)
    yield shown
    shown.close()


def _shown_groups(shown) -> list[str]:
    groups = shown._toolbar.page(PRACTICE_TAB).groups
    return [group.caption.text() for group in groups if group.isVisible()]


def _setup_button(shown):
    return next(button for button, glyph in shown.ribbon.buttons if glyph == "settings")


def test_a_run_is_started_at_the_left_and_what_is_set_once_is_folded(window, qt):
    keys = "On-screen and computer keys"
    assert _shown_groups(window) == ["Play", "Part", "Tempo", keys]
    _setup_button(window).click()
    qt.processEvents()
    assert _shown_groups(window) == ["Play", "Part", "Tempo", keys, "Input", "On the score"]
    assert settings.get(settings.PRACTICE_SETUP) is True


def test_setup_is_found_as_it_was_left(qt):
    settings.put(settings.PRACTICE_SETUP, True)
    shown = _opened(qt)
    try:
        assert _setup_button(shown).isChecked()
        assert "Input" in _shown_groups(shown)
    finally:
        shown.close()


def test_setup_says_what_the_notes_are_played_on(window):
    box = window._panel._input
    box.setCurrentIndex(box.findData("microphone"))
    assert "Microphone (one voice)" in _shown_groups(window)
    long = "A keyboard with a name longer than the button it stands under"
    window._panel.set_midi_ports([long])
    box.setCurrentIndex(1)
    caption = _setup_button(window).parentWidget().caption
    assert caption.text().startswith("MIDI: A key") and caption.text().endswith("…")
    assert long in caption.toolTip()


def test_a_symphony_does_not_push_start_out_of_the_window(window, qt):
    window._panel.set_score(score(*(staff() for _ in range(30))))
    qt.processEvents()
    start = window._panel._start
    assert start.visibleRegion().boundingRect() == start.rect()


def test_restart_is_there_but_for_a_run_only(window):
    panel = window._panel
    assert panel._restart.isVisible() and not panel._restart.isEnabled()
    window._practice.start()
    assert panel._restart.isEnabled()
    window._practice.stop()
    assert not panel._restart.isEnabled()


@pytest.mark.parametrize("height", [860, 600])
def test_how_it_went_and_what_is_next_are_both_in_sight(qt, height):
    shown = _opened(qt, height)
    try:
        panel = shown._panel
        shown._practice.start()
        qt.processEvents()
        for widget in (panel._detail, panel.suggestions):
            seen = widget.visibleRegion().boundingRect()
            assert seen.height() >= min(widget.height(), 60), type(widget).__name__
    finally:
        shown.close()


def test_a_low_window_opens_the_page_with_the_piano_folded(qt):
    shown = _opened(qt, 560)
    try:
        assert shown.height() == 560, "no page keeps the window from being so low"
        assert not shown._keyboard.isVisible()
        shown.show_page(WRITE)
        shown.resize(1100, 860)
        shown.show_page(PRACTICE)
        qt.processEvents()
        assert shown._keyboard.isVisible()
    finally:
        shown.close()
