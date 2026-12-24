"""Delay calibration: taps against clicks give the input delay."""

from __future__ import annotations

from statistics import median

import pytest

from euterpes.core.practice.calibration import Calibration


def test_taps_answer_their_clicks_in_order() -> None:
    calibration = Calibration((0.0, 1.0, 2.0))
    assert calibration.tap(0.05) is True
    assert calibration.tap(1.1) is True
    assert calibration.taps[1].click == 1.0


def test_a_second_tap_for_the_same_click_does_not_count() -> None:
    calibration = Calibration((0.0, 1.0))
    assert calibration.tap(0.05) is True
    assert calibration.tap(0.08) is False
    assert calibration.counted == 1


def test_a_click_without_a_tap_does_not_stop_the_count() -> None:
    calibration = Calibration(tuple(i * 0.6 for i in range(16)))
    assert calibration.tap(0.35) is False  # far late for the first click
    taps = [calibration.tap(click * 0.6 + 0.050) for click in (2, 3, 5, 6)]
    assert taps == [True] * 4
    assert calibration.measure() == pytest.approx(0.050)


def test_a_tap_too_late_answers_nothing() -> None:
    calibration = Calibration((0.0, 10.0))
    assert calibration.tap(0.5) is False
    assert calibration.taps[0].click is None
    assert calibration.counted == 0


def test_a_tap_that_anticipates_its_click_does_not_count() -> None:
    calibration = Calibration((0.0, 1.0))
    assert calibration.tap(0.05) is True
    assert calibration.tap(0.95) is False
    assert calibration.taps[1].click is None
    assert calibration.counted == 1


def test_a_recorded_sequence_gives_the_expected_delay() -> None:
    calibration = Calibration(tuple(i * 1.0 for i in range(12)))
    delays = [0.030, 0.042, 0.036, 0.038, 0.040, 0.044, 0.034]
    for click, delay in enumerate(delays):
        calibration.tap(click + delay)
    assert calibration.ready
    assert calibration.measure() == pytest.approx(median(delays), abs=1e-3)


def test_one_stray_distance_does_not_spoil_the_median() -> None:
    calibration = Calibration(tuple(i * 1.0 for i in range(12)))
    for click in range(5):
        calibration.tap(click + 0.040)
    calibration.tap(5 + 0.300)  # far late: answers nothing
    assert calibration.measure() == pytest.approx(0.040)


def test_no_measurement_before_enough_taps() -> None:
    calibration = Calibration((0.0, 1.0, 2.0, 3.0))
    for click in range(3):
        calibration.tap(click + 0.050)
    assert not calibration.ready
    assert calibration.measure() is None


def test_older_taps_are_dropped_so_the_run_stays_short() -> None:
    calibration = Calibration(tuple(i * 0.5 for i in range(40)))
    for click in range(20):
        calibration.tap(click * 0.5 + 0.050)
    assert len(calibration.taps) == 16
    assert calibration.counted == 20  # answers are kept; only the tap list stays short
    assert calibration.ready


def test_calibration_needs_a_click() -> None:
    with pytest.raises(ValueError):
        Calibration(())
