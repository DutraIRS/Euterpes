"""The Instruments window: the score's staves, added, named, ordered, checked and taken out.

It opens from the Instruments tab, beside the score and without blocking it, so a note found
out of range is selected on the score in view.

Every change of the staves is a text edit: a staff added to the score's text, one taken out,
one moved past its neighbour, one named, or a new file cut from the score's text with every
other staff taken out, never a silent change to the score model. Range checking only reads the
score; clicking a result selects its note, exactly as clicking it on the staff would.
"""

from __future__ import annotations

from fractions import Fraction

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from euterpes.core.instruments import INSTRUMENTS, Instrument, by_name, out_of_range_notes
from euterpes.core.model import Score, Staff
from euterpes.i18n import _
from euterpes.ui import names

EVENT_ROLE = Qt.ItemDataRole.UserRole


def staff_label(staff: Staff) -> str:
    """How a staff is named on the page: its instrument, its name, or its number."""
    return staff.instrument or staff.name or _("Staff {number}").format(number=staff.number + 1)


def guess_instrument(staff: Staff) -> Instrument | None:
    """The instrument a staff's name or instrument name speaks of, such as "Violin I", or None."""
    words = f"{staff.instrument} {staff.name}".lower()
    return next(
        (
            instrument
            for instrument in sorted(INSTRUMENTS, key=lambda each: -len(each.name))
            if instrument.name.lower() in words or instrument.name.split()[0].lower() in words
        ),
        None,
    )


class InstrumentsDialog(QDialog):
    """The score's staves, a staff to add for an instrument, a range check and a part to save."""

    insert_requested = Signal(str)
    """The name of an instrument to add a staff for."""

    remove_requested = Signal(int)
    """A staff number to take out of the score."""

    rename_requested = Signal(int, str)
    """A staff number to name, and the name to give it."""

    move_requested = Signal(int, int)
    """A staff number to move, and the step: -1 up, 1 down."""

    extract_requested = Signal(int)
    """A staff number to save as a score of its own."""

    assign_requested = Signal(int, str)
    """A staff number to make an instrument play, and the instrument's name."""

    event_clicked = Signal(int)
    """The id of an out-of-range event, to select on the score."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Instruments"))
        self.setModal(False)
        self.resize(560, 480)
        self._score: Score | None = None
        sorted_instruments = sorted(INSTRUMENTS, key=lambda inst: inst.name.casefold())
        self._add_instrument = QComboBox()
        self._add_instrument.addItems([instrument.name for instrument in sorted_instruments])
        self._add_button = QPushButton(_("Add staff"))
        self._add_button.clicked.connect(self._insert_clicked)
        self._staff = QComboBox()
        self._staff.currentIndexChanged.connect(self._staff_chosen)
        self._check_instrument = QComboBox()
        self._check_instrument.addItems([instrument.name for instrument in sorted_instruments])
        self._check_instrument.currentIndexChanged.connect(self._check_clicked)
        self._check_button = QPushButton(_("Check range"))
        self._check_button.clicked.connect(self._check_clicked)
        self._assign_button = QPushButton(_("Make it this one"))
        self._assign_button.setToolTip(
            _("Write this instrument's name and transposition on the staff")
        )
        self._assign_button.clicked.connect(self._assign_clicked)
        self._extract_button = QPushButton(_("Extract this part…"))
        self._extract_button.clicked.connect(self._extract_clicked)
        self._up_button = QPushButton(_("Move up"))
        self._up_button.setToolTip(_("Move this staff above the one over it"))
        self._up_button.clicked.connect(lambda: self._move_clicked(-1))
        self._down_button = QPushButton(_("Move down"))
        self._down_button.setToolTip(_("Move this staff below the one under it"))
        self._down_button.clicked.connect(lambda: self._move_clicked(1))
        self._rename_button = QPushButton(_("Rename…"))
        self._rename_button.setToolTip(_("Name this staff, as over its first line"))
        self._rename_button.clicked.connect(self._rename_clicked)
        self._remove_button = QPushButton(_("Remove"))
        self._remove_button.setToolTip(_("Take this staff out of the score"))
        self._remove_button.clicked.connect(self._remove_clicked)
        self._results = QListWidget()
        self._results.itemActivated.connect(self._result_activated)
        self._results.itemClicked.connect(self._result_activated)
        self._status = QLabel()
        self._status.setWordWrap(True)
        self._build()
        self._update_enabled()

    def _build(self) -> None:
        column = QVBoxLayout(self)
        column.setContentsMargins(16, 12, 16, 12)
        column.setSpacing(12)
        intro = QLabel(
            _(
                "Add instruments to the score; name, order and take out its staves; see whether "
                "each staff fits what its instrument can play; and save one staff as a part of "
                "its own. Every change is made in the text, so Undo takes it back."
            )
        )
        intro.setWordWrap(True)
        intro.setProperty("role", "secondary")
        column.addWidget(intro)

        add = QGroupBox(_("Add an instrument"))
        add_row = QHBoxLayout(add)
        add_row.addWidget(self._add_instrument)
        add_row.addWidget(self._add_button)
        add_row.addStretch(1)
        column.addWidget(add)

        staves = QGroupBox(_("A staff of the score"))
        grid = QGridLayout(staves)
        grid.addWidget(QLabel(_("Staff")), 0, 0)
        grid.addWidget(self._staff, 0, 1)
        grid.addWidget(self._extract_button, 0, 2)
        order = QHBoxLayout()
        buttons = (self._up_button, self._down_button, self._rename_button, self._remove_button)
        for button in buttons:
            order.addWidget(button)
        order.addStretch(1)
        grid.addLayout(order, 1, 1, 1, 3)
        grid.addWidget(QLabel(_("Played by")), 2, 0)
        grid.addWidget(self._check_instrument, 2, 1)
        grid.addWidget(self._check_button, 2, 2)
        grid.addWidget(self._assign_button, 2, 3)
        grid.addWidget(self._status, 3, 0, 1, 4)
        grid.addWidget(self._results, 4, 0, 1, 4)
        grid.setColumnStretch(3, 1)
        for combo in (self._add_instrument, self._staff, self._check_instrument):
            combo.setMinimumWidth(260)
        grid.setRowStretch(4, 1)
        column.addWidget(staves, 1)

    def set_score(self, score: Score | None) -> None:
        """Offer the staves of this score to check or extract, keeping the chosen one."""
        chosen = self._staff.currentData()
        self._score = score
        self._staff.blockSignals(True)
        self._staff.clear()
        if score is not None:
            for staff in score.staves:
                self._staff.addItem(staff_label(staff), staff.number)
        index = self._staff.findData(chosen) if chosen is not None else -1
        self._staff.setCurrentIndex(max(index, 0) if self._staff.count() else -1)
        self._staff.blockSignals(False)
        self._results.clear()
        self._status.clear()
        self._update_enabled()
        if self._staff.count():
            self._staff_chosen()

    def follow_staff(self, number: int) -> None:
        """Choose a staff by its new number, after it moved up or down."""
        index = self._staff.findData(number)
        if index >= 0:
            self._staff.setCurrentIndex(index)

    def _update_enabled(self) -> None:
        has_staves = self._staff.count() > 0
        widgets = (
            self._staff,
            self._check_instrument,
            self._check_button,
            self._assign_button,
            self._extract_button,
            self._rename_button,
        )
        for widget in widgets:
            widget.setEnabled(has_staves)
        index = self._staff.currentIndex()
        self._up_button.setEnabled(index > 0)
        self._down_button.setEnabled(0 <= index < self._staff.count() - 1)
        self._remove_button.setEnabled(self._staff.count() > 1)
        if not has_staves:
            self._status.setText(_("This score has no staff yet. Add an instrument above."))

    def _insert_clicked(self) -> None:
        self.insert_requested.emit(by_name(self._add_instrument.currentText()).name)

    def _assign_clicked(self) -> None:
        number = self._chosen_staff_number()
        if number is not None:
            self.assign_requested.emit(number, self._check_instrument.currentText())

    def _chosen_staff(self) -> Staff | None:
        number = self._chosen_staff_number()
        if self._score is None or number is None:
            return None
        return next((each for each in self._score.staves if each.number == number), None)

    def _chosen_staff_number(self) -> int | None:
        if self._staff.currentIndex() < 0:
            return None
        return int(self._staff.currentData())

    def _staff_chosen(self) -> None:
        """A staff was chosen: guess its instrument from its name, and check its range."""
        self._update_enabled()
        staff = self._chosen_staff()
        guessed = guess_instrument(staff) if staff is not None else None
        if guessed is not None and guessed.name != self._check_instrument.currentText():
            self._check_instrument.setCurrentText(guessed.name)  # checks the range
        else:
            self._check_clicked()

    def _check_clicked(self) -> None:
        self._results.clear()
        staff = self._chosen_staff()
        if staff is None:
            return
        instrument = by_name(self._check_instrument.currentText())
        found = out_of_range_notes(staff, instrument)
        if not found:
            self._status.setText(
                _("Every note fits {instrument}'s range.").format(instrument=instrument.name)
            )
            return
        message = (
            _("One note falls outside {instrument}'s range. Click it to see it.")
            if len(found) == 1
            else _("{count} notes fall outside {instrument}'s range. Click one to see it.")
        )
        self._status.setText(message.format(count=len(found), instrument=instrument.name))
        for event, note in sorted(found, key=lambda pair: (pair[0].onset, pair[1].pitch.midi)):
            bar = self._bar_of(event.onset)
            text = _("{pitch} in bar {bar}").format(pitch=names.display(note.pitch.name()), bar=bar)
            item = QListWidgetItem(text)
            item.setData(EVENT_ROLE, event.id)
            self._results.addItem(item)

    def _bar_of(self, onset: Fraction) -> int:
        """The number of the bar, from 1, that a position falls in."""
        bars = self._score.bars if self._score is not None else ()
        found = (number for number, bar in enumerate(bars, 1) if bar.start <= onset < bar.end)
        return next(found, len(bars))

    def _result_activated(self, item: QListWidgetItem) -> None:
        self.event_clicked.emit(int(item.data(EVENT_ROLE)))

    def _extract_clicked(self) -> None:
        number = self._chosen_staff_number()
        if number is not None:
            self.extract_requested.emit(number)

    def _move_clicked(self, step: int) -> None:
        number = self._chosen_staff_number()
        if number is not None:
            self.move_requested.emit(number, step)

    def _remove_clicked(self) -> None:
        number = self._chosen_staff_number()
        if number is not None:
            self.remove_requested.emit(number)

    def _rename_clicked(self) -> None:
        staff = self._chosen_staff()
        if staff is None:
            return
        name, ok = QInputDialog.getText(
            self,
            _("Name this staff"),
            _('The name written over its first line, such as "Violin I":'),
            text=staff.instrument or staff.name,
        )
        if ok and name.strip():
            self.rename_requested.emit(staff.number, name.strip())
