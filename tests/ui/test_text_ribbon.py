"""The sash and the pill on the divide resize and hide the text."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.ui.text_ribbon import CollapseButton, PanelSash


@pytest.fixture
def shown(qt):
    from euterpes import app as application  # noqa: F401 - imports set the app up
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow, welcome_text
    from euterpes.ui.score_view import load_music_font
    from tests.fakes import FakeClock, RecordingSynth

    window = MainWindow(
        Session(welcome_text()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.resize(1200, 800)
    window.show()
    qt.processEvents()
    yield window
    window._session.set_text(window._session._saved)
    window.close()


def test_the_sash_stands_on_the_divide(qt, shown):
    sash = shown._sash
    assert isinstance(sash, PanelSash)
    assert sash.isVisible()
    edge = shown._editor.width()
    assert abs(sash.geometry().center().x() - edge) <= SASH_SLACK
    shown._splitter.setSizes([600, 500, 290])
    qt.processEvents()
    assert abs(sash.geometry().center().x() - shown._editor.width()) <= SASH_SLACK


SASH_SLACK = 8
"""How far the sash's centre may sit from the panes' divide, in pixels."""


def test_the_sash_is_a_narrow_solid_strip(qt, shown):
    sash = shown._sash
    assert sash.width() == 6  # a target the mouse can honestly hit, not a wide straddle


def test_the_pill_is_self_contained_and_on_the_sash(qt, shown):
    pill = shown._ribbon
    assert isinstance(pill, CollapseButton)
    assert pill.isVisible()
    assert pill.width() == pill.height() == 22  # a round button, not a strip over the divide
    centre = pill.geometry().center()
    sash = pill._sash.geometry()
    assert sash.adjusted(-2, -2, 2, 2).contains(centre)


def test_clicking_the_pill_toggles_the_text(qt, shown):
    was = shown._text_toggle.isChecked()
    shown._ribbon.click()
    assert shown._text_toggle.isChecked() is not was
    assert shown._editor.isVisible() is (not was)
    shown._ribbon.click()
    assert shown._text_toggle.isChecked() is was


def test_the_chevron_points_where_the_text_will_go(qt, shown):
    shown._ribbon.set_text_shown(True)
    assert shown._ribbon._shown is True
    assert "Hide" in shown._ribbon.toolTip()
    shown._ribbon.set_text_shown(False)
    assert shown._ribbon._shown is False
    assert "Show" in shown._ribbon.toolTip()


def test_dragging_the_sash_resizes_the_text_pane(qt, shown):
    from PySide6.QtCore import QPoint
    from PySide6.QtTest import QTest

    sash = shown._sash
    shown._splitter.setSizes([400, 700, 290])
    qt.processEvents()
    before = shown._editor.width()
    QTest.mousePress(sash, __import__("PySide6.QtCore", fromlist=["Qt"]).Qt.MouseButton.LeftButton)
    target = QPoint(sash.x() + 3, sash.y() + 200)
    QTest.mouseMove(sash, QPoint(target.x() + 120, target.y()))
    QTest.mouseRelease(
        sash, __import__("PySide6.QtCore", fromlist=["Qt"]).Qt.MouseButton.LeftButton
    )
    qt.processEvents()
    after = shown._editor.width()
    assert after > before + 60, "dragging the sash wider left the pane as it was"
