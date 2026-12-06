"""The Accessibility page of Options, and the reach of the interface itself.

The size of the whole program goes through ``QT_SCALE_FACTOR`` before the application is
made, from the next start, and a scale in the environment wins. Calm motion, one switch,
stops the throb, the awaited chord's breathing, the shake, the bursts, the fireworks, the
bouncing cursors and the tutorial spotlight's pulse. The verdict colours can leave red and
green out of it. The stylesheet rings the control the keys act on, and every focusable
button of the main window has a name a screen reader can say.
"""

from __future__ import annotations

from fractions import Fraction

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt
from PySide6.QtGui import QAccessible
from PySide6.QtWidgets import QAbstractButton, QMainWindow, QMessageBox

from euterpes import settings
from euterpes.app import _apply_scale
from euterpes.core.lilypond import parse
from euterpes.core.practice import Judgement, Verdict
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui import scale, theme, verdicts
from euterpes.ui.main_window import MainWindow
from euterpes.ui.practice_display import PracticeDisplay
from euterpes.ui.quest_card import Spotlight
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth

SCORE = parse(r"\relative c' { c4 d e f | g1 }").score


@pytest.fixture(autouse=True)
def own_settings(monkeypatch, tmp_path):
    """Keep the choices of these tests out of the other tests' store."""
    monkeypatch.setenv(settings.SETTINGS_FILE_VARIABLE, str(tmp_path / "settings.ini"))


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(1.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    yield shown
    shown.close()


# The size of the whole program ------------------------------------------------------------


def test_the_scale_goes_through_the_environment(monkeypatch):
    monkeypatch.delenv("QT_SCALE_FACTOR", raising=False)
    settings.put(settings.UI_SCALE, 150)
    environ: dict[str, str] = {}
    assert _apply_scale(environ) == 150
    assert environ["QT_SCALE_FACTOR"] == "1.5"


def test_the_usual_size_sets_nothing(monkeypatch):
    monkeypatch.delenv("QT_SCALE_FACTOR", raising=False)
    settings.put(settings.UI_SCALE, 100)
    environ: dict[str, str] = {}
    assert _apply_scale(environ) is None
    assert environ == {}


def test_a_scale_set_in_the_environment_wins(monkeypatch):
    settings.put(settings.UI_SCALE, 150)
    environ = {"QT_SCALE_FACTOR": "1.25"}
    assert _apply_scale(environ) is None
    assert environ == {"QT_SCALE_FACTOR": "1.25"}


def _answer(monkeypatch, button):
    asked = []

    def question(_parent, _title, text, *_args, **_kwargs):
        asked.append(text)
        return button

    monkeypatch.setattr(QMessageBox, "question", question)
    return asked


def test_a_new_size_offers_to_start_again(window, monkeypatch):
    monkeypatch.delenv("QT_SCALE_FACTOR", raising=False)
    asked = _answer(monkeypatch, QMessageBox.StandardButton.Yes)
    settings.put(settings.UI_SCALE, 150)
    assert window.dialogs._offer_new_scale()
    assert len(asked) == 1
    assert window.restarting


def test_the_size_in_use_asks_nothing(window, monkeypatch):
    monkeypatch.delenv("QT_SCALE_FACTOR", raising=False)
    asked = _answer(monkeypatch, QMessageBox.StandardButton.Yes)
    settings.put(settings.UI_SCALE, 100)
    assert not window.dialogs._offer_new_scale()
    assert not asked


def test_the_size_the_program_started_with_asks_nothing_when_it_is_still_chosen(
    window, monkeypatch
):
    monkeypatch.delenv("QT_SCALE_FACTOR", raising=False)
    monkeypatch.setattr(scale, "_in_use", 150)
    asked = _answer(monkeypatch, QMessageBox.StandardButton.Yes)
    settings.put(settings.UI_SCALE, 150)
    assert not window.dialogs._offer_new_scale()
    assert not asked


def test_going_back_to_the_usual_size_offers_to_start_again(window, monkeypatch):
    monkeypatch.delenv("QT_SCALE_FACTOR", raising=False)
    monkeypatch.setattr(scale, "_in_use", 150)
    asked = _answer(monkeypatch, QMessageBox.StandardButton.No)
    settings.put(settings.UI_SCALE, 100)
    assert not window.dialogs._offer_new_scale()  # declined: the window stays
    assert len(asked) == 1


def test_a_scale_of_the_environment_asks_nothing(window, monkeypatch):
    monkeypatch.setenv("QT_SCALE_FACTOR", "1.25")
    asked = _answer(monkeypatch, QMessageBox.StandardButton.Yes)
    settings.put(settings.UI_SCALE, 150)
    assert not window.dialogs._offer_new_scale()
    assert not asked
    assert not window.restarting


# Calm motion ------------------------------------------------------------------------------


def test_calm_motion_stops_the_throb_of_the_note_at_the_cursor():
    display = PracticeDisplay(clock=lambda: 0.0)
    display.set_score(SCORE, lambda position: float(position) * 2)
    display.pulse = True
    display.effects = {"head"}
    display.calm = True
    cursor = Fraction(1, 4) + Fraction(1, 16)  # inside the throb of the second note
    assert display.scales(cursor, frozenset()) == {}


def test_calm_motion_stops_the_awaited_chords_breathing():
    display = PracticeDisplay(clock=lambda: 0.45)
    display.set_score(SCORE, lambda position: float(position))
    display.pulse = True
    display.calm = True
    first = next(iter(SCORE.events()))
    assert display.scales(None, frozenset({first.id})) == {}


def test_calm_motion_bursts_nothing_and_shakes_nothing():
    display = PracticeDisplay(clock=lambda: 0.1)
    display.effects = {"shake", "sparks", "fireworks"}
    display.calm = True
    display.hit([Judgement(Verdict.CORRECT, 60, 0.0, 3)])
    assert not display.bursting
    assert display.bursts() == []
    assert display.shaking() == []


def test_calm_motion_stands_the_bouncing_cursor_as_a_dot_and_an_emoji(qt):
    from euterpes.ui.score_view import ScoreView

    settings.put(settings.CALM_MOTION, True)
    view = ScoreView(load_music_font())
    try:
        view.set_cursor_style("bounce", "", 100)
        assert view._cursor_style == "dot"
        view.set_cursor_style("bounce_emoji", "🎵", 100)
        assert view._cursor_style == "emoji"
        view.set_cursor_style("bar", "", 100)
        assert view._cursor_style == "bar"
    finally:
        view.close()


def test_without_calm_motion_the_cursor_keeps_its_bounce(qt):
    from euterpes.ui.score_view import ScoreView

    settings.put(settings.CALM_MOTION, False)
    view = ScoreView(load_music_font())
    try:
        view.set_cursor_style("bounce", "", 100)
        assert view._cursor_style == "bounce"
    finally:
        view.close()


def test_the_spotlight_pulses_not_under_calm_motion(qt):
    main = QMainWindow()
    spot = Spotlight(main)
    try:
        settings.put(settings.CALM_MOTION, True)
        spot.point_at(lambda: None)
        assert not spot.pulsing()
        settings.put(settings.CALM_MOTION, False)
        spot.point_at(lambda: None)
        assert spot.pulsing()
    finally:
        spot.stop()
        main.close()


# Verdict colours --------------------------------------------------------------------------


def test_the_themes_own_colours_are_the_default():
    settings.put(settings.VERDICT_COLOURS, "theme")
    current = theme.build_theme("light")
    for verdict in Verdict:
        assert verdicts.verdict_colour(current, verdict) == current.q(verdicts.THEME_ROLES[verdict])


def test_the_distinct_set_tells_blue_ochre_and_orange_apart():
    settings.put(settings.VERDICT_COLOURS, "distinct")
    current = theme.build_theme("light")
    in_time = verdicts.verdict_colour(current, Verdict.CORRECT)
    edge = verdicts.verdict_colour(current, Verdict.EARLY)
    wrong = verdicts.verdict_colour(current, Verdict.WRONG)
    assert len({in_time.name(), edge.name(), wrong.name()}) == 3
    assert in_time.hue() != current.q("success").hue()  # no green
    assert wrong.hue() != current.q("danger").hue()  # no red


def test_the_distinct_set_has_a_light_and_a_dark_version():
    settings.put(settings.VERDICT_COLOURS, "distinct")
    light = verdicts.verdict_colour(theme.build_theme("light"), Verdict.CORRECT)
    dark = verdicts.verdict_colour(theme.build_theme("dark"), Verdict.CORRECT)
    assert light.name() != dark.name()


def test_a_missed_note_keeps_the_themes_own_colour():
    settings.put(settings.VERDICT_COLOURS, "distinct")
    current = theme.build_theme("light")
    assert verdicts.verdict_colour(current, Verdict.MISSED) == current.q("missed")


def test_the_colour_serves_the_score_and_the_program_alike():
    """The same verdict asks either theme, and the answer follows the theme it is drawn on."""
    settings.put(settings.VERDICT_COLOURS, "distinct")
    score_theme = theme.build_theme("black")
    program = theme.build_theme("light")
    assert verdicts.verdict_colour(score_theme, Verdict.CORRECT) != verdicts.verdict_colour(
        program, Verdict.CORRECT
    )


# The ring on the control the keys act on ----------------------------------------------------


def test_the_stylesheet_rings_buttons_and_their_kindred():
    sheet = theme.stylesheet(theme.build_theme("dark"))
    for rule in ("QPushButton:focus", "QToolButton:focus", "QCheckBox:focus::indicator"):
        assert rule in sheet


# Names on the buttons ------------------------------------------------------------------------


def test_every_focusable_button_of_the_main_window_has_a_name(window, qt):
    """Every button the keyboard can reach, on any page of the window, has a name.

    A button that is part of the window but only exists while something is under way (the
    import's stop button, the adventure's own buttons, named when its card fills) is asked
    of when it is shown, not while it waits hidden.
    """
    from euterpes.ui.nav_rail import LIBRARY, METRONOME, PRACTICE, TUNER, WRITE

    seen: set[int] = set()
    unnamed = []
    for page in (WRITE, PRACTICE, TUNER, METRONOME, LIBRARY):
        window.show_page(page)
        qt.processEvents()
        for button in window.findChildren(QAbstractButton):
            if id(button) in seen:
                continue
            if not button.focusPolicy() & (Qt.FocusPolicy.TabFocus | Qt.FocusPolicy.StrongFocus):
                continue
            if not button.isVisible():
                continue  # waiting, hidden: named when it shows, or not part of any page
            seen.add(id(button))
            interface = QAccessible.queryAccessibleInterface(button)
            name = interface.text(QAccessible.Text.Name) if interface else ""
            if not name:
                unnamed.append(button)
    assert unnamed == []
