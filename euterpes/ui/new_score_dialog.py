"""The New dialog: an empty score, or one for the players of the score that is open."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QRadioButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from euterpes.i18n import _
from euterpes.ui.field_polish import ok_cancel_buttons

MOST_BARS = 999


class NewScoreDialog(QDialog):
    """Asks what a new score begins as."""

    def __init__(self, bars: int, parent: QWidget | None = None) -> None:
        """Ask, offering as many ``bars`` as the open score has."""
        super().__init__(parent)
        self.setWindowTitle(_("New score"))
        self._empty = QRadioButton(_("An empty score"))
        self._like = QRadioButton(_("Like the one open"))
        self._like.setToolTip(
            _("The same staves, instruments, clefs, key and time, with a rest in every bar")
        )
        self._bars = QSpinBox()
        self._bars.setRange(1, MOST_BARS)
        self._bars.setValue(bars)
        self._bars.setEnabled(False)
        self._empty.setChecked(True)
        self._like.toggled.connect(self._bars.setEnabled)
        column = QVBoxLayout(self)
        column.addWidget(self._empty)
        column.addWidget(self._like)
        form = QFormLayout()
        form.setContentsMargins(26, 0, 0, 8)  # under the words of the choice it belongs to
        form.addRow(_("Bars"), self._bars)
        column.addLayout(form)
        column.addWidget(ok_cancel_buttons(self))

    @property
    def bars(self) -> int | None:
        """How many bars a score like the one open is to have; None for an empty score."""
        return self._bars.value() if self._like.isChecked() else None
