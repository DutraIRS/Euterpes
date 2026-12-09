"""Before and after an export: say what the format cannot hold, and keep a copy of the score.

Before writing a format that cannot hold all of a score, the window lists what it would lose
(:func:`euterpes.core.conversion.losses`), unless the user said not to be told again. After
writing, the score's LilyPond text goes inside the file (:mod:`euterpes.core.carrier`, and a PDF
attachment), so opening it here again loses nothing; both are switches in Options.

Where a file goes, saved or exported, is asked by :func:`ask_save_path`.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtWidgets import QCheckBox, QFileDialog, QMessageBox, QWidget

from euterpes import APP_NAME, settings
from euterpes.adapters.pdf_pages import PdfiumAttachments
from euterpes.core import carrier
from euterpes.core.conversion import PICTURES, RECORDINGS, losses
from euterpes.core.model import Score
from euterpes.i18n import N_, _

log = logging.getLogger(__name__)

FORMAT_NAMES = {
    "pdf": "PDF",
    "png": "PNG",
    "jpg": "JPEG",
    "svg": "SVG",
    "midi": "MIDI",
    "wav": "WAV",
    "mp3": "MP3",
    "flac": "FLAC",
    "ogg": "Ogg Vorbis",
    "musicxml": "MusicXML",
}

KEPT_COPY = N_(
    "Euterpes keeps a copy of your score inside the file, so opening it here again gives "
    "everything back, unless another program changes the file."
)
NO_COPY = N_(
    "Opening the file here again will not bring these back: the copy of the score kept inside "
    "exported files is turned off in Options."
)
PICTURE_NOTE = N_(
    "Other programs see the music only as it is drawn. Reading it back as notes needs a "
    "recognition program, which can make mistakes."
)
RECORDING_NOTE = N_(
    "A recording holds only the sound. Reading it back writes down a single melody, as well as "
    "it can be heard."
)


def ask_save_path(
    parent: QWidget, title: str, suggestion: str, filters: str, suffix: str
) -> Path | None:
    """Ask where to write a file. A name typed without an extension gets ``suffix``.

    Not every system's dialog adds it before asking whether to replace a file. When the
    name with the extension is taken, the dialog is therefore shown again with the whole name
    filled in, so that it asks about replacing that file.

    Returns:
        The path chosen, or None if the dialog was cancelled.
    """
    while True:
        name, _filter = QFileDialog.getSaveFileName(parent, title, suggestion, filters)
        if not name:
            return None
        path = Path(name)
        if path.suffix:
            return path
        path = path.with_suffix(suffix)
        if not path.exists():
            return path
        suggestion = str(path)


def message(score: Score, kind: str, copy: bool) -> tuple[str, list[str], str] | None:
    """The heading, the list and the closing note of the warning, or None to say nothing."""
    lost = losses(score, kind)
    if kind == "ly" or not lost:
        return None
    heading = _("{format} cannot hold everything in this score. It loses:").format(
        format=FORMAT_NAMES.get(kind, kind.upper())
    )
    notes = [_(KEPT_COPY) if copy else _(NO_COPY)]
    if kind in PICTURES:
        notes.insert(0, _(PICTURE_NOTE))
    elif kind in RECORDINGS:
        notes.insert(0, _(RECORDING_NOTE))
    return heading, [_(label) for label in lost], " ".join(notes)


def confirm_losses(parent: QWidget, score: Score, kind: str) -> bool:
    """Ask before an export that loses part of the score. True to go on."""
    if not settings.get(settings.EXPORT_WARN):
        return True
    found = message(score, kind, settings.get(settings.EXPORT_COPY))
    if found is None:
        return True
    heading, lost, note = found
    box = QMessageBox(parent)
    box.setWindowTitle(APP_NAME)
    box.setIcon(QMessageBox.Icon.Information)
    box.setText(heading)
    box.setInformativeText("\n".join("• " + label for label in lost) + "\n\n" + note)
    quiet = QCheckBox(_("Do not tell me again"))
    box.setCheckBox(quiet)
    box.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
    box.button(QMessageBox.StandardButton.Ok).setText(_("Export"))
    chosen = box.exec() == QMessageBox.StandardButton.Ok
    box.deleteLater()
    if chosen and quiet.isChecked():
        settings.put(settings.EXPORT_WARN, False)
    return chosen


def carry(path: Path, source: str) -> bool:
    """Put a copy of the score's text inside a file just exported, when Options asks for it.

    Returns whether a copy was put in. A failure is logged and leaves the file as written.
    """
    if not settings.get(settings.EXPORT_COPY) or not source.strip():
        return False
    try:
        if path.suffix.lower() == ".pdf":
            PdfiumAttachments().attach(path, source)
            return True
        return carrier.embed_file(path, source)
    except OSError:
        log.warning("Could not keep a copy of the score in %s", path, exc_info=True)
        return False
