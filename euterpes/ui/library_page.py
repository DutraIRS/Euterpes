"""The library page: a folder tree of the pieces kept in the library, open any one to practice.

The tree is the library's folder tree, one to one, both ways. Folders above a piece are the
user's own categories (era, composer, anything), shown in Title Case from their kebab-case names;
a piece is a leaf, shown by its title. Making, renaming, removing and dragging categories and
pieces on the page does the same to the folders on disk, and what is done to the folders outside
Euterpes shows on the page a moment later. Opening a piece loads its LilyPond text into a new,
unsaved score: practicing it never changes what is kept in the library, exactly as opening any
other file does.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

from PySide6.QtCore import QFile, QFileSystemWatcher, QPoint, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from euterpes import APP_NAME
from euterpes.core.library import LibraryNode, LibraryPiece, display_name, group_tree, matches
from euterpes.core.ports import PdfPages
from euterpes.i18n import _
from euterpes.services.includes import with_includes
from euterpes.services.library import METADATA_FILE, Library, file_in
from euterpes.ui import icons
from euterpes.ui.file_errors import plain_reason
from euterpes.ui.pdf_preview import PdfPreview

REFRESH_DELAY = 300
"""Milliseconds to wait after a change on disk, so a burst of changes redraws the tree once."""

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

    add_requested = Signal()
    """Emitted when the user asks to add a file of music to the library."""

    def __init__(self, pdf_pages: PdfPages | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self._library: Library | None = None
        self._entries: list[tuple[tuple[str, ...], LibraryPiece]] = []
        self._piece: LibraryPiece | None = None
        self._folder: Path | None = None
        """The folder of the piece shown."""
        self._preview = PdfPreview(pdf_pages)
        self._watcher = QFileSystemWatcher(self)
        self._refresh = QTimer(self, singleShot=True, interval=REFRESH_DELAY)
        self._refresh.timeout.connect(self.refresh)
        self._watcher.directoryChanged.connect(lambda _path: self._refresh.start())
        self._watcher.fileChanged.connect(lambda _path: self._refresh.start())
        self._tree = LibraryTree()
        self._tree.moved.connect(self.move)
        self._tree.customContextMenuRequested.connect(self._menu)
        self._tree.itemSelectionChanged.connect(self._selection_changed)
        self._tree.itemDoubleClicked.connect(self._double_clicked)
        self._make_texts()
        self._make_buttons()
        self._build()

    def _make_texts(self) -> None:
        """The details of the piece shown, and what the page says."""
        self._title = QLabel()
        self._title.setProperty("role", "title")
        self._title.setWordWrap(True)
        self._details = QLabel()
        self._details.setWordWrap(True)
        self._empty = QLabel(_("No library yet. Choose a folder to keep your pieces in."))
        self._busy = QLabel()
        self._busy.setWordWrap(True)
        self._busy.setProperty("role", "secondary")
        self._busy.hide()
        self._empty.setWordWrap(True)
        manage = _("Right-click a category or a piece to rename or remove it; drag it to move it.")
        self._tree.setToolTip(manage)
        outside = _("Changes made to the folders outside Euterpes show here too.")
        self._hint = QLabel(f"{manage}\n{outside}")
        self._hint.setWordWrap(True)
        self._hint.setProperty("role", "secondary")

    def _make_buttons(self) -> None:
        """The search box and the page's buttons."""
        self._open_button = QPushButton(_("Open this piece"))
        self._open_button.setEnabled(False)
        self._open_button.hide()
        self._open_button.clicked.connect(self._open_chosen)
        self._choose_button = QPushButton(_("Choose a library…"))
        self._choose_button.clicked.connect(lambda: self.setup_requested.emit())
        self._search = QLineEdit()
        self._search.setPlaceholderText(_("Search by title, composer, number or folder"))
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(lambda _text: self._filter())
        self._add_button = QPushButton(_("Add a piece…"))
        self._add_button.setToolTip(
            _("Put a score, a PDF or picture of one, or a recording in the library")
        )
        self._add_button.clicked.connect(lambda: self.add_requested.emit())
        self._category_button = QPushButton(_("New category…"))
        self._category_button.setToolTip(
            _("Make a category inside the one chosen, or at the top when none is")
        )
        self._category_button.clicked.connect(lambda: self._ask_new(self._category_chosen()))
        self._move_button = QPushButton(_("Change library location…"))
        self._move_button.clicked.connect(lambda: self.setup_requested.emit())

    def _build(self) -> None:
        row = QHBoxLayout(self)
        found = QVBoxLayout()
        found.addWidget(self._search)
        found.addWidget(self._tree, 1)
        making = QHBoxLayout()
        making.addWidget(self._add_button)
        making.addWidget(self._category_button)
        found.addLayout(making)
        found.addWidget(self._move_button)
        row.addLayout(found, 1)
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
        row.addWidget(self._preview, 2)

    def set_library(self, library: Library | None) -> None:
        """Show this library's folders and pieces, or an empty tree when there is none yet.

        The chosen piece or category stays chosen when it is still there.
        """
        items = self._tree.selectedItems()
        chosen = items[0].data(0, PARTS_ROLE) if items and library is self._library else None
        self._library = library
        folders: list[tuple[str, ...]] = []
        self._tree.clear()
        self._empty.setVisible(library is None)
        self._hint.setVisible(library is not None)
        self._choose_button.setVisible(library is None)
        for widget in (self._search, self._add_button, self._category_button, self._move_button):
            widget.setVisible(library is not None)
        if library is not None:
            self._entries = library.entries()
            folders = library.folders()
            tree = group_tree(self._entries, folders=folders)
            self._fill(self._tree.invisibleRootItem(), tree, ())
            self._tree.expandAll()
        self._show_details(None)
        self._watch(library, folders)
        self._filter()
        again = self.find_item(chosen) if chosen else None
        if again is not None:
            again.setSelected(True)

    def _filter(self) -> None:
        """Show the pieces the search finds, in their folders; without one, everything."""
        query = self._search.text().strip()
        known = {(*parts, piece.slug): piece for parts, piece in self._entries}

        def show(item: QTreeWidgetItem) -> bool:
            parts: tuple[str, ...] = item.data(0, PARTS_ROLE)
            inside = [show(item.child(i)) for i in range(item.childCount())]
            piece = known.get(parts) if item.data(0, SLUG_ROLE) is not None else None
            found = not query or any(inside)
            found = found or (piece is not None and matches(piece, parts[:-1], query))
            item.setHidden(not found)
            return found

        for index in range(self._tree.topLevelItemCount()):
            show(self._tree.topLevelItem(index))

    def refresh(self) -> None:
        """Draw the tree again from the folders on disk."""
        self.set_library(self._library)

    def _watch(self, library: Library | None, folders: Iterable[Sequence[str]]) -> None:
        """Follow the library's folders and pieces' metadata, and nothing else.

        Those followed already are left alone: letting thousands go and taking them again takes
        seconds.
        """
        paths: list[Path] = []
        if library is not None and library.root.is_dir():
            paths += [library.root, *(library.root.joinpath(*parts) for parts in folders)]
            for parts, piece in self._entries:
                folder = library.root.joinpath(*parts, piece.slug)
                paths += [folder, folder / METADATA_FILE]
        wanted = [str(path) for path in paths]
        watched = {*self._watcher.directories(), *self._watcher.files()}
        if gone := watched.difference(wanted):
            self._watcher.removePaths(list(gone))
        if new := [path for path in wanted if path not in watched]:
            self._watcher.addPaths(new)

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
            title = _(piece.title) if piece.title else display_name(piece.slug)
            item = QTreeWidgetItem(parent, [f"\U0001f4c3 {title}"])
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

    def rename_piece(self, slug: str, title: str, parts: Sequence[str] = ()) -> None:
        """Retitle a piece; its folder and files take the slug of the new title.

        ``parts``, the piece's folder in the tree, says which is meant when two share a slug.
        """
        self._change(lambda library: library.rename_piece(slug, title, self.folder_of(parts)))

    def remove_piece(self, slug: str, parts: Sequence[str] = ()) -> None:
        """Move a piece's folder, with every file in it, to the system's bin."""

        def to_bin(library: Library) -> None:
            folder = self.folder_of(parts) or library.find(slug)
            if folder is not None and not QFile.moveToTrash(str(folder)):
                raise OSError(_("{name} could not be moved to the bin").format(name=folder.name))

        self._change(to_bin)

    def folder_of(self, parts: Sequence[str]) -> Path | None:
        """Where a category or piece of the tree is on disk.

        None without a library, or for no parts: the library's own folder is neither.
        """
        if self._library is None or not parts:
            return None
        return self._library.root.joinpath(*parts)

    def _change(self, change: Callable[[Library], object]) -> None:
        if self._library is None:
            return
        # On Windows the watcher holds every watched folder open, and a folder held open cannot
        # be renamed or moved ("Access is denied"). Let go of them all for the change; the tree
        # is drawn again, and watched again, just after.
        if watched := self._watcher.directories() + self._watcher.files():
            self._watcher.removePaths(watched)
        try:
            change(self._library)
        except (OSError, ValueError) as error:
            reason = plain_reason(error)
            QMessageBox.warning(
                self, APP_NAME, _("The library could not be changed: {error}").format(error=reason)
            )
        self.set_library(self._library)

    def _menu(self, point: QPoint) -> None:
        if self._library is None:
            return
        menu = QMenu(self)
        inside = self._tree.category_at(point)
        menu.addAction(_("New category…"), lambda: self._ask_new(inside))
        item = self._tree.itemAt(point)
        if item is not None:
            self._item_actions(menu, item)
        menu.exec(self._tree.viewport().mapToGlobal(point))

    def _item_actions(self, menu: QMenu, item: QTreeWidgetItem) -> None:
        """The menu's actions for a category or a piece of the tree."""
        parts: tuple[str, ...] = item.data(0, PARTS_ROLE)
        slug = item.data(0, SLUG_ROLE)
        if slug is None:
            menu.addAction(_("Rename category…"), lambda: self._ask_rename(parts))
            remove = menu.addAction(_("Remove category"), lambda: self.remove_category(parts))
            remove.setEnabled(item.childCount() == 0)
        else:
            title = item.text(0).removeprefix("\U0001f4c3 ")
            menu.addAction(_("Rename piece…"), lambda: self._ask_rename_piece(slug, title, parts))
            menu.addAction(_("Remove piece…"), lambda: self._ask_remove_piece(slug, title, parts))
        menu.addSeparator()
        menu.addAction(_("Show in folder"), lambda: self._show_folder(parts))

    def _ask_rename_piece(self, slug: str, title: str, parts: tuple[str, ...]) -> None:
        name, ok = QInputDialog.getText(self, _("Rename piece"), _("Title"), text=title)
        if ok and name.strip():
            self.rename_piece(slug, name, parts)

    def _ask_remove_piece(self, slug: str, title: str, parts: tuple[str, ...]) -> None:
        answer = QMessageBox.question(
            self,
            _("Remove piece"),
            _("Move {name} to the bin, with its folder and every file in it?").format(name=title),
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.remove_piece(slug, parts)

    def _show_folder(self, parts: tuple[str, ...]) -> None:
        folder = self.folder_of(parts)
        if folder is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def _category_chosen(self) -> tuple[str, ...]:
        """The category chosen in the tree, or the one that holds the piece chosen."""
        items = self._tree.selectedItems()
        if not items:
            return ()
        parts: tuple[str, ...] = items[0].data(0, PARTS_ROLE)
        return parts if items[0].data(0, SLUG_ROLE) is None else parts[:-1]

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
        self._show_item(items[0] if items else None)

    def _show_item(self, item: QTreeWidgetItem | None) -> None:
        """Show the piece an item of the tree stands for; nothing for a category."""
        if item is None or item.data(0, SLUG_ROLE) is None:
            self._show_details(None)
            return
        folder = self.folder_of(item.data(0, PARTS_ROLE))
        piece = self._library.piece_in(folder) if self._library and folder else None
        self._show_details(piece, folder)

    def _show_details(self, piece: LibraryPiece | None, folder: Path | None = None) -> None:
        self._piece = piece
        self._folder = folder
        self._title.setText(_(piece.title) if piece else "")
        self._details.setText(_piece_lines(piece))
        self._open_button.setEnabled(piece is not None)
        self._open_button.setVisible(piece is not None)  # no greyed-out button over nothing
        self._preview.show_pdf(file_in(folder, "pdf") if piece and folder else None)

    def _double_clicked(self, item: QTreeWidgetItem, _column: int) -> None:
        """Open a piece at once, without going through the Open button."""
        if item.data(0, SLUG_ROLE) is None:
            return  # a category opens and closes as any tree folder does
        self._show_item(item)
        self._open_chosen()

    def _open_chosen(self) -> None:
        if self._piece is None or self._folder is None:
            return
        path = file_in(self._folder, "ly")
        try:
            if path is None:
                raise OSError(_("its folder holds no LilyPond file"))
            # What is opened is a copy that stands in no folder: it takes its includes along.
            text = with_includes(path.read_text(encoding="utf-8"), path.parent)
        except (OSError, UnicodeDecodeError) as error:
            QMessageBox.warning(
                self,
                APP_NAME,
                _("{name} could not be opened: {error}").format(
                    name=self._piece.title, error=plain_reason(error)
                ),
            )
            return
        # A big piece takes a while to read and engrave: say so before the window goes quiet.
        title = self._piece.title
        self.set_busy(_("Opening {name}… a big piece takes a moment.").format(name=title))
        self._tree.setEnabled(False)
        self._open_button.setEnabled(False)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        QApplication.processEvents()
        try:
            self.open_requested.emit(text, title, str(path.parent))
        finally:
            QApplication.restoreOverrideCursor()
            self._tree.setEnabled(True)
            self._open_button.setEnabled(self._piece is not None)
            self.set_busy("")


def _piece_lines(piece: LibraryPiece | None) -> str:
    """The details of a piece, one to a line, or an empty string for none chosen.

    A seed piece's words go through the catalogue; a piece you added shows its own words.
    """
    if piece is None:
        return ""
    lines = [piece.composer]
    lines.extend(part for part in (piece.catalogue, _(piece.year) if piece.year else "") if part)
    if piece.character:
        lines.append(", ".join(_(part) for part in piece.character))
    lines.extend(
        part
        for part in (
            _(piece.source) if piece.source else "",
            _(piece.licence) if piece.licence else "",
        )
        if part
    )
    return "\n".join(lines)
