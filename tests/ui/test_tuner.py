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


def test_a_goal_note_locks_the_wheel_and_its_buttons(page):
    page.choose(69)
    page._fixed.setChecked(True)
    assert page._wheel.locked and not page._steps[1].isEnabled()
    page._wheel.step(5)
    assert page.target == 69
    page._fixed.setChecked(False)
    page._wheel.step(1)
    assert page.target == 70


def test_without_a_goal_the_wheel_turns_to_the_note_heard(page):
    page._fixed.setChecked(False)
    page.show_frame(PitchFrame(0.0, frequency_of(64), 0.5))  # E4
    assert page.target == 64
    assert page._wheel.midi == 64
    assert page.gauge.reading.name == "E"


def test_a_note_has_its_other_spelling_after_a_slash(qt):
    from euterpes.ui.volvelle import label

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
    """Painted leaning a little off, no needle-coloured pixel lands in the note's name."""
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QColor, QImage

    from euterpes.core.tuning import reading
    from euterpes.ui import theme
    from euterpes.ui.tuner import TunerGauge

    gauge = TunerGauge()
    gauge.resize(400, 260)
    gauge.reading = reading(frequency_of(69) * 2 ** (cents / 1200))
    gauge.needle = cents
    image = QImage(gauge.size(), QImage.Format.Format_ARGB32)
    image.fill(QColor(theme.current().window))
    gauge.render(image, QPoint(0, 0))
    assert gauge.size().toTuple() == (400, 260)
    radius = min(gauge.width() / 2.2, gauge.height() / 1.35)
    centre_x, centre_y = gauge.width() / 2, gauge.height() * 0.08 + radius
    needle = QColor(theme.current().accent)
    # The band of the note's name only: the cents under it are drawn in the needle's colour.
    crossings = [
        (x, y)
        for x in range(int(centre_x - radius * 0.5), int(centre_x + radius * 0.5))
        for y in range(int(centre_y - radius * 0.62), int(centre_y - radius * 0.32))
        if _close(image.pixelColor(x, y), needle)
    ]
    assert crossings == []


def _close(colour, target) -> bool:
    return (
        abs(colour.red() - target.red())
        + abs(colour.green() - target.green())
        + abs(colour.blue() - target.blue())
        < 40
    )


def test_the_tone_takes_an_instrument_of_the_soundfont_from_the_page(page, tmp_path):
    from euterpes.ui import soundfonts
    from tests.dsp.sf2_builder import simple_font

    assert [page._sound.itemText(i) for i in range(page._sound.count())] == ["Pure tone"]
    assert not page._sound.isEnabled(), "nothing to choose without a soundfont"
    soundfonts._opened = None
    settings.put(settings.SOUNDFONT_PATH, str(simple_font(tmp_path / "mine.sf2")))
    announced = []
    soundfonts.on_change(lambda: announced.append(settings.get(settings.SOUNDFONT_TUNER)) or "")
    try:
        page.refresh_sounds()
        names = [page._sound.itemText(i) for i in range(page._sound.count())]
        assert names == ["Pure tone", "Test Organ"]  # a piano dies away: it only strikes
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
    assert offered == ["Pure tone", "Test Organ", "Test Violin"]  # no piano, no guitar


def test_a_bowed_instrument_brings_its_own_sound_and_a_plucked_one_keeps_the_held_one(page, font):
    page._instrument.setCurrentIndex(page._instrument.findData("violin"))
    assert settings.get(settings.SOUNDFONT_TUNER) == "0:40"
    assert page._sound.currentText() == "Test Violin"
    page._instrument.setCurrentIndex(page._instrument.findData("guitar"))
    assert settings.get(settings.SOUNDFONT_TUNER) == "0:40"  # a guitar's sound only strikes


def test_the_controls_stand_in_two_captioned_groups_with_plain_labels(page):
    from PySide6.QtWidgets import QGroupBox, QLabel

    groups = {box.title(): box for box in page.findChildren(QGroupBox)}
    assert set(groups) == {"Reference tone"}
    tone = groups["Reference tone"]
    assert page._listen.parentWidget() is page and page._reference.parentWidget() is page
    # What to tune and how the tone sounds are both in the tone group, each under its own label.
    for widget in (page._instrument, page._play, page._strike, page._sound):
        assert widget.parentWidget() is tone
    labels = {label.text() for label in tone.findChildren(QLabel)}
    assert {"Tuning for", "Instrument"} <= labels
    assert "Tune" not in labels and "Played as" not in labels
