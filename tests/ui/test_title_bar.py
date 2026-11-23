"""The window's own title bar (Windows): what each point of the window does, and its buttons."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QMainWindow, QMenuBar, QWidget

from euterpes.ui.title_bar import EDGE, TitleBar, WindowFrame

CAPTION, CLIENT, LEFT, TOP, BOTTOM_RIGHT = 2, 1, 10, 12, 17


@pytest.fixture
def window(qt):
    shown = QMainWindow()
    menus = QMenuBar()
    menus.addMenu("&File")
    menus.addMenu("&Edit")
    bar = TitleBar(shown, menus)
    shown.setMenuWidget(bar)
    shown.setCentralWidget(QWidget())
    shown.setWindowTitle("Minuet – Euterpes")
    frame = WindowFrame(shown, bar)
    shown.resize(900, 600)
    shown.show()
    qt.processEvents()
    yield shown, bar, frame
    shown.close()


def _centre(window, widget):
    return widget.mapTo(window, widget.rect().center())


def test_the_empty_row_drags_the_window_and_its_menus_and_buttons_are_pressed(window):
    shown, bar, frame = window
    assert frame.hit_at(QPoint(shown.width() // 2, bar.height() // 2)) == CAPTION
    file_menu = bar.menus.actionGeometry(bar.menus.actions()[0]).center()
    assert frame.hit_at(bar.menus.mapTo(shown, file_menu)) == CLIENT
    for button in bar.buttons.values():
        assert frame.hit_at(_centre(shown, button)) == CLIENT
    assert frame.hit_at(QPoint(shown.width() // 2, bar.height() + 50)) == CLIENT


def test_the_edges_resize_the_window(window):
    shown, _bar, frame = window
    assert frame.hit_at(QPoint(1, 300)) == LEFT
    assert frame.hit_at(QPoint(400, 1)) == TOP
    assert frame.hit_at(QPoint(shown.width() - 1, shown.height() - 1)) == BOTTOM_RIGHT
    assert frame.hit_at(QPoint(EDGE + 2, 300)) == CLIENT


def test_the_row_shows_the_title_and_the_window_s_state(window, qt):
    shown, bar, _frame = window
    assert bar._title.text() == "Minuet – Euterpes"
    shown.setWindowTitle("*Minuet – Euterpes")
    assert bar._title.text() == "*Minuet – Euterpes"
    assert bar.buttons["maximise"].toolTip() == "Maximise"
    shown.showMaximized()
    qt.processEvents()
    bar.sync()
    assert bar.buttons["maximise"].toolTip() == "Restore"
