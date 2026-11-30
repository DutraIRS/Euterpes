"""The tuner page: the tone to tune by, fixed mode, and the live summary (nothing is kept)."""

import pytest

from euterpes import settings
from euterpes.core.frames import PitchFrame
from euterpes.core.tuning import frequency_of
from euterpes.dsp.tone import ReferenceTone
from euterpes.ui.tuner import OLD_HISTORY, TunerPage


@pytest.fixture
def page(qt):
    shown = TunerPage(ReferenceTone())
    yield shown
    shown.deleteLater()


def test_a_string_button_chooses_the_note_and_the_tone_sounds_it(page):
    page._instrument.setCurrentIndex(page._instrument.findData("guitar"))
    assert [b.text() for b in page._strings.findChildren(type(page._play))] == [
        "E2",
        "A2",
        "D3",
        "G3",
        "B3",
        "E4",
    ]
    page.choose(45)  # A2
    page._play.setChecked(True)
    assert page.tone_playing
    assert page.tone.frequency == pytest.approx(110.0)
    page._reference.setValue(442.0)  # retuned with A4
    assert page.tone.frequency == pytest.approx(frequency_of(45, 442.0))
    page.stop_tone()
    assert not page.tone_playing
    assert settings.get(settings.TUNER_TONE) == 45


def test_the_strings_come_up_in_the_note_names_chosen_before_this_start(page, qt):
    """A start reads Options after the page is built: shown, the page names its strings again."""
    from euterpes.core import naming
    from euterpes.ui import names

    names._system = naming.LETTERS  # the page is built before Options are read
    page._instrument.setCurrentIndex(page._instrument.findData("guitar"))
    settings.put(settings.NOTE_NAMES, naming.SOLFEGE)
    names.refresh()  # what a start does, once the pages exist
    try:
        page.show()
        qt.processEvents()
        page.choose(45)
        row = page._strings.layout()
        buttons = [row.itemAt(index).widget() for index in range(row.count())]
        assert [button.text() for button in buttons] == ["Mi2", "La2", "Re3", "Sol3", "Si3", "Mi4"]
        assert [button.text() for button in buttons if button.isChecked()] == ["La2"]
    finally:
        names._system = naming.LETTERS
        settings.put(settings.NOTE_NAMES, naming.LETTERS)


def test_the_wheel_chooses_any_note_by_keys_and_buttons(page, qt):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    page._instrument.setCurrentIndex(page._instrument.findData("chromatic"))
    page.choose(60)
    page._wheel.setFocus()
    QTest.keyClick(page._wheel, Qt.Key.Key_Up)  # an octave up
    assert page.target == 72  # C5
    QTest.keyClick(page._wheel, Qt.Key.Key_Left)  # a semitone down
    assert page.target == 71
    page._steps[0].click()  # the leftmost button: down an octave
    assert page.target == 59


def test_a_goal_note_locks_the_wheel_but_the_buttons_still_move_the_goal(page):
    page.choose(69)
    page._fixed.setChecked(True)
    assert page._wheel.locked and page._steps[1].isEnabled()
    page._wheel.step(5)
    assert page.target == 69
    page._steps[1].click()  # down a semitone: the goal itself moves
    assert page.target == 68
    page._steps[3].click()  # up an octave
    assert page.target == 80
    page._fixed.setChecked(False)
    page._wheel.step(1)
    assert page.target == 81


def test_without_a_goal_the_wheel_turns_to_the_note_heard(page):
    page._fixed.setChecked(False)
    page.show_frame(PitchFrame(0.0, frequency_of(64), 0.5))  # E4
    assert page.target == 64
    assert page._wheel.midi == 64
    assert page.gauge.reading.name == "E"


def test_a_note_has_its_other_spelling_after_a_slash(qt):
    from euterpes.ui.tuner_dial import label

    assert label(61) == "C♯4/D♭4"
    assert label(60) == "C4/B♯3"


def test_fixed_mode_measures_against_the_chosen_note(page):
    page.choose(45)
    page._fixed.setChecked(True)
    page.show_frame(PitchFrame(0.0, frequency_of(43), 0.5))
    assert page.gauge.reading.name == "A"
    assert page.gauge.reading.cents == pytest.approx(-200.0)
    page._fixed.setChecked(False)
    page.show_frame(PitchFrame(0.1, frequency_of(43), 0.5))
    assert page.gauge.reading.name == "G"


def test_listening_is_summarised_when_it_stops_and_nothing_is_kept(page):
    page._listen.setChecked(True)
    for index in range(25):
        page.show_frame(PitchFrame(index * 0.05, frequency_of(69) * 1.001, 0.5))
    page._listen.setChecked(False)
    assert page._summary.text().startswith("Last session")
    assert not settings.store().contains(OLD_HISTORY)
    assert not hasattr(page, "sessions"), "no chart of past sessions"


def test_a_history_kept_by_an_older_version_is_removed(qt):
    settings.store().setValue(OLD_HISTORY, '[{"date": "2026-11-01"}]')
    shown = TunerPage()
    try:
        assert not settings.store().contains(OLD_HISTORY)
    finally:
        shown.close()


def test_the_chart_and_the_summary_cover_the_whole_session(page):
    """Five minutes going flat by two cents a minute: all five are charted and summarised."""
    page._listen.setChecked(True)
    for tick in range(5 * 60 * 20):  # twenty frames a second
        seconds = tick / 20
        cents = -2.0 * seconds / 60
        page.show_frame(PitchFrame(seconds, frequency_of(69) * 2 ** (cents / 1200), 0.5))
    chart = page.chart._readings
    assert chart[0][0] < 1.0 and chart[-1][0] > 5 * 60 - 1.0
    summary = page.log.summary()
    assert summary.minutes == pytest.approx(5.0, abs=0.01)
    assert summary.drift_per_minute == pytest.approx(-2.0, abs=0.1)
    page._listen.setChecked(False)
    assert "going flat by 2 ¢ a minute" in page._summary.text()


@pytest.mark.parametrize("cents", [8.0, 20.0, -14.0])
def test_the_needle_never_crosses_the_name_of_the_note(qt, cents):
    """Painted leaning a little off, the needle stays inside the wheel of notes."""
    from euterpes.ui.tuner_dial import GAUGE_RADIUS, RING_INNER, TunerDial

    dial = TunerDial()
    dial.resize(600, 380)
    dial.needle = cents
    assert GAUGE_RADIUS + 0.005 < RING_INNER


def test_a_drag_turns_the_wheel_and_a_click_beside_the_visor_picks_that_note(qt):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    from euterpes.ui.tuner_dial import TunerDial

    dial = TunerDial()
    dial.resize(600, 380)
    dial.show()
    heard = []
    dial.chosen.connect(heard.append)
    beside = dial._at(0.83, 50.0).toPoint()  # inside the first note's sector, beside the visor
    QTest.mouseClick(dial, Qt.MouseButton.LeftButton, pos=beside)
    assert heard == [70]
    top = dial._at(0.83, 0.0).toPoint()
    QTest.mousePress(dial, Qt.MouseButton.LeftButton, pos=top)
    to: QPoint = dial._at(0.83, 50.0).toPoint()
    QTest.mouseMove(dial, to)
    QTest.mouseRelease(dial, Qt.MouseButton.LeftButton, pos=to)
    assert dial.midi == 69, "turned clockwise by one note: the lower note comes to the top"
    dial.close()


def test_the_tone_takes_an_instrument_of_the_soundfont_from_the_page(page, tmp_path):
    from euterpes.ui import soundfonts
    from tests.dsp.sf2_builder import simple_font

    assert [page._sound.itemText(i) for i in range(page._sound.count())] == ["Plain tuning tone"]
    assert not page._sound.isEnabled(), "nothing to choose without a soundfont"
    soundfonts._opened = None
    settings.put(settings.SOUNDFONT_PATH, str(simple_font(tmp_path / "mine.sf2")))
    announced = []
    soundfonts.on_change(lambda: announced.append(settings.get(settings.SOUNDFONT_TUNER)) or "")
    try:
        page.refresh_sounds()
        names = [page._sound.itemText(i) for i in range(page._sound.count())]
        assert names == ["Plain tuning tone", "Test Organ"]  # a piano dies away: it only strikes
        page._sound.setCurrentIndex(1)
        page._sound.activated.emit(1)
        assert settings.get(settings.SOUNDFONT_TUNER) == "0:19"
        assert announced == ["0:19"], "the tone was not told to change its sound"
    finally:
        soundfonts._listeners.pop()
        settings.put(settings.SOUNDFONT_PATH, "")
        settings.put(settings.SOUNDFONT_TUNER, "")
        soundfonts._opened = None


def test_strike_sounds_the_note_once_and_lets_it_die_away(page):
    page.choose(69)
    page.strike()
    assert page.tone.playing and page.striking
    assert abs(page.tone.frequency - frequency_of(69, page.reference)) < 0.01
    page._struck.timeout.emit()
    assert not page.tone.playing


def test_holding_the_tone_ends_a_strike(page):
    page.strike()
    page._play.setChecked(True)
    assert not page.striking and page.tone.playing


@pytest.fixture
def font(tmp_path, monkeypatch):
    from euterpes.ui import soundfonts
    from tests.dsp.sf2_builder import Preset, Zone, sine_sample, write_sf2

    monkeypatch.setattr(soundfonts, "_opened", None)
    path = write_sf2(
        tmp_path / "gm.sf2",
        [sine_sample()],
        [
            Preset("Test Piano", 0, 0, (Zone(0),)),
            Preset("Test Guitar", 0, 25, (Zone(0),)),
            Preset("Test Violin", 0, 40, (Zone(0),)),
            Preset("Test Organ", 0, 19, (Zone(0),)),
        ],
    )
    settings.put(settings.SOUNDFONT_PATH, str(path))
    yield path
    settings.put(settings.SOUNDFONT_PATH, "")
    settings.put(settings.SOUNDFONT_TUNER, "")


def test_strike_sounds_like_the_chosen_sound_and_falls_back_to_the_instruments(font):
    from euterpes.ui import soundfonts

    # The sound chosen under "Sounds like" is the strike's too, even for "any note".
    struck = soundfonts.strike_tone("chromatic", "0:19", 44100)
    assert struck is not None and struck._synth._preset.name == "Test Organ"
    # No sound chosen: the instrument's own, when the soundfont has it.
    struck = soundfonts.strike_tone("guitar", "", 44100)
    assert struck is not None and struck._synth._preset.name == "Test Guitar"
    # A sound the font has not (the bass): the pure tone.
    assert soundfonts.strike_tone("bass", "", 44100) is None


def test_the_held_tone_offers_only_sounds_that_hold(page, font):
    page.refresh_sounds()
    offered = [page._sound.itemText(i) for i in range(page._sound.count())]
    assert offered == ["Plain tuning tone", "Test Organ", "Test Violin"]  # no piano, no guitar


def test_a_bowed_instrument_brings_its_own_sound_and_a_plucked_one_keeps_the_held_one(page, font):
    page._instrument.setCurrentIndex(page._instrument.findData("violin"))
    assert settings.get(settings.SOUNDFONT_TUNER) == "0:40"
    assert page._sound.currentText() == "Test Violin"
    page._instrument.setCurrentIndex(page._instrument.findData("guitar"))
    assert settings.get(settings.SOUNDFONT_TUNER) == "0:40"  # a guitar's sound only strikes


def test_the_controls_stand_on_three_cards_with_plain_labels(page):
    from PySide6.QtWidgets import QFrame, QLabel

    cards = [box for box in page.findChildren(QFrame) if box.objectName() == "Card"]
    assert len(cards) == 3
    dial, tone, chart = cards
    assert dial.isAncestorOf(page._listen) and dial.isAncestorOf(page._reference)
    assert dial.isAncestorOf(page._fixed)
    for widget in (page._instrument, page._play, page._strike, page._sound):
        assert tone.isAncestorOf(widget)
    assert chart.isAncestorOf(page.chart)
    labels = {label.text() for label in tone.findChildren(QLabel)}
    assert {"Tuning for", "Instrument (soundfont)"} <= labels
