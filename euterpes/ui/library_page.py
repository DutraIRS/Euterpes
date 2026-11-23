"""The library page: a folder tree of the pieces kept in the library, open any one to practice.

The tree is the library's folder tree, one to one. Folders above a piece are the user's own
categories (era, composer, anything), shown in Title Case from their kebab-case names; a piece is
a leaf, shown by its title. Making, renaming, removing and dragging categories and pieces on the
page does the same to the folders on disk. Opening a piece loads its LilyPond text into a new,
unsaved score: practicing it never changes what is kept in the library, exactly as opening any
other file does.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from euterpes import APP_NAME
from euterpes.core.library import LibraryNode, LibraryPiece, display_name, group_tree
from euterpes.i18n import _
from euterpes.services.library import Library
from euterpes.ui import icons

SLUG_ROLE = Qt.ItemDataRole.UserRole
PARTS_ROLE = Qt.ItemDataRole.UserRole + 1
"""Where an item's folder is, relative to the library root, as a tuple of names."""


class LibraryTree(QTreeWidget):
    """The tree of folders and pieces, whose drags are moves of folders on disk."""

    moved = Signal(tuple, tuple)
    """A folder (category or piece) dropped into a category: its parts and the category's."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setHeaderHidden(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    def category_at(self, point: QPoint) -> tuple[str, ...]:
        """The category a drop or a menu at ``point`` is about: the root, or a folder's."""
        item = self.itemAt(point)
        if item is None:
            return ()
        parts: tuple[str, ...] = item.data(0, PARTS_ROLE)
        return parts if item.data(0, SLUG_ROLE) is None else parts[:-1]

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802 - the name Qt calls
        """Ask for the dragged folder to move, and leave the redrawing to the page."""
        dragged = self.currentItem()
        event.setDropAction(Qt.DropAction.IgnoreAction)
        event.accept()  # the page redraws the tree from disk; Qt must not move items itself
        if dragged is not None:
            into = self.category_at(event.position().toPoint())
            self.moved.emit(dragged.data(0, PARTS_ROLE), into)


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
        self._tree = LibraryTree()
        self._tree.moved.connect(self.move)
        self._tree.customContextMenuRequested.connect(self._menu)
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
        self._hint = QLabel(
            _("Right-click to make or rename categories; drag pieces and categories to move them.")
        )
        self._hint.setWordWrap(True)
        self._hint.setProperty("role", "secondary")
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
        side.addWidget(self._hint)
        column = QWidget()
        column.setLayout(side)
        row.addWidget(column, 1)

    def set_library(self, library: Library | None) -> None:
        """Show this library's folders and pieces, or an empty tree when there is none yet."""
        self._library = library
        self._tree.clear()
        self._empty.setVisible(library is None)
        self._hint.setVisible(library is not None)
        self._choose_button.setText(
            _("Choose a library…") if library is None else _("Change library location…")
        )
        if library is not None:
            tree = group_tree(library.entries(), folders=library.folders())
            self._fill(self._tree.invisibleRootItem(), tree, ())
            self._tree.expandAll()
        self._show_details(None)

    def set_busy(self, text: str) -> None:
        """Say what the library is doing, such as rendering audio, or nothing for an empty text."""
        self._busy.setText(text)
        self._busy.setVisible(bool(text))
        self._choose_button.setEnabled(not text)

    def _fill(self, parent: QTreeWidgetItem, node: LibraryNode, parts: tuple[str, ...]) -> None:
        for folder in node.folders:
            item = QTreeWidgetItem(parent, [display_name(folder.name)])
            item.setIcon(0, icons.icon("library", size=16))
            item.setData(0, PARTS_ROLE, (*parts, folder.name))
            self._fill(item, folder, (*parts, folder.name))
        for piece in node.pieces:
            item = QTreeWidgetItem(parent, [piece.title or display_name(piece.slug)])
            item.setData(0, SLUG_ROLE, piece.slug)
            item.setData(0, PARTS_ROLE, (*parts, piece.slug))
            item.setToolTip(0, piece.composer)

    def find_item(self, parts: Sequence[str]) -> QTreeWidgetItem | None:
        """The tree's item for the folder ``parts``, or None."""
        wanted = tuple(parts)
        pending = [self._tree.topLevelItem(i) for i in range(self._tree.topLevelItemCount())]
        while pending:
            item = pending.pop()
            if item.data(0, PARTS_ROLE) == wanted:
                return item
            pending.extend(item.child(i) for i in range(item.childCount()))
        return None

    def move(self, parts: tuple[str, ...], into: tuple[str, ...]) -> None:
        """Move a category or piece into another category, on disk, and show the new tree."""
        self._change(lambda library: library.move(parts, into))

    def make_category(self, inside: tuple[str, ...], name: str) -> None:
        """Make a category, a folder named in kebab-case, inside another or at the top."""
        self._change(lambda library: library.make_folder(inside, name))

    def rename_category(self, parts: tuple[str, ...], name: str) -> None:
        """Rename a category's folder to ``name`` in kebab-case."""
        self._change(lambda library: library.rename_folder(parts, name))

    def remove_category(self, parts: tuple[str, ...]) -> None:
        """Remove an empty category's folder."""
        self._change(lambda library: library.remove_folder(parts))

    def _change(self, change: Callable[[Library], object]) -> None:
        if self._library is None:
            return
        try:
            change(self._library)
        except OSError as error:
            QMessageBox.warning(
                self, APP_NAME, _("The library could not be changed: {error}").format(error=error)
            )
        self.set_library(self._library)

    def _menu(self, point: QPoint) -> None:
        if self._library is None:
            return
        menu = QMenu(self)
        inside = self._tree.category_at(point)
        menu.addAction(_("New category…"), lambda: self._ask_new(inside))
        item = self._tree.itemAt(point)
        if item is not None and item.data(0, SLUG_ROLE) is None:
            parts = item.data(0, PARTS_ROLE)
            menu.addAction(_("Rename category…"), lambda: self._ask_rename(parts))
            remove = menu.addAction(_("Remove category"), lambda: self.remove_category(parts))
            remove.setEnabled(item.childCount() == 0)
        menu.exec(self._tree.viewport().mapToGlobal(point))

    def _ask_new(self, inside: tuple[str, ...]) -> None:
        name, ok = QInputDialog.getText(self, _("New category"), _("Name"))
        if ok and name.strip():
            self.make_category(inside, name)

    def _ask_rename(self, parts: tuple[str, ...]) -> None:
        name, ok = QInputDialog.getText(
            self, _("Rename category"), _("Name"), text=display_name(parts[-1])
        )
        if ok and name.strip():
            self.rename_category(parts, name)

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
        if not slug:
            return  # a category opens and closes as any tree folder does
        self._show_details(self._piece_of(slug))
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
