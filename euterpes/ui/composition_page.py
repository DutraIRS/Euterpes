"""The composition page: add an instrument's staff, check its written range, extract a part.

Inserting a staff and extracting a part are both text edits: a snippet to add to the editor, or
a new file written from one staff, never a silent change to the score model. Range checking
only reads the score; clicking a result selects its note, exactly as clicking it on the staff
would.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from euterpes.core.importers.writing import CLEF_NAMES
from euterpes.core.instruments import INSTRUMENTS, by_name, out_of_range_notes
from euterpes.core.model import Score
from euterpes.i18n import _

EVENT_ROLE = Qt.ItemDataRole.UserRole

STAFF_SNIPPET = """\\new Staff \\with {{
  instrumentName = "{name}"
}} {{
  \\clef {clef}
  R1
}}
"""
"""A new staff for an instrument: its usual clef, and one bar of rest to replace."""


class CompositionPage(QWidget):
    """Add an instrument's staff, check a staff's written range, extract a part."""

    insert_requested = Signal(str)
    """A LilyPond snippet for a new instrument staff, to insert into the editor."""

    extract_requested = Signal(int)
    """A staff number to save as a score of its own."""

    event_clicked = Signal(int)
    """The id of an out-of-range event, to select on the score."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self._score: Score | None = None
        self._add_instrument = QComboBox()
        self._add_instrument.addItems([instrument.name for instrument in INSTRUMENTS])
        self._add_button = QPushButton(_("Insert staff"))
        self._add_button.clicked.connect(self._insert_clicked)
        self._staff = QComboBox()
        self._check_instrument = QComboBox()
        self._check_instrument.addItems([instrument.name for instrument in INSTRUMENTS])
        self._check_button = QPushButton(_("Check range"))
        self._check_button.clicked.connect(self._check_clicked)
        self._extract_button = QPushButton(_("Extract this part…"))
        self._extract_button.clicked.connect(self._extract_clicked)
        self._results = QListWidget()
        self._results.itemActivated.connect(self._result_activated)
        self._status = QLabel()
        self._status.setWordWrap(True)
        self._build()
        self._update_enabled()

    def _build(self) -> None:
        column = QVBoxLayout(self)
        title = QLabel(_("Composition"))
        title.setProperty("role", "title")
        column.addWidget(title)
        add_row = QHBoxLayout()
        add_row.addWidget(QLabel(_("Add a staff for")))
        add_row.addWidget(self._add_instrument, 1)
        add_row.addWidget(self._add_button)
        column.addLayout(add_row)
        staff_row = QHBoxLayout()
        staff_row.addWidget(QLabel(_("Staff")))
        staff_row.addWidget(self._staff, 1)
        staff_row.addWidget(QLabel(_("is")))
        staff_row.addWidget(self._check_instrument, 1)
        staff_row.addWidget(self._check_button)
        staff_row.addWidget(self._extract_button)
        column.addLayout(staff_row)
        column.addWidget(self._results, 1)
        column.addWidget(self._status)

    def set_score(self, score: Score | None) -> None:
        """Offer the staves of this score to check or extract."""
        self._score = score
        self._staff.clear()
        if score is not None:
            for staff in score.staves:
                label = staff.name or _("Staff {number}").format(number=staff.number + 1)
                self._staff.addItem(label, staff.number)
        self._results.clear()
        self._status.clear()
        self._update_enabled()

    def _update_enabled(self) -> None:
        has_staves = self._staff.count() > 0
        widgets = (self._staff, self._check_instrument, self._check_button, self._extract_button)
        for widget in widgets:
            widget.setEnabled(has_staves)

    def _insert_clicked(self) -> None:
        instrument = by_name(self._add_instrument.currentText())
        snippet = STAFF_SNIPPET.format(name=instrument.name, clef=CLEF_NAMES[instrument.clef])
        self.insert_requested.emit(snippet)

    def _chosen_staff_number(self) -> int | None:
        if self._staff.currentIndex() < 0:
            return None
        return int(self._staff.currentData())

    def _check_clicked(self) -> None:
        self._results.clear()
        number = self._chosen_staff_number()
        if self._score is None or number is None:
            return
        staves = (candidate for candidate in self._score.staves if candidate.number == number)
        staff = next(staves, None)
        if staff is None:
            return
        instrument = by_name(self._check_instrument.currentText())
        found = out_of_range_notes(staff, instrument)
        if not found:
            self._status.setText(
                _("Every note fits {instrument}'s range.").format(instrument=instrument.name)
            )
            return
        self._status.setText(
            _("{count} notes fall outside {instrument}'s range.").format(
                count=len(found), instrument=instrument.name
            )
        )
        for event, note in found:
            item = QListWidgetItem(f"{note.pitch.name()} — {instrument.name}")
            item.setData(EVENT_ROLE, event.id)
            self._results.addItem(item)

    def _result_activated(self, item: QListWidgetItem) -> None:
        self.event_clicked.emit(int(item.data(EVENT_ROLE)))

    def _extract_clicked(self) -> None:
        number = self._chosen_staff_number()
        if number is not None:
            self.extract_requested.emit(number)
