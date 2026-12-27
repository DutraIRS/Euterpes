"""Arm, then apply: the staff's tools as a touch screen uses them (ADR 9 §3-4).

Every changing tool arms first and stays armed; each tap then says where it applies, and the
selection is never consulted. Only the selection commands (Cut, Copy, Paste, Delete and
Duplicate) act on the notes chosen, and they never arm. The interface finds what was tapped;
here the score's text is changed.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.editing import tools, writing
from euterpes.core.editing.bar_tools import (
    CLICK_A_BAR,
    NO_BAR,
    ONE_BAR,
    SOME_BARS,
    BarHost,
    BarTools,
)
from euterpes.core.engraving import Place
from euterpes.core.lilypond import Document, parse
from euterpes.core.lilypond.commands import COPIED, Outcome, each, once, run, run_between
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.lyric_edits import find_singable_note, set_syllable, singable_notes
from euterpes.core.lilypond.note_edits import (
    Clip,
    EditError,
    fill_rest,
    insert_after,
    move,
    move_in_time,
    move_many,
    move_to_staff,
    set_text_mark,
)
from euterpes.core.model import Event, EventKind, Score
from euterpes.core.text import N_

NOTHING_ARMED = N_("Nothing armed: a tap selects")
SPAN_LAST = N_("Now tap the note it ends on")
NO_MUSIC = N_("Tap a note: there is no music there")
CUT_SHORT = N_("Only the rest's own length fits there")
EMPTY_STAFF = N_("Write the first note of a staff in the text")
OWN_VOICE = N_("Drop the note on a note or rest of its own voice to move it in time")
SELECTED = "{count} selected"
"""Said when a box drawn chooses notes, counted in its plural."""

LYRICS, CHORD = "lyrics", "chord"
"""The tools that open a box on the note tapped, to type its words."""

_TYPE = {
    LYRICS: N_("Type the syllable; Space for the next note, - to join, Enter to stop"),
    CHORD: N_("Type the chord, Am7 for example; Enter to stop"),
}
_NOT_SUNG = {
    LYRICS: N_("Tap a note that takes its own syllable"),
    CHORD: N_("Tap a note that takes its own chord"),
}

MOVE = "move"
"""The Move tool's command: the only tool that drags a note."""

REPEATS = tools.REPEATS
"""The repeat tools: over the bars from the first note tapped to the last."""


BAR_TOOLS = ("bar one", "bar all")
"""The Bar tools: bars of the staff tapped, or of every staff."""

_BY_TOUCH = {
    ONE_BAR: N_("Bar {number} of {count}"),
    SOME_BARS: N_("Bars {first} to {last}"),
    CLICK_A_BAR: N_("Tap inside a bar to select it"),
    NO_BAR: N_("Tap a bar with a Bar tool first, or select a note in it"),
    "Click a note first, then choose what to do with it": N_(
        "Tap a note first, then choose what to do with it"
    ),
    "Take the whole octave sign: click its first and last note": N_(
        "Take the whole octave sign: tap its first and last note"
    ),
}
"""The desktop's words a touch screen says otherwise: without its keys, a tap for a click."""


def _english(text: str) -> str:
    return text


def _counted_in_english(singular: str, plural: str, count: int) -> str:
    return singular if count == 1 else plural


def arms(command: str) -> bool:
    """Whether a command is a tool of the app: all that change the score at a place tapped."""
    word = command.partition(" ")[0]
    return (
        command == MOVE
        or command in BAR_TOOLS
        or command in tools.STEPS
        or command in REPEATS
        or word in ("value", "add")
        or tools.armable(command)
    )


def _spans(command: str) -> bool:
    """Whether a tool takes a first note and a last one."""
    return tools.is_span(command)


@dataclass(frozen=True, slots=True)
class Entry:
    """A box open on a note: for its syllable or its chord name, holding what it has."""

    kind: str
    event: int
    text: str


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
        entry: The box open to type words on a note, or None.
    """

    text: str
    chosen: list[int]
    armed: str | None
    waiting: bool
    message: str = ""
    sound: int | None = None
    entry: Entry | None = None


class ArmedTools:
    """The tool in the hand and the notes selected, over a score's text.

    Call :meth:`open` with the text as it is now, then one gesture or command, then
    :meth:`done`. ``translate`` and ``count`` (as gettext's and ngettext's) put what is told in
    the player's language; without them it is English.
    """

    def __init__(
        self,
        translate: Callable[[str], str] = _english,
        count: Callable[[str, str, int], str] = _counted_in_english,
    ) -> None:
        self._translate, self._count = translate, count
        self.armed: str | None = None
        self.chosen: list[int] = []
        self.entry: Entry | None = None
        """The box open on a note while its words are typed."""
        self._note = -1
        self._anchor: int | None = None
        self._clips: list[Clip] = []
        self._text = ""
        self._document: Document | None = None
        self._message = ""
        self._sound: int | None = None
        self.bars = BarTools(
            BarHost(
                lambda: self._read,
                self._say,
                self._say,
                lambda: self.chosen,
                self._choose_bars,
                self._edit_bars,
                lambda: None,
                self._words,
            )
        )
        """The bars chosen with a Bar tool, and what is done to them."""

    def open(self, text: str) -> None:
        """Take the score's text; a text changed elsewhere forgets the notes chosen."""
        self._message, self._sound = "", None
        if text != self._text or self._document is None:
            self._change(text)
            self.chosen, self._anchor, self.entry = [], None, None
            self.bars.forget()

    def done(self) -> Done:
        """What the gestures since :meth:`open` did."""
        return Done(
            self._text,
            list(self.chosen),
            self.armed,
            self._anchor is not None,
            self._message,
            self._sound,
            self.entry,
        )

    # The tools --------------------------------------------------------------------------

    def tool(self, command: str) -> None:
        """A palette symbol or button: arm it, stop it if armed, or do it to the selection."""
        self.entry = None
        if command == self.armed:
            self.stop()
            self._tell(NOTHING_ARMED)
        elif arms(command):
            self.armed, self._anchor = command, None
            self.bars.forget()
        else:
            self.command(command)

    def stop(self) -> None:
        """Put the armed tool down, and close a box left open."""
        self.armed, self._anchor, self.entry = None, None, None
        self.bars.forget()

    # Taps and sweeps --------------------------------------------------------------------

    def writes(self) -> bool:
        """Whether a tap writes a note: the value tool is armed."""
        return self.armed is not None and self.armed.startswith("value ")

    @property
    def value(self) -> Duration:
        """The note value in hand while a tap writes (see :meth:`writes`)."""
        return Duration(int((self.armed or "").split()[1]))

    def press(self, event_id: int, note: int, extend: bool = False) -> None:
        """A tap on a note or a rest (``note`` -1); ``extend`` adds it to the selection."""
        self.entry = None  # a box left open closes, writing nothing
        event = self._event(event_id)
        if event is None:
            return
        if self.armed in BAR_TOOLS:
            self.bars.select_of(event_id, self.armed == "bar one", reach=extend)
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

    def place(self, place: Place | None, extend: bool = False) -> None:
        """A tap on the bare staff, or off the music (None); ``extend`` reaches a bar out."""
        if self.armed in BAR_TOOLS:
            if place is not None:
                self.bars.select_at(place, self.armed == "bar one", reach=extend)
        elif self.armed is None:
            self.chosen = []
        elif place is None or self.armed == MOVE:
            return
        elif self.writes():
            self._write(place, self.value)
        else:
            here = writing.sounding_at(self.score, place)
            if here is None:
                self._tell(NO_MUSIC)
            else:
                self._stamp(self.armed, here.id, 0 if here.notes else -1)

    def sweep(self, ids: Sequence[int], extend: bool = False) -> None:
        """A box drawn over notes: an armed tool works on them all; at rest it selects."""
        order = {e.id: (e.onset, e.id) for e in self.score.events()}
        found = sorted((i for i in ids if i in order), key=lambda i: order[i])
        armed = self.armed
        if armed in BAR_TOOLS:
            if found:  # the bars of the first to the last note swept, in the tool's scope
                self.bars.select_of(found[0], armed == "bar one")
                self.bars.select_of(found[-1], armed == "bar one", reach=True)
            return
        if armed is not None and found:
            if _spans(armed):
                self._span(armed, found)
                return
            if armed in tools.STEPS:
                self._make(move_many, found, tools.STEPS[armed])
                return
            if tools.sweepable(armed):
                stamp = tools.stamp_edit(armed)
                if stamp is not None:
                    self._take(each(self._text, found, stamp[0], *stamp[1]))
                return
        self.chosen = list(dict.fromkeys([*self.chosen, *found] if extend else found))
        self._note = -1
        many = len(self.chosen)
        if found and many > 1:  # one alone is lit, which says as much
            self._message = self._count(SELECTED, SELECTED, many).format(count=many)

    # The Move tool ----------------------------------------------------------------------

    @property
    def score(self) -> Score:
        """The score of the text opened, to find where a drag lands."""
        return self._read.score

    @property
    def _read(self) -> Document:
        assert self._document is not None, "open() comes first"
        return self._document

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
                self._tell(str(error))
        else:
            self._make(move, event_id, note, steps)

    def shift(self, event_id: int, position: Fraction, note: int = -1, steps: int = 0) -> None:
        """A note dragged sideways: onto the note or rest of its voice at that beat.

        The selection goes with it when it is part of one, and ``steps`` moves the pitch too.
        """
        score = self.score
        home = writing.home_voice(score, event_id)
        if home is None:
            return
        target = writing.beat_target(score, event_id, position)
        if target is None:
            self._tell(OWN_VOICE)
            return
        if target.id == event_id:
            if steps and note >= 0:
                self.drag(event_id, note, steps)  # still on its beat: the pitch alone
            return
        events = score.staves[home[0]].voices[home[1]].events
        source = next(e for e in events if e.id == event_id)
        block = tuple(self.chosen) if event_id in self.chosen and len(self.chosen) > 1 else ()
        moved = [e for e in events if e.id in (block or (event_id,))]
        landing = {e.onset + target.onset - source.onset for e in moved}
        only = note if note >= 0 else None
        if not self._make(move_in_time, event_id, target.id, steps, only, block):
            return
        after = self.score
        if home[0] < len(after.staves) and home[1] < len(after.staves[home[0]].voices):
            landed = [
                e.id
                for e in after.staves[home[0]].voices[home[1]].events
                if e.onset in landing and e.notes
            ]
            if landed:
                self.chosen = landed  # the moved notes stay selected, where they went

    # The Bar tools ----------------------------------------------------------------------

    def insert_bar(self, index: int, staff: int | None) -> None:
        """A ⊕ was tapped: an empty bar there."""
        self.bars.insert_at(index, staff)

    def drop_bar(self, source: int, target: int, staff: int) -> None:
        """A bar was dragged onto another: it, or the bars chosen with it, moves there."""
        if self.armed in BAR_TOOLS:
            self.bars.dropped(source, target, staff if self.armed == "bar one" else None)

    def _choose_bars(self, ids: list[int]) -> None:
        self.chosen = list(ids)

    def _say(self, words: str) -> None:
        """What the Bar tools tell, already in the player's words (through :meth:`_words`)."""
        self._message = words

    def _words(self, message: str) -> str:
        """A message marked for translation, worded for a touch screen, in the player's language."""
        return self._translate(_BY_TOUCH.get(message, message))

    def _tell(self, message: str) -> None:
        self._message = self._words(message)

    def _edit_bars(self, make: Callable[..., TextEdit], *arguments: object) -> TextEdit | None:
        """Make an edit of whole bars; None, saying why, when it is refused."""
        try:
            edit = make(self._read, *arguments)
        except EditError as error:
            self._tell(str(error))
            return None
        self._change(edit.apply(self._text))
        self.chosen = []
        return edit

    # The selection commands -------------------------------------------------------------

    def command(self, command: str) -> None:
        """Do a command that needs a selection (the clipboard, Delete, the Bar menu)."""
        word, _space, argument = command.partition(" ")
        if word == "bar":
            self.bars.act(argument)
            return
        if command in ("delete", "duplicate") and self.bars.scope is not None:
            self.bars.act(command)  # on bars chosen, whole bars go or are copied
            return
        try:
            asked = "rest" if command == "delete" else command
            outcome = run(self._text, asked, self.chosen, max(self._note, 0), self._clips)
        except EditError as error:
            self._tell(str(error))
            return
        if outcome.clips:
            self._clips = outcome.clips
        self._take(outcome)

    # Typing words -----------------------------------------------------------------------

    def type_word(self, text: str, hyphen: bool = False, step: int = 0) -> None:
        """Write what the box holds on its note, then go on ``step`` notes (0: close it).

        Each word is one edit of the text. ``hyphen`` joins a syllable to the next one; an
        empty text takes away what the note had.
        """
        entry = self.entry
        if entry is None:
            return
        self.entry = None
        notes = singable_notes(self._read, entry.event)
        if entry.event not in notes:
            return
        index = notes.index(entry.event)
        words = text.strip()
        if words or entry.text:  # an empty box on a bare note writes nothing
            make = set_syllable if entry.kind == LYRICS else set_text_mark
            arguments = (words, hyphen) if entry.kind == LYRICS else (words,)
            try:
                change = make(self._read, entry.event, *arguments)
            except EditError as error:
                self._tell(str(error))
                return
            self._change(change.apply(self._text))
            notes = singable_notes(self._read, notes[0]) or notes  # ids after reading again
        target = index + step
        if step and 0 <= target < len(notes):
            self._open_entry(entry.kind, notes[target])

    def _open_entry(self, kind: str, event_id: int) -> None:
        """Open the box on a note, or on the one that sings it (a slur, a tie, a rest)."""
        _notes, target = find_singable_note(self._read, event_id)
        event = None if target is None else self._event(target)
        if event is None:
            self._tell(_NOT_SUNG[kind])
            return
        if kind == LYRICS:
            held = event.lyrics[0].text if event.lyrics else ""
        else:
            held = next((t.text for t in event.texts if not t.below), "")
        self.entry = Entry(kind, event.id, held)
        self.chosen, self._note = [event.id], -1

    # Making the edit --------------------------------------------------------------------

    def _stamp(self, command: str, event_id: int, note: int) -> None:
        """Apply the armed tool to the tapped note; the tool stays armed.

        Lyrics and chord names open their box and put the tool down, as on the desktop.
        """
        if command in _TYPE:
            self.armed = None
            self._open_entry(command, event_id)
            if self.entry is not None:
                self._tell(_TYPE[command])  # said as the box opens, not note by note
            return
        if command in tools.STEPS:
            self._step(event_id, note, tools.STEPS[command])
            return
        if command.startswith("add "):
            self._add_letter(event_id, command.removeprefix("add "))
            return
        if _spans(command):
            if self._anchor is None:
                self._anchor, self.chosen = event_id, [event_id]
                self._tell(SPAN_LAST)
                return
            anchor, self._anchor = self._anchor, None
            self._span(command, run_between(self.score, anchor, event_id))
            return
        found = tools.click_edit(command, note)
        if found is not None:
            self._make(found[0], event_id, *found[1])
            self._note = note

    def _span(self, command: str, ids: list[int]) -> None:
        self._anchor = None
        make, arguments = tools.span_edit(command)
        self._make(make, ids, *arguments)

    def _step(self, event_id: int, note: int, steps: int) -> None:
        """Move the tapped note of an event along its staff."""
        which = max(note, 0)
        if self._make(move, event_id, which, steps):
            moved = self._event(self.chosen[-1]) if self.chosen else None
            if moved is not None:
                self._hear(moved, which)

    def _add_letter(self, event_id: int, letter: str) -> None:
        """Write the note named by a letter after the tapped one, as long as it."""
        event = self._event(event_id)
        if event is None:
            return
        staff = next(s for s in self.score.staves for v in s.voices if event in v.events)
        pitch = writing.letter_pitch(staff, event, letter)
        make = insert_after if event.kind is EventKind.NOTE else fill_rest
        if self._make(make, event.id, pitch, event.duration):
            self._sound = pitch.midi

    def _write(self, place: Place, duration: Duration) -> None:
        staves = self.score.staves
        if place.staff >= len(staves):
            return
        found = writing.writing_at(staves[place.staff], place, duration)
        if found is None:
            self._tell(EMPTY_STAFF)
            return
        if self._make(found.make, *found.arguments):
            self._sound = found.pitch.midi
            if found.cut_short:
                self._tell(CUT_SHORT)

    def _make(self, make: Callable[..., TextEdit], *arguments: object) -> bool:
        """Make one edit of the text; False, saying why, when it is refused."""
        try:
            self._take(once(self._text, make, *arguments))
        except EditError as error:
            self._tell(str(error))
            return False
        return True

    def _take(self, outcome: Outcome) -> None:
        self._change(outcome.text)
        self.chosen = list(outcome.chosen)
        if outcome.message == COPIED:
            kept = len(outcome.clips)
            self._message = self._count(COPIED, COPIED, kept).format(count=kept)
        elif outcome.message:
            self._tell(outcome.message)

    def _change(self, text: str) -> None:
        self._text = text
        self._document = parse(text)

    def _event(self, event_id: int) -> Event | None:
        return next((e for e in self.score.events() if e.id == event_id), None)

    def _hear(self, event: Event, note: int) -> None:
        if event.notes and 0 <= note < len(event.notes):
            self._sound = event.notes[note].pitch.midi
