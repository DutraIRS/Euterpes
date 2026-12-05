"""The Transpose dialog: move the music by an interval, or into another key.

Easy transposition for the selected notes or the whole score. By interval, a choice of
direction and interval; to a key, a list of keys of the same mode as the music's own, taking
the nearest way (up or down) to it.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from euterpes.core.lilypond.names import spell
from euterpes.core.lilypond.note_edits import key_interval
from euterpes.core.lilypond.words import tonic_of
from euterpes.core.pitch import Interval, Key
from euterpes.i18n import N_, _
from euterpes.ui import names

INTERVALS = (
    (N_("Minor second"), 1, 1),
    (N_("Major second"), 1, 2),
    (N_("Minor third"), 2, 3),
    (N_("Major third"), 2, 4),
    (N_("Perfect fourth"), 3, 5),
    (N_("Augmented fourth"), 3, 6),
    (N_("Perfect fifth"), 4, 7),
    (N_("Minor sixth"), 5, 8),
    (N_("Major sixth"), 5, 9),
    (N_("Minor seventh"), 6, 10),
    (N_("Major seventh"), 6, 11),
    (N_("Octave"), 7, 12),
)
"""The intervals offered: name, diatonic steps and semitones."""


def key_name(key: Key) -> str:
    """A key's name for a list: ``G major``, ``E♭ minor``.

    The tonic's sign is the symbol, which reads the same in every language, and goes with the
    letter, so German letters can call B♭ B.
    """
    tonic = tonic_of(key)
    letter = "CDEFGAB"[tonic.step]
    sign = {-2: "𝄫", -1: "♭", 0: "", 1: "♯", 2: "𝄪"}[tonic.alter]
    mode = _("minor") if key.mode == "minor" else _("major")
    return f"{names.display(letter + sign)} {mode}"


class TransposeDialog(QDialog):
    """Asks how to transpose, and of what."""

    def __init__(self, current: Key, has_selection: bool, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Transpose"))
        self._current = current
        self._by_interval = QRadioButton(_("By an interval"))
        self._to_key = QRadioButton(_("To a key"))
        self._direction = QComboBox()
        self._direction.addItem(_("Up"), 1)
        self._direction.addItem(_("Down"), -1)
        self._interval = QComboBox()
        for name, steps, semitones in INTERVALS:
            self._interval.addItem(_(name), (steps, semitones))
        self._interval.setCurrentIndex(1)
        self._key = QComboBox()
        minor = current.mode in ("minor", "aeolian")
        for fifths in range(-7, 8):
            key = Key(fifths, "minor" if minor else "major")
            self._key.addItem(key_name(key), key)
        self._key.setCurrentIndex(
            next(i for i in range(self._key.count()) if self._key.itemData(i) == current)
            if any(self._key.itemData(i) == current for i in range(self._key.count()))
            else 7
        )
        self._selection = QRadioButton(_("The selected notes"))
        self._whole = QRadioButton(_("The whole score"))
        self._selection.setEnabled(has_selection)
        (self._selection if has_selection else self._whole).setChecked(True)
        self._by_interval.setChecked(True)
        self._build()

    def _build(self) -> None:
        how = QButtonGroup(self)
        how.addButton(self._by_interval)
        how.addButton(self._to_key)
        scope = QButtonGroup(self)
        scope.addButton(self._selection)
        scope.addButton(self._whole)
        form = QFormLayout()
        form.addRow(self._by_interval)
        form.addRow(_("Direction"), self._direction)
        form.addRow(_("Interval"), self._interval)
        form.addRow(self._to_key)
        form.addRow(_("Key"), self._key)
        form.addRow(self._selection)
        form.addRow(self._whole)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        column = QVBoxLayout(self)
        column.addLayout(form)
        column.addWidget(buttons)

    def interval(self) -> Interval:
        """The interval chosen, or the one that takes the music's key to the key chosen."""
        if self._to_key.isChecked():
            return key_interval(self._current, self._key.currentData())
        steps, semitones = self._interval.currentData()
        sign = self._direction.currentData()
        return Interval(sign * steps, sign * semitones)

    def whole_score(self) -> bool:
        """Whether the whole score is to be transposed, rather than the selected notes."""
        return self._whole.isChecked()


def spelled_tonic(key: Key) -> str:
    """The tonic of a key in LilyPond's Dutch names, for tests and messages."""
    tonic = tonic_of(key)
    return spell(tonic.step, tonic.alter)
