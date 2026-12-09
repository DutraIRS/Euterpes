"""The Sound part of Options: add your own soundfont, see what is in it, choose what plays."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.dsp.sf2 import SoundFont, SoundfontError
from euterpes.i18n import _, n_
from euterpes.paths import ensure_dir
from euterpes.ui import soundfonts
from euterpes.ui.soundfont_downloads import SoundfontDownloads


class SoundOptions(QGroupBox):
    """Adding, listing, choosing and removing a SoundFont 2 file. Changes apply at once."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(_("Sound"), parent)
        self.file_name = QLabel()
        self.add_button = QPushButton(_("Add a soundfont…"))
        self.copy = QCheckBox(_("Keep a copy in this program's own folder"))
        self.own = QWidget()
        self._own_grid = QGridLayout(self.own)
        self.use_buttons: dict[str, QPushButton] = {}
        """A button per soundfont row, by file path; "" for the built-in sound."""
        self.delete_buttons: dict[str, QPushButton] = {}
        self.playback = QComboBox()
        self.tuner = QComboBox()
        self.presets = QListWidget()
        self.status = QLabel()
        self.folder_button = QPushButton(_("Open the soundfonts folder"))
        self.downloads = SoundfontDownloads()
        self._build()
        self.refresh()

    def _build(self) -> None:
        self.copy.setChecked(settings.get(settings.SOUNDFONT_COPY))
        self.copy.toggled.connect(lambda on: settings.put(settings.SOUNDFONT_COPY, on))
        self.copy.setToolTip(
            _("Otherwise the file stays where it is, and is read from there when it is needed.")
        )
        self.add_button.clicked.connect(self._ask_for_file)
        self.add_button.setToolTip(_("Any SoundFont 2 file you have, from anywhere."))
        self.folder_button.clicked.connect(self._open_folder)
        self.downloads.use_requested.connect(self.use_font)
        self.downloads.deleted.connect(self._deleted)
        self.playback.activated.connect(
            lambda: self._chosen(settings.SOUNDFONT_PLAYBACK, self.playback)
        )
        self.tuner.activated.connect(lambda: self._chosen(settings.SOUNDFONT_TUNER, self.tuner))
        self.presets.setMaximumHeight(110)
        self.presets.setAccessibleName(_("Instruments in the soundfont"))
        self.status.setWordWrap(True)
        self.status.setProperty("role", "caption")
        self.file_name.setWordWrap(True)
        buttons = QHBoxLayout()
        buttons.addWidget(self.add_button)
        buttons.addWidget(self.folder_button)
        buttons.addStretch(1)
        form = QFormLayout()
        form.addRow(_("Sound of the music"), self.playback)
        form.addRow(_("Sound of the tuner's tone"), self.tuner)
        column = QVBoxLayout(self)
        column.addWidget(self.file_name)
        column.addWidget(self.downloads)  # the easy way first, then a file of one's own
        column.addLayout(buttons)
        own_title = QLabel(_("Your soundfonts"))
        own_title.setProperty("role", "subtitle")
        column.addWidget(own_title)
        column.addWidget(self.own)
        column.addWidget(self.copy)
        column.addWidget(self.presets)
        column.addLayout(form)
        column.addWidget(self.status)

    # Actions ----------------------------------------------------------------------------

    def _ask_for_file(self) -> None:
        start = settings.get(settings.LAST_FOLDER)
        name, _filter = QFileDialog.getOpenFileName(
            self, _("Add a soundfont"), start, _("SoundFont 2 files (*.sf2)")
        )
        if name:
            self.add_soundfont(Path(name))

    def add_soundfont(self, path: Path) -> bool:
        """Use a SoundFont 2 file. On failure the choice is left as it was and the reason shown.

        Returns:
            Whether the file was added.
        """
        try:
            font = soundfonts.open_font(path)
            kept = soundfonts.remember_copy(path) if self.copy.isChecked() else path
        except SoundfontError as error:
            self.status.setText(_("Could not use this file: {reason}").format(reason=error))
            return False
        except OSError as error:
            reason = error.strerror or str(error)
            self.status.setText(_("Could not copy this file: {reason}").format(reason=reason))
            return False
        old = settings.get(settings.SOUNDFONT_PATH)
        if old and Path(old) != kept:
            soundfonts.forget(Path(old))
        # Files were copied or forgotten just now: stored at once, not on Apply (see put_now).
        settings.put_now(settings.SOUNDFONT_PATH, str(kept))
        self._remember(kept)
        first = soundfonts.preset_key(soundfonts.first_choice(font))
        settings.put_now(settings.SOUNDFONT_PLAYBACK, first)
        self._keep_tuner_preset(font)
        self._changed()
        return True

    @staticmethod
    def _remember(path: Path) -> None:
        """Keep a file the user added in the list, even while another sound plays."""
        known = settings.get_list(settings.SOUNDFONT_KNOWN)
        if str(path) not in known:
            settings.put_now(settings.SOUNDFONT_KNOWN, [*known, str(path)])

    def use_builtin(self) -> None:
        """Play the built-in sound: the soundfont stays on the disk, unused."""
        for key in (settings.SOUNDFONT_PATH, settings.SOUNDFONT_PLAYBACK, settings.SOUNDFONT_TUNER):
            settings.put_now(key, "")
        self._changed()

    def delete_font(self, path: Path) -> None:
        """Delete one of the program's own copies, or only forget a file kept in place.

        The user's own file is never deleted. The built-in sound takes over if it was playing.
        """
        copy = path in soundfonts.installed_fonts()
        question = (
            _("Delete {name} from the program's folder? Your original file is not touched.")
            if copy
            else _("Remove {name} from this list? The file itself is not touched.")
        )
        answer = QMessageBox.question(
            self, _("Delete the soundfont"), question.format(name=path.name)
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        playing = settings.get(settings.SOUNDFONT_PATH) == str(path)
        if copy:
            soundfonts.forget(path)
        else:
            known = [p for p in settings.get_list(settings.SOUNDFONT_KNOWN) if p != str(path)]
            settings.put_now(settings.SOUNDFONT_KNOWN, known)
        if playing:
            self.use_builtin()
        else:
            self._changed()

    def _chosen(self, key: str, box: QComboBox) -> None:
        settings.put(key, box.currentData())
        self._changed()

    def use_font(self, path: Path) -> None:
        """Play an installed or downloaded soundfont, keeping every other one on the disk."""
        try:
            font = soundfonts.open_font(path)
        except SoundfontError as error:
            self.status.setText(_("Could not use this file: {reason}").format(reason=error))
            return
        # A button: it takes effect at once, as Add and Delete do (see settings.put_now).
        settings.put_now(settings.SOUNDFONT_PATH, str(path))
        self._remember(path)
        first = soundfonts.preset_key(soundfonts.first_choice(font))
        settings.put_now(settings.SOUNDFONT_PLAYBACK, first)
        self._keep_tuner_preset(font)
        self._changed()

    def _deleted(self, path: Path) -> None:
        """A downloaded soundfont was deleted: if it was playing, the built-in sound takes over."""
        if settings.get(settings.SOUNDFONT_PATH) == str(path):
            for key in (
                settings.SOUNDFONT_PATH,
                settings.SOUNDFONT_PLAYBACK,
                settings.SOUNDFONT_TUNER,
            ):
                settings.put_now(key, "")
        self._changed()

    def _open_folder(self) -> None:
        """Show the program's soundfont folder, to see, add or delete files by hand."""
        folder = ensure_dir(soundfonts.copies_dir())
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def _keep_tuner_preset(self, font: SoundFont) -> None:
        """Keep the tuner's preset across a font change: the same one, else the playback one.

        A preset the new file does not have falls back to the playback preset; no file at all
        leaves the pure tone.
        """
        chosen = settings.get(settings.SOUNDFONT_TUNER)
        if chosen and soundfonts.choose_preset(font, chosen) is not None:
            return
        settings.put_now(settings.SOUNDFONT_TUNER, settings.get(settings.SOUNDFONT_PLAYBACK))

    def _changed(self) -> None:
        self.refresh()
        message = soundfonts.notify()
        if message:
            self.status.setText(_("Could not use this file: {reason}").format(reason=message))

    # Showing ----------------------------------------------------------------------------

    def refresh(self) -> None:
        """Show what the preferences name: the file, its presets and the choices."""
        path = settings.get(settings.SOUNDFONT_PATH)
        font, problem = self._read(path)
        self._fill_installed(path)
        self.downloads.refresh(path)
        self.file_name.setText(
            path
            or _(
                "No soundfont: the built-in synthesizer plays. You can add a soundfont of your own."
            )
        )
        for box, key, plain in (
            (self.playback, settings.SOUNDFONT_PLAYBACK, _("Built-in synthesizer")),
            (self.tuner, settings.SOUNDFONT_TUNER, _("Plain tuning tone")),
        ):
            self._fill(box, font, plain, settings.get(key))
        self.presets.clear()
        self.presets.setVisible(font is not None)  # an empty list says nothing
        if font is not None:
            presets, instruments = len(font.presets), len(font.instruments)
            self.status.setText(
                _("{presets}, {instruments}.").format(
                    presets=n_("{count} preset", "{count} presets", presets).format(count=presets),
                    instruments=n_("{count} instrument", "{count} instruments", instruments).format(
                        count=instruments
                    ),
                )
            )
            for preset in soundfonts.in_order(font):
                self.presets.addItem(
                    _("{name} (bank {bank}, program {program})").format(
                        name=preset.name, bank=preset.bank, program=preset.program
                    )
                )
        else:
            self.status.setText(
                _("Could not use this file: {reason}").format(reason=problem) if problem else ""
            )

    @staticmethod
    def _read(path: str) -> tuple[SoundFont | None, str]:
        if not path:
            return None, ""
        try:
            return soundfonts.open_font(Path(path)), ""
        except SoundfontError as error:
            return None, str(error)

    def _fill_installed(self, current_path: str) -> None:
        """Show one row per soundfont, the one in use marked and its name in bold.

        The rows are the built-in sound, the program's copies and a file kept elsewhere that is
        playing.
        """
        while self._own_grid.count():
            item = self._own_grid.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        self.use_buttons.clear()
        self.delete_buttons.clear()
        self._own_row("", _("Built-in synthesizer"), not current_path, deletable=False)
        copies = soundfonts.installed_fonts()
        known = [str(p) for p in copies] + settings.get_list(settings.SOUNDFONT_KNOWN)
        if current_path:
            known.append(current_path)
        for text in dict.fromkeys(known):  # each file once, in order
            path = Path(text)
            if not path.is_file() and text != current_path:
                continue  # a file since deleted by hand is no longer listed
            megabytes = path.stat().st_size / 1_000_000 if path.is_file() else 0.0
            label = _("{name} ({megabytes:.0f} MB)").format(name=path.name, megabytes=megabytes)
            self._own_row(text, label, text == current_path, deletable=True)

    def _own_row(self, key: str, label: str, playing: bool, deletable: bool) -> None:
        row = self._own_grid.rowCount()
        name = QLabel(f"<b>{label}</b>" if playing else label)
        self._own_grid.addWidget(name, row, 0)
        use = QPushButton(_("In use") if playing else _("Use"))
        use.setEnabled(not playing)
        if key:
            use.clicked.connect(lambda _checked=False, p=key: self.use_font(Path(p)))
        else:
            use.clicked.connect(self.use_builtin)
        self._own_grid.addWidget(use, row, 1)
        self.use_buttons[key] = use
        if deletable:
            copy = Path(key) in soundfonts.installed_fonts()
            delete = QPushButton(_("Delete") if copy else _("Remove from list"))
            delete.clicked.connect(lambda _checked=False, p=key: self.delete_font(Path(p)))
            self._own_grid.addWidget(delete, row, 2)
            self.delete_buttons[key] = delete
        self._own_grid.setColumnStretch(0, 1)

    @staticmethod
    def _fill(box: QComboBox, font: SoundFont | None, plain: str, current: str) -> None:
        box.blockSignals(True)
        box.clear()
        box.addItem(plain, "")
        presets = (
            sorted(
                soundfonts.in_order(font),
                key=lambda preset: (preset.name.casefold(), preset.bank, preset.program),
            )
            if font
            else ()
        )
        for preset in presets:
            box.addItem(preset.name, soundfonts.preset_key(preset))
        box.setCurrentIndex(max(box.findData(current), 0))
        box.setEnabled(font is not None)
        box.blockSignals(False)
