"""The main window opens fitted to its screen, where it was last, with a sheet that fits."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QSize

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import COMFORTABLE, MainWindow, fitted_size
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


def _window():
    return MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )


def test_a_large_screen_opens_at_the_comfortable_size():
    assert fitted_size(QSize(2560, 1400)) == COMFORTABLE
    assert fitted_size(COMFORTABLE) == COMFORTABLE


def test_a_small_screen_opens_maximised():
    assert fitted_size(QSize(1280, 680)) is None
    assert fitted_size(QSize(1366, 728)) is None


def test_the_window_comes_back_where_it_was(qt):
    first = _window()
    first.show_fitted()
    first.showNormal()
    # The test screen is 800 by 800; stay above the window's floor, which the fonts decide.
    size = first.minimumSizeHint().expandedTo(QSize(720, 640)) + QSize(10, 10)
    first.setGeometry(37, 61, size.width(), size.height())
    qt.processEvents()
    size = first.size()  # what the window really became: the screen may have shrunk it
    first._session.set_text(first._session._saved)
    first.close()
    assert settings.get(settings.WINDOW_PLACE)
    again = _window()
    again.show_fitted()
    qt.processEvents()
    try:
        screen = again.screen().availableGeometry().size()
        minimum = again.minimumSizeHint()
        expected = QSize(
            max(minimum.width(), min(size.width(), screen.width())),
            max(minimum.height(), min(size.height(), screen.height())),
        )
        assert again.size() == expected
    finally:
        again.close()


def test_until_zoomed_by_hand_a_sheet_fits_the_view(qt):
    settings.put(settings.SCORE_PAGE_MODE, True)
    shown = _window()
    shown.show_fitted()
    for _ in range(3):
        qt.processEvents()
    shown._side.splitter.setSizes(
        [0, 800, 0]
    )  # the score alone: room for a sheet above the least zoom
    qt.processEvents()
    shown.fit_sheet()
    try:
        assert not settings.has(settings.SCORE_ZOOM)
        width, _height = shown.display.paper_spaces()
        room = shown._scroll.viewport().width()  # with the scroll bar the sheet brings
        assert shown._view.zoom * width == pytest.approx(room * 0.92, rel=0.02)
        shown.display.zoom(1.25)
        shown.display.settle()  # a wheel's burst lands when the wheel rests
        assert settings.has(settings.SCORE_ZOOM)
    finally:
        shown.close()


HALF_A_SMALL_SCREEN = 640
"""Half of a 1280-pixel-wide screen: what Windows' snapping gives at 1920 pixels and 150 %."""


@pytest.mark.parametrize("page", range(5))
def test_every_page_fits_in_half_of_a_small_screen(qt, page):
    from PySide6.QtWidgets import QApplication

    from euterpes.ui.theme import apply_theme

    apply_theme(
        QApplication.instance(), "dark"
    )  # the program's own style, wider than Qt's plain one
    window = _window()
    window.show()
    window.show_page(page)
    qt.processEvents()
    try:
        assert window.minimumSizeHint().width() <= HALF_A_SMALL_SCREEN - 16  # the frame's share
    finally:
        window.close()
