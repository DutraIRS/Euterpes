"""Showing a long import: a window while it is waited for, or a corner of the bottom bar.

:class:`ImportDialog` says what is being read and offers to carry on in the background or to
stop. :class:`ImportStatus` then shows it at the right of the bottom bar: how far it is, a
button to stop it, and when it is done a button that opens what was read. A finished import
never takes the open score's place by itself.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from euterpes.i18n import _
from euterpes.ui import icons

BAR_WIDTH = 140
"""How wide the progress bar in the bottom bar is, in pixels."""

STEPS = 1000
"""The steps of a progress bar that knows how far it is."""


class ImportDialog(QDialog):
    """What is being read, with a way to carry on in the background or to stop."""

    background = Signal()
    """Close this window and show the import in the bottom bar."""
    stopped = Signal()
    """Give the import up."""

    def __init__(self, message: str, note: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Import music"))
        self.setWindowModality(Qt.WindowModality.WindowModal)
        label = QLabel(message)
        label.setWordWrap(True)
        warning = QLabel(note)
        warning.setWordWrap(True)
        warning.setProperty("role", "secondary")
        self.bar = QProgressBar()
        self.bar.setRange(0, 0)  # busy, until the reading says how far it is
        buttons = QDialogButtonBox()
        self.away = QPushButton(_("Continue in the background"))
        self.cancel = QPushButton(_("Cancel"))
        buttons.addButton(self.away, QDialogButtonBox.ButtonRole.ActionRole)
        buttons.addButton(self.cancel, QDialogButtonBox.ButtonRole.RejectRole)
        self.away.clicked.connect(self.background)
        buttons.rejected.connect(self.reject)
        self.rejected.connect(self.stopped)  # Cancel, Esc or the window's close button
        column = QVBoxLayout(self)
        for widget in (label, self.bar, warning, buttons):
            column.addWidget(widget)
        self.setMinimumWidth(420)

    def show_share(self, share: float) -> None:
        """Show how much is read, from 0 to 1."""
        _show_share(self.bar, share)


class ImportStatus(QWidget):
    """An import carried on in the background, at the right of the bottom bar."""

    stop_clicked = Signal()
    """Give up the import, or drop what was read."""
    open_clicked = Signal()
    """Take what was read."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.bar = QProgressBar()
        self.bar.setFixedWidth(BAR_WIDTH)
        self.bar.setTextVisible(False)
        self.open = QPushButton()
        self.stop = QToolButton()
        self.stop.setIconSize(QSize(14, 14))
        self.stop.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open.clicked.connect(self.open_clicked)
        self.stop.clicked.connect(self.stop_clicked)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        for widget in (self.bar, self.open, self.stop):
            row.addWidget(widget)
        self.hide()

    def show_reading(self, message: str, share: float | None) -> None:
        """Show an import under way, and how far it is, if that is known."""
        self.bar.setRange(0, 0)
        if share is not None:
            _show_share(self.bar, share)
        self.bar.setToolTip(message)
        self.bar.setAccessibleName(message)
        self._stop_says(_("Stop the import"))
        self.bar.show()
        self.open.hide()
        self.show()

    def show_share(self, share: float) -> None:
        """Show how much is read, from 0 to 1."""
        _show_share(self.bar, share)

    def show_done(self, label: str, tip: str) -> None:
        """Offer what an import ended with, behind a button."""
        self.open.setText(label)
        self.open.setToolTip(tip)
        self._stop_says(_("Dismiss"))
        self.bar.hide()
        self.open.show()
        self.show()

    def _stop_says(self, tip: str) -> None:
        self.stop.setIcon(icons.icon("clear"))
        self.stop.setToolTip(tip)
        self.stop.setAccessibleName(tip)


def _show_share(bar: QProgressBar, share: float) -> None:
    bar.setRange(0, STEPS)
    bar.setValue(round(max(0.0, min(share, 1.0)) * STEPS))
