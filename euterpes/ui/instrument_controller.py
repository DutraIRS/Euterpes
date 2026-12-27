"""The staves of the open score and their instruments: the ribbon's menus and the window.

Every change is an edit of the text, so Undo takes it back.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QMenu, QMessageBox, QWidget

from euterpes import APP_NAME
from euterpes.core.importers.writing import write_score
from euterpes.core.instruments import INSTRUMENTS, by_name
from euterpes.core.library import slugify
from euterpes.core.lilypond.editing import (
    TextEdit,
    insert_staff,
    move_staff,
    note_language,
    part_text,
    remove_staff,
    staff_text,
)
from euterpes.core.lilypond.instrument_edits import assign_instrument, rename_staff
from euterpes.core.parts import extract_part
from euterpes.i18n import _
from euterpes.ui.export_checks import ask_save_path
from euterpes.ui.file_controller import Files, score_filter
from euterpes.ui.file_errors import plain_reason
from euterpes.ui.instruments_dialog import staff_label
from euterpes.ui.nav_rail import PRACTICE, WRITE
from euterpes.ui.window_parts import Host, Parts


@dataclass(frozen=True, slots=True)
class StaffScreen:
    """What changing staves asks of the window's screen.

    Attributes:
        page: Gives the page shown.
        show_page: Shows a page of the window.
        show_note: Selects a note of the score, by its event's id.
    """

    page: Callable[[], int]
    show_page: Callable[[int], None]
    show_note: Callable[[int], None]


class StaffActions(QObject):
    """Adds, names, orders, removes and extracts staves, and gives them instruments."""

    def __init__(
        self, window: QWidget, host: Host, parts: Parts, files: Files, screen: StaffScreen
    ) -> None:
        super().__init__(window)
        self._window = window
        self._host = host
        self._editor = parts.editor
        self._dialog = parts.instruments
        self._files = files
        self._screen = screen

    def listen(self) -> None:
        """Do what the Instruments window asks."""
        dialog = self._dialog
        dialog.insert_requested.connect(self.insert_staff)
        dialog.remove_requested.connect(self.remove_staff)
        dialog.rename_requested.connect(self.rename_staff)
        dialog.move_requested.connect(self.move_staff)
        dialog.extract_requested.connect(self.extract_part)
        dialog.assign_requested.connect(self.assign_instrument)
        dialog.event_clicked.connect(self.show_note)

    def show_dialog(self) -> None:
        """Show the Instruments window beside the score: add, check ranges, extract parts."""
        self._dialog.set_score(self._host.document().score)
        self._dialog.show()
        self._dialog.raise_()
        self._dialog.activateWindow()

    def show_note(self, event_id: int) -> None:
        """An out-of-range note was chosen in the Instruments window: select it on the score."""
        if self._screen.page() not in (WRITE, PRACTICE):
            self._screen.show_page(WRITE)
        self._screen.show_note(event_id)

    # The edits ----------------------------------------------------------------------------------

    def _count(self) -> int:
        return len(self._host.document().score.staves)

    def _make(self, edit: TextEdit | None, refusal: str, done: str) -> None:
        """Apply an edit and say what was done, or say why not."""
        if edit is None:
            self._host.flash(refusal)
            return
        self._editor.apply_edit(edit, _("Instruments"))
        self._host.reread()
        self._host.flash(done)

    def insert_staff(self, name: str) -> None:
        """Add a staff for an instrument to the score's text, beside the staves it has."""
        instrument = by_name(name)
        language = note_language(self._editor.toPlainText())
        text = staff_text(instrument, self._host.document().score, language)
        self._screen.show_page(WRITE)
        edit = insert_staff(self._editor.toPlainText(), text)
        self._editor.apply_edit(edit, _("Instruments"))
        self._host.reread()
        # The name as the menu and the score's text show it: instrument names are not translated,
        # and passing one through _() would borrow an unrelated string ("Piano" is the dynamic).
        self._host.flash(_("Added a staff for {name}").format(name=instrument.name))

    def remove_staff(self, staff_number: int) -> None:
        """Take a staff out of the score's text, keeping the last one."""
        edit = remove_staff(self._editor.toPlainText(), staff_number, self._count())
        if edit is not None:
            self._screen.show_page(WRITE)
        self._make(edit, _("The score keeps its last staff."), _("Took the staff out."))

    def rename_staff(self, staff_number: int, name: str) -> None:
        """Name a staff of the score, written over its first line."""
        self._make(
            rename_staff(self._editor.toPlainText(), staff_number, self._count(), name),
            _("That staff could not be found in the text."),
            _("Named the staff {name}.").format(name=name),
        )

    def assign_instrument(self, staff_number: int, name: str) -> None:
        """Make a staff of the score played by an instrument: name, sound, clef, transposition."""
        instrument = by_name(name)
        text = self._editor.toPlainText()
        self._make(
            assign_instrument(text, staff_number, self._count(), instrument),
            _("That staff's instrument cannot be changed safely in this text."),
            _("The staff now plays the {name}.").format(name=instrument.name),
        )

    def move_staff(self, staff_number: int, step: int) -> None:
        """Move a staff one place up or down in the score's text."""
        edit = move_staff(self._editor.toPlainText(), staff_number, step, self._count())
        if edit is None:
            self._host.flash(_("That staff cannot move: it is written in several places."))
            return
        self._editor.apply_edit(edit, _("Instruments"))
        self._host.reread()
        self._dialog.follow_staff(staff_number + step)
        self._host.flash(_("Moved the staff."))

    def extract_part(self, staff_number: int) -> None:
        """Save one staff as a score of its own: the score's text with the other staves cut out.

        When the text's staves cannot be matched with the score's, the part is written afresh
        from the score instead, which keeps the notes but not every mark.
        """
        score = self._host.document().score
        try:
            part = extract_part(score, staff_number)
        except ValueError:
            return
        source = self._editor.toPlainText()
        cut = part_text(source, staff_number, len(score.staves))
        staff = part.staves[0]
        stem = staff.instrument or staff.name or part.title or "part"
        suggestion = str(Path(self._files.folder()) / (slugify(stem) + ".ly"))
        path = ask_save_path(
            self._window, _("Extract this part"), suggestion, score_filter(), ".ly"
        )
        if path is None:
            return
        try:
            path.write_text(cut or write_score(part), encoding="utf-8", newline="")
        except OSError as error:
            QMessageBox.warning(
                self._window,
                APP_NAME,
                _("Could not write {name}: {error}").format(
                    name=path.name, error=plain_reason(error)
                ),
            )
            return
        self._host.flash(_("Saved {name}").format(name=path.name))

    # The ribbon's menus -------------------------------------------------------------------------

    def fill_add_menu(self, menu: QMenu) -> None:
        """The instruments to add a staff for."""
        menu.clear()
        for instrument in INSTRUMENTS:
            action = menu.addAction(instrument.name)
            action.triggered.connect(lambda _c=False, n=instrument.name: self.insert_staff(n))

    def fill_assign_menu(self, menu: QMenu) -> None:
        """The staves, each with the instruments to give it; one staff needs no choosing."""
        menu.clear()
        staves = self._host.document().score.staves
        for staff in staves:
            target = menu if len(staves) == 1 else menu.addMenu(staff_label(staff))
            for instrument in INSTRUMENTS:
                action = target.addAction(instrument.name)
                action.setCheckable(True)
                action.setChecked(staff.instrument == instrument.name)
                action.triggered.connect(self._assigning(staff.number, instrument.name))
        if not staves:
            menu.addAction(_("This score has no staff yet")).setEnabled(False)

    def _assigning(self, staff_number: int, name: str) -> Callable[[], None]:
        """What choosing an instrument for a staff in the menu does."""
        return lambda: self.assign_instrument(staff_number, name)

    def fill_part_menu(self, menu: QMenu) -> None:
        """The staves to save as parts."""
        menu.clear()
        staves = self._host.document().score.staves
        for staff in staves:
            action = menu.addAction(staff_label(staff) + "…")
            action.triggered.connect(lambda _c=False, n=staff.number: self.extract_part(n))
        if not staves:
            menu.addAction(_("This score has no staff yet")).setEnabled(False)
