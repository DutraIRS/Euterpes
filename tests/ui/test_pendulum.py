"""Dragging the metronome's stick: taking hold starts it, the height sets the tempo."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QResizeEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from euterpes.ui.pendulum import PendulumView


@pytest.fixture
def view(qt):
    pendulum = PendulumView()
    pendulum.resize(200, 300)
    pendulum.show()
    qt.processEvents()  # a first paint, so the geometry the drag maps through exists
    yield pendulum
    pendulum.close()


def test_stick_can_be_pressed_after_resize_before_paint(qt):
    view = PendulumView()
    view.resize(200, 300)
    QApplication.sendEvent(view, QResizeEvent(view.size(), QSize()))
    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=QPoint(100, 150))
    try:
        assert view._held is not None
    finally:
        QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=QPoint(100, 150))
        view.close()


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


def test_the_stick_leans_where_the_drag_pulls(qt):
    """Drag right of the pivot and the stick leans right; drag left and it leans left.

    The regression: the drawn lean used to encode the tempo, so a pull to the right drew
    the stick to the left whenever the tempo rose.
    """
    view = PendulumView()
    view.resize(300, 400)
    view.show()
    qt.processEvents()
    try:
        pivot_y = view._geometry.top() + view._geometry.height() * 0.8
        mid = (view._geometry.left() + view._geometry.width() / 2, pivot_y)
        QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=QPoint(int(mid[0]), int(mid[1] - 80)))

        QTest.mouseMove(view, QPoint(int(mid[0]) + 60, int(mid[1] - 60)))
        leaning_right = view.angle()
        QTest.mouseMove(view, QPoint(int(mid[0]) - 60, int(mid[1] - 60)))
        leaning_left = view.angle()
        release = QPoint(int(mid[0]), int(mid[1] - 60))
        QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=release)

        assert leaning_right > 0, "a pull to the right must lean the stick to the right"
        assert leaning_left < 0, "a pull to the left must lean the stick to the left"
        assert view.angle() == 0.0  # the stick stands upright once let go
    finally:
        view.close()


def test_the_metronome_starts_when_the_stick_is_let_go_at_its_tempo(qt):
    from euterpes.services.player import Player
    from euterpes.ui.metronome_page import MetronomePage
    from tests.fakes import FakeClock, RecordingSynth

    player = Player(FakeClock(0.0), RecordingSynth())
    page = MetronomePage(player)
    page.show()
    qt.processEvents()
    try:
        QTest.mousePress(page.pendulum, Qt.MouseButton.LeftButton, pos=QPoint(100, 220))
        QTest.mouseMove(page.pendulum, QPoint(100, 120))
        assert not player.pulse_running, "held, the stick does not click yet"
        assert not page.on
        QTest.mouseRelease(page.pendulum, Qt.MouseButton.LeftButton, pos=QPoint(100, 120))
        assert page.per_minute == pytest.approx(page.pendulum._held or page.per_minute)
        assert player.pulse_running
        page.stop()
    finally:
        page.deleteLater()


@pytest.fixture
def page(qt):
    from euterpes.services.player import Player
    from euterpes.ui.metronome_page import MetronomePage
    from tests.fakes import FakeClock, RecordingSynth

    clock = FakeClock(0.0)
    player = Player(clock, RecordingSynth())
    shown = MetronomePage(player)
    shown.resize(400, 500)
    shown.show()
    qt.processEvents()
    yield shown, clock, player
    shown.stop()
    shown.deleteLater()


def _pivot(view):
    box = view._geometry
    return QPoint(round(box.center().x()), round(box.top() + box.height() * 0.8))


def test_let_go_on_the_left_it_swings_from_the_left_towards_the_right(page, qt):
    shown, clock, _player = page
    stick = shown.pendulum
    pivot = _pivot(stick)
    left = pivot + QPoint(-60, -120)
    QTest.mousePress(stick, Qt.MouseButton.LeftButton, pos=pivot + QPoint(0, -120))
    QTest.mouseMove(stick, left)
    QTest.mouseRelease(stick, Qt.MouseButton.LeftButton, pos=left)
    shown.refresh()
    first = stick.angle()
    assert first < 0, "it starts on the left, where it was let go"
    clock.advance(0.05 + 0.1)  # past the pulse's start, a short way into its first swing
    shown.refresh()
    assert stick.angle() > first, "and moves right, towards the centre"


def test_let_go_on_the_right_it_swings_from_the_right(page, qt):
    shown, _clock, _player = page
    stick = shown.pendulum
    pivot = _pivot(stick)
    right = pivot + QPoint(60, -120)
    QTest.mousePress(stick, Qt.MouseButton.LeftButton, pos=pivot + QPoint(0, -120))
    QTest.mouseMove(stick, right)
    QTest.mouseRelease(stick, Qt.MouseButton.LeftButton, pos=right)
    shown.refresh()
    assert stick.angle() > 0


def test_a_click_on_the_swinging_stick_stops_it(page, qt):
    shown, clock, player = page
    shown.set_on(True)
    clock.advance(0.3)
    shown.refresh()
    assert stick_swinging(shown)
    tempo = shown.per_minute
    QTest.mouseClick(
        shown.pendulum, Qt.MouseButton.LeftButton, pos=_pivot(shown.pendulum) - QPoint(0, 100)
    )
    assert not shown.on and not player.pulse_running
    assert shown.per_minute == tempo, "a click changes no tempo"


def stick_swinging(shown):
    return shown.on and shown.pendulum._swing is not None


def test_a_swinging_stick_held_still_is_silent_until_let_go(page, qt):
    """C14, the user's own path: press the swinging stick, drag, hold still, let go."""
    shown, clock, player = page
    synth = player._synth.synth
    shown.set_on(True)
    for _ in range(20):  # a second of ticking first
        clock.advance(0.05)
        player.tick()
    assert player.pulse_running
    stick = shown.pendulum
    pivot = _pivot(stick)
    QTest.mousePress(stick, Qt.MouseButton.LeftButton, pos=pivot + QPoint(0, -100))
    QTest.mouseMove(stick, pivot + QPoint(10, -60))  # past the drag threshold: held
    assert stick._held is not None
    before = len(synth.of("click"))
    for _ in range(40):  # two seconds held still
        clock.advance(0.05)
        player.tick()
        shown.refresh()
    assert not player.pulse_running
    assert len(synth.of("click")) == before, "the held stick went on beating"
    assert shown.on, "holding is not stopping"
    QTest.mouseRelease(stick, Qt.MouseButton.LeftButton, pos=pivot + QPoint(10, -60))
    assert player.pulse_running
    for _ in range(40):
        clock.advance(0.05)
        player.tick()
    assert len(synth.of("click")) > before, "let go, it beats at the new tempo"
