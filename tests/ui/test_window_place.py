"""The main window opens fitted to its screen, where it was last, with a sheet that fits."""

from itertools import pairwise

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QSize

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import COMFORTABLE, WRITE, MainWindow, fitted_size
from euterpes.ui.nav_rail import PRACTICE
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


def test_the_sheet_is_fitted_again_when_the_pane_beside_it_changes(qt):
    settings.put(settings.SCORE_PAGE_MODE, True)
    shown = _window()
    shown.resize(1440, 900)
    shown.show_fitted()
    shown.resize(1440, 900)
    sideways = shown._scroll.horizontalScrollBar()
    try:
        for change in (
            lambda: None,
            lambda: shown.show_page(PRACTICE),  # its panel is wider than the text at a start
            lambda: shown.show_page(WRITE),
            lambda: shown.show_text_panel(False),
            lambda: shown._side.resized(300),
        ):
            change()
            for _ in range(4):
                qt.processEvents()
            width = shown._view.physical_sheet()[0] * shown._view.zoom
            assert sideways.maximum() == 0, "the whole width of the sheet is in sight"
            assert width == pytest.approx(shown._scroll.viewport().width() * 0.92, rel=0.03)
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


def _told_whole(bar) -> bool:
    """Whether the bottom bar's parts stand apart, and the place in the music is not cut."""
    row = bar.layout()
    parts = [row.itemAt(i).widget() for i in range(row.count())]
    shown = sorted((part.geometry() for part in parts if part and part.isVisible()), key=_left)
    place = bar._where
    apart = all(before.right() < after.left() for before, after in pairwise(shown))
    return apart and place.width() >= place.fontMetrics().horizontalAdvance(place.text())


def _left(box) -> int:
    return box.left()


def test_the_bottom_bar_is_whole_in_the_narrowest_window(qt):
    """The tempo stood over the metronome's button, and "Bar 1" was cut in the middle."""
    from PySide6.QtWidgets import QApplication

    from euterpes.ui.theme import apply_theme

    apply_theme(QApplication.instance(), "dark")
    window = _window()
    window.resize(300, 700)  # as narrow as it goes
    window.show()
    bar = window._bar
    try:
        window._tick()  # the bar learns the place in the music
        qt.processEvents()
        assert _told_whole(bar) and bar._where.text() == "Bar 1"
        bar.flash("Saved as A long name for a tune.ly")
        bar.show_problems(3)
        for _ in range(3):  # the window follows the row, and the row the window
            qt.processEvents()
        assert _told_whole(bar) and bar._where.text() == "Bar 1"
        window.resize(1400, 700)
        qt.processEvents()
        assert _told_whole(bar) and bar._where.text() == "Bar 1 · 0:00.0"
    finally:
        window.close()


def test_the_narrowest_bottom_bar_has_room_for_the_number_of_a_late_bar(qt):
    from PySide6.QtWidgets import QVBoxLayout, QWidget

    from euterpes.ui.transport_bar import TransportBar

    window = QWidget()
    bar = TransportBar()
    QVBoxLayout(window).addWidget(bar)
    bar.show_state(True, "Bar 1 · 0:00.0")
    bar.show_situation("Read: a click sets where Play begins.")
    window.resize(300, 100)  # as narrow as it goes
    window.show()
    try:
        bar.show_state(True, "Bar 1024 · 52:07.4")
        qt.processEvents()
        assert _told_whole(bar) and bar._where.text() == "Bar 1024"
    finally:
        window.close()
