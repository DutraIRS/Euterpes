"""The piece library as the window uses it: where it lives, filling it, adding to it.

Rendering a piece's audio and engraving takes seconds, so seeding the library, adding a piece
and refreshing old audio all run in the background while the library page says what it is
doing. Nothing here touches the score open in the editor.
"""

from __future__ import annotations

import contextlib
import tempfile
from collections.abc import Sequence
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QDialog, QMessageBox, QWidget

from euterpes import APP_NAME, settings
from euterpes.core.library import LibraryPiece, slugify
from euterpes.i18n import _
from euterpes.paths import ensure_dir
from euterpes.services.library import Library
from euterpes.ui import library_seed
from euterpes.ui.background import run_in_background
from euterpes.ui.file_errors import plain_reason
from euterpes.ui.library_add import guess_piece, render_piece_files
from euterpes.ui.library_add_dialog import LibraryPieceDialog
from euterpes.ui.library_page import LibraryPage
from euterpes.ui.library_setup_dialog import LibrarySetupDialog


class LibraryController(QObject):
    """Chooses, fills and adds to the library shown on the library page."""

    opened = Signal(str, str, str)
    """A piece to open as a new score: its LilyPond text, a name and its folder."""
    message = Signal(str)
    """Something to tell in the bottom bar."""

    def __init__(self, window: QWidget, page: LibraryPage, music_font: str) -> None:
        super().__init__(window)
        self._window = window
        self.page = page
        self._music_font = music_font
        self._adding: set[str] = set()
        """The slugs of pieces being added, which the library cannot show yet."""
        page.open_requested.connect(self.opened)
        page.setup_requested.connect(self.choose_location)

    @property
    def library(self) -> Library | None:
        """The library chosen in the settings, or None before one is chosen."""
        chosen = settings.get(settings.LIBRARY_PATH)
        return Library(Path(chosen)) if chosen else None

    def load(self) -> None:
        """Show the library chosen before, and refresh audio an older version rendered.

        A library the installer chose is filled with the pieces Euterpes ships, once, without
        asking where it lives.
        """
        library = self.library
        if library is not None and settings.get(settings.LIBRARY_SEED):
            settings.put(settings.LIBRARY_SEED, False)
            self._fill(library.root)
            return
        if library is not None:
            with contextlib.suppress(OSError):  # left as it was, shown as it is
                library_seed.tidy_seed(library)  # an older version's <Era>/<piece> layout
        self.page.set_library(library)
        if library is not None:
            self._top_up(library)
        if (
            library is not None
            and settings.get(settings.LIBRARY_AUDIO) < library_seed.AUDIO_VERSION
        ):
            self._work(
                _("Rendering the audio of your pieces again…"),
                lambda: library_seed.render_audio(library),
                lambda _result: settings.put(settings.LIBRARY_AUDIO, library_seed.AUDIO_VERSION),
            )

    def _top_up(self, library: Library) -> None:
        """Add the pieces a newer version ships that this library was never offered."""
        offered = settings.get_list(settings.LIBRARY_OFFERED)
        if all(slug in offered for slug in library_seed.seed_slugs()):
            return
        self._work(
            _("Adding the pieces Euterpes comes with…"),
            lambda: library_seed.seed_default_library(library, offered),
            lambda _result: settings.put(settings.LIBRARY_OFFERED, library_seed.seed_slugs()),
        )

    def offer_setup(self) -> None:
        """Ask where the library lives, the first time only."""
        if self.library is None:
            self.choose_location()

    def choose_location(self) -> None:
        """Ask where the library lives, then fill it with the pieces Euterpes ships."""
        dialog = LibrarySetupDialog(self._window)
        chosen = dialog.exec()
        dialog.deleteLater()
        if chosen != QDialog.DialogCode.Accepted:
            return
        self._fill(dialog.chosen_path())

    def _fill(self, chosen: Path) -> None:
        """Keep the library in ``chosen`` and fill it with the pieces Euterpes ships."""
        if not chosen.is_absolute():  # an empty box would mean wherever the program runs
            return
        try:
            ensure_dir(chosen)
        except OSError as error:
            self._say_failed(error)
            return
        # The library moves now, so its place is stored now, even from Options (before Apply).
        settings.put_now(settings.LIBRARY_PATH, str(chosen))
        settings.put_now(settings.LIBRARY_AUDIO, library_seed.AUDIO_VERSION)
        library = Library(chosen)
        self.page.set_library(library)
        self._work(
            _("Adding the pieces Euterpes comes with…"),
            lambda: library_seed.seed_default_library(library),
            lambda _result: (
                settings.put(settings.LIBRARY_OFFERED, library_seed.seed_slugs()),
                self.message.emit(_("The library is ready")),
            ),
        )

    def add(self, text: str, suggested_name: str, pictures: Sequence[Path] = ()) -> None:
        """Ask for a piece's details, then add it to the library in the background.

        ``pictures`` are files the score names, kept with it under their own names.
        """
        if self.library is None:
            self.choose_location()
        library = self.library
        if library is None:
            return
        dialog = LibraryPieceDialog(guess_piece(text, suggested_name), self._window)
        chosen = dialog.exec()
        dialog.deleteLater()
        if chosen != QDialog.DialogCode.Accepted:
            return
        piece = dialog.piece().with_formats(frozenset())
        piece = piece.with_slug(library.unique_slug(piece.slug, self._adding))
        folder = "/".join(slugify(name) for name in dialog.folder().split("/") if name.strip())
        self._adding.add(piece.slug)
        self._work(
            _("Adding {name}…").format(name=piece.title),
            lambda: self._store(library, piece, text, folder, pictures),
            lambda _result: self.message.emit(
                _("Added {name} to the library").format(name=piece.title)
            ),
        )

    def _store(
        self,
        library: Library,
        piece: LibraryPiece,
        text: str,
        folder: str,
        pictures: Sequence[Path],
    ) -> None:
        try:
            with tempfile.TemporaryDirectory(prefix="euterpes-library-") as scratch:
                files = render_piece_files(piece, text, self._music_font, Path(scratch))
                library.add_piece(piece, files, under=folder, extras=pictures)
        finally:
            self._adding.discard(piece.slug)  # on the disk now, or never going to be

    def _say_failed(self, error: object) -> None:
        QMessageBox.warning(
            self._window,
            APP_NAME,
            _("The library could not be changed: {error}").format(error=plain_reason(error)),
        )

    def _work(self, doing: str, work, done) -> None:  # type: ignore[no-untyped-def]
        """Run library work in the background, saying so on the page, then show the result."""
        self.page.set_busy(doing)

        def finished(result: object) -> None:
            self.page.set_busy("")
            self.page.set_library(self.library)
            if isinstance(result, Exception):
                self._say_failed(result)
                return
            done(result)

        run_in_background(work, finished)
