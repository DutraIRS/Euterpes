"""The sash and the tab on the divide resize and hide the text."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest

from euterpes.ui.text_ribbon import DRAG_START, TAB_FOOT, CollapseButton, PanelSash


@pytest.fixture
def shown(qt):
    from euterpes import app as application  # noqa: F401 - imports set the app up
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.score_view import load_music_font
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.resize(1200, 800)
    window.show()
    qt.processEvents()
    yield window
    window._session.set_text(window._session._saved)
    window.close()


def test_the_sash_stands_on_the_divide(qt, shown):
    sash = shown._side.sash
    assert isinstance(sash, PanelSash)
    assert sash.isVisible()
    edge = shown._editor.width()
    assert abs(sash.geometry().center().x() - edge) <= SASH_SLACK
    shown._side.splitter.setSizes([600, 500, 290])
    qt.processEvents()
    assert abs(sash.geometry().center().x() - shown._editor.width()) <= SASH_SLACK


SASH_SLACK = 8
"""How far the sash's centre may sit from the panes' divide, in pixels."""


def test_the_sash_is_a_narrow_solid_strip(qt, shown):
    sash = shown._side.sash
    assert sash.width() == 6  # a target the mouse can honestly hit, not a wide straddle


def test_the_tab_is_a_rounded_rectangle_popping_out_of_the_wall(qt, shown):
    tab = shown._side.tab
    assert isinstance(tab, CollapseButton)
    assert tab.isVisible()
    assert tab.height() >= 2.5 * tab.width()  # an upright rectangle, not a circle
    sash = tab._sash.geometry()
    geometry = tab.geometry()
    assert geometry.left() == sash.left()  # it grows out of the wall...
    assert geometry.right() > sash.right() + 8  # ...and reaches out into the score
    assert sash.bottom() - geometry.bottom() == TAB_FOOT  # near the foot, above the bottom bar
    outline = tab.tab_path().boundingRect()
    assert outline.width() == pytest.approx(tab.width(), abs=0.5)
    corner = tab.tab_path()
    assert corner.contains(QPointF(0.5, 0.5))  # square where it meets the wall
    assert not corner.contains(QPointF(tab.width() - 0.5, 0.5))  # rounded where it is free


def test_the_tab_stays_out_of_the_window_side_when_the_text_hides(qt, shown):
    shown.show_text_panel(False)
    qt.processEvents()
    tab = shown._side.tab
    assert tab.isVisible()
    assert tab.geometry().left() <= shown._side.splitter.geometry().left() + SASH_SLACK
    shown.show_text_panel(True)


def _drag(qt, widget, start: QPoint, dx: int) -> None:
    """Drag as a real mouse does: fixed screen positions, the widget moving under them."""
    origin = widget.mapToGlobal(start)
    QTest.mousePress(widget, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    for step in range(1, 7):
        QTest.mouseMove(widget, widget.mapFromGlobal(origin + QPoint(dx * step // 6, 0)))
        qt.processEvents()
    end = widget.mapFromGlobal(origin + QPoint(dx, 0))
    QTest.mouseRelease(widget, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    qt.processEvents()


def test_the_practice_panel_stands_at_the_left_behind_the_same_sash_and_tab(qt, shown):
    from euterpes.ui.main_window import PRACTICE, WRITE

    shown.show_page(PRACTICE)
    qt.processEvents()
    assert shown._side.sash.isVisible() and shown._side.tab.isVisible()
    assert not shown._text_panel.isVisible() and shown._panel.isVisible()
    assert shown._side.splitter.widget(0) is shown._side.left, (
        "the panel is in the pane the text had"
    )
    assert "practice panel" in shown._side.tab.toolTip()
    assert not shown.ribbon.text_group.isVisibleTo(shown), "the View tab's Text button is put away"
    shown.show_page(WRITE)
    qt.processEvents()
    assert shown._side.sash.isVisible() and shown._side.tab.isVisible()
    assert shown._text_panel.isVisible() and not shown._panel.isVisible()
    assert "text" in shown._side.tab.toolTip()


def test_the_tab_folds_and_opens_the_practice_panel_and_remembers_it(qt, shown):
    from PySide6.QtTest import QTest

    from euterpes import settings
    from euterpes.ui.main_window import PRACTICE, WRITE

    shown.show_page(PRACTICE)
    qt.processEvents()
    QTest.mouseClick(shown._side.tab, Qt.MouseButton.LeftButton)
    qt.processEvents()
    assert not shown._panel.isVisible() and settings.get(settings.PRACTICE_PANEL) is False
    assert shown._text_toggle.isChecked(), "the text, on the Write page, is not affected"
    QTest.mouseClick(shown._side.tab, Qt.MouseButton.LeftButton)
    qt.processEvents()
    assert shown._panel.isVisible() and settings.get(settings.PRACTICE_PANEL) is True
    shown.show_page(WRITE)
    qt.processEvents()
    assert shown._text_panel.isVisible()


def test_each_pane_keeps_its_own_width_between_the_pages(qt, shown):
    from euterpes.ui.main_window import PRACTICE, WRITE

    shown._side.splitter.setSizes([430, 700])
    shown._side.resized(430)
    shown.show_page(PRACTICE)
    qt.processEvents()
    shown._side.splitter.setSizes([320, 810])
    shown._side.resized(320)
    shown.show_page(WRITE)
    qt.processEvents()
    assert shown._side.splitter.sizes()[0] == pytest.approx(430, abs=4)
    shown.show_page(PRACTICE)
    qt.processEvents()
    assert shown._side.splitter.sizes()[0] == pytest.approx(320, abs=4)


def test_dragging_the_tab_moves_the_divide_without_hiding_the_text(qt, shown):
    shown._side.splitter.setSizes([400, 700, 290])
    qt.processEvents()
    tab = shown._side.tab
    before = shown._editor.width()
    _drag(qt, tab, QPoint(tab.width() // 2, tab.height() // 2), 90)
    assert shown._text_toggle.isChecked(), "a drag is not a click"
    assert shown._editor.width() == pytest.approx(before + 90, abs=DRAG_START + 2)


def test_clicking_the_pill_toggles_the_text(qt, shown):
    was = shown._text_toggle.isChecked()
    shown._side.tab.click()
    assert shown._text_toggle.isChecked() is not was
    assert shown._editor.isVisible() is (not was)
    shown._side.tab.click()
    assert shown._text_toggle.isChecked() is was


def test_the_chevron_points_where_the_text_will_go(qt, shown):
    shown._side.tab.set_text_shown(True)
    assert shown._side.tab._shown is True
    assert "Hide" in shown._side.tab.toolTip()
    shown._side.tab.set_text_shown(False)
    assert shown._side.tab._shown is False
    assert "Show" in shown._side.tab.toolTip()


def test_dragging_the_sash_follows_the_mouse(qt, shown):
    """The divide lands under the mouse: 120 pixels to the right widens the text by 120."""
    sash = shown._side.sash
    shown._side.splitter.setSizes([400, 700, 290])
    qt.processEvents()
    before = shown._editor.width()
    _drag(qt, sash, QPoint(3, 200), 120)
    assert shown._editor.width() == pytest.approx(before + 120, abs=2)
    before = shown._editor.width()
    _drag(qt, sash, QPoint(3, 200), -150)
    assert shown._editor.width() == pytest.approx(before - 150, abs=2)


def test_dragging_the_sash_past_the_left_edge_folds_only_after_release(qt, shown):
    sash = shown._side.sash
    shown._side.splitter.setSizes([300, 800, 290])
    qt.processEvents()

    start = sash.mapToParent(QPoint(sash.width() // 2, sash.height() // 2))
    shown._side.sash.drag_to(QPoint(-sash.x(), start.y()))

    assert shown._text_toggle.isChecked()
    assert shown._side.is_open()

    shown._side.sash.finish_drag()
    assert not shown._text_toggle.isChecked()


def test_the_text_panel_can_be_narrower_than_its_wrap_label(qt, shown):
    shown._side.narrow()
    qt.processEvents()
    assert shown._side.floor() == 140
    assert shown._editor.width() < 180


@pytest.fixture
def from_the_right(qt):
    """The interface as Arabic has it, set before a window is made, as at startup."""
    before = qt.layoutDirection()
    qt.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    yield
    qt.setLayoutDirection(before)


def test_in_a_right_to_left_interface_the_music_and_its_text_still_read_from_the_left(
    qt, from_the_right, shown
):
    left_to_right = Qt.LayoutDirection.LeftToRight
    from euterpes.ui.replay import ReplayStage
    from euterpes.ui.score_view import load_music_font

    editor = shown._editor
    assert editor.layoutDirection() == left_to_right
    assert editor.document().defaultTextOption().textDirection() == left_to_right
    editor.setPlainText("% مرحبا\n{ " + "c'4 " * 80 + "}")
    qt.processEvents()
    editor.moveCursor(editor.textCursor().MoveOperation.Start)
    assert editor.horizontalScrollBar().value() == 0
    assert 0 <= editor.cursorRect().x() < 30, "the text begins at the left, in sight"
    assert shown._view.layoutDirection() == left_to_right
    assert shown._view.x() == 0, "the score opens with its left side in sight"
    for stage in (shown.rhythm_page.stage, ReplayStage(load_music_font())):
        assert stage.view.layoutDirection() == left_to_right


def test_in_a_right_to_left_interface_the_sash_and_tab_stand_on_the_divide(
    qt, from_the_right, shown
):
    side = shown._side
    side.splitter.setSizes([400, 700, 290])
    qt.processEvents()
    pane, sash, tab = side.left, side.sash, side.tab

    def divide() -> int:
        return pane.mapTo(shown.centralWidget(), QPoint(0, 0)).x()

    def middle(widget) -> int:
        return widget.mapTo(shown.centralWidget(), QPoint(0, 0)).x() + widget.width() // 2

    assert pane.x() > 0, "the pane stands at the right"
    assert abs(middle(sash) - divide()) <= SASH_SLACK
    assert tab.geometry().right() == sash.geometry().right()  # it grows out of the wall...
    assert tab.geometry().left() < sash.geometry().left() - 8  # ...towards the score, at the left
    assert tab.tab_path().contains(QPointF(tab.width() - 0.5, 0.5))  # square at the wall
    assert not tab.tab_path().contains(QPointF(0.5, 0.5))

    before = pane.width()
    _drag(qt, sash, QPoint(3, 200), -20)  # towards the score: the text widens
    assert shown._text_toggle.isChecked()
    assert pane.width() == pytest.approx(before + 20, abs=2)
    _drag(qt, sash, QPoint(3, 200), 90)
    assert pane.width() == pytest.approx(before - 70, abs=2)
    before = pane.width()
    _drag(qt, tab, QPoint(tab.width() // 2, tab.height() // 2), -60)
    assert shown._text_toggle.isChecked(), "a drag is not a click"
    assert pane.width() == pytest.approx(before + 60, abs=DRAG_START + 2)

    shown.show_text_panel(False)
    qt.processEvents()
    assert tab.isVisible()
    assert tab.geometry().right() >= side.splitter.geometry().right() - SASH_SLACK
    shown.show_text_panel(True)


@pytest.mark.parametrize("shown_at_start", [True, False])
def test_the_arrow_points_the_right_way_from_the_first_frame(qt, shown_at_start):
    """Started with the text hidden, the arrow points out (to show it); shown, it points in."""
    from euterpes import settings
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.score_view import load_music_font
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    settings.put(settings.TEXT_PANEL, shown_at_start)
    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    try:
        assert window._side.tab._shown is shown_at_start
        assert ("Hide" in window._side.tab.toolTip()) is shown_at_start
    finally:
        settings.put(settings.TEXT_PANEL, True)
        window._session.set_text(window._session._saved)
        window.close()
