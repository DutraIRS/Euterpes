"""The calibration dialog: taps against clicks give the input delay."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QApplication

from euterpes import settings
from euterpes.services.player import Player
from euterpes.ui.calibration_dialog import LEAD_IN, TAPS_WANTED, CalibrationDialog
from tests.fakes import FakeClock, RecordingSynth

SCALE = r"\relative c' { \time 4/4 \tempo 4 = 120 c4 d e f | g1 }"
PERIOD = 0.6


@pytest.fixture
def qt():
    return QApplication.instance() or QApplication(["test"])


@pytest.fixture
def settings_file(tmp_path, monkeypatch):
    """Preferences go to a throwaway file, so tests do not touch the user's own."""
    path = tmp_path / "settings.ini"
    monkeypatch.setenv(settings.SETTINGS_FILE_VARIABLE, str(path))
    return path


@pytest.fixture
def player():
    clock = FakeClock(10.0)
    return Player(clock, RecordingSynth())


def test_a_tapped_sequence_measures_the_expected_delay(qt, player, settings_file):
    dialog = CalibrationDialog(player)
    dialog.start()
    begin = 10.05  # start() stamps the run at player.now() + 0.05
    delay = 0.045
    for tap in range(1, TAPS_WANTED + 1):  # the first click went by before the first tap
        dialog.tap(begin + LEAD_IN + tap * PERIOD + delay)
    assert dialog._progress.value() == dialog._progress.maximum()
    assert settings.get(settings.PRACTICE_DELAY_MS) == 45
    assert not player.pulse_running
    dialog.reject()


def test_the_pulse_clicks_sound_and_stop(player, settings_file):
    dialog = CalibrationDialog(player)
    dialog.start()
    assert player.pulse_running
    dialog.reject()
    assert not player.pulse_running


def test_too_few_taps_offer_trying_again(qt, player, settings_file):
    dialog = CalibrationDialog(player)
    dialog.start()
    player._clock.advance(30.0)
    dialog._tick()
    assert not player.pulse_running
    assert not dialog._again.isHidden()
    dialog.reject()
