"""Arm, then apply: the staff's tools as a touch screen uses them (ADR 9 §3-4).

A changing tool arms first and stays armed; each tap then says where it applies, and the
selection is never consulted. The selection commands (the clipboard, Delete, moving a pitch,
repeats, writing a note by its letter) act on the notes chosen and never arm. The interface
finds what was tapped; here the score's text is changed.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.editing import tools, writing
from euterpes.core.engraving import Place
from euterpes.core.lilypond import Document, parse
from euterpes.core.lilypond.commands import Outcome, each, once, run, run_between
from euterpes.core.lilypond.note_edits import (
    Clip,
    EditError,
    fill_rest,
    insert_after,
    move,
    move_in_time,
    move_many,
    move_to_staff,
)
from euterpes.core.model import Event, EventKind, Score

NOTHING_ARMED = "Nothing armed: a tap selects"
SPAN_LAST = "Now tap the note it ends on"
NO_MUSIC = "Tap a note: there is no music there"
CUT_SHORT = "Only the rest's own length fits there"
EMPTY_STAFF = "Write the first note of a staff in the text"
OWN_VOICE = "Drop the note on a note or rest of its own voice to move it in time"

MOVE = "move"
"""The Move tool's command: the only tool that drags a note."""


@dataclass(frozen=True, slots=True)
class Done:
    """What a gesture or a command did.

    Attributes:
        text: The score's text afterwards.
        chosen: The notes selected afterwards, the primary one last.
        armed: The armed tool's command, or None.
        waiting: Whether a span tool has its first note and waits for its last.
        message: What to tell the player, or empty.
        sound: A note to be heard, as a MIDI pitch, or None.
    """

    text: str
    chosen: list[int]
    armed: str | None
    waiting: bool
    message: str = ""
    sound: int | None = None


class ArmedTools:
    """The tool in the hand and the notes selected, over a score's text.

    Call :meth:`open` with the text as it is now, then one gesture or command, then
    :meth:`done`.
    """

    def __init__(self) -> None:
        self.armed: str | None = None
        self.chosen: list[int] = []
        self._note = -1
        self._anchor: int | None = None
        self._clips: list[Clip] = []
        self._text = ""
        self._document: Document | None = None
        self._message = ""
        self._sound: int | None = None

    def open(self, text: str) -> None:
        """Take the score's text; a text changed elsewhere forgets the notes chosen."""
        self._message, self._sound = "", None
        if text != self._text or self._document is None:
            self._change(text)
            self.chosen, self._anchor = [], None

    def done(self) -> Done:
        """What the gestures since :meth:`open` did."""
        return Done(
            self._text,
            list(self.chosen),
            self.armed,
            self._anchor is not None,
            self._message,
            self._sound,
        )

    # The tools --------------------------------------------------------------------------

    def tool(self, command: str) -> None:
        """A palette symbol or button: arm it, stop it if armed, or do it to the selection."""
        if command == self.armed:
            self.stop()
            self._message = NOTHING_ARMED
        elif command == MOVE or command.startswith("value ") or tools.armable(command):
            self.armed, self._anchor = command, None
        else:
            self.command(command)

    def stop(self) -> None:
        """Put the armed tool down."""
        self.armed, self._anchor = None, None

    # Taps and sweeps --------------------------------------------------------------------

    def writes(self) -> bool:
        """Whether a tap writes a note: the value tool is armed."""
        return self.armed is not None and self.armed.startswith("value ")

    def press(self, event_id: int, note: int, extend: bool = False) -> None:
        """A tap on a note or a rest (``note`` -1); ``extend`` adds it to the selection."""
        event = self._event(event_id)
        if event is None:
            return
        if extend:
            if event_id in self.chosen:
                self.chosen = [i for i in self.chosen if i != event_id]
            else:
                self.chosen, self._note = [*self.chosen, event_id], note
            return
        self._hear(event, note)
        if self.armed in (None, MOVE):
            self.chosen, self._note = [event_id], note
        else:
            self._stamp(self.armed, event_id, note)

    def place(self, place: Place | None) -> None:
        """A tap on the bare staff, or off the music (None)."""
        if self.armed is None:
            self.chosen = []
        elif place is None or self.armed == MOVE:
            return
        elif self.writes():
            self._write(place, Duration(int(self.armed.split()[1])))
        else:
            here = writing.sounding_at(self.score, place)
            if here is None:
                self._message = NO_MUSIC
            else:
                self._stamp(self.armed, here.id, 0 if here.notes else -1)

    def sweep(self, ids: Sequence[int], extend: bool = False) -> None:
        """A box drawn over notes: an armed tool works on them all; at rest it selects."""
        order = {e.id: (e.onset, e.id) for e in self.score.events()}
        found = sorted((i for i in ids if i in order), key=lambda i: order[i])
        armed = self.armed
        if armed is not None and found:
            if armed.partition(" ")[0] in tools.SPANS:
                self._span(armed, found)
                return
            if tools.sweepable(armed):
                stamp = tools.stamp_edit(armed)
                if stamp is not None:
                    self._take(each(self._text, found, stamp[0], *stamp[1]))
                return
        self.chosen = list(dict.fromkeys([*self.chosen, *found] if extend else found))
        self._note = -1
        if found:
            self._message = f"{len(self.chosen)} selected"

    # The Move tool ----------------------------------------------------------------------

    @property
    def score(self) -> Score:
        """The score of the text opened, to find where a drag lands."""
        assert self._document is not None, "open() comes first"
        return self._document.score

    def drag(self, event_id: int, note: int, steps: int, staff: int | None = None) -> None:
        """A note let go after a drag up or down, or onto ``staff``.

        A note of the selection carries the whole of it.
        """
        if self._event(event_id) is None:
            return
        if staff is not None:
            self._make(move_to_staff, event_id, staff, steps)
        elif not steps:
            return
        elif event_id in self.chosen and len(self.chosen) > 1:
            try:
                self._take(once(self._text, move_many, list(self.chosen), steps, keep=self.chosen))
            except EditError as error:
                self._message = str(error)
        else:
            self._make(move, event_id, note, steps)

    def shift(self, event_id: int, position: Fraction) -> None:
        """A note dragged sideways: onto the note or rest of its voice at that beat."""
        score = self.score
        home = writing.home_voice(score, event_id)
        if home is None:
            return
        target = writing.beat_target(score, event_id, position)
        if target is None:
            self._message = OWN_VOICE
            return
        if target.id == event_id or not self._make(move_in_time, event_id, target.id):
            return
        after = self.score
        if home[0] < len(after.staves) and home[1] < len(after.staves[home[0]].voices):
            events = after.staves[home[0]].voices[home[1]].events
            landed = [e.id for e in events if e.onset == target.onset and e.notes]
            if landed:
                self.chosen = landed[:1]  # the moved note stays selected, where it went

    # The selection commands -------------------------------------------------------------

    def command(self, command: str) -> None:
        """Do a command that needs a selection: it never arms."""
        word, _space, argument = command.partition(" ")
        try:
            if word == "add" and self.chosen:
                self._add_letter(argument)
                return
            asked = "rest" if command == "delete" else command
            outcome = run(self._text, asked, self.chosen, max(self._note, 0), self._clips)
        except EditError as error:
            self._message = str(error)
            return
        if outcome.clips:
            self._clips = outcome.clips
        self._take(outcome)

    def _add_letter(self, letter: str) -> None:
        """Write the note named by a letter after the selection, of the armed value if any."""
        event = self._event(self.chosen[-1])
        if event is None:
            return
        staff = next(s for s in self.score.staves for v in s.voices if event in v.events)
        pitch = writing.letter_pitch(staff, event, letter)
        duration = Duration(int(self.armed.split()[1])) if self.writes() else event.duration
        make = insert_after if event.kind is EventKind.NOTE else fill_rest
        self._take(once(self._text, make, event.id, pitch, duration))
        self._sound = pitch.midi

    # Making the edit --------------------------------------------------------------------

    def _stamp(self, command: str, event_id: int, note: int) -> None:
        """Apply the armed tool to the tapped note; the tool stays armed."""
        if command.partition(" ")[0] in tools.SPANS:
            if self._anchor is None:
                self._anchor, self.chosen = event_id, [event_id]
                self._message = SPAN_LAST
                return
            anchor, self._anchor = self._anchor, None
            self._span(command, run_between(self.score, anchor, event_id))
            return
        found = tools.click_edit(command, note)
        if found is not None:
            self._make(found[0], event_id, *found[1])
            self._note = note

    def _span(self, command: str, ids: list[int]) -> None:
        make, arguments = tools.span_edit(command)
        self._anchor = None
        self._make(make, ids, *arguments)

    def _write(self, place: Place, duration: Duration) -> None:
        staves = self.score.staves
        if place.staff >= len(staves):
            return
        found = writing.writing_at(staves[place.staff], place, duration)
        if found is None:
            self._message = EMPTY_STAFF
            return
        if self._make(found.make, *found.arguments):
            self._sound = found.pitch.midi
            if found.cut_short:
                self._message = CUT_SHORT

    def _make(self, make: Callable[..., object], *arguments: object) -> bool:
        """Make one edit of the text; False, saying why, when it is refused."""
        try:
            self._take(once(self._text, make, *arguments))
        except EditError as error:
            self._message = str(error)
            return False
        return True

    def _take(self, outcome: Outcome) -> None:
        self._change(outcome.text)
        self.chosen = list(outcome.chosen)
        if outcome.message:
            self._message = outcome.message

    def _change(self, text: str) -> None:
        self._text = text
        self._document = parse(text)

    def _event(self, event_id: int) -> Event | None:
        return next((e for e in self.score.events() if e.id == event_id), None)

    def _hear(self, event: Event, note: int) -> None:
        if event.notes and 0 <= note < len(event.notes):
            self._sound = event.notes[note].pitch.midi
