"""The Titles dialog: the header's dedication, title, subtitle, composer and opus, written back."""

from __future__ import annotations

from collections.abc import Mapping

from PySide6.QtWidgets import QDialog, QFormLayout, QLineEdit, QWidget

from euterpes.core.lilypond.header_edits import TITLE_FIELDS, TITLE_LABELS
from euterpes.i18n import _
from euterpes.ui.field_polish import ok_cancel_buttons
from euterpes.ui.symbol_picker import with_picker


class TitlesDialog(QDialog):
    """Asks for the header's fields, filled in with the current ones."""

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
            form.addRow(_(TITLE_LABELS[name]), with_picker(line))
        form.addRow(ok_cancel_buttons(self))

    def values(self) -> dict[str, str]:
        """The fields as written, without spaces at their ends."""
        return {name: line.text().strip() for name, line in self.fields.items()}
