"""The library page: a folder tree of the pieces kept in the library, open any one to practice.

Folders above a piece are the user's own categories (era, composer, collection, anything), drawn
collapsed or expanded as any tree view; a piece is a leaf, shown by its title. Opening a piece
loads its LilyPond text into a new, unsaved score: practicing it never changes what is kept in
the library, exactly as opening any other file does.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from euterpes.core.library import LibraryNode, LibraryPiece, group_tree
from euterpes.i18n import _
from euterpes.services.library import Library
from euterpes.ui import icons

SLUG_ROLE = Qt.ItemDataRole.UserRole


class LibraryPage(QWidget):
    """A tree of folders and pieces, with the chosen piece's details beside it."""

    open_requested = Signal(str, str, str)
    """Emitted with (LilyPond text, a name for the new score, its folder) when a piece opens."""

    setup_requested = Signal()
    """Emitted when the user asks to choose or change where the library lives."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self._library: Library | None = None
        self._piece: LibraryPiece | None = None
        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.itemSelectionChanged.connect(self._selection_changed)
        self._tree.itemDoubleClicked.connect(self._double_clicked)
        self._title = QLabel()
        self._title.setProperty("role", "title")
        self._title.setWordWrap(True)
        self._details = QLabel()
        self._details.setWordWrap(True)
        self._open_button = QPushButton(_("Open to practice"))
        self._open_button.setEnabled(False)
        self._open_button.clicked.connect(self._open_chosen)
        self._choose_button = QPushButton(_("Choose a library…"))
        self._choose_button.clicked.connect(lambda: self.setup_requested.emit())
        self._empty = QLabel(_("No library yet. Choose a folder to keep your pieces in."))
        self._busy = QLabel()
        self._busy.setWordWrap(True)
        self._busy.setProperty("role", "secondary")
        self._busy.hide()
        self._empty.setWordWrap(True)
        self._build()

    def _build(self) -> None:
        row = QHBoxLayout(self)
        row.addWidget(self._tree, 2)
        side = QVBoxLayout()
        side.addWidget(self._empty)
        side.addWidget(self._busy)
        side.addWidget(self._choose_button)
        side.addWidget(self._title)
        side.addWidget(self._details)
        side.addWidget(self._open_button)
        side.addStretch(1)
        column = QWidget()
        column.setLayout(side)
        row.addWidget(column, 1)

    def set_library(self, library: Library | None) -> None:
        """Show this library's pieces, or an empty tree when there is none yet."""
        self._library = library
        self._tree.clear()
        self._empty.setVisible(library is None)
        self._choose_button.setText(
            _("Choose a library…") if library is None else _("Change library location…")
        )
        if library is not None:
            self._fill(self._tree.invisibleRootItem(), group_tree(library.entries()))
            self._tree.expandAll()
        self._show_details(None)

    def set_busy(self, text: str) -> None:
        """Say what the library is doing, such as rendering audio, or nothing for an empty text."""
        self._busy.setText(text)
        self._busy.setVisible(bool(text))
        self._choose_button.setEnabled(not text)

    def _fill(self, parent: QTreeWidgetItem, node: LibraryNode) -> None:
        for folder in node.folders:
            item = QTreeWidgetItem(parent, [folder.name])
            item.setIcon(0, icons.icon("library", size=16))
            self._fill(item, folder)
        for piece in node.pieces:
            item = QTreeWidgetItem(parent, [piece.title or piece.slug])
            item.setData(0, SLUG_ROLE, piece.slug)
            item.setToolTip(0, piece.composer)

    def _selection_changed(self) -> None:
        items = self._tree.selectedItems()
        slug = items[0].data(0, SLUG_ROLE) if items else None
        self._show_details(self._piece_of(slug) if slug else None)

    def _piece_of(self, slug: str) -> LibraryPiece | None:
        if self._library is None:
            return None
        return next((piece for piece in self._library.list_pieces() if piece.slug == slug), None)

    def _show_details(self, piece: LibraryPiece | None) -> None:
        self._piece = piece
        self._title.setText(piece.title if piece else "")
        self._details.setText(_piece_lines(piece))
        self._open_button.setEnabled(piece is not None)

    def _double_clicked(self, item: QTreeWidgetItem, _column: int) -> None:
        """Open a piece at once, without going through the Open button."""
        slug = item.data(0, SLUG_ROLE)
        self._show_details(self._piece_of(slug) if slug else None)
        self._open_chosen()

    def _open_chosen(self) -> None:
        if self._piece is None or self._library is None:
            return
        path = self._library.path_of(self._piece.slug, "ly")
        if path is None:
            return
        self.open_requested.emit(
            path.read_text(encoding="utf-8"), self._piece.title, str(path.parent)
        )


def _piece_lines(piece: LibraryPiece | None) -> str:
    """The details of a piece, one to a line, or an empty string for none chosen."""
    if piece is None:
        return ""
    lines = [piece.composer]
    lines.extend(part for part in (piece.catalogue, piece.year) if part)
    if piece.character:
        lines.append(", ".join(piece.character))
    lines.extend(part for part in (piece.source, piece.licence) if part)
    return "\n".join(lines)
