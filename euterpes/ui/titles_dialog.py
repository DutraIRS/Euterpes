"""The Titles dialog: the score's dedication, title, subtitle and composer, written into its header."""

from __future__ import annotations

from collections.abc import Mapping

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QWidget

from euterpes.core.lilypond.header_edits import TITLE_FIELDS
from euterpes.i18n import N_, _
from euterpes.ui.symbol_picker import with_picker

LABELS = {
    "dedication": N_("Dedication"),
    "title": N_("Title"),
    "subtitle": N_("Subtitle"),
    "composer": N_("Composer"),
}


class TitlesDialog(QDialog):
    """Asks for the dedication, the title, the subtitle and the composer, filled in with the current ones."""

    def __init__(self, current: Mapping[str, str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Titles"))
        self.fields: dict[str, QLineEdit] = {}
        form = QFormLayout(self)
        for name in TITLE_FIELDS:
            line = QLineEdit(current.get(name, ""))
            line.setMinimumWidth(320)
            line.setPlaceholderText(_("None"))
            self.fields[name] = line
            form.addRow(_(LABELS[name]), with_picker(line))
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def values(self) -> dict[str, str]:
        """The fields as written, without spaces at their ends."""
        return {name: line.text().strip() for name, line in self.fields.items()}
