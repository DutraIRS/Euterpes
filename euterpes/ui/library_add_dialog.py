"""Correcting a piece's details before it joins the library.

Scans and MIDI files rarely carry a title or composer; even a guess read from a LilyPond header
may be wrong. This dialog shows what was guessed and lets the user put it right before anything
is written to the library.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from euterpes.core.library import LibraryPiece, slug_for
from euterpes.i18n import _


class LibraryPieceDialog(QDialog):
    """Title, composer and the rest of a piece's details, with where to keep it."""

    def __init__(self, piece: LibraryPiece, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Add to library"))
        self.setMinimumWidth(420)
        self._title = QLineEdit(piece.title)
        self._composer = QLineEdit(piece.composer)
        self._catalogue = QLineEdit(piece.catalogue)
        self._year = QLineEdit(piece.year)
        self._character = QLineEdit(", ".join(piece.character))
        self._source = QLineEdit(piece.source)
        self._licence = QLineEdit(piece.licence)
        self._folder = QLineEdit()
        self._folder.setPlaceholderText(_("optional, for instance Romantic/Chopin"))
        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self._buttons.accepted.connect(self._try_accept)
        self._buttons.rejected.connect(self.reject)
        self._build()
        self._check_required()
        for field in (self._title, self._composer):
            field.textChanged.connect(self._check_required)

    def _build(self) -> None:
        intro = QLabel(
            _(
                "Scans and MIDI files rarely carry a title or composer. Check these before "
                "they join your library."
            )
        )
        intro.setWordWrap(True)
        form = QFormLayout()
        form.addRow(_("Title"), self._title)
        form.addRow(_("Composer"), self._composer)
        form.addRow(_("Catalogue number"), self._catalogue)
        form.addRow(_("Year"), self._year)
        form.addRow(_("Character"), self._character)
        form.addRow(_("Source"), self._source)
        form.addRow(_("Licence"), self._licence)
        form.addRow(_("Folder"), self._folder)
        layout = QVBoxLayout(self)
        layout.addWidget(intro)
        layout.addLayout(form)
        layout.addWidget(self._buttons)

    def _check_required(self) -> None:
        ready = bool(self._title.text().strip() and self._composer.text().strip())
        self._buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(ready)

    def _try_accept(self) -> None:
        if self._title.text().strip() and self._composer.text().strip():
            self.accept()

    def piece(self) -> LibraryPiece:
        """The piece with the details as corrected, its slug recomputed from them."""
        title = self._title.text().strip()
        composer = self._composer.text().strip()
        return LibraryPiece(
            slug=slug_for(composer, title),
            title=title,
            composer=composer,
            catalogue=self._catalogue.text().strip(),
            year=self._year.text().strip(),
            character=tuple(
                part.strip() for part in self._character.text().split(",") if part.strip()
            ),
            source=self._source.text().strip(),
            licence=self._licence.text().strip(),
        )

    def folder(self) -> str:
        """The folder to place the piece under, relative to the library root."""
        return self._folder.text().strip()
