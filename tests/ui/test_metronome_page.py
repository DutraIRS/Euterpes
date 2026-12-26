"""One metronome, switched from the bottom bar or from its page: off anywhere is off everywhere.

While it is on, it clicks along with the score when the score plays and ticks on its own at the
page's tempo when it does not. The bar's button is a split button: a click switches it, the
arrow opens the page and sets the count-in. It is off at every start.
"""

from __future__ import annotations

from itertools import pairwise

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui import pendulum
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    from euterpes.ui.main_window import MainWindow

    clock = FakeClock(10.0)
    synth = RecordingSynth()
    shown = MainWindow(Session(minuet()), Player(clock, synth), load_music_font())
    shown.resize(1100, 760)
    shown.show()
    qt.processEvents()
    yield shown, clock, synth
    shown._metronome.stop()
    shown._session.set_text(shown._session._saved)
    shown.close()


def _run(window, clock, seconds: float) -> None:
    for _ in range(round(seconds * 60)):
        clock.advance(1 / 60)
        window._tick()


def _clicks_between(synth, start: float, end: float) -> int:
    return sum(1 for click in synth.of("click") if start <= click[2] < end)


def test_the_bar_switches_the_metronome_on_and_it_ticks_alone(window):
    shown, clock, synth = window
    QTest.mouseClick(shown._bar.metronome_button, Qt.MouseButton.LeftButton)
    assert shown.metronome_on
    assert shown._metronome._start.text() == "Stop", "the page shows the same switch"
    _run(shown, clock, 2.0)
    assert _clicks_between(synth, 10.0, 12.2) >= 2
    QTest.mouseClick(shown._bar.metronome_button, Qt.MouseButton.LeftButton)
    assert not shown.metronome_on
    assert not shown._player.pulse_running
    assert shown._metronome._start.text() == "Start"


def test_off_on_the_page_is_off_in_the_bar_too(window):
    shown, _clock, _synth = window
    shown._metronome.toggle()
    assert shown._bar.metronome_on
    shown._metronome.toggle()
    assert not shown._bar.metronome_on
    assert not shown._player.pulse_running


def test_it_clicks_with_the_score_then_alone_and_stop_stops_it(window):
    shown, clock, synth = window
    shown._metronome.set_on(True)
    shown._player_toggle()
    _run(shown, clock, 1.5)
    assert shown._player.playing and not shown._player.pulse_running
    played = synth.of("click")
    assert played, "no click along with the score"
    shown._player.stop()  # the score ends, not Stop: the metronome left on goes on alone
    _run(shown, clock, 1.5)
    assert shown._player.pulse_running, "the metronome left on did not go on alone"
    shown._player_stop()  # Stop stops the metronome too
    _run(shown, clock, 0.5)
    assert not shown.metronome_on and not shown._player.pulse_running
    before = len(synth.of("click"))
    shown._player_toggle()
    _run(shown, clock, 1.5)
    shown._player_stop()
    assert len(synth.of("click")) == before, "switched off, the score still clicked"


def test_the_metronome_is_off_at_every_start(window):
    shown, _clock, _synth = window
    assert not shown.metronome_on
    assert not shown._bar.metronome_on


def test_the_arrow_opens_the_page_and_sets_the_count_in(window):
    from euterpes.ui.main_window import METRONOME

    shown, _clock, _synth = window
    shown._bar.metronome_page_requested.emit()
    assert shown.page == METRONOME
    shown._bar.count_in_chosen.emit(2)
    assert settings.get(settings.COUNT_IN_BARS) == 2
    assert shown._metronome._count_in.value() == 2
    shown._metronome._count_in.setValue(0)
    assert settings.get(settings.COUNT_IN_BARS) == 0


def test_letting_go_of_the_stick_switches_it_on_everywhere(window):
    shown, clock, synth = window
    shown._metronome._dragged(120.0)
    _run(shown, clock, 1.0)
    assert not shown.metronome_on and not synth.of("click"), "held, nothing clicks"
    shown._metronome._released(120.0)
    assert shown.metronome_on and shown._bar.metronome_on
    _run(shown, clock, 1.0)
    assert synth.of("click")


def test_a_metronome_running_swings_in_the_bar_on_every_page_the_metronome_page_too(window):
    from euterpes.ui.main_window import METRONOME, WRITE

    shown, clock, _synth = window
    shown.show_page(METRONOME)
    shown._metronome.set_on(True)
    _run(shown, clock, 0.2)
    assert shown._bar.swinging, "both pendulums swing on the metronome page"
    shown.show_page(WRITE)
    _run(shown, clock, 0.6)
    assert shown._bar.swinging
    shown._metronome.stop()
    _run(shown, clock, 0.1)
    assert not shown._bar.swinging


def test_the_slider_and_the_stick_share_one_range_of_tempos(window):
    shown, _clock, _synth = window
    slider = shown._metronome._slider
    assert (slider.minimum(), slider.maximum()) == (pendulum.SLOWEST, pendulum.FASTEST)


def test_the_page_names_a_tempo_with_the_word_the_whole_program_uses(window):
    from euterpes.core.metronome import MARKINGS, marking

    shown, _clock, _synth = window
    page = shown._metronome
    edges = [limit + step for limit, _name in MARKINGS for step in (-1, 0)]
    for tempo in (30, *edges, 250):
        page._set_tempo(tempo)
        assert page._word.text() == marking(tempo), tempo
    page._set_tempo(120)
    assert page._word.text() == "Allegro"
    page._set_tempo(200)
    assert page._word.text() == "Prestissimo"


def test_a_click_on_the_swinging_pendulum_stops_it_everywhere(window):
    from euterpes.ui.main_window import METRONOME

    shown, clock, _synth = window
    shown.show_page(METRONOME)
    shown._metronome.set_on(True)
    _run(shown, clock, 0.3)
    stick = shown._metronome.pendulum
    QTest.mouseClick(stick, Qt.MouseButton.LeftButton, pos=stick.rect().center())
    assert not shown.metronome_on and not shown._bar.metronome_on


def test_by_default_play_starts_with_the_piece_metronome_on_or_off(window):
    from euterpes import settings

    shown, clock, synth = window
    assert settings.get(settings.COUNT_IN_BARS) == 0, "no count-in unless one is chosen"
    for metronome in (True, False):
        shown._metronome.set_on(metronome)
        start = clock.now()
        shown._player_toggle()
        _run(shown, clock, 0.3)
        assert synth.of("on") and synth.of("on")[0][4] == pytest.approx(start, abs=0.1)
        shown._player_stop()
        synth.calls.clear()


def test_the_beat_can_be_shown_five_ways_and_the_choice_is_remembered(window, qt):
    from euterpes.ui.beat_views import VIEWS

    shown, _clock, _synth = window
    page = shown._metronome
    assert page.view == "pendulum"
    for key in VIEWS:
        page.choose_view(key)
        qt.processEvents()
        assert settings.get(settings.PULSE_VIEW) == key
        expected = page.views.get(key, page.pendulum)
        assert page._shown.currentWidget() is expected and expected.isVisibleTo(page)
    page.choose_view("pendulum")


@pytest.mark.parametrize("key", ["bar", "ball", "circle", "polygon"])
def test_each_view_keeps_step_with_the_clicks(window, qt, key):
    shown, clock, _synth = window
    page = shown._metronome
    page.choose_view(key)
    view = page.views[key]
    page.set_on(True)
    seen = []
    for _ in range(int(60 * 60 / page.per_minute * 4)):  # a bar of 4 beats, sixty frames a second
        clock.advance(1 / 60)
        page.refresh()
        seen.append((view._swing.beat, round(view.through_bar, 3)))
    page.stop()
    page.choose_view("pendulum")
    assert {beat for beat, _ in seen} == {1, 2, 3, 4}  # every beat of the bar was shown
    for (_, before), (beat, share) in pairwise(seen):
        assert share >= before or beat == 1  # it fills steadily, and starts again with the bar
    view.grab()  # paints without error


def test_the_ball_touches_the_walls_and_the_wall_it_hits_lights_then_fades():
    from euterpes.ui.beat_views import WALL_FLASH, wall_flash

    assert wall_flash(0.0) == (0, 1.0)  # the left wall on the first click
    assert wall_flash(1.0) == (1, 1.0)  # the right wall on the next
    assert wall_flash(2.0)[0] == 0
    side, strength = wall_flash(1.0 + WALL_FLASH / 2)
    assert side == 1 and strength == pytest.approx(0.5)
    assert wall_flash(1.0 + WALL_FLASH)[1] == pytest.approx(0.0)  # faded
    assert wall_flash(1.7)[1] == 0.0  # dark between hits


def test_the_ball_rests_against_the_wall_on_a_click_and_paints_lit_walls(qt):
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QImage, QPainter

    from euterpes.core.metronome import Swing
    from euterpes.ui.beat_views import BallView

    view = BallView()
    box = QRectF(0, 0, 400, 200)
    view.set_swing(Swing(0.0, 1, True), 4)
    left_x = view.ball_x(box)
    view.set_swing(Swing(1.0, 2, False), 4)
    right_x = view.ball_x(box)
    assert left_x < 200 < right_x  # beat 0 at the left wall, as wall_flash says

    for beats in (0.0, 0.1, 1.0, 1.1, 1.5):
        view.set_swing(Swing(beats, 1, True), 4)
        image = QImage(400, 200, QImage.Format.Format_ARGB32)
        image.fill(0)
        painter = QPainter(image)
        view.draw(painter, box)
        painter.end()
        assert not image.isNull()


def test_clicking_the_slider_track_jumps_to_that_tempo(qt):
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QMouseEvent, QPointingDevice

    from euterpes.ui.metronome_page import JumpSlider

    slider = JumpSlider(Qt.Orientation.Horizontal)
    slider.setRange(40, 240)
    slider.resize(200, 30)
    slider.setValue(40)
    local = QPointF(170, 15)
    event = QMouseEvent(
        QMouseEvent.Type.MouseButtonPress,
        local,
        slider.mapToGlobal(local.toPoint()),
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        QPointingDevice.primaryPointingDevice(),
    )
    slider.mousePressEvent(event)
    assert slider.value() > 180
