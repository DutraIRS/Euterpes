"""Bringing music in from other files, as the window offers it.

MusicXML, MIDI and LaTeX files are read at once. A scanned page (PDF or picture) is read by a
recognition engine in the background, with a busy note, and an SVG page is drawn as a picture
first. What comes in is LilyPond text: opened as a new score, or handed to the library.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox, QProgressDialog, QWidget

from euterpes import APP_NAME, AUDIVERIS_URL, settings
from euterpes.i18n import _
from euterpes.services.importing import (
    FileKind,
    Imported,
    Importer,
    ImportFailedError,
    NoEngineError,
    kind_of,
)
from euterpes.ui.background import run_in_background

IMPORT_FILTER = (
    "Music (*.musicxml *.xml *.mxl *.mid *.midi *.tex *.lytex *.pdf *.png *.jpg *.jpeg "
    "*.tif *.tiff *.svg);;All files (*)"
)

PAGE_PIXELS = 2480
"""The width an SVG page is drawn at for recognition: an A4 page at 300 dots an inch."""


class Imports(QObject):
    """Reads files of music and hands over their LilyPond text."""

    opened = Signal(str, str)
    """Music to open as a new score: its LilyPond text and a name."""
    for_library = Signal(str, str)
    """Music to add to the library: its LilyPond text and a suggested name."""

    def __init__(self, window: QWidget, importer: Importer) -> None:
        super().__init__(window)
        self._window = window
        self.importer = importer

    def ask(self, folder: str, to_library: bool = False) -> None:
        """Choose a file of music, then read it."""
        title = _("Add to library") if to_library else _("Import music")
        name, _filter = QFileDialog.getOpenFileName(self._window, title, folder, IMPORT_FILTER)
        if name:
            self.read(Path(name), to_library)

    def read(self, path: Path, to_library: bool = False) -> None:
        """Read a file: scans in the background, everything else at once."""
        settings.put(settings.LAST_FOLDER, str(path.parent))
        if path.suffix.lower() == ".svg":
            self._picture(path, to_library)
        elif kind_of(path) is FileKind.SCAN:
            self._scan(path, None, to_library)
        else:
            try:
                result: object = self.importer.read(path)
            except (ImportFailedError, OSError) as error:
                result = error
            self._done(result, to_library)

    def _picture(self, path: Path, to_library: bool) -> None:
        """An SVG page is drawn as a picture first, which recognition engines can read."""
        renderer = QSvgRenderer(str(path))
        if not renderer.isValid():
            self._done(
                ImportFailedError(f"{path.name} is not a picture that can be read"), to_library
            )
            return
        size = renderer.defaultSize()
        scale = max(PAGE_PIXELS / max(size.width(), 1), 1.0)
        image = QImage(
            int(size.width() * scale), int(size.height() * scale), QImage.Format.Format_RGB32
        )
        image.fill(Qt.GlobalColor.white)
        painter = QPainter(image)
        renderer.render(painter)
        painter.end()
        folder = tempfile.TemporaryDirectory(prefix="euterpes-svg-")
        page = Path(folder.name) / (path.stem + ".png")
        image.save(str(page), "PNG")
        self._scan(page, folder, to_library)

    def _scan(
        self, path: Path, folder: tempfile.TemporaryDirectory[str] | None, to_library: bool
    ) -> None:
        engine = self.importer.engine
        if engine is None or not engine.available():
            if folder is not None:
                folder.cleanup()
            self._done(NoEngineError("no recognition engine is installed"), to_library)
            return
        busy = QProgressDialog(
            _("Reading the music on {name}…").format(name=path.name), "", 0, 0, self._window
        )
        busy.setCancelButton(None)
        busy.setWindowModality(Qt.WindowModality.WindowModal)
        busy.show()

        def done(result: object) -> None:
            busy.close()
            if folder is not None:
                folder.cleanup()
            self._done(result, to_library)

        run_in_background(lambda: self.importer.read(path), done)

    def _done(self, result: object, to_library: bool) -> None:
        """Hand over what an import found, or say what went wrong."""
        if isinstance(result, NoEngineError):
            self._no_engine()
            return
        if not isinstance(result, Imported):
            QMessageBox.warning(
                self._window,
                APP_NAME,
                _("Could not import the music: {error}").format(error=result),
            )
            return
        text = self._choose(result)
        if text is not None:
            (self.for_library if to_library else self.opened).emit(text, result.name)

    def _choose(self, result: Imported) -> str | None:
        """The piece to take from a file that holds several, as the user picks it."""
        if len(result.texts) == 1:
            return result.texts[0]
        labels = [_("Piece {number}").format(number=n + 1) for n in range(len(result.texts))]
        choice, chosen = QInputDialog.getItem(
            self._window,
            APP_NAME,
            _("This file holds {count} pieces of music. Which one?").format(count=len(labels)),
            labels,
            0,
            False,
        )
        return result.texts[labels.index(choice)] if chosen else None

    def _no_engine(self) -> None:
        box = QMessageBox(self._window)
        box.setWindowTitle(APP_NAME)
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(_("Reading printed music needs Audiveris"))
        box.setInformativeText(
            _("Audiveris is a free program that reads scanned music on this computer.")
            + " "
            + _("Install it, then import the page again.")
        )
        get = box.addButton(_("Get Audiveris"), QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        if box.clickedButton() is get:
            QDesktopServices.openUrl(QUrl(AUDIVERIS_URL))
