"""The rhythm game, sight-reading and dictation: their own scores, judged and marked."""

from __future__ import annotations

from fractions import Fraction

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from euterpes.core.engraving import Place
from euterpes.core.practice import Verdict
from euterpes.core.transport import TransportState
from euterpes.services.player import Player
from euterpes.ui.exercises import (
    IDLE_TICK_MS,
    TICK_MS,
    DictationPage,
    RhythmGamePage,
    SightReadingPage,
)
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

STEP = 1 / 60


@pytest.fixture
def clock():
    return FakeClock(10.0)


@pytest.fixture
def player(clock):
    return Player(clock, RecordingSynth(), lookahead=0.1)


def run(page, clock, seconds):
    for _ in range(round(seconds / STEP)):
        page.tick()
        clock.advance(STEP)


def due(page):
    """Each note of the piece: when it is due and when it ends, in seconds after the count-in,
    and its pitch."""
    whole = 60 / (page.piece.tempo * page.piece.meter.beat)  # seconds of a whole note
    found, at = [], Fraction(0)
    for bar in page.piece.bars:
        for value in bar:
            end = float((at + value.length) * whole)
            if not value.rest and not (found and found[-1][3]):  # a tied note is not played again
                found.append((float(at * whole), end, value.pitch.midi, value.tie))
            elif found and found[-1][3] and not value.rest:
                found[-1] = (found[-1][0], end, found[-1][2], value.tie)
            at += value.length
    return [(when, end, pitch) for when, end, pitch, _tie in found]


def play_it(page, clock, wrong_pitch=None, held=0.9):
    """Play the piece in time, each note held for ``held`` of its length."""
    count_in = float(page.piece.meter.pulses * 60 / page.piece.tempo)
    begun = clock.now()
    for when, end, pitch in due(page):
        run(page, clock, begun + count_in + when - clock.now())
        page.note(wrong_pitch or pitch, 90)
        run(page, clock, (end - when) * held)
        page.note(wrong_pitch or pitch, 0)
    run(page, clock, 6.0)


def test_playing_the_rhythm_in_time_scores_every_note_and_marks_the_staff(qt, player, clock):
    page = RhythmGamePage(player, load_music_font(), seed=3)
    page.level.setCurrentIndex(0)
    page.bars.setValue(2)
    assert page.rhythm is not None and len(page.rhythm.bars) == 2
    page.start()
    assert page.running and page.practice.active
    play_it(page, clock, wrong_pitch=40)  # any pitch counts
    assert not page.running
    summary = page.practice.summary()
    assert summary.correct == summary.expected and summary.wrong == 0
    assert page.hero.text() == "100 %" and page.hero.isVisibleTo(page)
    assert set(page.stage.view._marks.values()) == {
        page.practice.marks[k] for k in page.practice.marks
    }
    assert "Every note right" in page.step.text()
    page.deactivate()


def test_sight_reading_wants_the_written_pitch(qt, player, clock):
    page = SightReadingPage(player, load_music_font(), seed=4)
    page.level.setCurrentIndex(0)
    page.bars.setValue(2)
    page.start()
    play_it(page, clock)
    assert page.hero.text() == "100 %"
    page.start()
    play_it(page, clock, wrong_pitch=30)
    summary = page.practice.summary()
    assert summary.correct == 0 and summary.wrong > 0
    page.deactivate()


def test_a_note_let_go_too_soon_spoils_a_perfect_run_unless_the_input_cannot_tell(
    qt, player, clock
):
    page = SightReadingPage(player, load_music_font(), seed=4)
    page.level.setCurrentIndex(0)
    page.bars.setValue(2)
    page.start()
    play_it(page, clock, held=0.3)
    summary = page.practice.summary()
    assert summary.correct == summary.expected and summary.short > 0
    assert "too short" in page.detail.text()
    assert "Every note right" not in page.step.text()
    page.input_choices = lambda options: options  # the microphone: no note's end is heard
    page.start()
    play_it(page, clock, held=0.3)
    assert page.practice.summary().short == 0 and "Every note right" in page.step.text()
    page.deactivate()


def test_every_verdict_has_a_colour_on_the_staff(qt, player):
    page = SightReadingPage(player, load_music_font(), seed=4)
    page.bars.setValue(page.bars.maximum())
    notes = [e.id for e in page.stage.view._score.events() if e.notes]
    marks = dict(zip(notes, Verdict, strict=False))
    assert len(marks) == len(Verdict)  # every verdict, a note each
    page.stage.view.set_marks(marks)
    assert set(page.stage.view.colours().events) >= set(marks)
    page.stage.view.grab()  # and the staff paints with them
    page.deactivate()


def test_the_pedal_holds_a_key_let_go_in_a_game(qt, player, clock):
    page = RhythmGamePage(player, load_music_font(), seed=3)
    page.level.setCurrentIndex(0)
    page.bars.setValue(2)
    page.start()
    page.pedal(True)
    play_it(page, clock, held=0.3)
    assert page.practice.summary().short == 0
    page.deactivate()


def test_sight_reading_follows_the_clef_chosen(qt, player):
    page = SightReadingPage(player, load_music_font(), seed=1)
    page.clef.setCurrentIndex(page.clef.findData("bass"))
    page.clef.activated.emit(page.clef.currentIndex())
    assert "\\clef bass" in page.piece.text()
    page.deactivate()


def test_space_starts_a_run_escape_stops_it_and_keys_tap_only_while_it_runs(qt, player):
    page = RhythmGamePage(player, load_music_font(), seed=1)
    page.show()
    space = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Space, Qt.KeyboardModifier.NoModifier)
    assert page.eventFilter(page.stage, space)
    assert page.running
    key = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_A, Qt.KeyboardModifier.NoModifier)
    assert page.eventFilter(page.stage, key)
    assert len(page.practice._inbox) == 1
    escape = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier)
    assert page.eventFilter(page.stage, escape)
    assert not page.running
    assert not page.eventFilter(page.stage, key)  # no run, no taps: keys work as ever
    page.listen()
    assert page.eventFilter(page.stage, escape)  # Escape stops the bars heard too
    assert page.player.state is TransportState.STOPPED
    assert not page.eventFilter(page.stage, escape)  # nothing going on: Escape is not taken
    page.close()


def test_a_new_rhythm_follows_the_level_and_bars_chosen(qt, player):
    page = RhythmGamePage(player, load_music_font(), seed=5)
    page.level.setCurrentIndex(4)
    page.level.activated.emit(4)
    page.bars.setValue(3)
    assert len(page.rhythm.bars) == 3
    assert page.tempo.value() == page.rhythm.tempo == 66  # level 5's own
    before = page.rhythm
    page.new_button.click()
    assert page.rhythm != before
    assert player.timeline is not None  # the companion plays the rhythm, not the piece
    page.deactivate()


def test_dictation_is_written_on_its_own_staff_and_marked_six_ways(qt, player):
    page = DictationPage(player, load_music_font(), seed=2)
    page.begin()  # as when it is first shown
    assert page.stage.isHidden()  # the melody is heard, not seen
    assert "\\key" in page.answer_editor.toPlainText()  # an answer staff of its own
    page.check_button.click()  # the empty staff: little is right
    assert page.marking is not None and page.marking.total < 100
    assert not page.stage.isHidden()
    page.answer_editor.setPlainText(page.melody.text())  # the melody itself
    page._reread()
    page.check_button.click()
    assert page.hero.text() == "100 / 100"
    assert "Intervals <b>20 / 20</b>" in page.detail.text()
    page.new_button.click()
    assert page.stage.isHidden() and page.hero.isHidden()
    page.play_button.click()
    assert player.playing
    page.deactivate()
    assert not player.playing


def test_a_one_bar_dictation_at_level_three_is_made_and_the_given_note_scores_nothing(qt, player):
    page = DictationPage(player, load_music_font(), seed=0)
    page.begin()  # as when it is first shown
    page.level.setCurrentIndex(page.level.count() - 1)
    page.level.activated.emit(page.level.currentIndex())
    for _attempt in range(8):  # a single held note, most times: it once raised IndexError
        page.bars.setValue(2)
        page.bars.setValue(1)
        assert page.melody is not None and len(page.melody.bars) == 1
    page.bars.setValue(3)
    page.check_button.click()  # the staff as it was handed out, the first note on it
    assert page.marking is not None and page.marking.total == 0
    page.answer_editor.setPlainText(page.melody.text())
    page._reread()
    page.check_button.click()
    assert page.hero.text() == "100 / 100"
    assert set(page.stage.view._marks.values()) == {Verdict.CORRECT}  # every note shown right
    page.deactivate()


def test_the_writing_tools_write_on_the_answer_staff_and_undo_takes_it_back(qt, player):
    page = DictationPage(player, load_music_font(), seed=2)
    page.begin()  # as when it is first shown
    given = page.answer_editor.toPlainText()
    page.first_note.setChecked(False)  # an untouched staff loses the first note at once
    assert page.answer_editor.toPlainText() != given
    before = page.answer_editor.toPlainText()
    page.writer.tool("value 2")  # a crotchet
    page.answer.view.place_clicked.emit(Place(0, 0, Fraction(0), 0))
    after = page.answer_editor.toPlainText()
    assert after != before
    notes = [e for e in page._document.score.events() if e.notes]
    assert len(notes) == 1
    page.first_note.setChecked(True)  # a begun answer is never thrown away
    assert page.answer_editor.toPlainText() == after
    page.undo()
    assert page.answer_editor.toPlainText() == before
    page.deactivate()


def test_a_dictation_note_is_written_in_silence_and_both_melodies_play_once_checked(qt, player):
    page = DictationPage(player, load_music_font(), seed=2)
    page.begin()  # as when it is first shown
    assert page.writer._sound is None  # hearing each note as it is placed would give it away
    assert not page.hear_button.isEnabled()
    page.check_button.click()
    assert page.hear_button.isEnabled()
    page.hear_button.click()
    assert player.playing and page._hearing_answer
    page.tick()
    assert page.stage.view._cursor is None  # the cursor runs on the answer heard
    page.play_button.click()
    assert player.playing and not page._hearing_answer
    page.clear_button.click()
    assert not page.hear_button.isEnabled()
    page.deactivate()


def test_the_transport_play_plays_the_bars_of_a_game_and_never_starts_a_run(qt, player):
    page = SightReadingPage(player, load_music_font(), seed=2)
    page.begin()  # as when it is first shown
    page.listen_or_stop()
    assert player.playing and not page.running  # heard, as Listen does: nothing is judged
    page.listen_or_stop()
    assert not player.playing
    page.start()
    page.listen_or_stop()  # a run going on is stopped
    assert not page.running and not player.playing
    page.deactivate()


def test_a_game_ticks_slowly_while_idle_and_at_full_pace_while_it_plays(qt, player):
    page = RhythmGamePage(player, load_music_font(), seed=2)
    page.begin()  # as when it is first shown
    timer = page._timer
    assert timer.interval() == IDLE_TICK_MS
    page.listen()
    assert timer.interval() == TICK_MS
    page._ticked()
    assert timer.interval() == TICK_MS  # still playing
    page.stop()
    page._ticked()
    assert timer.interval() == IDLE_TICK_MS
    page.start()
    assert timer.interval() == TICK_MS
    page._ticked()
    assert timer.interval() == TICK_MS  # a run, counting in
    page.stop()
    page._ticked()
    assert timer.interval() == IDLE_TICK_MS
    page.deactivate()


def test_ctrl_and_the_wheel_zoom_every_staff_of_a_game_and_the_size_is_kept(qt, player):
    page = DictationPage(player, load_music_font(), seed=2)
    before = page.answer.view.zoom
    page.stage.view.zoom_requested.emit(1.15, QPointF())  # as Ctrl and the wheel ask
    assert page.answer.view.zoom == pytest.approx(before * 1.15)
    assert page.stage.view.zoom == page.answer.view.zoom
    other = SightReadingPage(player, load_music_font(), seed=2)
    assert other.stage.view.zoom == page.answer.view.zoom  # one size for every game
    page.deactivate()
    other.deactivate()


def test_every_game_puts_its_bars_and_clef_under_the_level(qt, player):
    for page in (
        DictationPage(player, load_music_font(), seed=2),
        SightReadingPage(player, load_music_font(), seed=2),
    ):
        sections = page.ribbon_sections()  # kept: the ribbon owns its groups' widgets
        captions = [caption for caption, _content in sections]
        assert captions[0] == "Level" and "Clef" not in captions
        page.deactivate()
        del sections


def test_the_answer_staff_has_a_tie_tool_for_notes_held_over_the_bar_line(qt, player):
    page = DictationPage(player, load_music_font(), seed=2)
    page.begin()  # as when it is first shown
    sections = dict(page.ribbon_sections())
    assert page.tie_button in sections["Note"]
    given = next(e for e in page._document.score.events() if e.notes)  # the first note, given
    page.tie_button.click()
    page.answer.view.note_pressed.emit(given.id, -1)
    tied = next(e for e in page._document.score.events() if e.notes)
    assert all(note.tie for note in tied.notes)
    assert "~" in page.answer_editor.toPlainText()
    page.deactivate()


def test_the_practice_page_opens_again_on_the_tab_that_was_left(qt):
    from euterpes.services.session import Session
    from euterpes.ui.main_window import WRITE, MainWindow
    from euterpes.ui.nav_rail import PRACTICE, TUNER
    from euterpes.ui.window_ribbon import PRACTICE_TAB, RHYTHM_TAB
    from tests.builders import minuet

    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    tabs = window._toolbar.tabs
    try:
        window.show_page(PRACTICE)
        assert tabs.currentIndex() == PRACTICE_TAB
        for left in (PRACTICE_TAB, RHYTHM_TAB):
            tabs.setCurrentIndex(left)
            for elsewhere in (WRITE, TUNER):
                window.show_page(elsewhere)
                assert tabs.currentIndex() == 0, "the Write page's own first tab"
                assert [tabs.isTabVisible(i) for i in (0, PRACTICE_TAB)] == [True, False]
                window.show_page(PRACTICE)
                assert tabs.currentIndex() == left
                assert [tabs.isTabVisible(i) for i in (0, PRACTICE_TAB)] == [False, True]
    finally:
        window.close()


def test_the_practice_page_has_a_tab_for_each_exercise_and_leaves_the_piece_alone(qt):
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.nav_rail import PRACTICE
    from euterpes.ui.window_ribbon import DICTATION_TAB, RHYTHM_TAB, SIGHT_TAB
    from tests.builders import minuet

    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.show()
    tabs = window._toolbar.tabs
    piece = window._parts.editor.toPlainText()
    try:
        window.show_page(PRACTICE)
        for tab, page in (
            (RHYTHM_TAB, window.rhythm_page),
            (SIGHT_TAB, window.sight_page),
            (DICTATION_TAB, window.dictation_page),
        ):
            tabs.setCurrentIndex(tab)
            assert window._exercises.currentWidget().widget() is page
        dictation = window.dictation_page
        dictation.writer.tool("value 2")
        dictation.answer.view.place_clicked.emit(Place(0, 0, Fraction(1, 2), 0))
        undo = next(button for button, glyph in window.ribbon.buttons if glyph == "undo")
        assert undo.isEnabled()  # it follows the answer's history, not the piece's
        window.undo()  # the answer's change, not the piece's
        assert not undo.isEnabled()
        assert window._page == PRACTICE, "writing the answer stays on the Practice page"
        assert window._parts.editor.toPlainText() == piece
        dictation.check_button.click()
        assert dictation.marking is not None
        tabs.setCurrentIndex(SIGHT_TAB)
        window._practice._panel._octave.setChecked(True)  # "Any octave counts"
        window.sight_page.bars.setFocus()  # the focus left in the Bars box
        window.sight_page.start()
        assert window.focusWidget() is window._keyboard  # the computer keys play
        options = window.sight_page.practice._options
        assert options.octave_free and options.lengths  # the panel's choices, keys' lengths
        window._player_stop()  # the bottom bar's Stop ends the game's run too
        assert not window.sight_page.running
        window._player_toggle()  # the bottom bar's Play: the bars are heard
        window._follow_playback()
        assert window._bar._play.property("glyph") == "pause"  # the bar shows the game playing
        window._player_stop()
        window._follow_playback()
        assert window._bar._play.property("glyph") == "play"
    finally:
        window._session.set_text(window._session._saved)
        window.close()
    QApplication.processEvents()
