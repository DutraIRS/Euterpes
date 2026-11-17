"""The tuner page: the tone to tune by, fixed mode, and the history of sessions."""

import pytest

from euterpes import settings
from euterpes.core.frames import PitchFrame
from euterpes.core.tuning import frequency_of
from euterpes.dsp.tone import ReferenceTone
from euterpes.ui.tuner import SESSION_READINGS, TunerPage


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


def test_any_note_is_chosen_by_name_and_octave(page):
    page._instrument.setCurrentIndex(page._instrument.findData("chromatic"))
    page._note.setCurrentIndex(0)
    page._octave.setValue(5)
    assert page.target == 72  # C5


def test_fixed_mode_measures_against_the_chosen_note(page):
    page.choose(45)
    page._fixed.setChecked(True)
    page.show_frame(PitchFrame(0.0, frequency_of(43), 0.5))
    assert page.gauge.reading.name == "A"
    assert page.gauge.reading.cents == pytest.approx(-200.0)
    page._fixed.setChecked(False)
    page.show_frame(PitchFrame(0.1, frequency_of(43), 0.5))
    assert page.gauge.reading.name == "G"


def test_a_session_is_summarised_and_kept_when_listening_stops(page):
    page._listen.setChecked(True)
    for index in range(SESSION_READINGS + 5):
        page.show_frame(PitchFrame(index * 0.05, frequency_of(69) * 1.001, 0.5))
    page._listen.setChecked(False)
    assert len(page.sessions._sessions) == 1
    assert page._summary.text().startswith("Last session")
    page._clear_history()
    assert page.sessions._sessions == []


def test_a_moment_of_listening_is_not_a_session(page):
    page._listen.setChecked(True)
    page.show_frame(PitchFrame(0.0, 440.0, 0.5))
    page._listen.setChecked(False)
    assert page.sessions._sessions == []
