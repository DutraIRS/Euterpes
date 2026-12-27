"""A wheel's zoom bursts lay the score out once, at the zoom they reach."""

from __future__ import annotations

import importlib.util

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt, QTimer
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication

from euterpes.ui.score_display import ScoreDisplay
from euterpes.ui.score_view import ScoreView

spec = importlib.util.spec_from_file_location("builders", "tests/builders.py")
builders = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builders)


def _display() -> ScoreDisplay:
    """A display holding a real view, built without the whole window."""
    display = ScoreDisplay.__new__(ScoreDisplay)
    view = ScoreView("Bravura")
    view.set_score(builders.simple_score("C4:1 D4:1 E4:1", tempo=60), lambda position: 0.0)
    display._view = view
    display._pending = 1.0
    display.fitting = False
    display.zoom_elsewhere = lambda _factor: False
    display._wheel = QTimer()
    display._wheel.setSingleShot(True)
    display._wheel.setInterval(1)
    display._wheel.timeout.connect(display.settle)
    return display


def _settle(display: ScoreDisplay) -> None:
    """Run the timer's tick the way the event loop would."""
    display._wheel.timeout.emit()


def test_a_burst_of_wheel_steps_zooms_once(qt) -> None:
    display = _display()
    view = display._view
    started = view.zoom
    relayouts = 0
    original = view._relayout

    def counted() -> None:
        nonlocal relayouts
        relayouts += 1
        original()

    view._relayout = counted

    display.zoom(1.15)
    display.zoom(1.15)
    display.zoom(1.15)
    assert view.zoom == started  # nothing applies while the wheel keeps turning

    _settle(display)
    assert relayouts == 1
    assert view.zoom == pytest.approx(started * 1.15**3)


@pytest.mark.parametrize(
    ("turned", "asked"),
    [((0, 120), [1.15]), ((0, -120), [1 / 1.15]), ((120, 0), []), ((-120, 0), [])],
    ids=["up", "down", "left", "right"],
)
def test_only_a_wheel_turned_up_or_down_zooms(qt, turned, asked) -> None:
    """With Ctrl held, a finger that slid sideways on a touchpad made the score smaller."""
    view = ScoreView("Bravura")
    zooms: list[float] = []
    view.zoom_requested.connect(lambda factor, _point: zooms.append(factor))
    kind = Qt.MouseButton.NoButton, Qt.KeyboardModifier.ControlModifier
    phase = Qt.ScrollPhase.NoScrollPhase
    spot = QPointF(5, 5)
    wheel = QWheelEvent(spot, spot, QPoint(), QPoint(*turned), *kind, phase, False)
    QApplication.sendEvent(view, wheel)
    assert zooms == asked and wheel.isAccepted()


def test_a_single_step_still_applies_after_the_quiet_moment(qt) -> None:
    display = _display()
    started = display._view.zoom

    display.zoom(0.9)
    _settle(display)
    assert display._view.zoom == pytest.approx(started * 0.9)
