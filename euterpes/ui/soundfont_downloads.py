"""The free soundfonts Options offers: download one, use it, delete it.

The three are the installer's (``SOUNDFONT_DOWNLOADS``), downloaded only when the user presses
Download, from their pinned addresses, and kept only when their SHA-256 is right. They land in
the program's soundfont folder beside any copy the user added, so they show among the installed
soundfonts too. Any other ``.sf2`` the user has stays welcome through *Add a soundfont…*.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import PLAYFUL_SOUNDFONT_DOWNLOADS, SOUNDFONT_DOWNLOADS
from euterpes.adapters.downloads import DownloadCancelledError, download
from euterpes.i18n import N_, _
from euterpes.paths import ensure_dir
from euterpes.ui import soundfonts
from euterpes.ui.background import run_in_background

KINDS = {
    "light": N_("Light: {name}"),
    "standard": N_("Standard: {name}"),
    "best": N_("Best: {name}"),
}
"""The installer's three choices, named before the soundfont's own name as Options says them.
(The installer names them in English alone; the playful ones keep the names the guide gives.)"""


@dataclass(frozen=True, slots=True)
class Offer:
    """One soundfont on offer, as ``SOUNDFONT_DOWNLOADS`` lists it."""

    key: str
    name: str
    megabytes: int
    licence: str
    file_name: str
    url: str
    sha256: str

    @property
    def path(self) -> Path:
        """Where it is kept once downloaded."""
        return soundfonts.copies_dir() / self.file_name

    @property
    def label(self) -> str:
        """Its name as shown: the choice translated (Light, Standard…), the soundfont's own not."""
        kind = KINDS.get(self.key)
        _english, colon, own = self.name.partition(": ")
        return _(kind).format(name=own) if kind and colon else self.name


OFFERS = tuple(Offer(*entry) for entry in (*SOUNDFONT_DOWNLOADS, *PLAYFUL_SOUNDFONT_DOWNLOADS))
FIRST_PLAYFUL = len(SOUNDFONT_DOWNLOADS)
"""The place in ``OFFERS`` where the playful ones, for fun, begin."""


class _Progress(QObject):
    """Carries the download's progress from the worker thread to the window."""

    moved = Signal(int, int)


class SoundfontDownloads(QGroupBox):
    """A row for each free soundfont: Download (or Use, or In use) and Delete."""

    use_requested = Signal(Path)
    """A downloaded soundfont should be played from now on."""
    deleted = Signal(Path)
    """A downloaded soundfont was deleted from the disk."""
    ended = Signal()
    """A download is over, whether it was kept, failed or was cancelled."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(_("Free soundfonts to download"), parent)
        self._current = ""
        self._busy: Offer | None = None
        self._cancel = False
        self._progress = _Progress()
        self._progress.moved.connect(self._moved)
        self.action_buttons: dict[str, QPushButton] = {}
        self.delete_buttons: dict[str, QPushButton] = {}
        self.bar = QProgressBar()
        self.cancel_button = QPushButton(_("Cancel"))
        self.status = QLabel()
        self._build()

    def _build(self) -> None:
        intro = QLabel(
            _(
                "Free General MIDI soundfonts, for a fuller sound than the built-in one. They "
                "are downloaded only when you ask, and checked before they are kept."
            )
        )
        intro.setWordWrap(True)
        intro.setProperty("role", "caption")
        grid = QGridLayout()
        row = -1
        for number, offer in enumerate(OFFERS):
            row += 1
            if number == FIRST_PLAYFUL:  # a line apart for the ones that are only for fun
                fun = QLabel(f"<b>{_('Just for fun')}</b>")
                why = QLabel(_("Playful sounds, not made for every piece"))
                why.setProperty("role", "caption")
                grid.addWidget(fun, row, 0)
                grid.addWidget(why, row, 1, 1, 3)
                row += 1
            name = QLabel(f"<b>{offer.label}</b>")
            detail = QLabel(
                _("about {megabytes} MB · {licence}").format(
                    megabytes=offer.megabytes, licence=offer.licence
                )
            )
            detail.setProperty("role", "caption")
            action = QPushButton()
            action.clicked.connect(lambda _checked=False, o=offer: self._act(o))
            delete = QPushButton(_("Delete"))
            delete.clicked.connect(lambda _checked=False, o=offer: self.delete(o))
            self.action_buttons[offer.key], self.delete_buttons[offer.key] = action, delete
            grid.addWidget(name, row, 0)
            grid.addWidget(detail, row, 1)
            grid.addWidget(action, row, 2)
            grid.addWidget(delete, row, 3)
        grid.setColumnStretch(1, 1)
        self.cancel_button.clicked.connect(self.cancel)
        working = QHBoxLayout()
        working.addWidget(self.bar, 1)
        working.addWidget(self.cancel_button)
        self.status.setWordWrap(True)
        self.status.setProperty("role", "caption")
        column = QVBoxLayout(self)
        column.addWidget(intro)
        column.addLayout(grid)
        column.addLayout(working)
        column.addWidget(self.status)
        self.refresh("")

    def refresh(self, current: str) -> None:
        """Show which are downloaded and which one plays (``current`` is the chosen file)."""
        self._current = current
        for offer in OFFERS:
            action = self.action_buttons[offer.key]
            here = offer.path.is_file()
            playing = here and current and Path(current) == offer.path
            if self._busy is offer:
                action.setText(_("Downloading…"))
            elif playing:
                action.setText(_("In use"))
            else:
                action.setText(_("Use") if here else _("Download"))
            action.setEnabled(self._busy is None and not playing)
            self.delete_buttons[offer.key].setEnabled(here and self._busy is None)
        self.bar.setVisible(self._busy is not None)
        self.cancel_button.setVisible(self._busy is not None)

    def _act(self, offer: Offer) -> None:
        if offer.path.is_file():
            self.use_requested.emit(offer.path)
        else:
            self.start(offer)

    # Downloading --------------------------------------------------------------------------

    @property
    def busy(self) -> bool:
        """Whether a download is under way."""
        return self._busy is not None

    def start(self, offer: Offer) -> None:
        """Download a soundfont on a worker thread; it is used as soon as it is kept."""
        if self._busy is not None:
            return
        self._busy, self._cancel = offer, False
        self.bar.setRange(0, 0)  # busy until the size is known
        self.status.setText(_("Downloading {name}…").format(name=offer.label))
        target = ensure_dir(soundfonts.copies_dir()) / offer.file_name

        def work() -> Path:
            return download(
                offer.url,
                target,
                offer.sha256,
                progress=self._progress.moved.emit,
                cancelled=lambda: self._cancel,
            )

        run_in_background(work, self._finished)
        self.refresh(self._current)

    def cancel(self) -> None:
        """Stop the download under way; nothing of it is kept."""
        self._cancel = True

    def _moved(self, received: int, total: int) -> None:
        if total > 0:
            self.bar.setRange(0, 1000)
            self.bar.setValue(round(received / total * 1000))
        megabytes = received / 1_000_000
        self.bar.setFormat(_("{megabytes:.0f} MB").format(megabytes=megabytes))

    def _finished(self, result: object) -> None:
        offer, self._busy = self._busy, None
        if isinstance(result, DownloadCancelledError):
            self.status.setText(_("Download cancelled."))
        elif isinstance(result, Exception):
            self.status.setText(_("Could not download it: {reason}").format(reason=result))
        elif offer is not None:
            self.status.setText(
                _("{name} is ready, and plays from now on.").format(name=offer.label)
            )
            self.use_requested.emit(offer.path)
        self.refresh(self._current)
        self.ended.emit()

    # Deleting -----------------------------------------------------------------------------

    def delete(self, offer: Offer) -> None:
        """Delete a downloaded soundfont from the disk, once the user agrees."""
        if not offer.path.is_file() or not self.confirm_delete(offer):
            return
        try:
            offer.path.unlink()
        except OSError as error:
            self.status.setText(_("Could not delete it: {reason}").format(reason=error))
            return
        self.status.setText(_("{name} was deleted.").format(name=offer.label))
        self.deleted.emit(offer.path)
        self.refresh(self._current)

    def confirm_delete(self, offer: Offer) -> bool:
        """Ask before deleting: a big soundfont takes a while to download again."""
        answer = QMessageBox.question(
            self,
            _("Delete the soundfont"),
            _(
                "Delete {name} ({megabytes} MB) from this computer? It can be downloaded again."
            ).format(name=offer.label, megabytes=offer.megabytes),
        )
        return answer == QMessageBox.StandardButton.Yes


__all__ = ["OFFERS", "Offer", "SoundfontDownloads"]
