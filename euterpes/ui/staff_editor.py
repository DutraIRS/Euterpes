"""Editing on the staff: what the mouse, the keys and the palette do to the score.

Every change is worked out by :mod:`euterpes.core.lilypond.note_edits` as an edit of the text,
made in the editor as one step that Undo takes back, and the score is read again; the edited
note stays selected, so the next key or symbol applies to it. A change that cannot be made on
the staff says why in the bottom bar.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from enum import Enum
from fractions import Fraction

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QApplication

from euterpes.core.duration import Duration
from euterpes.core.engraving import Place
from euterpes.core.engraving.notation import pitch_at
from euterpes.core.lilypond import Document
from euterpes.core.lilypond.commands import altered as _altered
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import (
    Clip,
    EditError,
    add_to_chord,
    clips_text,
    copy_events,
    delete_bars,
    delete_many,
    duplicate_bars,
    fill_rest,
    insert_after,
    insert_command,
    make_repeat,
    move,
    move_in_time,
    move_many,
    move_to_staff,
    paste_after,
    rehearsal_markup,
    rest_of,
    set_duration,
    set_dynamic,
    set_pedal,
    set_tempo,
    set_text_mark,
    span_hairpin,
    to_rest,
    toggle_dot,
    toggle_hairpin,
    toggle_mark,
    toggle_reminder,
)
from euterpes.core.lilypond.note_edits import transpose as transpose_notes
from euterpes.core.model import Event, EventKind, Staff, Voice
from euterpes.core.pitch import STEP_NAMES, Interval, Pitch
from euterpes.core.selection import ScoreState
from euterpes.i18n import _
from euterpes.ui import names
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.palette import Palette
from euterpes.ui.score_view import ScoreView

PREVIEW_MS = 280
"""How long a note sounds when it is dragged or written, in milliseconds."""

_STEPS = {"up": 1, "down": -1, "octave up": 7, "octave down": -7}
_ALTERS = {"sharp": 1, "flat": -1}
_DOUBLES = {"double sharp": 2, "double flat": -2}
_REMINDERS = {"reminder": "!", "courtesy": "?"}
_PER_NOTE: dict[str, Callable[..., TextEdit]] = {
    "mark": toggle_mark,
    "hairpin": toggle_hairpin,
    "dynamic": set_dynamic,
    "pedal": set_pedal,
    "text": set_text_mark,
}


class MouseMode(Enum):
    """What a click on the bare staff does."""

    SELECT = "select"
    """Click selects notes or moves the cursor; a note value must be explicitly applied."""
    WRITE = "write"
    """With a note value chosen, a click on the staff writes a note there."""


class StaffEditor(QObject):
    """Turns what is done on the staff into edits of the text."""

    edited = Signal()
    """An edit was made."""

    lyrics_requested = Signal(int)
    """Start typing lyrics on an event, by id."""

    armed_changed = Signal(object)
    """The armed command changed (command string or None)."""

    state_changed = Signal(object)
    """The Read/Edit state changed (a ScoreState): the pencil toggle follows it."""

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
        self.mode: MouseMode = MouseMode.WRITE
        """Whether a click on the bare staff writes a note (with a value chosen) or selects."""
        self.selected: tuple[int, int] | None = None
        """The primary selected event and which of its notes (-1 for a rest), or None."""
        self.chosen: list[int] = []
        """Every selected event, in the order chosen; the primary is the last."""
        self.clips: list[Clip] = []
        """What Copy last kept, to paste."""
        self.armed: str | None = None
        """A palette symbol chosen with nothing selected: the next note clicked gets it."""
        self.locked = False
        """While practicing, the staff selects but does not change the score."""
        self.state: ScoreState = ScoreState.READ
        """Read or Edit (ADR 9 §1): in Read no gesture changes the score; 'E' toggles."""
        self.seek: Callable[[Fraction], None] = lambda _position: None
        """Move playback to a written position: a click on the bare staff puts the cursor there."""
        view.note_pressed.connect(self._pressed)
        view.note_toggled.connect(self._toggled)
        view.rectangle_selected.connect(self._rectangle)
        view.drag_moved.connect(self._dragging)
        view.note_dragged.connect(self._dragged)
        view.staff_dragged.connect(self._staff_dragged)
        view.note_shifted.connect(self._shifted)
        view.place_clicked.connect(self._place_clicked)
        view.symbol_dropped.connect(self._dropped)
        view.command.connect(self.command)
        view.writes_on_rests = self._writes
        palette.chosen.connect(self.command)
        palette.mode_chosen.connect(self._mode_chosen)

    def _writes(self) -> bool:
        """Whether a click on the staff writes: Edit state, Write mode, a note value chosen."""
        return (
            self.state is ScoreState.EDIT
            and self.mode is MouseMode.WRITE
            and self._palette.value is not None
            and not self.locked
        )

    def _mode_chosen(self, mode: str) -> None:
        """Switch between Select and Write mouse modes."""
        self.mode = MouseMode.WRITE if mode == "write" else MouseMode.SELECT

    # Selection ---------------------------------------------------------------------------

    def _pressed(self, event_id: int, note: int) -> None:
        if event_id in self.chosen and len(self.chosen) > 1 and self.armed is None:
            self.selected = (event_id, max(note, 0))  # a drag of the selection may start here
            return
        self._choose([event_id])
        self.selected = (event_id, note)
        found = self._event(event_id)
        if found is not None and found.notes and note >= 0:
            self._play(found.notes[note].pitch)
        if self.armed is not None:
            command, self.armed = self.armed, None
            self._palette.set_armed(None)
            self.armed_changed.emit(None)
            self.command(command)

    def _choose(self, ids: list[int]) -> None:
        """Make these events the selection, and show it."""
        self.chosen = list(dict.fromkeys(ids))
        if not self.chosen:
            self.selected = None
        elif self.selected is None or self.selected[0] != self.chosen[-1]:
            found = self._event(self.chosen[-1])
            self.selected = (self.chosen[-1], 0 if found is not None and found.notes else -1)
        self._view.select(self.chosen)

    def _toggled(self, event_id: int) -> None:
        """Shift or Ctrl and a click: add an event to the selection, or take it out."""
        if event_id in self.chosen:
            self._choose([i for i in self.chosen if i != event_id])
        else:
            self._choose([*self.chosen, event_id])

    def _rectangle(self, ids: list, extend: bool) -> None:
        """A rectangle (or Select all) chose these events, in the order they are played."""
        order = {e.id: (e.onset, e.id) for e in self._document().score.events()}
        found = sorted((i for i in ids if i in order), key=lambda i: order[i])
        self._choose([*self.chosen, *found] if extend else found)
        if found:
            self._flash(_("{count} selected").format(count=len(self.chosen)))

    def _dragged(self, event_id: int, note: int, steps: int) -> None:
        """A note let go after a drag: the whole selection moves if it was part of it."""
        if event_id in self.chosen and len(self.chosen) > 1:
            self._edit(move_many, list(self.chosen), steps, keep=True)
        else:
            self._edit(move, event_id, note, steps)

    # Bars (A6) -----------------------------------------------------------------------------

    def chosen_bars(self) -> tuple[int, int] | None:
        """The first and last bar (indices) the selected notes are in, or None."""
        score = self._document().score
        onsets = [e.onset for e in score.events() if e.id in set(self.chosen)]
        found = [i for i, bar in enumerate(score.bars) for o in onsets if bar.start <= o < bar.end]
        return (min(found), max(found)) if found else None

    def select_bars(self) -> None:
        """Select every note and rest of the bars the selection is in, on every staff."""
        bars = self.chosen_bars()
        if bars is None:
            self._flash(_("Select a note in each bar first"))
            return
        score = self._document().score
        begin, finish = score.bars[bars[0]].start, score.bars[bars[1]].end
        self._choose([e.id for e in score.events() if begin <= e.onset < finish])

    def duplicate_bars(self) -> None:
        """Write the bars of the selection again after themselves, on every staff."""
        bars = self.chosen_bars()
        if bars is None:
            self._flash(_("Select a note in each bar first"))
            return
        self._edit(duplicate_bars, *bars)

    def delete_bars(self) -> None:
        """Take the bars of the selection out of the score, on every staff."""
        bars = self.chosen_bars()
        if bars is None:
            self._flash(_("Select a note in each bar first"))
            return
        self._edit(delete_bars, *bars)
        self._choose([])

    def _shifted(self, event_id: int, position: Fraction) -> None:
        """A note dragged sideways: onto the note or rest of its voice at that beat (A19)."""
        score = self._document().score
        home = next(
            (
                (staff_index, voice_index)
                for staff_index, staff in enumerate(score.staves)
                for voice_index, voice in enumerate(staff.voices)
                if any(e.id == event_id for e in voice.events)
            ),
            None,
        )
        if home is None:
            return
        events = score.staves[home[0]].voices[home[1]].events
        target = next(
            (e for e in events if not e.grace and e.onset <= position < e.onset + e.length), None
        )
        if target is None:
            self._flash(_("Drop the note on a note or rest of its own voice to move it in time"))
            return
        if target.id == event_id:
            return  # let go where it began
        self._edit(move_in_time, event_id, target.id)
        after = self._document().score
        if home[0] < len(after.staves) and home[1] < len(after.staves[home[0]].voices):
            landed = [
                e.id
                for e in after.staves[home[0]].voices[home[1]].events
                if e.onset == target.onset and e.notes
            ]
            if landed:
                self._choose(landed[:1])  # the moved note stays selected, where it went

    def _staff_dragged(self, event_id: int, staff: int, steps: int) -> None:
        """A note dragged onto its other staff: it moves there, at the pitch it was dragged to."""
        self._edit(move_to_staff, event_id, staff, steps)

    def _event(self, event_id: int) -> Event | None:
        return next((e for e in self._document().score.events() if e.id == event_id), None)

    def _staff_of(self, event: Event) -> Staff:
        score = self._document().score
        return next(s for s in score.staves for v in s.voices if event in v.events)

    def _neighbour(self, step: int) -> None:
        """Select the event before or after the selected one on its staff, in time.

        The next event of the same voice when it has one at the next moment; otherwise the
        nearest event of the staff in that direction, so the selection walks through music
        whose voices start and stop, and never leaves its staff.
        """
        event = self._event(self.selected[0]) if self.selected else None
        if event is None:
            return
        staff = self._staff_of(event)
        home = next(number for number, v in enumerate(staff.voices) if event in v.events)
        written = [
            (number, e)
            for number, voice in enumerate(staff.voices)
            for e in voice.events
            if e.span is not None
        ]
        if step > 0:
            later = [(e.onset, number != home, number, e.id) for number, e in written]
            ahead = [key for key in later if key[0] > event.onset]
            found = min(ahead, default=None)
        else:
            earlier = [(e.onset, number == home, -number, e.id) for number, e in written]
            behind = [key for key in earlier if key[0] < event.onset]
            found = max(behind, default=None)
        if found is None:
            return
        chosen = next(e for _number, e in written if e.id == found[3])
        self.selected = (chosen.id, 0 if chosen.notes else -1)
        self.chosen = [chosen.id]
        self._view.select([chosen.id])
        if chosen.span is not None:
            self._editor.select_span(chosen.span.start, chosen.span.end)

    # Commands ----------------------------------------------------------------------------

    def command(self, command: str) -> None:
        """Do an editing command: from a key, a palette click or a drop on the selection."""
        if self.state is ScoreState.READ and command not in _READ_SAFE:
            self._flash(_("Press E to change the score"))
            return
        word, _space, argument = command.partition(" ")
        if command == "toggle edit":
            self.toggle_edit_state()
        elif command == "cancel":
            self._disarm()
            self._choose([])
        elif command in ("previous", "next"):
            self._neighbour(-1 if command == "previous" else 1)
        elif word == "value":
            self._value(int(argument))
        elif word == "add":
            self._add_letter(argument)
        elif command == "select all":
            self._view.select_all()
        elif command in ("copy", "cut", "paste", "duplicate"):
            self._clipboard(command)
        elif self.selected is None:
            self._without_selection(command)
        else:
            self._on_selection(command, *self.selected)

    def _without_selection(self, command: str) -> None:
        """A command with nothing selected: let an armed symbol go, arm one, or say what to do."""
        if command == self.armed:
            self._disarm()
        elif _armable(command):
            self.armed = command
            self._palette.set_armed(command)
            self.armed_changed.emit(command)
            self._flash(_("Now click the note it goes on (Esc to cancel)"))
        else:
            self._flash(_("Click a note first, then choose what to do with it"))

    def toggle_edit_state(self) -> None:
        """Switch between Read and Edit, with 'E' (ED1, ADR 9 §1); say which is now on."""
        self.state = ScoreState.READ if self.state is ScoreState.EDIT else ScoreState.EDIT
        self.state_changed.emit(self.state)
        self._flash(
            _("Read: a click sets where Play starts; E edits")
            if self.state is ScoreState.READ
            else _("Edit: a click selects; E returns to Read")
        )

    def _disarm(self) -> None:
        if self.armed is not None:
            self.armed = None
            self._palette.set_armed(None)
            self.armed_changed.emit(None)

    def _on_selection(self, command: str, event_id: int, note: int) -> None:
        """Apply a command to the selection: all of it, or the one note clicked."""
        word, _space, argument = command.partition(" ")
        many = len(self.chosen) > 1
        if command in _STEPS:
            self._step(_STEPS[command], event_id, note)
        elif command == "rest" and many:
            self._edit(delete_many, list(self.chosen), keep=True)
        elif command == "rest":
            self._edit(to_rest, event_id)
        elif word == "rest":
            self._apply(rest_of, Duration(int(argument)))
        elif command in ("repeat", "endings"):
            self._edit(make_repeat, list(self.chosen), command == "endings", keep=True)
        elif word in ("clef", "key", "time"):
            self._edit(insert_command, event_id, f"\\{word} {argument}")
        elif command == "rehearsal":
            self._edit(set_text_mark, event_id, rehearsal_markup(self._document().score))
        elif word == "tempo":
            self._edit(set_tempo, event_id, *_tempo_of(argument))
        elif command == "lyrics":
            self.lyrics_requested.emit(event_id)
        else:
            self._marking(command, word, argument)

    def _step(self, steps: int, event_id: int, note: int) -> None:
        """Move the whole selection, or the one note clicked, by staff steps."""
        if len(self.chosen) > 1:
            self._edit(move_many, list(self.chosen), steps, keep=True)
        else:
            self._edit(move, event_id, max(note, 0), steps)

    def _marking(self, command: str, word: str, argument: str) -> None:
        """Accidentals, dots, ties, articulations and dynamics, for every selected note."""
        if command in _ALTERS or command in _DOUBLES or command == "natural":
            self._apply(_altered, command)
        elif command in _REMINDERS:
            self._apply(toggle_reminder, _REMINDERS[command])
        elif command == "dot":
            self._apply(toggle_dot)
        elif command == "tie":
            self._apply(toggle_mark, "tie")
        elif word == "hairpin" and len(self.chosen) > 1:
            self._edit(span_hairpin, list(self.chosen), argument, keep=True)
        elif word in _PER_NOTE:
            self._apply(_PER_NOTE[word], argument)

    def _apply(self, make: Callable[..., TextEdit], *arguments: object) -> None:
        """Make the same change to every selected note: one step for Undo."""
        if self._refused():
            return
        keys = self._keys(self.chosen)
        with self._editor.grouped():
            for key in sorted(keys, reverse=True):  # later notes first, so earlier ones stay put
                ids = self._ids_of([key])
                if not ids:
                    continue
                try:
                    edit = make(self._document(), ids[0], *arguments)
                except EditError as error:
                    self._flash(_(str(error)))
                    continue
                self._editor.apply_edit(edit)
                self._reread()
        self._choose(self._ids_of(keys))
        self.edited.emit()

    def _value(self, log2: int) -> None:
        """Choose a note value: it changes the selected notes, and new notes get it."""
        self._palette.set_value(log2)
        if self.selected is not None:
            self._apply(set_duration, Duration(log2))

    # Copy, cut, paste, duplicate, transpose ----------------------------------------------

    def _clipboard(self, command: str) -> None:
        if command == "paste":
            self._paste(self.selected[0] if self.selected else None)
            return
        try:
            self.clips = copy_events(self._document(), self.chosen)
        except EditError as error:
            self._flash(_(str(error)))
            return
        QApplication.clipboard().setText(clips_text(self.clips))
        if command == "cut":
            self._edit(delete_many, list(self.chosen), keep=True)
        elif command == "duplicate":
            order = {e.id: e.onset for e in self._document().score.events()}
            self._paste(max(self.chosen, key=lambda i: order[i]))
        else:
            self._flash(_("Copied {count}").format(count=len(self.clips)))

    def _paste(self, event_id: int | None) -> None:
        if event_id is None:
            self._flash(_("Click a note first: pasted notes go after it"))
        else:
            self._edit(paste_after, event_id, self.clips)

    def transpose(self, interval: Interval, whole: bool) -> None:
        """Transpose the selection, or every note of the score, by an interval."""
        if not whole and not self.chosen:
            self._flash(_("Select some notes first, or transpose the whole score"))
            return
        self._edit(transpose_notes, interval, None if whole else list(self.chosen), keep=True)

    # Keeping the selection across an edit ---------------------------------------------------

    def _keys(self, ids: Iterable[int]) -> list[tuple[int, int, int]]:
        """Where events are, as (staff, voice, place in the voice): stable across an edit."""
        wanted = set(ids)
        return [
            (staff.number, number, index)
            for staff in self._document().score.staves
            for number, voice in enumerate(staff.voices)
            for index, event in enumerate(voice.events)
            if event.id in wanted
        ]

    def _ids_of(self, keys: Iterable[tuple[int, int, int]]) -> list[int]:
        found = []
        for number, voice, index in keys:
            staff = next((s for s in self._document().score.staves if s.number == number), None)
            if staff is not None and voice < len(staff.voices):
                events = staff.voices[voice].events
                if index < len(events):
                    found.append(events[index].id)
        return found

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
        """Apply an armed symbol there; in Write mode with a value, write a note; else move."""
        if self.armed is not None:
            here = self._sounding_at(place)
            if here is None:
                self._flash(_("Click a note: there is no music there"))
                return
            self._pressed(here.id, 0 if here.notes else -1)
            return
        value = self._palette.value
        if value is None or self.mode is MouseMode.SELECT:
            self.selected = None
            self._view.select([])
            if self.state is ScoreState.READ:
                # Read: a click sets where Play starts. Edit: the cursor never moves (ADR 9 §1).
                self._view.set_cursor(place.position)
                self.seek(place.position)  # or the next tick puts the cursor back where playback is
            return
        self._write_at(place, Duration(value))

    def _sounding_at(self, place: Place) -> Event | None:
        """The event of the clicked staff that sounds at the place, the nearest voice first."""
        score = self._document().score
        if place.staff >= len(score.staves):
            return None
        staff = score.staves[place.staff]
        found = [e for v in staff.voices if (e := _event_at(v.events, place.position))]
        return found[0] if found else None

    def _dropped(self, command: str, event_id: int, note: int, place: Place | None) -> None:
        """A symbol dropped on a note acts on it; a note value dropped on the staff writes one."""
        word, _space, argument = command.partition(" ")
        if word == "value" and place is not None and (event_id < 0 or note < 0):
            self._write_at(place, Duration(int(argument)))
            return
        if event_id < 0:
            self._flash(_("Drop it on a note"))
            return
        if event_id not in self.chosen:
            self._choose([event_id])
        self.selected = (event_id, max(note, 0))
        self.command(command)

    def _write_at(self, place: Place, duration: Duration) -> None:
        """A note at a place on the staff: into a rest there, onto a note there, or at the end."""
        score = self._document().score
        if place.staff >= len(score.staves):
            return
        staff = score.staves[place.staff]
        pitch = pitch_at(place.step, staff.clef_at(place.position), staff.key_at(place.position))
        voices = [v for v in staff.voices if any(e.span is not None for e in v.events)]
        if not voices:
            self._flash(_("Write the first note of a staff in the text"))
            return
        here = _target(voices, place.position, pitch, place.step)
        if here is not None and here.kind is EventKind.NOTE:
            self._edit(add_to_chord, here.id, pitch)
        elif here is not None:
            self._edit(fill_rest, here.id, pitch, duration)
            if duration.length > here.length:
                self._flash(_("Only the rest's own length fits there"))
        else:
            # Past the end: after the last note of the voice that goes furthest.
            ends = [[e for e in v.events if e.span is not None][-1] for v in voices]
            last = max(ends, key=lambda e: e.end)
            self._edit(insert_after, last.id, pitch, duration)
        self._play(pitch)

    # Making the edit ------------------------------------------------------------------------

    def _refused(self) -> bool:
        """Whether edits are refused now, saying why: Read state, or a practice run going on."""
        if self.state is ScoreState.READ:
            self._flash(_("Press E to change the score"))
            return True
        if self.locked:
            self._flash(_("Stop practicing to change the score"))
        return self.locked

    def _edit(self, make: Callable[..., TextEdit], *arguments: object, keep: bool = False) -> None:
        """Make one edit; with ``keep`` the selected notes stay selected afterwards."""
        if self._refused():
            return
        keys = self._keys(self.chosen) if keep else []
        try:
            edit = make(self._document(), *arguments)
        except EditError as error:
            self._flash(_(str(error)))
            return
        self._editor.apply_edit(edit)
        self._reread()
        if keep:
            self._choose(self._ids_of(keys))
        elif edit.focus is not None:
            event = self._document().event_at(edit.focus)
            if event is not None:
                note = self.selected[1] if self.selected and self.selected[1] >= 0 else 0
                self.selected = (event.id, note if event.notes else -1)
                self.chosen = [event.id]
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
    return names.display(f"{STEP_NAMES[pitch.step]}{signs[pitch.alter]}{pitch.octave}")


_ARMABLE = frozenset(
    {"sharp", "flat", "natural", "double sharp", "double flat", "reminder", "courtesy"}
    | {"dot", "tie", "lyrics"}
)
_ARMABLE_WORDS = frozenset(
    {"mark", "dynamic", "hairpin", "text", "clef", "time", "rest", "pedal", "tempo"}
)


_READ_SAFE = frozenset({"cancel", "previous", "next", "select all", "copy", "toggle edit"})
"""Commands that never change the score, so Read lets them through (ADR 9 §1)."""


def _tempo_of(argument: str) -> tuple[str, int | None]:
    """The word and number of a ``tempo`` command: ``132 Allegro``, ``- Allegro``, ``96``."""
    number, _space, word = argument.partition(" ")
    return word.strip(), int(number) if number.isdigit() else None


def _armable(command: str) -> bool:
    """Whether a command is a symbol that can wait for the note it goes on."""
    return command in _ARMABLE or command.partition(" ")[0] in _ARMABLE_WORDS


def _target(voices: list[Voice], position: Fraction, pitch: Pitch, step: int) -> Event | None:
    """The event a note written at a position goes into, of the voice it most likely belongs to.

    A rest sounding there is filled first: the upper voice's for a note on or above the middle
    line, the lower voice's below it. Otherwise the note joins the chord nearest it in pitch.
    None when no voice has music there.
    """
    here = [e for v in voices if (e := _event_at(v.events, position)) is not None]
    rests = [e for e in here if e.kind is not EventKind.NOTE]
    if rests:
        return rests[0] if step >= 0 else rests[-1]
    if not here:
        return None
    return min(here, key=lambda e: min(abs(n.pitch.midi - pitch.midi) for n in e.notes))


def _event_at(events: tuple[Event, ...], position: Fraction) -> Event | None:
    """The event sounding at a position, or None past the end."""
    return next(
        (e for e in events if e.span is not None and e.onset <= position < e.end),
        None,
    )
