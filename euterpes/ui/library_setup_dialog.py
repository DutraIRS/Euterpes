"""The first-run choice of where the piece library lives, in the manner of Calibre."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import APP_NAME
from euterpes.i18n import _
from euterpes.paths import default_library_dir


class LibrarySetupDialog(QDialog):
    """Asks where to keep the piece library: every format of a piece kept together."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Choose your library"))
        self.setMinimumWidth(480)
        self._path = QLineEdit(str(default_library_dir()))
        browse = QPushButton(_("Browse…"))
        browse.clicked.connect(self._browse)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        intro = QLabel(
            _(
                "{name} keeps a small library of pieces to try: the LilyPond source, MIDI, "
                "audio and engraved PDF of each, kept together, one folder per piece."
            ).format(name=APP_NAME)
            + " "
            + _("Where should it live?")
        )
        intro.setWordWrap(True)
        row = QHBoxLayout()
        row.addWidget(self._path)
        row.addWidget(browse)
        layout = QVBoxLayout(self)
        layout.addWidget(intro)
        layout.addLayout(row)
        layout.addWidget(buttons)

    def _browse(self) -> None:
        # The suggested folder doesn't exist yet on a first run, and file dialogs given a
        # missing folder open somewhere else (KDE's in the working folder): start at the
        # nearest folder that exists.
        start = Path(self._path.text()).expanduser()
        while not start.is_dir() and start != start.parent:
            start = start.parent
        chosen = QFileDialog.getExistingDirectory(self, _("Choose your library"), str(start))
        if chosen:
            self._path.setText(chosen)

    def chosen_path(self) -> Path:
        """The folder the user picked or typed."""
        return Path(self._path.text()).expanduser()
