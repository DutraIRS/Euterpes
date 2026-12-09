"""Typing lyrics on the staff: a small box under a note, moving note by note as you type.

Space or Tab sings the syllable and moves to the next note; a hyphen does the same and joins
the syllable to the next one; Shift+Tab goes back; Enter sings it and stops; Esc stops.
Each syllable is one edit of the text, so Undo takes it back.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QLineEdit

from euterpes.core.engraving.analysis import LYRIC_SIZE
from euterpes.core.engraving.drawing import LYRIC_TOP
from euterpes.core.lilypond import Document
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.lyric_edits import find_singable_note, set_syllable, singable_notes
from euterpes.core.lilypond.note_edits import EditError, set_text_mark
from euterpes.core.model import Event
from euterpes.i18n import _
from euterpes.ui.score_view import ScoreView


class LyricEntry(QObject):
    """The box lyrics are typed into, and where it goes next."""

    def __init__(
        self,
        view: ScoreView,
        document: Callable[[], Document],
        apply: Callable[[TextEdit], None],
        flash: Callable[[str], None],
        settle: Callable[[], None] = lambda: None,
    ) -> None:
        super().__init__(view)
        self._view = view
        self._document = document
        self._apply = apply
        self._flash = flash
        self._settle = settle
        """Shows the score with what was typed, when the box closes; while it moves note to
        note the score waits for the typing to pause."""
        self._typed = False
        self._box = QLineEdit(view)
        self._box.setObjectName("LyricBox")
        self._box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._box.hide()
        self._box.installEventFilter(self)
        self._note: int | None = None
        view.score_shown.connect(self._follow)

    @property
    def active(self) -> bool:
        """Whether the box is open on a note."""
        return self._note is not None

    def start(self, event_id: int) -> None:
        """Open the box on a note, holding the syllable it already has."""
        _notes, target_id = find_singable_note(self._document(), event_id)
        if target_id is None:
            self._flash(_("Click a note that takes its own syllable"))
            return
        self._view.select([target_id])
        self._open(target_id)
        self._flash(_("Type the syllable; Space for the next note, - to join, Enter to stop"))

    def _open(self, event_id: int) -> None:
        self._note = event_id
        event = next((e for e in self._document().score.events() if e.id == event_id), None)
        if event is None:
            self.stop()
            return
        self._box.setText(self._text_for(event))
        if not self._place(event):
            self.stop()
            return
        self._box.show()
        self._box.setFocus()
        self._box.selectAll()

    def _follow(self) -> None:
        """Keep the open box under its note as the score is laid out again, the text kept."""
        if self._note is None:
            return
        event = next((e for e in self._document().score.events() if e.id == self._note), None)
        if event is None or not self._place(event):
            self._typed = False  # the score just shown has what was typed
            self.stop()

    def _place(self, event: Event) -> bool:
        """Put the box under the note, at its staff. False when the note is not shown."""
        rect = self._view.event_rect(event.id)
        layout = self._view.layout
        if rect is None or layout is None:
            return False
        system = next(
            (s for s in layout.systems if s.start <= event.onset <= s.end),
            layout.systems[0] if layout.systems else None,
        )
        if system is None:
            return False
        z = self._view.zoom
        tops = [self._view.view_point(0, top).y() for top in system.staff_tops]
        # The note's staff: the lowest top line not far below the note itself.
        above = [y for y in tops if y <= rect.center().y() + 3 * z]
        staff = max(above) if above else tops[0]
        width = max(int(6 * z), 60)
        height = max(int(LYRIC_SIZE * z * 1.6), 22)
        self._box.setGeometry(
            int(rect.center().x() - width / 2), int(staff + (LYRIC_TOP - 1.6) * z), width, height
        )
        return True

    def stop(self) -> None:
        """Close the box."""
        self._note = None
        self._box.hide()
        self._view.setFocus()
        if self._typed:
            self._typed = False
            self._settle()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt's name
        """Space, Tab, hyphen, Shift+Tab, Enter and Esc move through the notes."""
        if watched is self._box and event.type() == QEvent.Type.KeyPress:
            assert isinstance(event, QKeyEvent)
            return self._key(event)
        return super().eventFilter(watched, event)

    def _key(self, event: QKeyEvent) -> bool:
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self.stop()
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._sing(hyphen=False, step=0)
        elif key == Qt.Key.Key_Backtab:
            self._sing(hyphen=False, step=-1)
        elif key in (Qt.Key.Key_Space, Qt.Key.Key_Tab):
            self._sing(hyphen=False, step=1)
        elif key == Qt.Key.Key_Minus:
            self._sing(hyphen=True, step=1)
        else:
            return False
        return True

    def _sing(self, hyphen: bool, step: int) -> None:
        """Write the syllable in the box on its note, then go on ``step`` notes (0: stop)."""
        note = self._note
        if note is None:
            return
        notes = singable_notes(self._document(), note)
        index = notes.index(note)
        try:
            self._apply(set_syllable(self._document(), note, self._box.text().strip(), hyphen))
            self._typed = True
        except EditError as error:
            self._flash(_(str(error)))
            self.stop()
            return
        notes = singable_notes(self._document(), notes[0]) or notes  # ids after reading again
        target = index + step
        if step == 0 or not 0 <= target < len(notes):
            self.stop()
            return
        self._view.select([notes[target]])
        self._open(notes[target])

    def _text_for(self, event: Event) -> str:
        """The text the box opens with: the syllable the note already sings."""
        return event.lyrics[0].text if event.lyrics else ""


class ChordEntry(LyricEntry):
    """The box chord names are typed into: a name above the note, Tab to the next one.

    Enter writes the name and stops; Tab writes it and moves to the next note;
    Esc leaves without writing. Every other key just types.
    """

    def start(self, event_id: int) -> None:
        """Open the box on a note, holding the chord name it already has."""
        _notes, target_id = find_singable_note(self._document(), event_id)
        if target_id is None:
            self._flash(_("Click a note that takes its own chord"))
            return
        self._view.select([target_id])
        self._open(target_id)
        self._flash(_("Type the chord, Am7 for example; Tab for the next note, Enter to stop"))

    def _key(self, event: QKeyEvent) -> bool:
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self.stop()
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._write(step=0)
        elif key == Qt.Key.Key_Backtab:
            self._write(step=-1)
        elif key == Qt.Key.Key_Tab:
            self._write(step=1)
        else:
            return False
        return True

    def _write(self, step: int) -> None:
        """Write the chord name above its note, then go on ``step`` notes (0: stop)."""
        note = self._note
        if note is None:
            return
        notes = singable_notes(self._document(), note)
        index = notes.index(note)
        try:
            self._apply(set_text_mark(self._document(), note, self._box.text().strip()))
            self._typed = True
        except EditError as error:
            self._flash(_(str(error)))
            self.stop()
            return
        notes = singable_notes(self._document(), notes[0]) or notes  # ids after reading again
        target = index + step
        if step == 0 or not 0 <= target < len(notes):
            self.stop()
            return
        self._view.select([notes[target]])
        self._open(notes[target])

    def _text_for(self, event: Event) -> str:
        """The text the box opens with: the chord name the note already carries."""
        return next((t.text for t in event.texts if not t.below), "")
