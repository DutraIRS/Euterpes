"""Editing on the staff: what the mouse, the keys and the palette do to the score.

Every change is worked out by :mod:`euterpes.core.lilypond.note_edits` as an edit of the text,
made in the editor as one step that Undo takes back, and the score is read again; the edited
note stays selected, so the next key or symbol applies to it. A change that cannot be made on
the staff says why in the bottom bar.
"""

from __future__ import annotations

from collections.abc import Callable
from fractions import Fraction

from PySide6.QtCore import QObject, QTimer, Signal

from euterpes.core.duration import Duration
from euterpes.core.engraving import Place
from euterpes.core.engraving.notation import pitch_at
from euterpes.core.lilypond import Document
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import (
    EditError,
    add_to_chord,
    fill_rest,
    insert_after,
    insert_command,
    move,
    set_alteration,
    set_duration,
    set_dynamic,
    to_rest,
    toggle_dot,
    toggle_mark,
)
from euterpes.core.model import Event, EventKind, Staff
from euterpes.core.pitch import STEP_NAMES, Pitch
from euterpes.i18n import _
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.palette import Palette
from euterpes.ui.score_view import ScoreView

PREVIEW_MS = 280
"""How long a note sounds when it is dragged or written, in milliseconds."""

_STEPS = {"up": 1, "down": -1, "octave up": 7, "octave down": -7}
_ALTERS = {"sharp": 1, "flat": -1}


class StaffEditor(QObject):
    """Turns what is done on the staff into edits of the text."""

    edited = Signal()
    """An edit was made."""

    def __init__(
        self,
        view: ScoreView,
        palette: Palette,
        editor: LilyPondEditor,
        document: Callable[[], Document],
        reread: Callable[[], None],
        flash: Callable[[str], None],
        sound: Callable[[int, int], None] | None = None,
    ) -> None:
        super().__init__(view)
        self._view = view
        self._palette = palette
        self._editor = editor
        self._document = document
        self._reread = reread
        self._flash = flash
        self._sound = sound
        self.selected: tuple[int, int] | None = None
        """The selected event and which of its notes (-1 for a rest), or None."""
        view.note_pressed.connect(self._pressed)
        view.drag_moved.connect(self._dragging)
        view.note_dragged.connect(lambda event, note, steps: self._edit(move, event, note, steps))
        view.place_clicked.connect(self._place_clicked)
        view.symbol_dropped.connect(self._dropped)
        view.command.connect(self.command)
        palette.chosen.connect(self.command)

    # Selection ---------------------------------------------------------------------------

    def _pressed(self, event_id: int, note: int) -> None:
        self.selected = (event_id, note)
        found = self._event(event_id)
        if found is not None and found.notes and note >= 0:
            self._play(found.notes[note].pitch)

    def _event(self, event_id: int) -> Event | None:
        return next((e for e in self._document().score.events() if e.id == event_id), None)

    def _staff_of(self, event: Event) -> Staff:
        score = self._document().score
        return next(s for s in score.staves for v in s.voices if event in v.events)

    def _neighbour(self, step: int) -> None:
        """Select the event before or after the selected one in its voice."""
        event = self._event(self.selected[0]) if self.selected else None
        if event is None:
            return
        voice = next(v for v in self._staff_of(event).voices if event in v.events)
        events = [e for e in voice.events if e.span is not None]
        index = events.index(event) + step
        if 0 <= index < len(events):
            chosen = events[index]
            self.selected = (chosen.id, 0 if chosen.notes else -1)
            self._view.select([chosen.id])
            if chosen.span is not None:
                self._editor.select_span(chosen.span.start, chosen.span.end)

    # Commands ----------------------------------------------------------------------------

    def command(self, command: str) -> None:
        """Do an editing command: from a key, a palette click or a drop on the selection."""
        word, _space, argument = command.partition(" ")
        if command in ("previous", "next"):
            self._neighbour(-1 if command == "previous" else 1)
        elif word == "value":
            self._value(int(argument))
        elif word == "add":
            self._add_letter(argument)
        elif self.selected is None:
            self._flash(_("Click a note first, then choose what to do with it"))
        else:
            self._on_selection(command, *self.selected)

    def _on_selection(self, command: str, event_id: int, note: int) -> None:
        word, _space, argument = command.partition(" ")
        index = max(note, 0)
        if command in _STEPS:
            self._edit(move, event_id, index, _STEPS[command])
        elif command in _ALTERS or command == "natural":
            self._alter(event_id, index, command)
        elif command == "rest":
            self._edit(to_rest, event_id)
        elif command == "dot":
            self._edit(toggle_dot, event_id)
        elif command == "tie":
            self._edit(toggle_mark, event_id, "tie")
        elif word == "mark":
            self._edit(toggle_mark, event_id, argument)
        elif word == "dynamic":
            self._edit(set_dynamic, event_id, argument)
        elif word in ("clef", "time"):
            self._edit(insert_command, event_id, f"\\{word} {argument}")

    def _alter(self, event_id: int, note: int, command: str) -> None:
        event = self._event(event_id)
        if event is None or not event.notes:
            return
        current = event.notes[min(note, len(event.notes) - 1)].pitch.alter
        alter = 0 if command == "natural" else max(min(current + _ALTERS[command], 2), -2)
        self._edit(set_alteration, event_id, note, alter)

    def _value(self, log2: int) -> None:
        """Choose a note value: it changes the selected note, and new notes get it."""
        self._palette.set_value(log2)
        if self.selected is not None:
            self._edit(set_duration, self.selected[0], Duration(log2))

    def _add_letter(self, letter: str) -> None:
        """Write the note named by a letter after the selection, nearest to the note before."""
        event = self._event(self.selected[0]) if self.selected else None
        if event is None:
            self._flash(_("Click a note first; new notes are written after it"))
            return
        key = self._staff_of(event).key_at(event.onset)
        step = "cdefgab".index(letter)
        near = event.notes[0].pitch if event.notes else Pitch(step, 0, 4)
        diatonic = min(
            (near.octave + shift) * 7 + step
            for shift in (-1, 0, 1)
            if abs((near.octave + shift) * 7 + step - near.diatonic) <= 3
        )
        pitch = Pitch.from_diatonic(diatonic, key.alteration(step))
        duration = (
            Duration(self._palette.value) if self._palette.value is not None else event.duration
        )
        if event.kind is not EventKind.NOTE:
            self._edit(fill_rest, event.id, pitch, duration)
        else:
            self._edit(insert_after, event.id, pitch, duration)
        self._play(pitch)

    # The mouse and the palette -------------------------------------------------------------

    def _dragging(self, event_id: int, note: int, steps: int) -> None:
        """Let the dragged note be heard and named, a step at a time."""
        event = self._event(event_id)
        if event is None or note >= len(event.notes):
            return
        current = event.notes[note].pitch
        diatonic = current.diatonic + steps
        if steps % 7 == 0:
            pitch = Pitch(current.step, current.alter, current.octave + steps // 7)
        else:
            key = self._staff_of(event).key_at(event.onset)
            pitch = Pitch.from_diatonic(diatonic, key.alteration(diatonic % 7))
        self._flash(shown(pitch))
        self._play(pitch)

    def _place_clicked(self, place: Place) -> None:
        """With a note value chosen, a click on the staff writes a note there."""
        value = self._palette.value
        if value is None:
            self.selected = None
            self._view.select([])
            return
        self._write_at(place, Duration(value))

    def _dropped(self, command: str, event_id: int, note: int, place: Place | None) -> None:
        """A symbol dropped on a note acts on it; a note value dropped on the staff writes one."""
        word, _space, argument = command.partition(" ")
        if word == "value" and place is not None and (event_id < 0 or note < 0):
            self._write_at(place, Duration(int(argument)))
            return
        if event_id < 0:
            self._flash(_("Drop it on a note"))
            return
        self.selected = (event_id, note)
        self.command(command)

    def _write_at(self, place: Place, duration: Duration) -> None:
        """A note at a place on the staff: into a rest there, onto a note there, or at the end."""
        score = self._document().score
        if place.staff >= len(score.staves):
            return
        staff = score.staves[place.staff]
        pitch = pitch_at(place.step, staff.clef_at(place.position), staff.key_at(place.position))
        voice = next((v for v in staff.voices if v.events), None)
        if voice is None:
            self._flash(_("Write the first note of a staff in the text"))
            return
        here = _event_at(voice.events, place.position)
        if here is not None and here.kind is EventKind.NOTE:
            self._edit(add_to_chord, here.id, pitch)
        elif here is not None:
            self._edit(fill_rest, here.id, pitch, duration)
        else:
            last = [e for e in voice.events if e.span is not None][-1]
            self._edit(insert_after, last.id, pitch, duration)
        self._play(pitch)

    # Making the edit ------------------------------------------------------------------------

    def _edit(self, make: Callable[..., TextEdit], *arguments: object) -> None:
        try:
            edit = make(self._document(), *arguments)
        except EditError as error:
            self._flash(_(str(error)))
            return
        self._editor.apply_edit(edit)
        self._reread()
        if edit.focus is not None:
            event = self._document().event_at(edit.focus)
            if event is not None:
                note = self.selected[1] if self.selected and self.selected[1] >= 0 else 0
                self.selected = (event.id, note if event.notes else -1)
                self._view.select([event.id])
        self.edited.emit()

    def _play(self, pitch: Pitch) -> None:
        if self._sound is None:
            return
        midi = pitch.midi
        self._sound(midi, 90)
        QTimer.singleShot(PREVIEW_MS, lambda: self._sound(midi, 0) if self._sound else None)


def shown(pitch: Pitch) -> str:
    """A pitch's name as people read it: ``F♯5``, ``B♭4``."""
    signs = {-2: "♭♭", -1: "♭", 0: "", 1: "♯", 2: "♯♯"}
    return f"{STEP_NAMES[pitch.step]}{signs[pitch.alter]}{pitch.octave}"


def _event_at(events: tuple[Event, ...], position: Fraction) -> Event | None:
    """The event sounding at a position, or None past the end."""
    return next(
        (e for e in events if e.span is not None and e.onset <= position < e.end),
        None,
    )
