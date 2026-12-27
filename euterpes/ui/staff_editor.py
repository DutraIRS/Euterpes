"""Editing on the staff: what the mouse, the keys and the palette do to the score.

Every change is worked out by :mod:`euterpes.core.lilypond.note_edits` as an edit of the text,
made in the editor as one step that Undo takes back, and the score is read again. The resting
pointer only selects (ADR 9 §2): every changing tool **arms** first, stays pressed, and each
click applies it — the selection is never consulted (ADR 9 §3, amended). An armed tool stops on
the same icon again, Esc, a right-click, another tool, or switching to Read. A change that
cannot be made on the staff says why in the bottom bar.

What each tool does is in :mod:`.staff_tools`, which note a gesture means in
:mod:`.staff_writing`, and the Bar tools in :mod:`euterpes.core.editing.bar_tools`.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from fractions import Fraction

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication

from euterpes import settings
from euterpes.core.anchors import renumbered
from euterpes.core.duration import Duration
from euterpes.core.editing.bar_tools import BarHost, BarTools
from euterpes.core.engraving import Place
from euterpes.core.lilypond import Document
from euterpes.core.lilypond.commands import run_between
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import (
    Clip,
    EditError,
    clips_text,
    copy_events,
    delete_many,
    fill_rest,
    insert_after,
    insert_command,
    move,
    move_in_time,
    move_many,
    move_to_staff,
    paste_after,
    rest_of,
    set_duration,
    set_tempo,
    to_rest,
    toggle_rehearsal,
)
from euterpes.core.lilypond.note_edits import transpose as transpose_notes
from euterpes.core.model import Event, EventKind, Staff
from euterpes.core.pitch import Interval, Pitch
from euterpes.core.selection import ScoreState
from euterpes.i18n import _, n_
from euterpes.ui import staff_tools
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.palette import BAR_AND_MOVE, Palette
from euterpes.ui.score_view import ScoreView
from euterpes.ui.staff_writing import (
    beat_target,
    described,
    dragged_pitch,
    home_voice,
    letter_pitch,
    shown,
    sounding_at,
    writing_at,
)

PREVIEW_MS = 280
"""How long a note sounds when it is dragged or written, in milliseconds."""


@dataclass(frozen=True, slots=True)
class EditorHost:
    """What the staff editor asks of whoever holds the score.

    Attributes:
        document: Gives the score's text as it was last read.
        reread: Reads the text again, after an edit.
        flash: Shows a short message.
        sound: Sounds a note (pitch, velocity), to be heard as it is written; None for silence.
        read: Reads the text again without showing it, between the edits of one step; None
            to use ``reread``, which engraves the score each time.
    """

    document: Callable[[], Document]
    reread: Callable[[], None]
    flash: Callable[[str], None]
    sound: Callable[[int, int], None] | None = None
    read: Callable[[], None] | None = None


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

    selection_changed = Signal()
    """Other notes are selected, or kept to paste: the commands of the selection follow it."""

    def __init__(
        self, view: ScoreView, palette: Palette, editor: LilyPondEditor, host: EditorHost
    ) -> None:
        super().__init__(view)
        self._view = view
        self._palette = palette
        self._editor = editor
        self._document = host.document
        self._reread = host.reread
        self._read = host.read or host.reread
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
        self.bars = BarTools(
            BarHost(
                host.document,
                lambda _words: None,  # they are in the situation, for as long as they are true
                self._explain,
                lambda: self.chosen,
                self._choose,
                self._make_and_apply,
                self.edited.emit,
                _,
            )
        )
        """The Bar tools, and the bars chosen with them."""
        self.locked = False
        """While practicing, the staff selects but does not change the score."""
        self.state: ScoreState = ScoreState.READ
        """Read or Edit (ADR 9 §1): in Read no gesture changes the score; 'E' toggles."""
        self._doing = ""
        """The command or armed tool being carried out, which names the edits made for it."""
        self._coached = False
        """Whether a first click in Read has been told, at the hand, how to change the score."""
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
        view.tool_armed = lambda: self.armed is not None
        view.move_armed = lambda: self.armed == "move"
        view.bar_armed = lambda: self.armed in ("bar one", "bar all")
        view.bar_per_staff = lambda: self.armed == "bar one"
        view.bar_insert_requested.connect(self.bars.insert_at)
        view.bar_dragged.connect(self._bar_dropped)
        view.text_armed = lambda: self.armed in ("lyrics", "chord")
        view.span_waiting = lambda: self.anchor is not None
        view.pointer_miniature = self._miniature
        view.describe = self._describe
        palette.chosen.connect(self.tool)
        palette.tool_chosen.connect(self.tool)

    def _writes(self) -> bool:
        """Whether a click writes a note: Edit state, the value tool armed, no practice going."""
        return self.state is ScoreState.EDIT and self._palette.value is not None and not self.locked

    def _describe(self, event_id: int, note: int | None) -> str:
        """What the note under the mouse is, in Edit; in Read a click is about where Play starts."""
        if self.state is ScoreState.READ or self.locked or not settings.get(settings.TELL_NOTE):
            return ""
        return described(self._document().score, event_id, note)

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
        self._catch_up()
        self._view.set_annotation_mode(None)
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
            return
        if command in BAR_AND_MOVE:
            self._arm(command)
            return
        if command.startswith("value ") or staff_tools.armable(command):
            self._arm(command)
            return
        self.command(command)

    def _arm(self, command: str) -> None:
        """Arm a tool: it stays pressed and each click applies it (ADR 9 §3)."""
        if self.locked:
            self._explain(_("Stop practicing to change the score"))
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

    def _stamp_one(self, command: str, event_id: int, note: int) -> None:
        """Apply the armed tool to the clicked note; the tool stays armed (ADR 9 §4)."""
        if staff_tools.is_span(command):  # a span tool or a repeat: over two clicked notes
            if self.anchor is None:
                self.anchor = event_id
                self._view.refresh_pointer()  # the pointer shows the span is waiting
                self._view.tell(self.situation)
                return
            anchor, self.anchor = self.anchor, None
            self._span(command, run_between(self._document().score, anchor, event_id))
            return
        if command == "lyrics":
            self.lyrics_requested.emit(event_id)
            self._disarm()
            return
        if command == "chord":
            self.chord_requested.emit(event_id)
            self._disarm()
            return
        found = staff_tools.click_edit(command, note)
        if found is not None:
            make, arguments = found
            self._doing = command
            self._edit(make, event_id, *arguments)

    def _span(self, command: str, ids: list[int]) -> None:
        """One mark over a run of notes (hairpin, slur, octave sign) or a repeat; one Undo."""
        make, arguments = staff_tools.span_edit(command)
        self._doing = command
        with self._editor.grouped(staff_tools.deed(make, command)):  # one Undo (ADR 9 L5)
            self._edit(make, ids, *arguments)

    def _stamp_many(self, command: str, ids: list[int]) -> None:
        """A point tool swept across notes: each is marked, one Undo for the bunch (ADR 9 §4)."""
        found = staff_tools.stamp_edit(command)
        if found is None or self._refused():
            return
        make, arguments = found
        with self._editor.grouped(staff_tools.deed(make, command)):
            for event_id in ids:
                try:
                    edit = make(self._document(), event_id, *arguments)
                except EditError as error:
                    self._explain(_(str(error)))
                    continue
                self._editor.apply_edit(edit)
                self._read()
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
            self._play_note(event_id, note)
            if self.state is ScoreState.READ and not self.locked and not self._coached:
                self._coached = True
                self._view.tell(self.situation)
            return
        if self.armed in ("bar one", "bar all"):
            self.bars.select_of(event_id, this_staff=self.armed == "bar one")
            return
        self._play_note(event_id, note)
        self._stamp_one(self.armed, event_id, note)

    def _play_note(self, event_id: int, note: int) -> None:
        """Let a clicked note be heard."""
        found = self._event(event_id)
        if found is not None and found.notes and note >= 0:
            self._play(found.notes[note].pitch)

    def _choose(self, ids: list[int]) -> None:
        """Make these events the selection, and show it."""
        self.chosen = list(dict.fromkeys(ids))
        self.bars.forget()  # only a Bar tool's click makes the selection a bar's
        if not self.chosen:
            self.selected = None
        elif self.selected is None or self.selected[0] != self.chosen[-1]:
            found = self._event(self.chosen[-1])
            self.selected = (self.chosen[-1], 0 if found is not None and found.notes else -1)
        self._view.select(self.chosen)
        self.selection_changed.emit()

    def point_at(self, event_id: int) -> None:
        """Select the note a menu is about, or keep the notes selected with it.

        Bars chosen with a Bar tool count as their notes from here on, as the menu's words do.
        """
        self._choose(self.chosen if event_id in self.chosen else [event_id])

    def can(self, command: str) -> bool:
        """Whether a command of the selection has notes to work on, and Paste any to paste."""
        return bool(self.chosen) and (command != "paste" or bool(self.clips))

    def forget(self) -> None:
        """Let the selection go, and a span's first note: another score has been opened."""
        self.anchor = None
        self._choose([])

    def follow(self, before: Document) -> None:
        """Keep the selection on its notes in a text changed elsewhere, as typed or undone.

        ``before`` is the text the selection's numbers were taken from; each reading of the
        score counts its notes anew.
        """
        if self.selected is None and self.anchor is None:
            return
        after = self._document()
        primary, note = self.selected or (None, -1)
        numbers = renumbered(
            [primary, self.anchor, *self.chosen],
            before.text,
            before.score,
            after.text,
            after.score,
        )
        there = {event.id: event for event in after.score.events()}
        primary, self.anchor, *chosen = (i if i in there else None for i in numbers)
        self.chosen = list(dict.fromkeys(i for i in chosen if i is not None))
        self.selected = None
        if primary is not None:
            last = len(there[primary].notes) - 1  # -1 for a rest
            self.selected = (primary, min(max(note, 0), last))
        self.bars.follow()

    def _catch_up(self) -> None:
        """Have a text just typed or undone read before the selection is looked at.

        The reading numbers the notes anew, and :meth:`follow` finds the selection again.
        """
        self._document()

    def show_selection(self) -> None:
        """Highlight the notes chosen, once the score they are in is shown, where it stands."""
        self._view.select(self.chosen, reveal=False)

    def text_cursor_at(self, event_id: int | None) -> None:
        """The text cursor was sent to a note: that is highlighted, and no other stays chosen.

        A command must never change notes that are not the ones shown.
        """
        ids = [] if event_id is None else [event_id]
        if ids != self.chosen:
            self._choose([])
        self._view.select(ids)

    def _toggled(self, event_id: int) -> None:
        """Shift or Ctrl and a click: add an event to the selection, or take it out.

        With a Bar tool, the bars chosen reach to the one clicked.
        """
        if self.armed in ("bar one", "bar all"):
            self.bars.select_of(event_id, this_staff=self.armed == "bar one", reach=True)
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
                self.bars.select_of(found[0], this_staff)
                self.bars.select_of(found[-1], this_staff, reach=True)
            return
        if self.armed is not None and found:
            if staff_tools.is_span(self.armed):  # a span tool or a repeat: the swept range
                self._span(self.armed, found)
                return
            if staff_tools.sweepable(self.armed):  # a point tool: every note, one Undo
                self._stamp_many(self.armed, found)
                return
        self._choose([*self.chosen, *found] if extend else found)
        if found:
            count = len(self.chosen)
            self._flash(n_("{count} selected", "{count} selected", count).format(count=count))

    def _dragged(self, event_id: int, note: int, steps: int) -> None:
        """A note let go after a drag: the whole selection moves if it was part of it."""
        self._doing = "move"
        if event_id in self.chosen and len(self.chosen) > 1:
            self._edit(move_many, list(self.chosen), steps, keep=True)
        else:
            self._edit(move, event_id, note, steps)

    def _bar_dropped(self, source: int, target: int, staff: int) -> None:
        """A bar was dragged onto another with a Bar tool."""
        self.bars.dropped(source, target, staff if self.armed == "bar one" else None)

    def _shifted(self, event_id: int, position: Fraction, note: int = -1, steps: int = 0) -> None:
        """A note dragged across: onto the note or rest of its voice at that beat (A19).

        The selection goes with it when it is part of one, and ``steps`` moves the pitch too.
        """
        score = self._document().score
        home = home_voice(score, event_id)
        if home is None:
            return
        target = beat_target(score, event_id, position)
        if target is None:
            self._explain(_("Drop the note on a note or rest of its own voice to move it in time"))
            return
        if target.id == event_id:
            if steps and note >= 0:
                self._dragged(event_id, note, steps)  # still on its beat: the pitch alone
            return
        events = score.staves[home[0]].voices[home[1]].events
        source = next(e for e in events if e.id == event_id)
        block = tuple(self.chosen) if event_id in self.chosen and len(self.chosen) > 1 else ()
        moved = [e for e in events if e.id in (block or (event_id,))]
        landing = {e.onset + target.onset - source.onset for e in moved}
        before = self._document().text
        only = note if note >= 0 else None
        self._doing = "move"
        self._edit(move_in_time, event_id, target.id, steps, only, block)
        if self._document().text == before:
            return  # refused: the selection stays as it was
        after = self._document().score
        if home[0] < len(after.staves) and home[1] < len(after.staves[home[0]].voices):
            landed = [
                e.id
                for e in after.staves[home[0]].voices[home[1]].events
                if e.onset in landing and e.notes
            ]
            if landed:
                self._choose(landed)  # the moved notes stay selected, where they went

    def _staff_dragged(self, event_id: int, staff: int, steps: int) -> None:
        """A note dragged onto its other staff: it moves there, at the pitch it was dragged to."""
        self._doing = "move"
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

    def edit_chord(self, event_id: int) -> None:
        """A chord name was double-clicked: open its box. An armed tool keeps its own clicks."""
        if self.armed is not None:
            return
        if self.state is ScoreState.READ:
            self._explain(_("Press E to change the score"))
            return
        self.chord_requested.emit(event_id)

    def command(self, command: str) -> None:
        """Do an editing command: from a key, a menu, or a drop on the selection."""
        self._catch_up()
        if self.state is ScoreState.READ and command not in _READ_SAFE:
            self._explain(_("Press E to change the score"))
            return
        if command == "toggle edit":
            self.toggle_edit_state()
            return
        if command == "cancel":
            # Esc stops the armed tool first; at rest it clears the selection (ADR 9 §3).
            if self.armed is not None:
                self._disarm()
            else:
                self._choose([])
            return
        if command == "disarm":
            self._disarm()
            return
        self._act(command)

    def _act(self, command: str) -> None:
        """The commands that act: selection walking, values, the clipboard, the edits."""
        self._doing = command
        word, _space, argument = command.partition(" ")
        if word == "value":
            self._value(int(argument))
        elif word == "add":
            self._add_letter(argument)
        elif word == "bar":
            self.bars.act(argument)
        elif command in _ANYTIME:
            _ANYTIME[command](self)
        elif command == "rest" and self.bars.scope is not None:
            self.bars.act("delete")  # Delete on a bar's selection takes the bar out (ADR 9 §6)
        elif self.selected is not None:
            self._on_selection(command, *self.selected)
        elif staff_tools.armable(command):  # e.g. Lyrics with nothing selected: arm it
            self._arm(command)
        else:
            self._explain(_("Click a note first, then choose what to do with it"))

    @property
    def situation(self) -> str:
        """What a click on the staff does now, in words; empty while a practice run goes on."""
        if self.locked:
            return ""
        at_bars = self.armed is None or self.armed in ("bar one", "bar all")
        if at_bars and (words := self.bars.words()):
            return words  # Delete would take these bars out
        reading = self.state is ScoreState.READ
        return staff_tools.situation(reading, self.armed, self.anchor is not None)

    def set_state(self, state: ScoreState) -> None:
        """Be in Read or Edit."""
        if state is self.state:
            return
        self.state = state
        if state is ScoreState.READ:
            self._disarm()  # switching to Read stops the armed tool (ADR 9 §3)
        self.state_changed.emit(state)

    def toggle_edit_state(self) -> None:
        """Switch between Read and Edit, with 'E' (ED1, ADR 9 §1)."""
        self.set_state(ScoreState.READ if self.state is ScoreState.EDIT else ScoreState.EDIT)

    def _on_selection(self, command: str, event_id: int, note: int) -> None:
        """Apply a command to the selection: all of it, or the one note clicked."""
        word, _space, argument = command.partition(" ")
        if command in staff_tools.STEPS:
            self._step(staff_tools.STEPS[command], event_id, note)
        elif word == "rest":
            self._make_rest(argument, event_id)
        elif word in ("clef", "key", "time"):
            self._edit(insert_command, event_id, f"\\{word} {argument}")
        elif word == "tempo":
            self._edit(set_tempo, event_id, *staff_tools.tempo_of(argument))
        elif command in _ON_NOTE:
            _ON_NOTE[command](self, event_id)
        else:
            self._marking(command)

    def _make_rest(self, value: str, event_id: int) -> None:
        """Turn the selection into a rest, or write a rest of ``value`` in each place."""
        if value:
            self._apply(rest_of, Duration(int(value)))
        elif len(self.chosen) > 1:
            self._edit(delete_many, list(self.chosen), keep=True)
        else:
            self._edit(to_rest, event_id)

    def _step(self, steps: int, event_id: int, note: int) -> None:
        """Move the whole selection, or the one note clicked, by staff steps."""
        if len(self.chosen) > 1:
            self._edit(move_many, list(self.chosen), steps, keep=True)
        else:
            self._edit(move, event_id, max(note, 0), steps)

    def _marking(self, command: str) -> None:
        """Accidentals, dots, articulations and dynamics, for every selected note."""
        # One selected chord: the accidental goes on the note that was clicked.
        one = self.selected[1] if self.selected and len(self.chosen) == 1 else -1
        found = staff_tools.marking_edit(command, one)
        if found is not None:
            make, arguments = found
            self._apply(make, *arguments)

    def _apply(self, make: Callable[..., TextEdit], *arguments: object) -> None:
        """Make the same change to every selected note: one step for Undo."""
        if self._refused():
            return
        keys = self._keys(self.chosen)
        with self._editor.grouped(staff_tools.deed(make, self._doing)):
            for key in sorted(keys, reverse=True):  # later notes first, so earlier ones stay put
                ids = self._ids_of([key])
                if not ids:
                    continue
                try:
                    edit = make(self._document(), ids[0], *arguments)
                except EditError as error:
                    self._explain(_(str(error)))
                    continue
                self._editor.apply_edit(edit)
                self._read()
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
        if command == "duplicate" and self.bars.scope is not None:
            self.bars.act("duplicate")  # a bar's selection duplicates whole bars (ADR 9 §6)
            return
        try:
            self.clips = copy_events(self._document(), self.chosen)
        except EditError as error:
            self._explain(_(str(error)))
            return
        QApplication.clipboard().setText(clips_text(self.clips))
        self.selection_changed.emit()
        if command == "cut":
            self._edit(delete_many, list(self.chosen), keep=True)
        elif command == "duplicate":
            order = {e.id: e.onset for e in self._document().score.events()}
            self._paste(max(self.chosen, key=lambda i: order[i]))
        else:
            count = len(self.clips)
            self._flash(n_("Copied {count}", "Copied {count}", count).format(count=count))

    def _paste(self, event_id: int | None) -> None:
        if event_id is None:
            self._explain(_("Click a note first: pasted notes go after it"))
        else:
            self._edit(paste_after, event_id, self.clips)

    def transpose(self, interval: Interval, whole: bool) -> None:
        """Transpose the selection, or every note of the score, by an interval."""
        self._catch_up()
        if not whole and not self.chosen:
            self._explain(_("Select some notes first, or transpose the whole score"))
            return
        self._doing = "transpose"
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
            self._explain(_("Click a note first; new notes are written after it"))
            return
        pitch = letter_pitch(self._staff_of(event), event, letter)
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
        pitch = dragged_pitch(self._staff_of(event), event, event.notes[note].pitch, steps)
        self._flash(shown(pitch))
        self._play(pitch)

    def _place_clicked(self, place: Place) -> None:
        """A click on bare staff: the armed tool applies; at rest it clears the selection."""
        if self.armed is not None:
            if self.armed in ("move",):
                return  # the hand only grabs notes; empty space does nothing
            if self.armed in ("bar one", "bar all"):
                shift = QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier
                self.bars.select_at(place, self.armed == "bar one", bool(shift))
                return
            if self.armed.startswith("value "):
                self._write_at(place, Duration(int(self.armed.split()[1])))
                return
            here = sounding_at(self._document().score, place)
            if here is None:
                # A span's anchor waits through a click off a note; whether such a click
                # should clear it instead is undecided (Iago, 2026-11-28) — flip here.
                self._explain(_("Click a note: there is no music there"))
                return
            self._stamp_one(self.armed, here.id, 0 if here.notes else -1)
            return
        self._choose([])
        if self.state is ScoreState.READ:
            # Read: a click sets where Play starts. Edit: the cursor never moves (ADR 9 §1).
            self._view.set_cursor(place.position)
            self.seek(place.position)  # or the next tick puts the cursor back where playback is

    def _dropped(self, command: str, event_id: int, note: int, place: Place | None) -> None:
        """A symbol dropped is placed once and becomes the armed tool (ADR 9 §4)."""
        word, _space, argument = command.partition(" ")
        if word == "value" and place is not None and (event_id < 0 or note < 0):
            self._write_at(place, Duration(int(argument)))
            self._arm(command)
            return
        if event_id < 0 and place is not None and word in ("key", "clef", "time"):
            here = sounding_at(self._document().score, place)  # dropped anywhere in a bar
            event_id, note = (here.id, 0) if here is not None else (-1, -1)
        if event_id < 0:
            self._explain(_("Drop it on a note"))
            return
        self._arm(command)  # arming first: a drop in View passes into Edit, as a click does
        self._stamp_one(command, event_id, note)

    def _write_at(self, place: Place, duration: Duration) -> None:
        """A note at a place on the staff: into a rest there, onto a note there, or at the end."""
        score = self._document().score
        if place.staff >= len(score.staves):
            return
        writing = writing_at(score.staves[place.staff], place, duration)
        if writing is None:
            self._explain(_("Write the first note of a staff in the text"))
            return
        self._doing = f"value {duration.log2}"
        self._edit(writing.make, *writing.arguments)
        if writing.cut_short:
            self._explain(_("Only the rest's own length fits there"))
        self._play(writing.pitch)

    # Making the edit ------------------------------------------------------------------------

    def _explain(self, words: str) -> None:
        """Say why nothing, or not all, was done: at the hand, where one looks, and in the bar."""
        self._flash(words)
        self._view.tell(words)

    def _refused(self) -> bool:
        """Whether edits are refused now, saying why: Read state, or a practice run going on."""
        if self.state is ScoreState.READ:
            self._explain(_("Press E to change the score"))
            return True
        if self.locked:
            self._explain(_("Stop practicing to change the score"))
        return self.locked

    def _make_and_apply(self, make: Callable[..., TextEdit], *arguments: object) -> TextEdit | None:
        """Make one edit of the text and read the score again; None when it was refused."""
        if self._refused():
            return None
        try:
            edit = make(self._document(), *arguments)
        except EditError as error:
            self._explain(_(str(error)))
            return None
        self._editor.apply_edit(edit, staff_tools.deed(make, self._doing))
        self._reread()
        return edit

    def _edit(self, make: Callable[..., TextEdit], *arguments: object, keep: bool = False) -> None:
        """Make one edit; with ``keep`` the selected notes stay selected afterwards."""
        keys = self._keys(self.chosen) if keep else []
        edit = self._make_and_apply(make, *arguments)
        if edit is None:
            return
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
    "rehearsal": lambda editor, event: editor._edit(toggle_rehearsal, event),
    # Both open their text box on the selected note (the box is the same widget shape).
    "lyrics": lambda editor, event: editor.lyrics_requested.emit(event),
    "chord": lambda editor, event: editor.chord_requested.emit(event),
}
"""The commands that are a word alone and apply to the selected note."""
