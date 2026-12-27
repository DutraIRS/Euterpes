"""Looping bars: the loop box, the Loop button, Alt on the score, and playing round."""

from fractions import Fraction

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from euterpes import settings
from euterpes.core.looping import Ramp
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.loop_box import LoopBox
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    clock = FakeClock(10.0)
    shown = MainWindow(Session(minuet()), Player(clock, RecordingSynth()), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    yield shown, clock
    shown._session.set_text(shown._session._saved)
    shown.close()


def test_the_loop_box_remembers_its_choices(qt):
    box = LoopBox()
    assert not box.enabled and box.ramp is None
    box.set_bars(2, 3)
    box._slower.setChecked(True)
    box._start.setValue(50)
    box._step.setValue(5)
    box.set_enabled(True)
    again = LoopBox()
    assert again.enabled
    assert again.bars == (2, 3)
    assert again.ramp == Ramp(50, 5)
    assert settings.get(settings.LOOP_FROM) == 2


def test_the_ramp_boxes_work_only_when_starting_slower(qt):
    box = LoopBox()
    assert not box._start.isEnabled()
    box._slower.setChecked(True)
    assert box._start.isEnabled() and box._step.isEnabled()


def test_choosing_bars_loops_them_in_the_player_and_shades_the_score(window):
    shown, _clock = window
    shown._panel.loop.set_bars(2, 3)
    shown._panel.loop.set_enabled(True)
    assert shown._player.loop is not None
    assert shown._view.loop == (Fraction(3, 4), Fraction(9, 4))
    assert shown._player.loop_seconds is not None
    assert shown._bar.loop_button.isChecked()
    shown._panel.loop.set_enabled(False)
    assert shown._player.loop is None
    assert shown._view.loop is None
    assert not shown._bar.loop_button.isChecked()


def test_the_loop_button_in_the_transport_bar_repeats_the_chosen_bars(window):
    shown, clock = window
    shown._panel.loop.set_bars(1, 1)
    shown._bar.loop_button.click()
    assert shown._panel.loop.enabled
    shown._player_toggle()
    for _ in range(round(6 / 0.05)):
        shown._player.tick()
        clock.advance(0.05)
    start, end = shown._player.loop_seconds
    assert shown._player.laps >= 1
    assert start <= shown._player.position() < end


def test_alt_and_drag_over_bars_of_the_score_chooses_them(window, qt):
    shown, _clock = window
    view = shown._view
    assert view.layout is not None
    bars = shown._document.score.bars

    def centre(index):
        left, top, right, bottom = view.layout.bands(bars[index].start, bars[index].end)[0]
        # The band is in the layout's own coordinates; the view places it on screen.
        return view.view_point((left + right) / 2, (top + bottom) / 2).toPoint()

    alt = Qt.KeyboardModifier.AltModifier
    chosen: list[tuple[int, int]] = []
    view.bars_chosen.connect(lambda first, last: chosen.append((first, last)))
    QTest.mousePress(view, Qt.MouseButton.LeftButton, alt, centre(1))
    assert view.loop is None
    QTest.mouseMove(view, centre(2))
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, alt, centre(2))
    assert chosen == [(1, 2)], "the drag never landed on the music: dead coordinates"
    assert shown._panel.loop.bars == (2, 3)
    assert shown._panel.loop.enabled
    assert view.loop == (bars[1].start, bars[2].end)


@pytest.mark.parametrize("narrow", [False, True])
def test_the_first_loop_says_at_the_shading_how_bars_are_chosen_and_never_again(window, qt, narrow):
    shown, _clock = window
    view, bars = shown._view, shown._document.score.bars
    bands = view.layout.bands(bars[1].start, bars[2].end)
    end = view.view_point(max(right for _left, _top, right, _bottom in bands), 0).x()
    if narrow:  # no room for the words at the right of the bars
        shown.resize(shown.width() - round(view._sight().right() - end) + 60, 800)
        qt.processEvents()
    shown._panel.loop.set_bars(2, 3)
    shown._bar.loop_button.click()
    tag = view._tag
    assert tag.isVisible() and "Alt" in tag.text()
    assert view._sight().contains(tag.geometry()), "all of it can be read"
    beside = min(abs(tag.x() - end), abs(tag.geometry().right() - end))  # on the side with room
    assert beside < 60, "at the end of the shaded bars"
    if narrow:
        assert tag.geometry().right() < end
    tag.hide()
    shown._bar.loop_button.click()
    shown._bar.loop_button.click()
    assert not view._tag.isVisible()


def test_the_tip_waits_for_a_loop_in_sight_and_not_for_one_who_drags_already(window, qt):
    shown, _clock = window
    view = shown._view
    shown._bar.loop_button.click()
    assert settings.get(settings.LOOP_TOLD) is True
    shown._bar.loop_button.click()
    settings.put(settings.LOOP_TOLD, False)
    shown._editor.setPlainText("{ \\time 4/4 " + "c'4 d' e' f' | " * 300 + "}")
    shown._reread_now()
    qt.processEvents()
    shown._panel.loop.set_bars(290, 292)
    view._tag.hide()
    shown._bar.loop_button.click()
    assert not view._tag.isVisible(), "the shading is far down the score"
    assert settings.get(settings.LOOP_TOLD) is False
    view.bars_chosen.emit(0, 1)
    assert settings.get(settings.LOOP_TOLD) is True


def test_a_loop_survives_editing_the_text(window):
    shown, _clock = window
    shown._panel.loop.set_bars(2, 3)
    shown._panel.loop.set_enabled(True)
    shown._editor.setPlainText(shown._editor.toPlainText() + "\n% a comment")
    shown._reread_now()
    assert shown._view.loop == (Fraction(3, 4), Fraction(9, 4))


def test_the_loop_button_repeats_the_bars_of_the_selected_notes_and_only_them(window, qt):
    """B6: select notes, press Loop: their bars repeat, shaded, and nothing else is heard."""
    shown, clock = window
    score = shown._document.score
    bars = score.bars
    shown._panel.loop.set_bars(1, 1)  # an earlier choice, which the selection overrides
    in_bars = [e for e in score.events() if e.notes and bars[1].start <= e.onset < bars[2].end]
    first = min(in_bars, key=lambda e: e.onset)
    last = max(in_bars, key=lambda e: e.onset)
    shown._staff_editor._choose([first.id, last.id])
    shown._bar.loop_button.click()
    assert shown._panel.loop.bars == (bars[1].number, bars[2].number)
    assert shown._view.loop == (bars[1].start, bars[2].end), "the chosen bars are shaded"
    allowed = {n.pitch.midi for e in in_bars for n in e.notes}
    synth = shown._player._synth.synth
    synth.calls.clear()
    shown._player_toggle()
    for _ in range(round(8 / 0.05)):
        shown._player.tick()
        clock.advance(0.05)
    heard = {call[1] for call in synth.of("on")}
    assert heard and heard <= allowed, "a note outside the looped bars was played"
    assert shown._player.laps >= 1
    shown._player_stop()


def test_without_a_selection_the_loop_button_keeps_the_bars_chosen_before(window):
    shown, _clock = window
    shown._staff_editor._choose([])
    shown._panel.loop.set_bars(3, 4)
    shown._bar.loop_button.click()
    assert shown._panel.loop.bars == (3, 4)


def test_the_loop_button_names_the_bars_that_repeat_and_a_click_ends_it(window):
    shown, _clock = window
    button = shown._bar.loop_button
    how = button.toolTip()
    assert button.text() == ""
    shown._panel.loop.set_bars(3, 2)
    shown._panel.loop.set_enabled(True)
    assert button.text() == "Bars 2 to 3" and button.text() in button.toolTip()
    assert button.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonTextBesideIcon
    shown._panel.loop.set_bars(2, 2)
    assert button.text() == "Bar 2"
    button.click()
    assert shown._player.loop is None
    assert button.text() == "" and button.toolTip() == how


def test_in_a_narrow_bar_the_loop_button_keeps_only_its_icon(window):
    shown, _clock = window
    bar = shown._bar
    needed = bar.minimumSizeHint().width()
    shown._panel.loop.set_bars(2, 3)
    shown._panel.loop.set_enabled(True)
    assert bar.minimumSizeHint().width() == needed, "the window could no longer be as narrow"
    bar._fit_width(needed)
    assert bar.loop_button.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonIconOnly


def test_the_loop_button_says_how_the_bars_are_chosen(window):
    tip = window[0]._bar.loop_button.toolTip()
    assert "selected notes" in tip and "Alt" in tip and "shaded" in tip
