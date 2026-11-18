"""The LilyPond part of Options: whether it is found, where, and a way to point at it."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.adapters.lilypond import LilyPondAdapter
from euterpes.i18n import _


class LilyPondOptions(QWidget):
    """Shows LilyPond's state and keeps the place the user chose for it."""

    def __init__(self, adapter: LilyPondAdapter, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._adapter = adapter
        self.status = QLabel()
        self.path = QLineEdit(settings.get(settings.LILYPOND_PATH))
        self.path.setPlaceholderText(_("Look in the usual places"))
        self.browse = QPushButton(_("Browse…"))
        self.find = QPushButton(_("Find again"))
        note = QLabel(
            _(
                "LilyPond is optional. When Euterpes finds it, the Export menu offers PDF, PNG "
                "and SVG engraved by LilyPond, and a print preview. Choose its file or folder "
                "here if it is not found by itself."
            )
        )
        note.setWordWrap(True)
        note.setProperty("role", "caption")
        row = QHBoxLayout()
        row.addWidget(self.path, 1)
        row.addWidget(self.browse)
        row.addWidget(self.find)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(QLabel("<b>" + _("LilyPond") + "</b>"))
        column.addWidget(self.status)
        column.addLayout(row)
        column.addWidget(note)
        self.path.editingFinished.connect(self.find_again)
        self.find.clicked.connect(self.find_again)
        self.browse.clicked.connect(self._browse)
        self._show_state()

    def _show_state(self) -> None:
        found = self._adapter.executable
        if found is not None and self._adapter.available():
            self.status.setText(_("LilyPond found: {path}").format(path=found))
        else:
            self.status.setText(_("LilyPond was not found."))

    def find_again(self) -> None:
        """Keep the chosen place and look for LilyPond again."""
        chosen = self.path.text().strip()
        settings.put(settings.LILYPOND_PATH, chosen)
        self._adapter.configure(chosen)
        self._show_state()

    def _browse(self) -> None:
        name, _filter = QFileDialog.getOpenFileName(
            self, _("Where is LilyPond?"), self.path.text(), "LilyPond (lilypond*);;*"
        )
        if name:
            self.path.setText(name)
            self.find_again()
