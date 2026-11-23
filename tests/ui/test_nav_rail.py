"""The navigation rail: every label fits its button, whatever the font or the language."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtGui import QFont

from euterpes.ui.nav_rail import BUTTON_WIDTH, NavRail


def _labels_fit(rail: NavRail) -> bool:
    return all(
        button.fontMetrics().horizontalAdvance(button.text()) < button.width()
        for button, _glyph in rail._buttons
    )


def test_every_label_fits_its_button(qt):
    rail = NavRail()
    assert _labels_fit(rail)
    assert all(button.width() >= BUTTON_WIDTH for button, _glyph in rail._buttons)


def test_a_wider_font_widens_the_rail_instead_of_cutting_labels(qt):
    normal = NavRail().width()
    font = qt.font()
    try:
        qt.setFont(QFont(font.family(), round(font.pointSizeF() * 1.6)))
        rail = NavRail()
        assert _labels_fit(rail)
        assert rail.width() >= normal
    finally:
        qt.setFont(font)
