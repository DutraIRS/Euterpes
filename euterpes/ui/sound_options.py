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
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.dsp.sf2 import SoundFont, SoundfontError
from euterpes.i18n import _
from euterpes.paths import ensure_dir
from euterpes.ui import soundfonts
from euterpes.ui.soundfont_downloads import SoundfontDownloads


class SoundOptions(QGroupBox):
    """Adding, listing, choosing and removing a SoundFont 2 file. Changes apply at once."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(_("Sound"), parent)
        self.file_name = QLabel()
        self.add_button = QPushButton(_("Add a soundfont…"))
        self.remove_button = QPushButton(_("Remove"))
        self.copy = QCheckBox(_("Keep a copy in this program's own folder"))
        self.installed = QComboBox()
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
        self.remove_button.clicked.connect(self.remove)
        self.folder_button.clicked.connect(self._open_folder)
        self.downloads.use_requested.connect(self.use_font)
        self.downloads.deleted.connect(self._deleted)
        self.installed.activated.connect(self._switch_font)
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
        buttons.addWidget(self.remove_button)
        buttons.addWidget(self.folder_button)
        buttons.addStretch(1)
        form = QFormLayout()
        form.addRow(_("Installed soundfonts"), self.installed)
        form.addRow(_("Sound of the music"), self.playback)
        form.addRow(_("Sound of the tuner's tone"), self.tuner)
        column = QVBoxLayout(self)
        column.addWidget(self.file_name)
        column.addWidget(self.downloads)  # the easy way first, then a file of one's own
        column.addLayout(buttons)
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
        settings.put(settings.SOUNDFONT_PATH, str(kept))
        first = soundfonts.preset_key(soundfonts.first_choice(font))
        settings.put(settings.SOUNDFONT_PLAYBACK, first)
        self._keep_tuner_preset(font)
        self._changed()
        return True

    def remove(self) -> None:
        """Stop using the soundfont, and delete it if it is the program's own copy."""
        old = settings.get(settings.SOUNDFONT_PATH)
        for key in (settings.SOUNDFONT_PATH, settings.SOUNDFONT_PLAYBACK, settings.SOUNDFONT_TUNER):
            settings.put(key, "")
        if old:
            soundfonts.forget(Path(old))
        self._changed()

    def _chosen(self, key: str, box: QComboBox) -> None:
        settings.put(key, box.currentData())
        self._changed()

    def _switch_font(self) -> None:
        """Switch to a different installed soundfont without re-adding it."""
        path = self.installed.currentData()
        if path:
            self.use_font(Path(path))

    def use_font(self, path: Path) -> None:
        """Play an installed or downloaded soundfont, keeping every other one on the disk."""
        try:
            font = soundfonts.open_font(path)
        except SoundfontError as error:
            self.status.setText(_("Could not use this file: {reason}").format(reason=error))
            return
        settings.put(settings.SOUNDFONT_PATH, str(path))
        first = soundfonts.preset_key(soundfonts.first_choice(font))
        settings.put(settings.SOUNDFONT_PLAYBACK, first)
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
                settings.put(key, "")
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
        settings.put(settings.SOUNDFONT_TUNER, settings.get(settings.SOUNDFONT_PLAYBACK))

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
            path or _("No soundfont: the built-in sound is used. You can add one of your own.")
        )
        self.remove_button.setEnabled(bool(path))
        for box, key, plain in (
            (self.playback, settings.SOUNDFONT_PLAYBACK, _("Built-in sound")),
            (self.tuner, settings.SOUNDFONT_TUNER, _("Pure tone")),
        ):
            self._fill(box, font, plain, settings.get(key))
        self.presets.clear()
        self.presets.setVisible(font is not None)  # an empty list says nothing
        if font is not None:
            self.status.setText(
                _("{presets} presets, {instruments} instruments.").format(
                    presets=len(font.presets), instruments=len(font.instruments)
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
        """List every soundfont copied into the program's folder, with the chosen one selected."""
        self.installed.blockSignals(True)
        self.installed.clear()
        self.installed.addItem(_("None (built-in sound)"), "")
        for font_path in soundfonts.installed_fonts():
            megabytes = font_path.stat().st_size / 1_000_000
            label = _("{name} ({megabytes:.0f} MB)").format(
                name=font_path.name, megabytes=megabytes
            )
            self.installed.addItem(label, str(font_path))
        if current_path:
            index = self.installed.findData(current_path)
            if index >= 0:
                self.installed.setCurrentIndex(index)
        self.installed.blockSignals(False)

    @staticmethod
    def _fill(box: QComboBox, font: SoundFont | None, plain: str, current: str) -> None:
        box.blockSignals(True)
        box.clear()
        box.addItem(plain, "")
        for preset in soundfonts.in_order(font) if font else ():
            box.addItem(preset.name, soundfonts.preset_key(preset))
        box.setCurrentIndex(max(box.findData(current), 0))
        box.setEnabled(font is not None)
        box.blockSignals(False)
