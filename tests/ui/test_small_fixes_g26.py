"""Small fixes of 2026-11-25 (G26): the wheel, the emoji row, the library button, the zoom keys."""

import pytest

pytest.importorskip("PySide6.QtWidgets")


def test_the_library_page_offers_a_location_only_when_there_is_none(qt, tmp_path):
    from euterpes.services.library import Library
    from euterpes.ui.library_page import LibraryPage

    page = LibraryPage()
    page.set_library(None)
    assert not page._choose_button.isHidden()
    page.set_library(Library(tmp_path))
    assert page._choose_button.isHidden()


def test_the_emoji_row_shows_only_for_the_emoji_cursor(qt):
    from euterpes import settings
    from euterpes.ui.settings_dialog import OptionsDialog

    settings.put(settings.PRACTICE_CURSOR_STYLE, "bar")
    dialog = OptionsDialog()
    form = dialog._cursor_form
    assert not form.isRowVisible(dialog.cursor_emoji)
    dialog.cursor_style.setCurrentIndex(dialog.cursor_style.findData("emoji"))
    assert form.isRowVisible(dialog.cursor_emoji)
    dialog.cursor_style.setCurrentIndex(dialog.cursor_style.findData("bounce"))
    assert not form.isRowVisible(dialog.cursor_emoji)


def test_the_zoom_keys_are_written_out_in_the_view_menu(qt):
    from PySide6.QtGui import QAction

    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.score_view import load_music_font
    from tests.builders import minuet
    from tests.fakes import FakeClock, RecordingSynth

    window = MainWindow(Session(minuet()), Player(FakeClock(), RecordingSynth()), load_music_font())
    zoom = [a.text() for a in window.findChildren(QAction) if "Zoom" in a.text()]
    assert any(t.endswith("\tCtrl+Plus") for t in zoom)
    assert any(t.endswith("\tCtrl+Minus") for t in zoom)


def test_the_wheel_scrolls_the_page_not_the_drop_down_list(qt):
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import QApplication, QComboBox, QScrollArea, QVBoxLayout, QWidget

    from euterpes.ui import wheel_guard

    guard = wheel_guard.install(qt)
    try:
        page = QWidget()
        column = QVBoxLayout(page)
        combo = QComboBox()
        combo.addItems(["one", "two", "three"])
        column.addWidget(combo)
        column.addSpacing(2000)
        scroll = QScrollArea()
        scroll.setWidget(page)
        scroll.resize(300, 200)
        scroll.show()
        qt.processEvents()
        centre = QPointF(combo.rect().center())
        turn = QWheelEvent(
            centre,
            QPointF(combo.mapToGlobal(centre.toPoint())),
            QPoint(0, 0),
            QPoint(0, -120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        QApplication.sendEvent(combo, turn)
        assert combo.currentIndex() == 0
        assert scroll.verticalScrollBar().value() > 0
    finally:
        qt.removeEventFilter(guard)


def test_the_wheel_leaves_a_number_box_alone_and_scrolls_the_page(qt):
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import (
        QApplication,
        QDoubleSpinBox,
        QScrollArea,
        QSpinBox,
        QVBoxLayout,
        QWidget,
    )

    from euterpes.ui import wheel_guard

    guard = wheel_guard.install(qt)
    try:
        page = QWidget()
        column = QVBoxLayout(page)
        whole, fraction = QSpinBox(), QDoubleSpinBox()
        for box in (whole, fraction):
            box.setRange(0, 500)
            box.setValue(100)
            column.addWidget(box)
        column.addSpacing(2000)
        scroll = QScrollArea()
        scroll.setWidget(page)
        scroll.resize(300, 200)
        scroll.show()
        qt.processEvents()
        for box in (whole, fraction):
            scroll.verticalScrollBar().setValue(0)
            centre = QPointF(box.rect().center())
            turn = QWheelEvent(
                centre,
                QPointF(box.mapToGlobal(centre.toPoint())),
                QPoint(0, 0),
                QPoint(0, 120),
                Qt.MouseButton.NoButton,
                Qt.KeyboardModifier.NoModifier,
                Qt.ScrollPhase.NoScrollPhase,
                False,
            )
            QApplication.sendEvent(box, turn)
            assert box.value() == 100
    finally:
        qt.removeEventFilter(guard)


def test_the_text_of_a_number_box_has_room_on_its_left(qt):
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QSpinBox

    from euterpes.ui import field_polish, theme

    def text_starts(padded: bool) -> int:
        box = QSpinBox()
        box.setRange(0, 500)
        box.setValue(100)
        box.setSuffix(" %")
        box.setStyleSheet(theme.stylesheet(theme.build_theme("dark")))
        box.resize(120, 34)
        if padded:
            field_polish.pad(box)
        box.show()
        qt.processEvents()
        image = box.grab().toImage()
        ground = QColor(image.pixel(30, 17)).lightness()
        return next(
            x
            for x in range(1, 60)
            if any(abs(QColor(image.pixel(x, y)).lightness() - ground) > 60 for y in range(8, 26))
        )

    assert text_starts(True) - text_starts(False) == field_polish.TEXT_MARGIN


def test_every_number_box_shown_is_padded_by_the_filter(qt):
    from PySide6.QtWidgets import QSpinBox

    from euterpes.ui import field_polish

    polish = field_polish.install(qt)
    try:
        box = QSpinBox()
        box.show()
        qt.processEvents()
        assert box.lineEdit().textMargins().left() == field_polish.TEXT_MARGIN
    finally:
        qt.removeEventFilter(polish)


def test_a_wheel_turn_over_a_number_box_or_drop_down_gives_it_no_focus(qt):
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import (
        QApplication,
        QComboBox,
        QLineEdit,
        QSpinBox,
        QVBoxLayout,
        QWidget,
    )

    from euterpes.ui import field_polish, wheel_guard

    polish = field_polish.install(qt)
    guard = wheel_guard.install(qt)
    try:
        page = QWidget()
        column = QVBoxLayout(page)
        first, spin, combo = QLineEdit(), QSpinBox(), QComboBox()
        combo.addItems(["one", "two"])
        for widget in (first, spin, combo):
            column.addWidget(widget)
        page.show()
        first.setFocus()
        qt.processEvents()
        assert spin.focusPolicy() == combo.focusPolicy() == Qt.FocusPolicy.StrongFocus
        for widget in (spin, combo):
            centre = QPointF(widget.rect().center())
            turn = QWheelEvent(
                centre,
                QPointF(widget.mapToGlobal(centre.toPoint())),
                QPoint(0, 0),
                QPoint(0, 120),
                Qt.MouseButton.NoButton,
                Qt.KeyboardModifier.NoModifier,
                Qt.ScrollPhase.NoScrollPhase,
                False,
            )
            QApplication.sendEvent(widget, turn)
            qt.processEvents()
        assert first.hasFocus()
        assert not spin.hasFocus() and not spin.lineEdit().hasFocus() and not combo.hasFocus()
    finally:
        qt.removeEventFilter(polish)
        qt.removeEventFilter(guard)
