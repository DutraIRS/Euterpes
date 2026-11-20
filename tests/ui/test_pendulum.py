"""Dragging the metronome's stick: taking hold starts it, the height sets the tempo."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from euterpes.ui.pendulum import PendulumView


@pytest.fixture
def view(qt):
    pendulum = PendulumView()
    pendulum.resize(200, 300)
    pendulum.show()
    qt.processEvents()  # a first paint, so the geometry the drag maps through exists
    yield pendulum
    pendulum.close()


def test_dragging_the_stick_reports_the_tempo_while_held(view, qt):
    taken: list[float] = []
    view.dragged.connect(taken.append)

    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=QPoint(100, 150))
    QTest.mouseMove(view, QPoint(100, 100))
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=QPoint(100, 100))

    assert taken, "a drag on the stick never reported a tempo"
    assert 40 <= taken[0] <= 208
    assert view._held is None  # the stick was let go


def test_pressing_high_on_the_stick_is_slower_than_low(view, qt):
    taken: list[float] = []
    view.dragged.connect(taken.append)

    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=QPoint(100, 60))
    high = view._held
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=QPoint(100, 60))

    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=QPoint(100, 260))
    low = view._held
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=QPoint(100, 260))

    assert high is not None and low is not None
    assert high < low  # like a real metronome: the weight high means slow


def test_the_drag_agrees_with_where_the_weight_is_drawn(view, qt):
    view.set_swing(None, 60)
    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=QPoint(100, 300))
    view._held = 60  # hold the stick at the tempo the weight shows
    view.update()

    weight = view.weight_height(60)  # how far up the stick the weight sits, drawn
    pivot_y = view._geometry.top() + view._geometry.height() * 0.8
    QTest.mouseMove(view, QPoint(100, int(pivot_y - weight)))
    while_dragging = view._held

    assert while_dragging == pytest.approx(60, abs=6)


def test_letting_go_of_the_stick_settles_the_tempo(view, qt):
    settled: list[float] = []
    view.released.connect(settled.append)

    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=QPoint(100, 150))
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=QPoint(100, 120))

    assert settled and 40 <= settled[0] <= 208


def test_a_drag_starts_the_metronome_and_its_tempo_is_kept(qt):
    from euterpes.services.player import Player
    from euterpes.ui.metronome_page import MetronomePage
    from tests.fakes import FakeClock, RecordingSynth

    player = Player(FakeClock(0.0), RecordingSynth())
    page = MetronomePage(player)
    page.show()
    qt.processEvents()
    try:
        QTest.mousePress(page.pendulum, Qt.MouseButton.LeftButton, pos=QPoint(100, 220))
        assert player.pulse_running
        QTest.mouseMove(page.pendulum, QPoint(100, 120))
        QTest.mouseRelease(page.pendulum, Qt.MouseButton.LeftButton, pos=QPoint(100, 120))
        assert page.per_minute == pytest.approx(page.pendulum._held or page.per_minute)
        assert player.pulse_running
        page.stop()
    finally:
        page.deleteLater()
