"""The metronome behind the score: when it shows, how big, and the music drawn over it."""

from fractions import Fraction

import numpy as np
import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QImage, QPixmap, QRegion
from PySide6.QtWidgets import QScrollArea

from euterpes import settings
from euterpes.core.lilypond import parse
from euterpes.core.metronome import Swing
from euterpes.core.timing import Timeline
from euterpes.paths import resource_path
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.beat_views import VIEWS
from euterpes.ui.main_window import MainWindow
from euterpes.ui.metronome_ghost import MetronomeGhost
from euterpes.ui.score_view import ScoreView, load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth

SEEDS = resource_path("library_seed")
SIGHT = QRect(0, 300, 1000, 500)


# Where it is ---------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", VIEWS)
@pytest.mark.parametrize("dots", [1.0, 1.25, 1.5, 2.0])
def test_it_stands_in_the_middle_of_what_is_in_sight_as_big_as_chosen(qt, kind, dots):
    ghost = MetronomeGhost()
    ghost.show(True, kind, 50)
    half = ghost.box(SIGHT, dots)
    ghost.show(True, kind, 100)
    whole = ghost.box(SIGHT, dots)
    assert (half.center() - SIGHT.center()).manhattanLength() <= 6
    assert abs(whole.height() - 2 * half.height()) <= 16
    assert whole.height() <= SIGHT.height() + 4 and whole.width() <= SIGHT.width() + 4
    for edge in (half.left(), half.top(), half.width(), half.height()):
        assert (edge * dots).is_integer(), "its edges fall between dots of the screen"


def test_it_has_no_place_while_it_is_hidden(qt):
    ghost = MetronomeGhost()
    assert ghost.box(SIGHT, 1.0).isEmpty()


# The music over it ---------------------------------------------------------------------------


@pytest.fixture(params=[False, True], ids=["one page", "sheets"])
def scrolled(qt, request):
    text = next((SEEDS / "petzold-minuet-in-g").glob("*.ly")).read_text(encoding="utf-8")
    score = parse(text).score
    view, area = ScoreView(load_music_font()), QScrollArea()
    area.setWidgetResizable(True)
    area.resize(700, 500)
    view.set_score(score, Timeline(score).written_seconds)
    view.set_page_mode(request.param)
    area.setWidget(view)
    area.show()
    qt.processEvents()
    yield qt, view, area, score
    area.close()


def _seen(area):
    """What shows, as rows of dots of red, green and blue."""
    shown = area.viewport().grab().toImage().convertToFormat(QImage.Format.Format_RGB32)
    dots = np.frombuffer(shown.constBits(), np.uint8).reshape(shown.height(), -1, 4)
    return dots[:, :, :3].astype(int)


def _swing(view, step):
    view.move_ghost(Swing(step / 7, 1 + step % 3, step % 3 == 0), 90.0, 3, 1.0)


def test_what_changed_is_drawn_again_and_the_rest_is_as_if_it_were(scrolled):
    qt, view, area, score = scrolled
    view.show_ghost(True, "pendulum", 90)
    events = [event.id for event in score.events() if event.notes]
    for step in range(40):  # past a note that lies over the edge of what is drawn again
        _swing(view, step)
        view.set_cursor(Fraction(step, 8))
        if step == 4:
            view.select(events[3:9])
        if step == 7:
            area.verticalScrollBar().setValue(90)
        if step == 10:
            view.select([])
        qt.processEvents()
        kept = _seen(area)
        view.ghost._kept = None  # as if nothing had been kept
        apart = np.abs(kept - _seen(area))
        assert apart.max() <= 1, f"step {step}: at {np.argwhere(apart > 1)[0]}"


def test_the_notes_are_as_black_over_it_as_without_it(scrolled, monkeypatch):
    """Against the same drawing with an empty ghost: Qt smooths letters another way without one."""
    qt, view, area, _score = scrolled
    view.show_ghost(True, "circle", 80)
    _swing(view, 3)
    qt.processEvents()
    over = _seen(area)
    clear = QPixmap(1, 1)
    clear.fill(Qt.GlobalColor.transparent)
    monkeypatch.setattr(view.ghost, "_ghost", lambda box, dots: clear)
    plain = _seen(area)
    assert (over - plain)[plain < 60].max() <= 8, "a note is paler"
    assert (over < plain - 8)[plain > 220].sum() > 15000, "nothing behind"


def test_only_the_beat_is_drawn_while_nothing_else_changes(scrolled, monkeypatch):
    qt, view, _area, _score = scrolled
    view.show_ghost(True, "pendulum", 90)
    _swing(view, 0)
    qt.processEvents()
    drawn = []
    music = view._paint_music
    monkeypatch.setattr(view, "_paint_music", lambda *a: drawn.append(1) or music(*a))
    for step in range(1, 6):
        _swing(view, step)
        qt.processEvents()
    assert drawn == []


def test_scrolling_leaves_no_trace_of_it_where_it_was(scrolled, monkeypatch):
    qt, view, area, _score = scrolled
    view.show_ghost(True, "pendulum", 50)
    qt.processEvents()
    before, told = view._ghost_box(), []
    paint = view.ghost.paint
    monkeypatch.setattr(
        view.ghost,
        "paint",
        lambda p, box, region, *a: told.append(region) or paint(p, box, region, *a),
    )
    area.verticalScrollBar().setValue(60)
    qt.processEvents()
    after = view._ghost_box()
    assert after.top() == pytest.approx(before.top() + 60, abs=1)
    drawn = QRegion()
    for region in told:
        drawn = drawn.united(region)
    assert QRegion(before.united(after)).intersected(view._sight()).subtracted(drawn).isEmpty()


# In the program ------------------------------------------------------------------------------


@pytest.fixture
def window(qt):
    clock = FakeClock(10.0)
    shown = MainWindow(Session(minuet()), Player(clock, RecordingSynth()), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    yield shown, clock
    shown._metronome.stop()
    shown._player.stop()
    shown._session.set_text(shown._session._saved)
    shown.close()


def test_it_is_off_until_it_is_asked_for(window):
    shown, _clock = window
    shown._bar._metronome.setChecked(True)
    shown._tick()
    assert not shown._view.ghost.shown


def test_it_shows_while_the_metronome_ticks_and_goes_when_it_stops(window):
    shown, _clock = window
    shown._bar._ghost.setChecked(True)
    shown._tick()
    assert not shown._view.ghost.shown, "nothing ticks yet"
    shown._bar._metronome.setChecked(True)
    shown._tick()
    assert shown._view.ghost.shown
    shown._metronome.stop()
    shown._tick()
    assert not shown._view.ghost.shown


def test_its_menu_shows_it_at_rest_and_sizes_it_under_the_eye(window, qt):
    shown, _clock = window
    menu = shown._bar._metronome.menu()
    menu.aboutToShow.emit()
    shown._bar._ghost.setChecked(True)
    shown._bar._ghost_size.setValue(40)
    shown._tick()
    small = shown._view._ghost_box()
    shown._bar._ghost_size.setValue(80)
    shown._tick()
    assert shown._view._ghost_box().height() > 1.8 * small.height()
    menu.aboutToHide.emit()
    shown._tick()
    assert not shown._view.ghost.shown
    assert settings.get(settings.METRONOME_GHOST) is True
    assert settings.get(settings.METRONOME_GHOST_SIZE) == 80


def test_it_looks_as_the_metronome_page_shows_the_beat(window):
    shown, _clock = window
    shown._bar._ghost.setChecked(True)
    shown._bar._metronome.setChecked(True)
    shown._tick()
    pendulum = shown._view._ghost_box()
    shown._metronome.choose_view("ball")
    shown._tick()
    ball = shown._view._ghost_box()
    assert ball.width() / ball.height() > 3 > pendulum.width() / pendulum.height()


def test_while_the_score_plays_its_bars_are_the_scores(window, qt):
    shown, clock = window
    page = shown._metronome
    page.choose_view("bar")
    shown._bar._ghost.setChecked(True)
    shown._bar._metronome.setChecked(True)

    def bars():
        shown._tick()
        page.refresh()
        shown._view.grab()
        return page.views["bar"]._per_bar, shown._view.ghost._views["bar"]._per_bar

    assert bars() == (4, 4), "as many beats as the page was given"
    shown._player.play()
    clock.advance(0.5)
    assert bars() == (3, 3), "a minuet"


def test_options_change_it_at_once(window):
    shown, _clock = window
    settings.put(settings.METRONOME_GHOST, True)
    settings.put(settings.METRONOME_GHOST_SIZE, 30)
    shown.apply_preferences()
    assert shown._bar._ghost.isChecked() and shown._bar._ghost_size.value() == 30
    shown._bar._metronome.setChecked(True)
    shown._tick()
    assert shown._view.ghost.shown
