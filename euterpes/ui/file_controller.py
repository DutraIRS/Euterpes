"""The files of the window: new, open, save, import, record and export.

The open score is the session's; this is where it comes from and where it goes. Unsaved changes
are offered for saving before anything replaces them.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QDialog, QFileDialog, QMainWindow, QMenu, QMessageBox

from euterpes import APP_NAME, settings
from euterpes.core.annotations import Annotation, positioned
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond.blank import BLANK_SCORE
from euterpes.core.parts import rests_like
from euterpes.core.ports import Engraver, Mp3Encoder
from euterpes.i18n import _, n_
from euterpes.paths import default_scores_dir
from euterpes.services.importing import (
    LOOK_AT,
    PARTLY,
    UNREAD,
    FileKind,
    Imported,
    bar_list,
    kind_of,
)
from euterpes.services.player import Player
from euterpes.services.session import UNTITLED, keep_copy, spare_name
from euterpes.services.takes import safe_name
from euterpes.ui import score_painter
from euterpes.ui.export_checks import ask_save_path
from euterpes.ui.export_controller import EXPORTS, ExportController, Exported
from euterpes.ui.file_errors import plain_reason
from euterpes.ui.imports import ALL_FILES
from euterpes.ui.lilypond_controller import ExportPlace, LilyPondController
from euterpes.ui.nav_rail import WRITE
from euterpes.ui.new_score_dialog import NewScoreDialog
from euterpes.ui.window_parts import Host, Parts

LONG_NOTE = 30_000
"""How long a note that names bars to look up stays, in thousandths of a second."""


def score_filter() -> str:
    """The files offered when a score is opened or saved, in the reader's language."""
    return f"LilyPond (*.ly *.ily);;{_(ALL_FILES)}"


@dataclass(frozen=True, slots=True)
class Writers:
    """What the exports are written with.

    Attributes:
        music_font: The family of the music font the pictures are drawn in.
        mp3: Writes MP3 files, when there is an encoder.
        engraver: LilyPond, for the engraved exports.
    """

    music_font: str
    mp3: Mp3Encoder | None
    engraver: Engraver | None


@dataclass(frozen=True, slots=True)
class FileScreen:
    """What changing files asks of the window's screen.

    Attributes:
        reading_pending: Whether text typed has not yet been read.
        show_page: Shows a page of the window.
        reveal_text: Shows the text of the score.
    """

    reading_pending: Callable[[], bool]
    show_page: Callable[[int], None]
    reveal_text: Callable[[], None]


class Files(QObject):
    """Opens, saves, imports and exports the window's score.

    Attributes:
        export_menu: The Export menu, with the LilyPond entries when LilyPond is found.
        exports: Writes the program's own exports.
        lilypond: Writes LilyPond's.
    """

    def __init__(
        self,
        window: QMainWindow,
        player: Player,
        writers: Writers,
        host: Host,
        parts: Parts,
        screen: FileScreen,
    ) -> None:
        super().__init__(window)
        self._window = window
        self._player = player
        self._session = host.session
        self._host = host
        self._parts = parts
        self._screen = screen
        self.picture_folder: Path | None = None
        """Where the pictures of a score opened from the library are, besides its own folder."""
        self.save_count = 0
        """Scores saved, which the tutorial watches for."""
        self._given_up: tuple[str, list[Annotation]] | None = None
        """The score as it was when the Record window was asked for: saved or given up."""
        self.export_menu = QMenu(_("Export"), window)
        self.exports = ExportController(
            window, self.exported, host.flash, writers.music_font, writers.mp3
        )
        self.exports.share.connect(parts.bar.show_render_share)
        place = ExportPlace(
            host.flash,
            self.export_suggestion,
            lambda path: settings.put(settings.LAST_FOLDER, str(path.parent)),
            screen.reveal_text,
            lambda: bool(self._session.annotations),
        )
        self.lilypond = LilyPondController(window, writers.engraver, parts.editor, place)
        for kind, (title, _pattern, _suffix) in EXPORTS.items():
            action = self.export_menu.addAction(_(title) + "…")
            action.triggered.connect(lambda _checked=False, kind=kind: self.export(kind))
        self.lilypond.add_to(self.export_menu)

    def listen(self) -> None:
        """Take the scores the library, the importer and the recorder hand over."""
        parts = self._parts
        parts.library.opened.connect(self.open_from_library)
        parts.library.message.connect(self._host.flash)
        parts.imports.opened.connect(self._open_imported)
        parts.imports.doubtful.connect(self._look_at)
        parts.imports.may_replace = self.confirm_discard
        parts.recording.opened.connect(self.open_text)
        parts.recording.may_replace = self._may_take_recording
        parts.recording.problem.connect(
            lambda text: QMessageBox.information(self._window, APP_NAME, text)
        )
        parts.imports.for_library.connect(parts.library.add)
        parts.library_page.add_requested.connect(self.add_to_library_dialog)

    def folder(self) -> str:
        """The folder the file dialogs start in."""
        return settings.get(settings.LAST_FOLDER) or str(default_scores_dir())

    def update_title(self) -> None:
        """Name the open score in the window's title, and look for its pictures beside it."""
        mark = "*" if self._session.dirty else ""
        self._window.setWindowTitle(f"{mark}{self._session.name} – {APP_NAME}")
        # Pictures a score names are looked for beside it, as LilyPond looks for them.
        path = self._session.path
        folders = [path.parent] if path is not None else []
        if self.picture_folder is not None:
            folders.append(self.picture_folder)  # a library piece opened as a copy
        score_painter.image_folders[:] = folders

    def confirm_discard(self) -> bool:
        """Ask to save unsaved changes. Returns whether it is safe to go on."""
        if self._screen.reading_pending():
            self._host.reread()  # typing not yet read counts as a change
        if not self._session.dirty:
            return True
        answer = QMessageBox.question(
            self._window,
            APP_NAME,
            _("Save the changes to {name}?").format(name=self._session.name),
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.save()
        return answer == QMessageBox.StandardButton.Discard

    # Opening ------------------------------------------------------------------------------------

    def show_text(self, text: str) -> None:
        """Put another score in the editor, read it and show the Write page."""
        self._player.stop()
        self._player.set_solo(None)  # a part chosen in the last piece means nothing in this one
        self._parts.practice.stop()  # a run of the last piece ends; the reread clears its marks
        self._parts.staff_editor.forget()  # the notes chosen in it are not these
        self._parts.editor.setPlainText(text)
        self._host.reread()
        self._screen.show_page(WRITE)

    def new_file(self) -> None:
        """Start a new score: an empty one, or one with the staves of the score that is open."""
        bars = None
        score = self._host.document().score
        if score.staves:
            dialog = NewScoreDialog(len(score.bars), self._window)
            chosen = dialog.exec()
            bars = dialog.bars
            dialog.deleteLater()
            if chosen != QDialog.DialogCode.Accepted:
                return
        if self.confirm_discard():
            text = BLANK_SCORE if bars is None else write_score(rests_like(score, bars))
            self.picture_folder = None
            self._session.new(text)
            self.show_text(self._session.text)

    def open_dialog(self) -> None:
        """Choose a score file and open it."""
        if not self.confirm_discard():
            return
        name, _filter = QFileDialog.getOpenFileName(
            self._window, _("Open a score"), self.folder(), score_filter()
        )
        if name:
            self.open_path(Path(name))

    def open_path(self, path: Path) -> None:
        """Open a score file, or say why it cannot be opened."""
        try:
            self._session.open(path)
            self.picture_folder = None
        except (OSError, UnicodeDecodeError, ValueError) as error:
            QMessageBox.warning(
                self._window,
                APP_NAME,
                _("Could not open {name}: {error}").format(
                    name=path.name, error=plain_reason(error)
                ),
            )
            return
        settings.put(settings.LAST_FOLDER, str(path.parent))
        settings.put(settings.LAST_PIECE, f"file:{path}")
        self.show_text(self._session.text)

    def open_from_library(self, text: str, name: str, folder: str = "") -> None:
        """Open a library piece's text as a new, unsaved score, without touching the library.

        Unsaved changes to the open score are offered for saving first. Pictures the piece names
        are found in its folder of the library.
        """
        if not self.confirm_discard():
            return
        self._session.new(text, title=name)  # an unsaved copy, named after the piece
        self.picture_folder = Path(folder) if folder else None
        if folder:
            settings.put(settings.LAST_PIECE, f"library:{folder}\n{name}")
        self.show_text(text)
        self._host.flash(_("Opened {name}: save it to keep your changes").format(name=name))
        self._screen.show_page(WRITE)

    def open_text(self, text: str, note: str) -> None:
        """Make ``text`` the whole score, in a fresh session, and say ``note``."""
        self.picture_folder = None
        self._session.new("")
        self._session.set_text(text)
        self.show_text(text)
        self._host.flash(note)

    def reopen_last_piece(self) -> bool:
        """Open the piece that was open when the program last closed, if the option asks.

        A piece that has gone leaves the opening score.

        Returns:
            Whether the last piece was opened.
        """
        kind, _colon, rest = str(settings.get(settings.LAST_PIECE)).partition(":")
        if not settings.get(settings.OPEN_LAST_PIECE) or not rest:
            return False
        if kind == "file" and Path(rest).is_file():
            self.open_path(Path(rest))
            return True
        folder, _newline, name = rest.partition("\n")
        scores = sorted(Path(folder).glob("*.ly")) if kind == "library" else []
        if not scores:
            return False
        try:
            text = scores[0].read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return False
        self.open_from_library(text, name, folder)
        return True

    # Saving -------------------------------------------------------------------------------------

    def save(self) -> bool:
        """Save to the score's file, asking for a name the first time. Returns whether it saved."""
        if self._session.path is None:
            return self.save_as()
        return self.write(self._session.path)

    def save_as(self) -> bool:
        """Save under a new name. Returns whether it saved."""
        path = ask_save_path(
            self._window, _("Save the score"), self.folder(), score_filter(), ".ly"
        )
        if path is None:
            return False
        settings.put(settings.LAST_FOLDER, str(path.parent))
        return self.write(path)

    def write(self, path: Path) -> bool:
        """Save the score to a path. Returns whether it saved.

        Changes another program made to the open file are not replaced unasked.
        """
        self._session.set_text(self._parts.editor.toPlainText())
        try:
            if self._session.changed_outside(path) and not self._set_aside(path):
                return False
            self._session.save(path)
            settings.put(settings.LAST_PIECE, f"file:{path}")
        except OSError as error:
            QMessageBox.warning(
                self._window,
                APP_NAME,
                _("Could not save {name}: {error}").format(
                    name=path.name, error=plain_reason(error)
                ),
            )
            return False
        self.save_count += 1
        self.update_title()
        return True

    def _set_aside(self, path: Path) -> bool:
        """Ask before saving over another program's changes, and keep a copy of them.

        Returns:
            Whether to go on and save.

        Raises:
            OSError: If the copy cannot be made.
        """
        copy = spare_name(path)
        answer = QMessageBox.question(
            self._window,
            APP_NAME,
            _(
                "{name} has been changed by another program. Save over it? "
                "The changed file is first kept beside it as {copy}."
            ).format(name=path.name, copy=copy.name),
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Save:
            return False
        keep_copy(path, copy)
        return True

    # Export -------------------------------------------------------------------------------------

    def export(self, kind: str) -> None:
        """Ask where, then write the score as PDF, PNG, SVG, MIDI or a copy of the text."""
        if self._screen.reading_pending():
            self._host.reread()
        self.exports.ask(kind, self.folder())

    def export_suggestion(self, suffix: str) -> str:
        """Where an export of this kind is first offered: beside the score, or the last folder."""
        return str(Path(self.folder()) / (self.exported().name + suffix))

    def exported(self) -> Exported:
        """The score as it stands, for an export."""
        if self._session.path:
            name = Path(self._session.name).stem
        elif self._session.name == UNTITLED:
            name = "score"
        else:  # a library piece or a titled score not saved yet: offered under its name
            name = safe_name(self._session.name)
        text = self._parts.editor.toPlainText()
        annotations = tuple(self._session.annotations)
        layout = self._parts.view.layout if annotations else None
        if layout is not None:
            annotations = tuple(positioned(item, layout) for item in annotations)
        return Exported(
            self._host.document().score,
            text,
            self._player.notes,
            name,
            annotations,
            layout,
            self._parts.view.annotation_right() if annotations else None,
        )

    # Import -------------------------------------------------------------------------------------

    def import_dialog(self) -> None:
        """Choose a file of music to bring in as a new score."""
        if self.confirm_discard():
            self._parts.imports.ask(self.folder())

    def import_path(self, path: Path) -> None:
        """Import a file as a new score: scans in the background, everything else at once."""
        self._parts.imports.read(path)

    def take_dropped(self, path: Path) -> None:
        """A file dropped on the window: a LilyPond score opens, any other music is imported.

        Unsaved changes are offered for saving first, as when a file is chosen by hand.
        """
        kind = kind_of(path)
        if kind is None:
            QMessageBox.information(
                self._window,
                APP_NAME,
                _("{name} is not a file of music Euterpes can open or import.").format(
                    name=path.name
                ),
            )
        elif self.confirm_discard():
            if kind is FileKind.LILYPOND:
                self.open_path(path)
            else:
                self.import_path(path)

    def add_to_library_dialog(self) -> None:
        """Choose a file of music to add to the library; the open score is never touched."""
        self._parts.imports.ask(self.folder(), to_library=True)

    def _open_imported(self, text: str, name: str) -> None:
        self.open_text(text, _("Imported {name}: save it to keep it").format(name=name))

    def _look_at(self, read: Imported) -> None:
        """Say which bars just read to compare with the page, and which pages gave less."""
        said = []
        if pages := read.unread:
            said.append(n_(*UNREAD, len(pages)).format(name=read.name, pages=bar_list(pages)))
        if pages := read.partly:
            said.append(n_(*PARTLY, len(pages)).format(name=read.name, pages=bar_list(pages)))
        if bars := read.doubtful:
            said.append(n_(*LOOK_AT, len(bars)).format(name=read.name, bars=bar_list(bars)))
        self._host.flash(" ".join(said), LONG_NOTE)

    def record_dialog(self) -> None:
        """Open the window for playing a piece in and getting it written as a new score."""
        if self.confirm_discard():
            self._given_up = self._content()
            self._parts.recording.show()

    def _content(self) -> tuple[str, list[Annotation]]:
        return self._session.text, list(self._session.annotations)

    def _may_take_recording(self) -> bool:
        """Whether a finished recording may take the score's place.

        The Record window leaves the score open to editing: what was changed since it was asked
        for is offered for saving first.
        """
        if self._screen.reading_pending():
            self._host.reread()
        return self._content() == self._given_up or self.confirm_discard()
