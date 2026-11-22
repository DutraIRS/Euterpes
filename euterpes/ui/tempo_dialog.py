"""The Tempo dialog: a tempo word, a metronome number, or both, for a mark at a note."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QSpinBox,
    QWidget,
)

from euterpes.core.lilypond.note_edits import TEMPO_WORDS
from euterpes.i18n import _

SPEEDS = {
    "Grave": 40,
    "Largo": 50,
    "Adagio": 66,
    "Andante": 80,
    "Moderato": 100,
    "Allegretto": 112,
    "Allegro": 132,
    "Vivace": 150,
    "Presto": 176,
}
"""A usual crotchet speed for each tempo word, offered when the word is chosen."""


class TempoDialog(QDialog):
    """Asks for a tempo word (chosen or written) and a crotchet speed, each optional."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Tempo"))
        self.word = QComboBox()
        self.word.setEditable(True)
        self.word.addItems(["", *TEMPO_WORDS])
        self.word.setMinimumWidth(220)
        self.word.lineEdit().setPlaceholderText(_("A word, such as Allegro, or none"))
        self.with_number = QCheckBox(_("Crotchets a minute"))
        self.with_number.setChecked(True)
        self.number = QSpinBox()
        self.number.setRange(20, 300)
        self.number.setValue(100)
        self.with_number.toggled.connect(self.number.setEnabled)
        self.word.currentTextChanged.connect(self._suggest)
        form = QFormLayout(self)
        form.addRow(_("Word"), self.word)
        form.addRow(self.with_number, self.number)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def _suggest(self, word: str) -> None:
        if word in SPEEDS:
            self.number.setValue(SPEEDS[word])

    def command(self) -> str:
        """The mark as the staff editor takes it: ``tempo 132 Allegro``, ``tempo - Allegro``."""
        number = str(self.number.value()) if self.with_number.isChecked() else "-"
        return f"tempo {number} {self.word.currentText().strip()}".rstrip()
