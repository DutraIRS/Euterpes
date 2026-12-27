"""Bringing music in from other files, as the window offers it.

MusicXML, MEI, ABC, MIDI and LaTeX files are read at once. A scanned page (PDF or picture) is
read by a recognition engine in the background, and an SVG page is drawn as a picture first; a
recording is listened to in the background too. A window shows how far that is, and offers to
carry on in the bottom bar, where the result waits until asked for. A file Euterpes exported
gives back the copy of its score it carries, without any of that. What comes in is LilyPond
text: opened as a new score, or handed to the library.
"""

from __future__ import annotations

import re
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox, QWidget

from euterpes import APP_NAME, settings
from euterpes.core.ports import Watch
from euterpes.i18n import N_, _, explained, n_
from euterpes.services.importing import (
    SLOW,
    FileKind,
    Imported,
    Importer,
    ImportFailedError,
    NoEngineError,
    kind_of,
    piece_names,
)
from euterpes.ui.background import run_in_background
from euterpes.ui.import_progress import ImportDialog, ImportStatus

ALL_FILES = N_("All files (*)")
"""The last choice of every file dialog's filter, marked for translation."""

IMPORT_PATTERNS = (
    "*.ly *.ily *.musicxml *.xml *.mxl *.mei *.abc *.mid *.midi *.tex *.lytex *.pdf "
    "*.png *.jpg *.jpeg *.tif *.tiff *.svg *.wav *.mp3 *.flac *.ogg"
)
"""The files Import offers."""


def import_filter() -> str:
    """Import's file filter, in the reader's language."""
    music = _("Music ({patterns})").format(patterns=IMPORT_PATTERNS)
    return f"{music};;{_(ALL_FILES)}"


PAGE_PIXELS = 2480
"""The width an SVG page is drawn at for recognition: an A4 page at 300 dots an inch."""

_PICTURE_NAME = re.compile(r'"([^"\n/\\]+\.(?:png|jpe?g|svg|eps))"', re.IGNORECASE)
"""A picture a score names, kept beside it: a file name alone, with no folders."""


def draw_svg(path: Path, page: Path) -> None:
    """Draw an SVG page as a PNG picture, white behind, wide enough for recognition to read.

    Raises:
        ImportFailedError: If it is not a drawing that can be read, or cannot be drawn.
    """
    renderer = QSvgRenderer(str(path))
    if not renderer.isValid():
        raise ImportFailedError(N_("{name} is not a picture that can be read"), name=path.name)
    size = renderer.defaultSize()
    scale = max(PAGE_PIXELS / max(size.width(), 1), 1.0)
    image = QImage(
        int(size.width() * scale), int(size.height() * scale), QImage.Format.Format_RGB32
    )
    image.fill(Qt.GlobalColor.white)
    painter = QPainter(image)
    renderer.render(painter)
    painter.end()
    if not image.save(str(page), "PNG"):
        raise ImportFailedError(N_("{name} could not be drawn as a picture"), name=path.name)


def _named_pictures(path: Path) -> list[Path]:
    """The pictures beside a LilyPond file that its text names; none if it cannot be read."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []  # the import itself says what is wrong
    found = (path.parent / name for name in dict.fromkeys(_PICTURE_NAME.findall(text)))
    return [picture for picture in found if picture.is_file()]


@dataclass
class SlowImport:
    """A scan or a recording being read on a worker thread.

    Attributes:
        name: The file's name.
        message: What is being done to it, as the window and the bar say it.
        to_library: Whether the music is for the library.
        watch: Follows the reading, and stops it.
        dialog: The window waiting for it, or None once it is gone.
        share: How much is read, from 0 to 1, or None while that is not known.
        away: Whether it was sent to the bottom bar.
        result: What it ended with: the music, or the error; None while reading.
    """

    name: str
    message: str
    to_library: bool
    watch: Watch
    dialog: ImportDialog | None
    share: float | None = None
    away: bool = False
    result: object = None

    def close_dialog(self) -> None:
        """Take the waiting window away, without that stopping the reading."""
        if self.dialog is not None:
            self.dialog.hide()
            self.dialog.deleteLater()
            self.dialog = None


class _Relay(QObject):
    """Brings how far a reading is from its thread to the interface's."""

    reached = Signal(float)


class Imports(QObject):
    """Reads files of music and hands over their LilyPond text."""

    opened = Signal(str, str)
    """Music to open as a new score: its LilyPond text and a name."""
    for_library = Signal(str, str, list)
    """Music to add to the library: its LilyPond text, a suggested name, and the pictures
    beside a LilyPond file that its text names."""
    doubtful = Signal(Imported)
    """After either: music read off pages, when some of its bars are to be compared with them, or
    nothing was read from some of them."""

    def __init__(
        self, window: QWidget, importer: Importer, status: ImportStatus | None = None
    ) -> None:
        super().__init__(window)
        self._window = window
        self.importer = importer
        self.status = status or ImportStatus(window)
        """Where an import carried on in the background shows, in the bottom bar."""
        self.slow: SlowImport | None = None
        """The scan or recording being read, or read and not yet taken."""
        self.may_replace: Callable[[], bool] = lambda: True
        """Whether the open score may give way to what an import in the background read."""
        self.status.stop_clicked.connect(self.stop)
        self.status.open_clicked.connect(self._take_finished)

    def ask(self, folder: str, to_library: bool = False) -> None:
        """Choose a file of music, then read it."""
        title = _("Add to library") if to_library else _("Import music")
        name, _filter = QFileDialog.getOpenFileName(self._window, title, folder, import_filter())
        if name:
            self.read(Path(name), to_library)

    def read(self, path: Path, to_library: bool = False) -> None:
        """Read a file: scans and recordings in the background, everything else at once."""
        settings.put(settings.LAST_FOLDER, str(path.parent))
        kind = kind_of(path)
        if kind in SLOW and self.slow is not None:
            self._say(
                _("Open or stop the import of {name} first: it is in the bottom bar.").format(
                    name=self.slow.name
                )
            )
            return
        if kind is FileKind.PICTURE:
            self._picture(path, to_library)
        elif kind in SLOW:
            message = (
                _("Listening to {name}…")
                if kind is FileKind.AUDIO
                else _("Reading the music on {name}…")
            )
            self._in_background(path, None, to_library, message.format(name=path.name))
        else:
            pictures = _named_pictures(path) if kind is FileKind.LILYPOND else []
            self._done(self._read_now(path), to_library, pictures)

    def _say(self, words: str) -> None:
        QMessageBox.information(self._window, APP_NAME, words)

    def confirm_close(self) -> bool:
        """Before quitting: stop a reading under way, once that is agreed to."""
        if self.reading:
            answer = QMessageBox.question(
                self._window,
                APP_NAME,
                _("{name} is still being read. Stop it and quit?").format(name=self.reading),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return False
        self.stop()
        return True

    def _read_now(self, path: Path, watch: Watch | None = None) -> object:
        try:
            return self.importer.read(path, watch)
        except (ImportFailedError, OSError) as error:
            return error

    def _picture(self, path: Path, to_library: bool) -> None:
        """An SVG page is drawn as a picture first, which recognition engines can read."""
        try:
            copy = self.importer.copy_in(path)
        except OSError as error:
            self._done(error, to_library)
            return
        if copy is not None:
            self._done(Imported((copy,), path.stem, exact=True), to_library)
            return
        folder = tempfile.TemporaryDirectory(prefix="euterpes-svg-")
        page = Path(folder.name) / (path.stem + ".png")
        try:
            draw_svg(path, page)
        except ImportFailedError as error:
            folder.cleanup()
            self._done(error, to_library)
            return
        message = _("Reading the music on {name}…").format(name=path.name)
        self._in_background(page, folder, to_library, message)

    def _in_background(
        self,
        path: Path,
        folder: tempfile.TemporaryDirectory[str] | None,
        to_library: bool,
        message: str,
    ) -> None:
        """Read a file on a worker thread, and clean up after it.

        A window shows how far it is; from there it goes on in the bottom bar, or stops.
        """
        note = _("Reading printed music and recordings is experimental: check the result.")
        dialog = ImportDialog(message, note, self._window)
        relay = _Relay(self)
        slow = SlowImport(path.name, message, to_library, Watch(relay.reached.emit), dialog)
        relay.reached.connect(lambda share: self._reached(slow, share))
        dialog.background.connect(self._send_away)
        dialog.stopped.connect(self.stop)
        self.slow = slow
        dialog.show()

        def done(result: object) -> None:
            if folder is not None:
                folder.cleanup()
            relay.deleteLater()
            self._finished(slow, result)

        run_in_background(lambda: self._read_now(path, slow.watch), done)

    def _reached(self, slow: SlowImport, share: float) -> None:
        if slow is not self.slow:
            return  # a stopped import, still winding down
        slow.share = share
        if slow.dialog is not None:
            slow.dialog.show_share(share)
        else:
            self.status.show_share(share)

    def _send_away(self) -> None:
        """Go on reading in the bottom bar."""
        slow = self.slow
        if slow is None or slow.dialog is None:
            return
        slow.close_dialog()
        slow.away = True
        self.status.show_reading(slow.message, slow.share)

    def stop(self) -> None:
        """Give up the import under way, or drop what was read."""
        slow, self.slow = self.slow, None
        if slow is None:
            return
        slow.watch.stop()
        slow.close_dialog()
        self.status.hide()

    @property
    def reading(self) -> str:
        """The name of the file being read now, or empty."""
        slow = self.slow
        return slow.name if slow is not None and slow.result is None else ""

    def _finished(self, slow: SlowImport, result: object) -> None:
        if slow is not self.slow:
            return  # stopped: nothing is wanted of it
        slow.result = result
        if slow.dialog is not None:  # it was waited for: take it at once
            self._take_finished()
        elif isinstance(result, Imported):
            self.status.show_done(
                _("Open {name}").format(name=slow.name),
                _("The music has been read: add it to the library")
                if slow.to_library
                else _("The music has been read: open it as a new score"),
            )
        else:
            self.status.show_done(
                _("{name} could not be read").format(name=slow.name), _("See why")
            )

    def _take_finished(self) -> None:
        slow = self.slow
        if slow is None:
            return
        # Waited for, it takes the place of the score as asked; from the bar, the score may
        # have changed since, and is offered for saving first. Refused, the music waits on.
        replaces = isinstance(slow.result, Imported) and not slow.to_library
        if slow.away and replaces and not self.may_replace():
            return
        self.slow = None
        slow.close_dialog()
        self.status.hide()
        self._done(slow.result, slow.to_library)

    def _done(self, result: object, to_library: bool, pictures: Sequence[Path] = ()) -> None:
        """Hand over what an import found, or say what went wrong.

        ``pictures`` are those a LilyPond file names, for the library to keep with it.
        """
        if isinstance(result, NoEngineError):
            self._no_engine()
            return
        if not isinstance(result, Imported):
            reason = explained(result) if isinstance(result, BaseException) else str(result)
            QMessageBox.warning(
                self._window,
                APP_NAME,
                _("Could not import the music: {error}").format(error=reason),
            )
            return
        text = self._choose(result)
        if text is None:
            return
        if to_library:
            self.for_library.emit(text, result.name, list(pictures))
        else:
            self.opened.emit(text, result.name)
        if result.doubtful or result.unread or result.left_out:
            self.doubtful.emit(result)

    def _choose(self, result: Imported) -> str | None:
        """The piece to take from a file that holds several, as the user picks it."""
        if len(result.texts) == 1:
            return result.texts[0]
        labels = [
            f"{number}. {name}" if name else _("Piece {number}").format(number=number)
            for number, name in enumerate(piece_names(result.texts), start=1)
        ]
        choice, chosen = QInputDialog.getItem(
            self._window,
            APP_NAME,
            n_(
                "This file holds {count} piece of music. Which one?",
                "This file holds {count} pieces of music. Which one?",
                len(labels),
            ).format(count=len(labels)),
            labels,
            0,
            False,
        )
        return result.texts[labels.index(choice)] if chosen else None

    def _no_engine(self) -> None:
        QMessageBox.warning(
            self._window,
            APP_NAME,
            _(
                "This copy of Euterpes lacks the files it reads printed music with. "
                "Install Euterpes again to import scans and pictures."
            ),
        )
