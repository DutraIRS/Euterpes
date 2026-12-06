r"""Editing commands for the staff, as plain text edits: what a palette symbol or a key does.

A command is a short string, as :mod:`euterpes.core.symbols` and the keys spell it: ``value 2``,
``sharp``, ``mark staccato``, ``up``, ``rest``, ``key d \major``. :func:`run` makes one on a
selection of the score's text and gives back the new text, the selection to keep and anything to
tell the player. It is pure: the desktop's staff editor and the Android app share it.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from euterpes.core.duration import Duration
from euterpes.core.lilypond import Document, parse
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import (
    GRACE_KINDS,
    Clip,
    EditError,
    add_grace,
    clips_text,
    copy_events,
    delete_many,
    fill_rest,
    insert_after,
    insert_command,
    make_repeat,
    make_triplet,
    move,
    move_many,
    paste_after,
    rest_of,
    set_alteration,
    set_bar_line,
    set_duration,
    set_dynamic,
    set_pedal,
    set_tempo,
    span_hairpin,
    span_line,
    span_ottava,
    span_slur,
    to_rest,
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
from euterpes.core.model import EventKind, Score
from euterpes.core.pitch import Pitch
from euterpes.core.text import N_

COPIED = "Copied {count}"
"""Copy's message: told with the number of notes kept (``len(clips)``), counted in its plural."""

SPANS = ("hairpin", "legato", "ottava", "line", "twin")
"""The command words that mark a run of notes, from its first note to its last."""

STEPS = {"up": 1, "down": -1, "octave up": 7, "octave down": -7}
ALTERS = {"sharp": 1, "flat": -1}
DOUBLES = {"double sharp": 2, "double flat": -2}
REMINDERS = {"reminder": "!", "courtesy": "?"}

Make = Callable[..., TextEdit]


def altered(document: Document, event_id: int, command: str, note: int = 0) -> TextEdit:
    """A sharp, flat or natural for one note: one step more, a double one, or none.

    ``note`` says which note of a chord; the others keep their pitches.

    A natural on a note that has no accidental prints one as a reminder (``!``), or stops.

    Raises:
        EditError: If the event is a rest.
    """
    event = next(e for e in document.score.events() if e.id == event_id)
    if not event.notes:
        raise EditError(N_("Only a note can have an accidental"))
    note = note if 0 <= note < len(event.notes) else 0
    current = event.notes[note].pitch.alter
    if command == "natural" and current == 0:
        return toggle_reminder(document, event_id, "!", note)
    if command in DOUBLES:
        alter = DOUBLES[command]
    else:
        alter = 0 if command == "natural" else max(min(current + ALTERS[command], 2), -2)
    return set_alteration(document, event_id, note, alter)


def per_note(command: str) -> tuple[Make, tuple[object, ...]] | None:
    """The edit a command makes to each selected note in turn, or None for other commands."""
    word, _space, argument = command.partition(" ")
    if command in ALTERS or command in DOUBLES or command == "natural":
        return altered, (command,)
    if command in REMINDERS:
        return toggle_reminder, (REMINDERS[command],)
    found: dict[str, tuple[Make, tuple[object, ...]]] = {
        "triplet": (make_triplet, ()),
        "voice": (add_voice, ()),
        **{kind: (add_grace, (kind,)) for kind in GRACE_KINDS},
        "barline": (set_bar_line, (argument,)),
        "dot": (toggle_dot, ()),
        "tie": (toggle_mark, ("tie",)),
        "value": (set_duration, (Duration(int(argument)),) if argument.isdigit() else ()),
        "mark": (toggle_mark, (argument,)),
        "hairpin": (toggle_hairpin, (argument,)),
        "tremolo": (toggle_tremolo, (argument,)),
        "finger": (toggle_finger, (argument,)),
        "dynamic": (set_dynamic, (argument,)),
        "pedal": (set_pedal, (argument,)),
        "text": (toggle_text_mark, (argument,)),
    }
    if word == "rest" and argument.isdigit():
        return rest_of, (Duration(int(argument)),)
    return found.get(word if word in found else command)


@dataclass(frozen=True, slots=True)
class Outcome:
    """What a command did.

    Attributes:
        text: The score's text afterwards (unchanged if the command was refused).
        chosen: The selected events afterwards.
        message: What to tell the player (a refusal, or :data:`COPIED`), or empty; marked for
            translation, the teller translates it.
        clips: What Copy keeps, to paste later.
    """

    text: str
    chosen: list[int]
    message: str = ""
    clips: list[Clip] = field(default_factory=list)


def _keys(document: Document, ids: Sequence[int]) -> list[tuple[int, int, int]]:
    """Where events are, as (staff, voice, place in the voice): stable across an edit."""
    wanted = set(ids)
    return [
        (staff.number, number, index)
        for staff in document.score.staves
        for number, voice in enumerate(staff.voices)
        for index, event in enumerate(voice.events)
        if event.id in wanted
    ]


def _ids_of(document: Document, keys: Sequence[tuple[int, int, int]]) -> list[int]:
    found = []
    staves = {staff.number: staff for staff in document.score.staves}
    for number, voice, index in keys:
        staff = staves.get(number)
        if (
            staff is not None
            and voice < len(staff.voices)
            and index < len(staff.voices[voice].events)
        ):
            found.append(staff.voices[voice].events[index].id)
    return found


def each(text: str, ids: Sequence[int], make: Make, *arguments: object) -> Outcome:
    """Make the same change to every selected note, later ones first; one undo step."""
    document = parse(text)
    keys = _keys(document, ids)
    refusal = ""
    for key in sorted(keys, reverse=True):
        found = _ids_of(document, [key])
        if not found:
            continue
        try:
            text = make(document, found[0], *arguments).apply(text)
        except EditError as error:
            refusal = str(error)
            continue
        document = parse(text)
    return Outcome(text, _ids_of(document, keys), refusal)


def once(text: str, make: Make, *arguments: object, keep: Sequence[int] = ()) -> Outcome:
    """Make one edit; the notes in ``keep`` stay selected, else the note the edit put in focus."""
    document = parse(text)
    keys = _keys(document, keep)
    edit = make(document, *arguments)
    text = edit.apply(text)
    after = parse(text)
    if keep:
        return Outcome(text, _ids_of(after, keys))
    event = after.event_at(edit.focus) if edit.focus is not None else None
    return Outcome(text, [event.id] if event is not None else [])


_RANGES: dict[str, Callable[[str], tuple[Make, tuple[object, ...]]]] = {
    "ottava": lambda argument: (span_ottava, (int(argument),)),
    "line": lambda argument: (span_line, (argument,)),
    "twin": lambda _argument: (span_twin, ()),
}
"""The tools that work over the run of notes chosen, by their word: the edit and its arguments."""


def run(
    text: str, command: str, chosen: Sequence[int], note: int = 0, clips: Sequence[Clip] = ()
) -> Outcome:
    """Do a command on the selected events (the last is the primary one) of a score's text.

    Raises:
        EditError: If the command cannot be done here; the text is then unchanged.
    """
    if not chosen:
        raise EditError(N_("Click a note first, then choose what to do with it"))
    word, _space, argument = command.partition(" ")
    many = len(chosen) > 1
    if word == "hairpin" and many:
        return once(text, span_hairpin, list(chosen), argument, keep=chosen)
    if word in _RANGES:
        make, arguments = _RANGES[word](argument)
        return once(text, make, list(chosen), *arguments, keep=chosen)
    if command == "legato":
        return once(text, span_slur, list(chosen), keep=chosen)
    found = per_note(command)
    if found is not None:
        return each(text, chosen, found[0], *found[1])
    primary = chosen[-1]
    if command in STEPS:
        if many:
            return once(text, move_many, list(chosen), STEPS[command], keep=chosen)
        return once(text, move, primary, max(note, 0), STEPS[command], keep=chosen)
    if command == "rest":
        return (
            once(text, delete_many, list(chosen), keep=chosen)
            if many
            else once(text, to_rest, primary)
        )
    if command in ("repeat", "endings"):
        return once(text, make_repeat, list(chosen), command == "endings", keep=chosen)
    at_note = _at_note(text, word, argument, primary)
    return at_note if at_note is not None else _clipboard(text, command, chosen, clips)


def _at_note(text: str, word: str, argument: str, primary: int) -> Outcome | None:
    """Clefs, keys, metres, tempo, rehearsal marks and new notes, at the primary note."""
    if word in ("clef", "key", "time"):
        return once(text, insert_command, primary, f"\\{word} {argument}")
    if word == "rehearsal":
        return once(text, toggle_rehearsal, primary)
    if word == "add":
        return once(text, *_letter(parse(text), primary, argument))
    if word == "tempo" and argument:
        return once(text, set_tempo, primary, *tempo_of(argument))
    return None


def run_between(score: Score, first: int, last: int) -> list[int]:
    """Two chosen notes and, when they share a voice, every note between them."""
    for staff in score.staves:
        for voice in staff.voices:
            ids = [e.id for e in voice.events]
            if first in ids and last in ids:
                low, high = sorted((ids.index(first), ids.index(last)))
                return ids[low : high + 1]
    return [first, last]


def tempo_of(argument: str) -> tuple[str, int | None]:
    """The word and number of a ``tempo`` command: ``132 Allegro``, ``- Allegro``, ``96``."""
    number, _space, word = argument.partition(" ")
    return word.strip(), int(number) if number.isdigit() else None


def _clipboard(text: str, command: str, chosen: Sequence[int], clips: Sequence[Clip]) -> Outcome:
    if command == "paste":
        if not clips:
            raise EditError(N_("Copy some notes first"))
        outcome = once(text, paste_after, chosen[-1], list(clips))
        return Outcome(outcome.text, outcome.chosen, clips=list(clips))
    if command not in ("copy", "cut", "duplicate"):
        raise EditError(N_("This command is not available here yet"))
    kept = copy_events(parse(text), list(chosen))
    if command == "copy":
        return Outcome(text, list(chosen), COPIED, kept)
    if command == "cut":
        outcome = once(text, delete_many, list(chosen), keep=chosen)
        return Outcome(outcome.text, outcome.chosen, clips=kept)
    order = {e.id: e.onset for e in parse(text).score.events()}
    outcome = once(text, paste_after, max(chosen, key=lambda i: order[i]), kept)
    return Outcome(outcome.text, outcome.chosen, clips=kept)


def _letter(document: Document, event_id: int, letter: str) -> tuple[Make, int, Pitch, Duration]:
    """The edit that writes the note named by a letter after an event, nearest the note before."""
    event = next(e for e in document.score.events() if e.id == event_id)
    staff = next(s for s in document.score.staves for v in s.voices if event in v.events)
    step = "cdefgab".index(letter)
    near = event.notes[0].pitch if event.notes else Pitch(step, 0, 4)
    diatonic = min(
        (near.octave + shift) * 7 + step
        for shift in (-1, 0, 1)
        if abs((near.octave + shift) * 7 + step - near.diatonic) <= 3
    )
    pitch = Pitch.from_diatonic(diatonic, staff.key_at(event.onset).alteration(step))
    make: Make = fill_rest if event.kind is not EventKind.NOTE else insert_after
    return make, event.id, pitch, event.duration


__all__ = [
    "SPANS",
    "Outcome",
    "altered",
    "clips_text",
    "each",
    "once",
    "per_note",
    "run",
    "run_between",
]
