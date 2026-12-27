"""The menu a right-click on the score opens while no tool is in hand (ADR 9 §3)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction

from PySide6.QtCore import QObject, QPoint, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QMenu

from euterpes.core.lilypond import Document
from euterpes.core.model import EventKind
from euterpes.i18n import _
from euterpes.ui.score_view import ScoreView
from euterpes.ui.staff_editor import ScoreState, StaffEditor


@dataclass(frozen=True, slots=True)
class Doings:
    """What the menu can do that is not an edit of the notes.

    Attributes:
        play_from: Play from a written position.
        loop_from: Repeat from the bar a written position is in.
        loop_to: Repeat up to the bar a written position is in.
        transpose: Ask how to transpose the selected notes.
        practice: Open the Practice page; None when it is the one shown.
    """

    play_from: Callable[[Fraction], None]
    loop_from: Callable[[Fraction], None]
    loop_to: Callable[[Fraction], None]
    transpose: Callable[[], None]
    practice: Callable[[], Callable[[], None] | None]


class ScoreMenu(QObject):
    """Offers what can be done with the note, or at the place, a menu was asked for."""

    def __init__(
        self,
        view: ScoreView,
        staff: StaffEditor,
        document: Callable[[], Document],
        doings: Doings,
    ) -> None:
        super().__init__(view)
        self._view = view
        self._staff = staff
        self._document = document
        self._doings = doings
        view.menu_requested.connect(self.open)

    def open(self, at: QPoint, event_id: int, position: Fraction) -> None:
        """Open the menu at a point of the screen.

        Args:
            at: Where.
            event_id: The note or rest it is about, which gets selected; -1 for none.
            position: The written position nearest the point, for a menu about no note.
        """
        if self._staff.locked:
            return  # a practice run goes on: nothing else is to play or change
        events = self._document().score.events()
        start = next((event.onset for event in events if event.id == event_id), position)
        menu = QMenu(self._view)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        doings = self._doings
        menu.addAction(_("Play from here"), lambda: doings.play_from(start))
        menu.addAction(_("Loop from here"), lambda: doings.loop_from(start))
        menu.addAction(_("Loop to here"), lambda: doings.loop_to(start))
        if event_id >= 0:
            self._staff.point_at(event_id)
        if self._staff.state is ScoreState.READ:
            practice = doings.practice()
            if practice is not None:
                menu.addSeparator()
                menu.addAction(_("Practice this piece"), practice)
        elif event_id >= 0:
            menu.addSeparator()
            self._note_items(menu)
        menu.popup(at)

    def _note_items(self, menu: QMenu) -> None:
        """What Edit can do with the selected notes; rests alone can only be repeated."""
        chosen = set(self._staff.chosen)
        events = self._document().score.events()
        notes = any(event.id in chosen and event.kind is EventKind.NOTE for event in events)
        command = self._staff.command
        for text, keys, do, offered in (
            (_("&Transpose…"), "Ctrl+Shift+T", self._doings.transpose, notes),
            (_("&Lyrics"), "Ctrl+L", lambda: command("lyrics"), notes),
            (_("Make a rest"), "Del", lambda: command("rest"), notes),
            (_("Duplicate"), "Ctrl+D", lambda: command("duplicate"), True),
        ):
            shown = QKeySequence(keys).toString(QKeySequence.SequenceFormat.NativeText)
            # The keys after a tab are only shown: they belong to the window's own menus.
            menu.addAction(f"{text}\t{shown}", do).setEnabled(offered)
