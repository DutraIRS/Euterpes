"""What each tool of the staff does: which arm, which sweep, and the edit each one makes."""

from __future__ import annotations

from collections.abc import Callable

from euterpes.core.duration import Duration
from euterpes.core.lilypond.commands import altered
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import (
    GRACE_KINDS,
    add_grace,
    insert_command,
    make_triplet,
    rest_of,
    set_bar_line,
    set_duration,
    set_dynamic,
    set_pedal,
    set_tempo,
    span_hairpin,
    span_line,
    span_ottava,
    span_slur,
    toggle_dot,
    toggle_finger,
    toggle_hairpin,
    toggle_mark,
    toggle_rehearsal,
    toggle_reminder,
    toggle_text_mark,
    toggle_tremolo,
)
from euterpes.core.lilypond.twin_edits import span_twin
from euterpes.core.lilypond.voice_edits import add_voice
from euterpes.i18n import _

type Edit = tuple[Callable[..., TextEdit], tuple]
"""A function of :mod:`note_edits` and the arguments it takes after the document and the note."""

STEPS = {"up": 1, "down": -1, "octave up": 7, "octave down": -7}
"""The commands that move a note along the staff, in half spaces."""

_ALTERS = frozenset({"sharp", "flat", "double sharp", "double flat", "natural"})
REMINDERS = {"reminder": "!", "courtesy": "?"}
_PER_NOTE: dict[str, Callable[..., TextEdit]] = {
    "mark": toggle_mark,
    "hairpin": toggle_hairpin,
    "dynamic": set_dynamic,
    "pedal": set_pedal,
    "text": toggle_text_mark,
    "tremolo": toggle_tremolo,
}
_STAMP_SINGLE: dict[str, Edit] = {
    "dot": (toggle_dot, ()),
    "triplet": (make_triplet, ()),
    "voice": (add_voice, ()),
    **{kind: (add_grace, (kind,)) for kind in GRACE_KINDS},
}
"""The armed tools of one word: the edit they make on a clicked note."""


def tempo_of(argument: str) -> tuple[str, int | None]:
    """The word and number of a ``tempo`` command: ``132 Allegro``, ``- Allegro``, ``96``."""
    number, _space, word = argument.partition(" ")
    return word.strip(), int(number) if number.isdigit() else None


_STAMP_WORDS: dict[str, tuple[Callable[..., TextEdit], Callable[[str, str], tuple]]] = {
    "value": (set_duration, lambda _w, a: (Duration(int(a)),)),
    "rest": (rest_of, lambda _w, a: (Duration(int(a)),)),
    "clef": (insert_command, lambda w, a: (f"\\{w} {a}",)),
    "key": (insert_command, lambda w, a: (f"\\{w} {a}",)),
    "time": (insert_command, lambda w, a: (f"\\{w} {a}",)),
    "tempo": (set_tempo, lambda _w, a: tempo_of(a)),
    "mark": (toggle_mark, lambda _w, a: (a,)),
    "dynamic": (set_dynamic, lambda _w, a: (a,)),
    "pedal": (set_pedal, lambda _w, a: (a,)),
    "text": (toggle_text_mark, lambda _w, a: (a,)),
    "tremolo": (toggle_tremolo, lambda _w, a: (a,)),
    "finger": (toggle_finger, lambda _w, a: (a,)),
    "barline": (set_bar_line, lambda _w, a: (a,)),
}
"""The armed tools of a word and an argument: the edit, and its arguments from the command."""

SPANS = ("hairpin", "legato", "ottava", "line", "twin")
"""The tools that mark a run of notes: armed, they take its first and last note."""

_ARMABLE = _ALTERS | frozenset(
    {"reminder", "courtesy", "dot", "legato", "lyrics", "chord", "rehearsal", "triplet", "voice"}
    | set(GRACE_KINDS)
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
        "line",
        "twin",
        "tremolo",
        "finger",
        "barline",
    }
)
_SWEEPABLE_WORDS = frozenset({"mark", "dynamic", "text", "pedal", "value", "tremolo", "finger"})


def stamp_edit(command: str) -> Edit | None:
    """The single-event edit an armed tool makes on a clicked note, and its arguments."""
    word, _space, argument = command.partition(" ")
    if command in _ALTERS:
        return altered, (command,)
    if command in REMINDERS:
        return toggle_reminder, (REMINDERS[command],)
    if command in _STAMP_SINGLE:
        return _STAMP_SINGLE[command]
    if command == "rehearsal":
        return toggle_rehearsal, ()
    if word in _STAMP_WORDS:
        factory, arguments = _STAMP_WORDS[word]
        return factory, arguments(word, argument)
    return None


def click_edit(command: str, note: int) -> Edit | None:
    """The edit of an armed tool clicked on one note of an event (-1 for a rest)."""
    found = stamp_edit(command)
    if found is None:
        return None
    make, arguments = found
    if make in (altered, toggle_finger):
        return make, (*arguments, max(note, 0))  # one note of a chord, the clicked one
    if make is toggle_reminder and note >= 0:
        return make, (*arguments, note)
    return found


def marking_edit(command: str, note: int) -> Edit | None:
    """The accidental, dot, fingering or mark a command writes on a selected note.

    ``note`` is the one note of a chord it goes on, or -1 for the event as a whole.
    """
    word, _space, argument = command.partition(" ")
    which = (note,) if note >= 0 else ()
    if command in _ALTERS:
        return altered, (command, *which)
    if command in REMINDERS:
        return toggle_reminder, (REMINDERS[command], *which)
    if command == "dot":
        return toggle_dot, ()
    if word == "finger":
        return toggle_finger, (argument, *which)
    if word in _PER_NOTE:
        return _PER_NOTE[word], (argument,)
    return None


def span_edit(command: str) -> Edit:
    """The edit of a span tool over a run of notes: a hairpin, slur, octave sign or line."""
    word, _space, argument = command.partition(" ")
    if word == "hairpin":
        return span_hairpin, (argument,)
    if word == "line":
        return span_line, (argument,)
    if word == "twin":
        return span_twin, ()
    if word == "ottava":
        return span_ottava, (int(argument),)
    return span_slur, ()


def armable(command: str) -> bool:
    """Whether a command is a tool that arms and waits for the notes it applies to."""
    return command in _ARMABLE or command.partition(" ")[0] in _ARMABLE_WORDS


def sweepable(command: str) -> bool:
    """Whether an armed tool works on a swept bunch: the point tools (ADR 9 §4)."""
    word = command.partition(" ")[0]
    return (
        word in _SWEEPABLE_WORDS or command in _ALTERS or command in REMINDERS or command == "dot"
    )


def hint(command: str) -> str:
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
    if command.partition(" ")[0] in SPANS:
        return _("Click the note it starts on, then the one it ends on (Esc to cancel)")
    return _("Armed: {tool} — click notes to apply (Esc or the icon to stop)").format(tool=command)
