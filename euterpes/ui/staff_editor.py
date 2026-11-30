"""Editing on the staff: what the mouse, the keys and the palette do to the score.

Every change is worked out by :mod:`euterpes.core.lilypond.note_edits` as an edit of the text,
made in the editor as one step that Undo takes back, and the score is read again. The resting
pointer only selects (ADR 9 §2): every changing tool **arms** first, stays pressed, and each
click applies it — the selection is never consulted (ADR 9 §3, amended). An armed tool stops on
the same icon again, Esc, a right-click, another tool, or switching to Read. A change that
cannot be made on the staff says why in the bottom bar.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from fractions import Fraction

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication

from euterpes.core.duration import Duration
from euterpes.core.engraving import Place
from euterpes.core.engraving.notation import pitch_at
from euterpes.core.lilypond import Document
from euterpes.core.lilypond.bar_edits import (
    clear_bars,
    delete_bars,
    duplicate_bars,
    insert_bar,
    move_bars,
)
from euterpes.core.lilypond.commands import altered as _altered
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import (
    Clip,
    EditError,
    add_to_chord,
    clips_text,
    copy_events,
    delete_many,
    fill_rest,
    insert_after,
    insert_command,
    make_repeat,
    move,
    move_in_time,
    move_many,
    move_to_staff,
    paste_after,
    rest_of,
    set_duration,
    set_dynamic,
    set_pedal,
    set_tempo,
    span_hairpin,
    span_ottava,
    span_slur,
    to_rest,
    toggle_dot,
    toggle_hairpin,
    toggle_mark,
    toggle_rehearsal,
    toggle_reminder,
    toggle_text_mark,
)
from euterpes.core.lilypond.note_edits import transpose as transpose_notes
from euterpes.core.model import Event, EventKind, Staff, Voice
from euterpes.core.pitch import STEP_NAMES, Interval, Pitch
from euterpes.core.selection import ScoreState
from euterpes.i18n import _
from euterpes.ui import names
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.palette import BAR_AND_MOVE, Palette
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
    "text": toggle_text_mark,
}
_STAMP_SINGLE: dict[str, tuple[Callable[..., TextEdit], tuple]] = {
    "dot": (toggle_dot, ()),
}
"""The armed tools of one word: the edit they make on a clicked note."""

_STAMP_WORDS: dict[str, tuple[Callable[..., TextEdit], Callable[[str, str], tuple]]] = {
    "value": (set_duration, lambda _w, a: (Duration(int(a)),)),
    "rest": (rest_of, lambda _w, a: (Duration(int(a)),)),
    "clef": (insert_command, lambda w, a: (f"\\{w} {a}",)),
    "key": (insert_command, lambda w, a: (f"\\{w} {a}",)),
    "time": (insert_command, lambda w, a: (f"\\{w} {a}",)),
    "tempo": (set_tempo, lambda _w, a: _tempo_of(a)),
    "mark": (toggle_mark, lambda _w, a: (a,)),
    "dynamic": (set_dynamic, lambda _w, a: (a,)),
    "pedal": (set_pedal, lambda _w, a: (a,)),
    "text": (toggle_text_mark, lambda _w, a: (a,)),
}
"""The armed tools of a word and an argument: the edit, and its arguments from the command."""


@dataclass(frozen=True, slots=True)
class EditorHost:
    """What the staff editor asks of whoever holds the score.

    Attributes:
        document: Gives the score's text as it was last read.
        reread: Reads the text again, after an edit.
        flash: Shows a short message.
        sound: Sounds a note (pitch, velocity), to be heard as it is written; None for silence.
    """

    document: Callable[[], Document]
    reread: Callable[[], None]
    flash: Callable[[str], None]
    sound: Callable[[int, int], None] | None = None


class StaffEditor(QObject):
    """Turns what is done on the staff into edits of the text."""

    edited = Signal()
    """An edit was made."""

    lyrics_requested = Signal(int)
    """Start typing lyrics on an event, by id."""
    chord_requested = Signal(int)
    """Start typing a chord name on an event, by id."""

    armed_changed = Signal(object)
    """The armed tool changed: a command, 'move', 'bar one', 'bar all', or None (ADR 9 §3)."""

    state_changed = Signal(object)
    """The Read/Edit state changed (a ScoreState): the ribbon's tools follow it."""

    def __init__(
        self, view: ScoreView, palette: Palette, editor: LilyPondEditor, host: EditorHost
    ) -> None:
        super().__init__(view)
        self._view = view
        self._palette = palette
        self._editor = editor
        self._document = host.document
        self._reread = host.reread
        self._flash = host.flash
        self._sound = host.sound
        self.selected: tuple[int, int] | None = None
        """The primary selected event and which of its notes (-1 for a rest), or None."""
        self.chosen: list[int] = []
        """Every selected event, in the order chosen; the primary is the last."""
        self.clips: list[Clip] = []
        """What Copy last kept, to paste."""
        self.armed: str | None = None
        """The armed tool: a palette command, 'move', 'bar one' or 'bar all' (ADR 9 §3).
        An armed tool stays armed: each click applies it, one Undo each; the selection is
        never consulted (L4). It stops on the same icon again, Esc, a right-click, another
        tool, or switching to Read."""
        self.anchor: int | None = None
        """The note a span tool's first click anchored, waiting for the second (ADR 9 §4)."""
        self._bar_scope: int | None = None
        """The staff a this-staff bar selection is scoped to; -1 every staff; None not bars."""
        self._bar_range = (0, 0)
        """The first and last bar of a bar selection, while ``_bar_scope`` says there is one."""
        self._bar_anchor = 0
        """The bar a Bar tool's plain click chose, which a Shift-click reaches out from."""
        self.locked = False
        """While practicing, the staff selects but does not change the score."""
        self.state: ScoreState = ScoreState.READ
        """Read or Edit (ADR 9 §1): in Read no gesture changes the score; 'E' toggles."""
        self.seek: Callable[[Fraction], None] = lambda _position: None
        """Move playback to a written position: a click on the bare staff puts the cursor there."""
        self._listen_to(view, palette)

    def _listen_to(self, view: ScoreView, palette: Palette) -> None:
        """Take what is done on the staff and the palette, and tell the view what is armed."""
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
        view.move_armed = lambda: self.armed == "move"
        view.bar_armed = lambda: self.armed in ("bar one", "bar all")
        view.bar_per_staff = lambda: self.armed == "bar one"
        view.bar_insert_requested.connect(self._insert_bar_at)
        view.bar_dragged.connect(self._bar_dropped)
        view.text_armed = lambda: self.armed in ("lyrics", "chord")
        view.span_waiting = lambda: self.anchor is not None
        view.pointer_miniature = self._miniature
        palette.chosen.connect(self.tool)
        palette.tool_chosen.connect(self.tool)

    def _writes(self) -> bool:
        """Whether a click writes a note: Edit state, the value tool armed, no practice going."""
        return self.state is ScoreState.EDIT and self._palette.value is not None and not self.locked

    def _miniature(self, ratio: float) -> QPixmap | None:
        """The armed tool's icon at the pointer, but not for the hand, Bar and typing tools.

        Those change the mouse cursor instead, so no ghost rides below it.
        """
        if self.armed in BAR_AND_MOVE or self.armed in ("lyrics", "chord"):
            return None
        return self._palette.miniature(ratio, self.armed)

    # Arming (ADR 9 §3: the selection never wins) ----------------------------------------------

    def tool(self, command: str) -> None:
        """A tool or palette button was clicked: arm it, or stop it if it is the armed one.

        Every changing tool arms first and then each click says where it applies; no changing
        tool ever looks at the selection (ADR 9 §3 amended). Selection commands and one-shot
        actions (repeats, clipboard) go on acting on the selection.
        """
        if command == "view":
            if self.state is not ScoreState.READ:
                self.toggle_edit_state()  # to Read, which stops the armed tool (ADR 9 §3)
            else:
                self._disarm()  # View is the resting mode: a Bar mode gives way to it
            return
        if command == "edit":
            if self.armed in ("bar one", "bar all"):
                self._disarm()  # Edit and the Bar modes are exclusive (ADR 9 §6)
            if self.state is not ScoreState.EDIT:
                self.toggle_edit_state()
            return
        if command == self.armed:
            self._disarm()
            self._flash(_("Nothing armed: a click selects; click a tool to arm it"))
            return
        if command in BAR_AND_MOVE:
            self._arm(command)
            return
        if command.startswith("value ") or _armable(command):
            self._arm(command)
            return
        self.command(command)

    def _arm(self, command: str) -> None:
        """Arm a tool: it stays pressed and each click applies it (ADR 9 §3)."""
        if self.locked:
            self._flash(_("Stop practicing to change the score"))
            self._unpress(command)
            return
        if self.state is ScoreState.READ:
            # An arming click passes out of View into Edit (amended 2026-11-27: arming was
            # refused in Read); the score itself is untouched until a click lands.
            self.toggle_edit_state()
        self._disarm()
        self.armed = command
        self._palette.set_value(None)
        self._palette.set_armed(None)
        if command.startswith("value "):
            self._palette.set_value(int(command.split()[1]))
        elif command not in BAR_AND_MOVE:
            self._palette.set_armed(command)
        self.armed_changed.emit(command)
        self._flash(_hint(command))
        self._view.update()  # the icon at the pointer follows the arming at once
        self._view.refresh_pointer()

    def _unpress(self, command: str) -> None:
        """Take back the button a refused click pressed in: the palette shows what is armed."""
        if command.startswith("value "):
            armed = self.armed or ""
            self._palette.set_value(int(armed.split()[1]) if armed.startswith("value ") else None)
        else:
            self._palette.show_tools(self.state is ScoreState.READ, self.armed)

    def _disarm(self) -> None:
        """Stop the armed tool and clear a span's anchor; no-op when nothing is armed."""
        self.anchor = None
        if self.armed is None:
            return
        self.armed = None
        self._palette.set_armed(None)
        self._palette.set_value(None)
        self.armed_changed.emit(None)
        self._view.update()  # the pointer's icon goes as the arming does
        self._view.refresh_pointer()

    def _stamp_maker(self, command: str) -> tuple[Callable[..., TextEdit], tuple] | None:
        """The single-event edit an armed tool makes on a clicked note, and its arguments."""
        word, _space, argument = command.partition(" ")
        if command in _ALTERS or command in _DOUBLES or command == "natural":
            return _altered, (command,)
        if command in _REMINDERS:
            return toggle_reminder, (_REMINDERS[command],)
        if command in _STAMP_SINGLE:
            return _STAMP_SINGLE[command]
        if command == "rehearsal":
            return toggle_rehearsal, ()
        if word in _STAMP_WORDS:
            factory, arguments = _STAMP_WORDS[word]
            return factory, arguments(word, argument)
        return None

    def _stamp_one(self, command: str, event_id: int, note: int) -> None:
        """Apply the armed tool to the clicked note; the tool stays armed (ADR 9 §4)."""
        word, _space, _argument = command.partition(" ")
        if word in _SPANS:  # a span tool: one mark over two clicked notes
            if self.anchor is None:
                self.anchor = event_id
                self._view.refresh_pointer()  # the pointer shows the span is waiting
                self._flash(_("Now click the note it ends on (Esc to cancel)"))
                return
            anchor, self.anchor = self.anchor, None
            self._span(command, self._run_between(anchor, event_id))
            return
        if command == "lyrics":
            self.lyrics_requested.emit(event_id)
            self._disarm()
            return
        if command == "chord":
            self.chord_requested.emit(event_id)
            self._disarm()
            return
        found = self._stamp_maker(command)
        if found is None:
            return
        make, arguments = found
        if make is _altered:
            arguments = (*arguments, max(note, 0))  # one note of a chord, the clicked one
        elif make is toggle_reminder and note >= 0:
            arguments = (*arguments, note)
        self._edit(make, event_id, *arguments)

    def _run_between(self, first: int, last: int) -> list[int]:
        """Two clicked notes and, when they share a voice, every note between them."""
        for staff in self._document().score.staves:
            for voice in staff.voices:
                ids = [e.id for e in voice.events]
                if first in ids and last in ids:
                    low, high = sorted((ids.index(first), ids.index(last)))
                    return ids[low : high + 1]
        return [first, last]

    def _span(self, command: str, ids: list[int]) -> None:
        """One mark over a run of notes: a hairpin, a slur or an octave sign; one Undo."""
        word, _space, argument = command.partition(" ")
        with self._editor.grouped():  # the span is one Undo (ADR 9 L5)
            if word == "hairpin":
                self._edit(span_hairpin, ids, argument)
            elif word == "ottava":
                self._edit(span_ottava, ids, int(argument))
            else:
                self._edit(span_slur, ids)

    def _stamp_many(self, command: str, ids: list[int]) -> None:
        """A point tool swept across notes: each is marked, one Undo for the bunch (ADR 9 §4)."""
        found = self._stamp_maker(command)
        if found is None or self._refused():
            return
        make, arguments = found
        with self._editor.grouped():
            for event_id in ids:
                try:
                    edit = make(self._document(), event_id, *arguments)
                except EditError as error:
                    self._flash(_(str(error)))
                    continue
                self._editor.apply_edit(edit)
                self._reread()
        self.edited.emit()

    # Selection ---------------------------------------------------------------------------

    def _pressed(self, event_id: int, note: int) -> None:
        """A click on a note: at rest it selects; an armed tool applies there (ADR 9 §2-4)."""
        if self.armed is None or self.armed == "move":
            if event_id in self.chosen and len(self.chosen) > 1:
                self.selected = (event_id, max(note, 0))  # a drag of the selection may start
            else:
                self._choose([event_id])
                self.selected = (event_id, note)
            found = self._event(event_id)
            if found is not None and found.notes and note >= 0:
                self._play(found.notes[note].pitch)
            return
        if self.armed in ("bar one", "bar all"):
            self._select_bar_of(event_id, this_staff=self.armed == "bar one")
            return
        found = self._event(event_id)
        if found is not None and found.notes and note >= 0:
            self._play(found.notes[note].pitch)
        self._stamp_one(self.armed, event_id, note)

    def _choose(self, ids: list[int]) -> None:
        """Make these events the selection, and show it."""
        self.chosen = list(dict.fromkeys(ids))
        self._bar_scope = None  # only a Bar tool's click makes the selection a bar's
        if not self.chosen:
            self.selected = None
        elif self.selected is None or self.selected[0] != self.chosen[-1]:
            found = self._event(self.chosen[-1])
            self.selected = (self.chosen[-1], 0 if found is not None and found.notes else -1)
        self._view.select(self.chosen)

    def _toggled(self, event_id: int) -> None:
        """Shift or Ctrl and a click: add an event to the selection, or take it out.

        With a Bar tool, the bars chosen reach to the one clicked.
        """
        if self.armed in ("bar one", "bar all"):
            self._select_bar_of(event_id, this_staff=self.armed == "bar one", reach=True)
        elif event_id in self.chosen:
            self._choose([i for i in self.chosen if i != event_id])
        else:
            self._choose([*self.chosen, event_id])

    def _rectangle(self, ids: list, extend: bool) -> None:
        """A drag box: an armed tool works on the bunch; at rest it selects (ADR 9 §3-4)."""
        order = {e.id: (e.onset, e.id) for e in self._document().score.events()}
        found = sorted((i for i in ids if i in order), key=lambda i: order[i])
        if self.armed in ("bar one", "bar all"):
            if found:  # the bars of the first to the last note swept, in the tool's scope
                this_staff = self.armed == "bar one"
                self._select_bar_of(found[0], this_staff)
                self._select_bar_of(found[-1], this_staff, reach=True)
            return
        if self.armed is not None and found:
            word = self.armed.partition(" ")[0]
            if word in _SPANS:  # a span tool: one mark over the swept range
                self._span(self.armed, found)
                return
            if _sweepable(self.armed):  # a point tool: every note of the bunch, one Undo
                self._stamp_many(self.armed, found)
                return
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
        """The first and last bar (indices) chosen, or holding the selected notes; or None."""
        if self._bar_scope is not None and self.chosen:
            return self._bar_range
        score = self._document().score
        onsets = [e.onset for e in score.events() if e.id in set(self.chosen)]
        found = [i for i, bar in enumerate(score.bars) for o in onsets if bar.start <= o < bar.end]
        return (min(found), max(found)) if found else None

    def bar_action(self, action: str) -> None:
        """Do something to whole bars.

        ``action`` is ``insert``, ``append``, ``duplicate``, ``delete``, ``clear``, ``left``
        or ``right``. It works on the bars of the selection: on one staff when the
        "this staff" Bar tool chose them, otherwise on every staff. The bars worked on
        stay selected.
        """
        scope = self._chosen_staff()
        bars = self.chosen_bars()
        if action == "append":
            count = len(self._document().score.bars)
            self._bar_edit((count, count), scope, insert_bar, count, scope)
            return
        if bars is None:
            self._flash(_("Click a bar with a Bar tool first, or select a note in it"))
            return
        if action in _ON_CHOSEN_BARS:
            _ON_CHOSEN_BARS[action](self, *bars, scope)

    def _insert_before(self, first: int, _last: int, scope: int | None) -> None:
        self._bar_edit((first, first), scope, insert_bar, first, scope)

    def _duplicate(self, first: int, last: int, scope: int | None) -> None:
        copies = (last + 1, 2 * last - first + 1)
        self._bar_edit(copies, scope, duplicate_bars, first, last, scope)

    def _empty(self, first: int, last: int, scope: int | None) -> None:
        self._bar_edit((first, last), scope, clear_bars, first, last, scope)

    def _take_out(self, first: int, last: int, scope: int | None) -> None:
        self._bar_edit((first, first), scope, delete_bars, first, last, scope)

    def move_chosen_bars(self, to: int) -> None:
        """Move the chosen bars so that the first of them becomes the bar at index ``to``."""
        bars = self.chosen_bars()
        if bars is None:
            return
        first, last = bars
        scope = self._chosen_staff()
        self._bar_edit((to, to + last - first), scope, move_bars, first, last, to, scope)

    def _insert_bar_at(self, index: int, staff: int | None) -> None:
        """A ⊕ was clicked: an empty bar there, on its staff or on every staff."""
        self._bar_edit((index, index), staff, insert_bar, index, staff)

    def _bar_dropped(self, source: int, target: int, staff: int) -> None:
        """A bar was dragged onto another: it, or the bars chosen with it, moves there."""
        chosen = self.chosen_bars() if self._bar_scope is not None else None
        if chosen is None or not chosen[0] <= source <= chosen[1]:
            self._pick_bar(source, staff if self.armed == "bar one" else None, reach=False)
            chosen = (source, source)
        first, last = chosen
        room = len(self._document().score.bars) - (last - first + 1)
        to = max(0, min(first + target - source, room))
        if to != first:
            self.move_chosen_bars(to)

    def _chosen_staff(self) -> int | None:
        """The one staff a bar selection is scoped to; None for every staff."""
        return None if self._bar_scope is None or self._bar_scope < 0 else self._bar_scope

    def duplicate_bars(self) -> None:
        """Write the bars of the selection again after themselves, in the chosen scope."""
        self.bar_action("duplicate")

    def delete_bars(self) -> None:
        """Take the bars of the selection out of the score, in the chosen scope."""
        self.bar_action("delete")

    def _bar_edit(
        self,
        then: tuple[int, int],
        scope: int | None,
        make: Callable[..., TextEdit],
        *arguments: object,
    ) -> None:
        """Make an edit of whole bars, then select the bars ``then``: first and last index."""
        if self._refused():
            return
        try:
            edit = make(self._document(), *arguments)
        except EditError as error:
            self._flash(_(str(error)))
            return
        self._editor.apply_edit(edit)
        self._reread()
        count = len(self._document().score.bars)
        if count:
            first, last = (max(0, min(index, count - 1)) for index in then)
            self._select_bars(first, last, scope)
        self.edited.emit()

    def _select_bar_of(self, event_id: int, this_staff: bool, reach: bool = False) -> None:
        """An armed Bar tool clicked a note: its bar is selected (ADR 9 §6, 'Read')."""
        event = self._event(event_id)
        if event is None:
            return
        index = self._bar_at(event.onset)
        if index is not None:
            self._pick_bar(index, self._staff_index_of(event_id) if this_staff else None, reach)

    def _select_bar_at(self, place: Place, this_staff: bool) -> None:
        """An armed Bar tool clicked a bar's empty space: the bar is selected, tinted."""
        index = self._bar_at(place.position)
        if index is None:
            self._flash(_("Click inside a bar to select it"))
            return
        shift = QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier
        self._pick_bar(index, place.staff if this_staff else None, bool(shift))

    def _bar_at(self, position: Fraction) -> int | None:
        """The index of the bar holding a written position."""
        bars = self._document().score.bars
        return next((i for i, bar in enumerate(bars) if bar.start <= position < bar.end), None)

    def _pick_bar(self, index: int, staff: int | None, reach: bool) -> None:
        """Choose a bar; with ``reach`` (Shift), every bar from the one chosen first to it.

        A reach keeps the staff the first click chose.
        """
        if reach and self._bar_scope is not None:
            staff = self._chosen_staff()
            first, last = sorted((self._bar_anchor, index))
        else:
            self._bar_anchor = first = last = index
        self._select_bars(first, last, staff)

    def _select_bars(self, first: int, last: int, staff: int | None) -> None:
        """Select the events of some bars — one staff's when scoped — and say what can be done."""
        score = self._document().score
        begin, end = score.bars[first].start, score.bars[last].end
        events = [e for e in score.events() if begin <= e.onset < end]
        if staff is not None and staff < len(score.staves):
            mine = {e.id for voice in score.staves[staff].voices for e in voice.events}
            events = [e for e in events if e.id in mine]
        self._choose([e.id for e in events])
        self._bar_scope = -1 if staff is None else staff
        self._bar_range = (first, last)
        if first == last:
            words = _(
                "Bar {number} of {count}: Ins adds, Ctrl+D copies, Del removes, Alt+arrows move"
            ).format(number=score.bars[first].number, count=len(score.bars))
        else:
            words = _("Bars {first} to {last}: Ctrl+D copies, Del removes, Alt+arrows move").format(
                first=score.bars[first].number, last=score.bars[last].number
            )
        self._flash(words)

    def _staff_index_of(self, event_id: int) -> int | None:
        """The index of the staff holding an event, for a this-staff bar selection."""
        score = self._document().score
        return next(
            (
                index
                for index, staff in enumerate(score.staves)
                if any(event_id == e.id for voice in staff.voices for e in voice.events)
            ),
            None,
        )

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
        """Do an editing command: from a key, a menu, or a drop on the selection."""
        if self.state is ScoreState.READ and command not in _READ_SAFE:
            self._flash(_("Press E to change the score"))
            return
        if command == "toggle edit":
            self.toggle_edit_state()
            return
        if command == "cancel":
            # Esc stops the armed tool first; at rest it clears the selection (ADR 9 §3).
            if self.armed is not None:
                self._disarm()
                self._flash(_("Nothing armed: a click selects; click a tool to arm it"))
            else:
                self._choose([])
            return
        if command == "disarm":
            self._disarm()
            return
        self._act(command)

    def _act(self, command: str) -> None:
        """The commands that act: selection walking, values, the clipboard, the edits."""
        word, _space, argument = command.partition(" ")
        if word == "value":
            self._value(int(argument))
        elif word == "add":
            self._add_letter(argument)
        elif word == "bar":
            self.bar_action(argument)
        elif command in _ANYTIME:
            _ANYTIME[command](self)
        elif command == "rest" and self._bar_scope is not None:
            self.delete_bars()  # Delete on a bar's selection takes the bar out (ADR 9 §6)
        elif self.selected is not None:
            self._on_selection(command, *self.selected)
        elif _armable(command):  # e.g. Lyrics with nothing selected: arm it (ADR 9 §3)
            self._arm(command)
        else:
            self._flash(_("Click a note first, then choose what to do with it"))

    def toggle_edit_state(self) -> None:
        """Switch between Read and Edit, with 'E' (ED1, ADR 9 §1); say which is now on."""
        self.state = ScoreState.READ if self.state is ScoreState.EDIT else ScoreState.EDIT
        if self.state is ScoreState.READ:
            self._disarm()  # switching to Read stops the armed tool (ADR 9 §3)
        self.state_changed.emit(self.state)
        self._flash(
            _("Read: a click sets where Play starts; E edits")
            if self.state is ScoreState.READ
            else _("Edit: a click selects; E returns to Read")
        )

    def _on_selection(self, command: str, event_id: int, note: int) -> None:
        """Apply a command to the selection: all of it, or the one note clicked."""
        word, _space, argument = command.partition(" ")
        if command in _STEPS:
            self._step(_STEPS[command], event_id, note)
        elif word == "rest":
            self._make_rest(argument, event_id)
        elif word in ("clef", "key", "time"):
            self._edit(insert_command, event_id, f"\\{word} {argument}")
        elif word == "tempo":
            self._edit(set_tempo, event_id, *_tempo_of(argument))
        elif command in _ON_NOTE:
            _ON_NOTE[command](self, event_id)
        else:
            self._marking(command, word, argument)

    def _make_rest(self, value: str, event_id: int) -> None:
        """Turn the selection into a rest, or write a rest of ``value`` in each place."""
        if value:
            self._apply(rest_of, Duration(int(value)))
        elif len(self.chosen) > 1:
            self._edit(delete_many, list(self.chosen), keep=True)
        else:
            self._edit(to_rest, event_id)

    def _repeat_chosen(self, *, endings: bool) -> None:
        self._edit(make_repeat, list(self.chosen), endings, keep=True)

    def _step(self, steps: int, event_id: int, note: int) -> None:
        """Move the whole selection, or the one note clicked, by staff steps."""
        if len(self.chosen) > 1:
            self._edit(move_many, list(self.chosen), steps, keep=True)
        else:
            self._edit(move, event_id, max(note, 0), steps)

    def _marking(self, command: str, word: str, argument: str) -> None:
        """Accidentals, dots, articulations and dynamics, for every selected note."""
        # One selected chord: the accidental goes on the note that was clicked.
        one = self.selected[1] if self.selected and len(self.chosen) == 1 else -1
        which = (one,) if one >= 0 else ()
        if command in _ALTERS or command in _DOUBLES or command == "natural":
            self._apply(_altered, command, *which)
        elif command in _REMINDERS:
            self._apply(toggle_reminder, _REMINDERS[command], *which)
        elif command == "dot":
            self._apply(toggle_dot)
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
        """A duration key: it rewrites the selection and arms the value tool (ADR 9 §4).

        The value tool is the Place/Change tool of notes: armed, a click on bare staff writes
        a note of that value and a click on a note rewrites its length.
        """
        if self.armed != f"value {log2}":
            self._arm(f"value {log2}")
        if self.selected is not None:
            self._apply(set_duration, Duration(log2))

    # Copy, cut, paste, duplicate, transpose ----------------------------------------------

    def _clipboard(self, command: str) -> None:
        if command == "paste":
            self._paste(self.selected[0] if self.selected else None)
            return
        if command == "duplicate" and self._bar_scope is not None:
            self.duplicate_bars()  # a bar's selection duplicates whole bars (ADR 9 §6)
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
        """A click on bare staff: the armed tool applies; at rest it clears the selection."""
        if self.armed is not None:
            if self.armed in ("move",):
                return  # the hand only grabs notes; empty space does nothing
            if self.armed in ("bar one", "bar all"):
                self._select_bar_at(place, this_staff=self.armed == "bar one")
                return
            if self.armed.startswith("value "):
                self._write_at(place, Duration(int(self.armed.split()[1])))
                return
            here = self._sounding_at(place)
            if here is None:
                # A span's anchor waits through a click off a note; whether such a click
                # should clear it instead is undecided (Iago, 2026-11-28) — flip here.
                self._flash(_("Click a note: there is no music there"))
                return
            self._stamp_one(self.armed, here.id, 0 if here.notes else -1)
            return
        self._choose([])
        if self.state is ScoreState.READ:
            # Read: a click sets where Play starts. Edit: the cursor never moves (ADR 9 §1).
            self._view.set_cursor(place.position)
            self.seek(place.position)  # or the next tick puts the cursor back where playback is

    def _sounding_at(self, place: Place) -> Event | None:
        """The event of the clicked staff that sounds at the place, the nearest voice first."""
        score = self._document().score
        if place.staff >= len(score.staves):
            return None
        staff = score.staves[place.staff]
        found = [e for v in staff.voices if (e := _event_at(v.events, place.position))]
        return found[0] if found else None

    def _dropped(self, command: str, event_id: int, note: int, place: Place | None) -> None:
        """A symbol dropped is placed once and becomes the armed tool (ADR 9 §4)."""
        word, _space, argument = command.partition(" ")
        if word == "value" and place is not None and (event_id < 0 or note < 0):
            self._write_at(place, Duration(int(argument)))
            self._arm(command)
            return
        if event_id < 0 and place is not None and word in ("key", "clef", "time"):
            here = self._sounding_at(place)  # these may be dropped anywhere in a bar
            event_id, note = (here.id, 0) if here is not None else (-1, -1)
        if event_id < 0:
            self._flash(_("Drop it on a note"))
            return
        self._arm(command)  # arming first: a drop in View passes into Edit, as a click does
        self._stamp_one(command, event_id, note)

    def _write_at(self, place: Place, duration: Duration) -> None:
        """A note at a place on the staff: into a rest there, onto a note there, or at the end."""
        score = self._document().score
        if place.staff >= len(score.staves):
            return
        staff = score.staves[place.staff]
        shift = next(
            (
                e.ottava
                for v in staff.voices
                if (e := _event_at(v.events, place.position)) is not None and e.ottava
            ),
            0,
        )  # under an octave sign a note sounds an octave from where it is clicked
        pitch = pitch_at(
            place.step + 7 * shift,
            staff.clef_at(place.position),
            staff.key_at(place.position),
        )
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


_SPANS = ("hairpin", "legato", "ottava")
"""The tools that mark a run of notes: armed, they take its first and last note."""

_ARMABLE = frozenset(
    {"sharp", "flat", "natural", "double sharp", "double flat", "reminder", "courtesy"}
    | {"dot", "legato", "lyrics", "chord", "rehearsal"}
)
_ARMABLE_WORDS = frozenset(
    {
        "mark",
        "dynamic",
        "hairpin",
        "text",
        "clef",
        "key",
        "time",
        "rest",
        "pedal",
        "tempo",
        "ottava",
    }
)
_SWEEPABLE_WORDS = frozenset({"mark", "dynamic", "text", "pedal", "value"})


_READ_SAFE = frozenset(
    {"cancel", "disarm", "previous", "next", "select all", "copy", "toggle edit"}
)
"""Commands that never change the score, so Read lets them through (ADR 9 §1)."""

_ANYTIME: dict[str, Callable[[StaffEditor], None]] = {
    "previous": lambda editor: editor._neighbour(-1),
    "next": lambda editor: editor._neighbour(1),
    "select all": lambda editor: editor._view.select_all(),
    "copy": lambda editor: editor._clipboard("copy"),
    "cut": lambda editor: editor._clipboard("cut"),
    "paste": lambda editor: editor._clipboard("paste"),
    "duplicate": lambda editor: editor._clipboard("duplicate"),
}
"""The commands that need no note selected first."""

_ON_NOTE: dict[str, Callable[[StaffEditor, int], None]] = {
    "repeat": lambda editor, _event: editor._repeat_chosen(endings=False),
    "endings": lambda editor, _event: editor._repeat_chosen(endings=True),
    "rehearsal": lambda editor, event: editor._edit(toggle_rehearsal, event),
    # Both open their text box on the selected note (the box is the same widget shape).
    "lyrics": lambda editor, event: editor.lyrics_requested.emit(event),
    "chord": lambda editor, event: editor.chord_requested.emit(event),
}
"""The commands that are a word alone and apply to the selected note."""

_ON_CHOSEN_BARS: dict[str, Callable[[StaffEditor, int, int, int | None], None]] = {
    "insert": StaffEditor._insert_before,
    "duplicate": StaffEditor._duplicate,
    "clear": StaffEditor._empty,
    "delete": StaffEditor._take_out,
    "left": lambda editor, first, _last, _scope: editor.move_chosen_bars(first - 1),
    "right": lambda editor, first, _last, _scope: editor.move_chosen_bars(first + 1),
}
"""What each bar action does to the chosen bars: first, last, and the staff or None."""


def _tempo_of(argument: str) -> tuple[str, int | None]:
    """The word and number of a ``tempo`` command: ``132 Allegro``, ``- Allegro``, ``96``."""
    number, _space, word = argument.partition(" ")
    return word.strip(), int(number) if number.isdigit() else None


def _armable(command: str) -> bool:
    """Whether a command is a tool that arms and waits for the notes it applies to."""
    return command in _ARMABLE or command.partition(" ")[0] in _ARMABLE_WORDS


def _sweepable(command: str) -> bool:
    """Whether an armed tool works on a swept bunch: the point tools (ADR 9 §4)."""
    word = command.partition(" ")[0]
    return (
        word in _SWEEPABLE_WORDS
        or command in _ALTERS
        or command in _DOUBLES
        or command == "natural"
        or command in _REMINDERS
        or command == "dot"
    )


def _hint(command: str) -> str:
    """The hint line for an armed tool: what is armed and how to stop it (ADR 9 §3)."""
    if command == "move":
        return _("Move armed: grab a note and drag it (Esc or the icon to stop)")
    if command == "bar one":
        return _("Bars, this staff armed: click a bar to select it (Esc or the icon to stop)")
    if command == "bar all":
        return _("Bars, every staff armed: click a bar to select it (Esc or the icon to stop)")
    if command.startswith("value "):
        return _(
            "Placing notes: click a place to write, or a note to rewrite its length "
            "(Esc or the icon to stop)"
        )
    if command.partition(" ")[0] in _SPANS:
        return _("Click the note it starts on, then the one it ends on (Esc to cancel)")
    return _("Armed: {tool} — click notes to apply (Esc or the icon to stop)").format(tool=command)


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
