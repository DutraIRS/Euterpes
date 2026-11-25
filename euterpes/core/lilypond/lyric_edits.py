r"""Lyrics written on the staff: the syllable of one note, changed as one edit of the text.

A note's syllable is changed inside its line of lyrics, which is written out again. A voice
with no line yet gets one: ``\addlyrics { ... }`` straight after the block of music that holds
the voice, with ``_`` for the notes before the one sung, as LilyPond reads it.
"""

from __future__ import annotations

from collections.abc import Sequence

from euterpes.core.lilypond.document import Document
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import EditError
from euterpes.core.lyrics import line_text, singable
from euterpes.core.model import Event, EventKind, LyricLine, Syllable
from euterpes.core.text import N_


def set_syllable(
    document: Document, event_id: int, text: str, hyphen: bool = False, verse: int = 0
) -> TextEdit:
    """Sing ``text`` on a note in a verse; an empty text takes its syllable away.

    Raises:
        EditError: For a rest, or a note a slur or a tie keeps on the syllable before it.
    """
    event = _note(document, event_id)
    syllable = Syllable(text, verse, hyphen) if text else None
    line = next(
        (line for line in document.score.lyrics if line.verse == verse and event_id in line.notes),
        None,
    )
    if line is not None:
        syllables = list(line.syllables)
        syllables[line.notes.index(event_id)] = syllable
        return _rewrite(line.body.start, line.body.end, syllables)
    return _new_line(document, event, syllable, verse)


def singable_notes(document: Document, event_id: int) -> list[int]:
    """The ids of the notes of an event's voice that take a syllable, in order."""
    voice = next(
        (v for staff in document.score.staves for v in staff.voices if _holds(v.events, event_id)),
        None,
    )
    return [event.id for event in singable(voice.events)] if voice is not None else []


def find_singable_note(document: Document, event_id: int) -> tuple[list[int], int | None]:
    """The singable notes of an event's voice (or score), and the note id closest to event_id.

    If event_id itself is singable, it is returned as the second element.
    If event_id is in a voice but is slurred, tied, a rest, or grace note, the preceding
    singable note taking that syllable/melisma is returned.
    """
    notes = singable_notes(document, event_id)
    if event_id in notes:
        return notes, event_id

    voice = next(
        (v for staff in document.score.staves for v in staff.voices if _holds(v.events, event_id)),
        None,
    )
    if voice is not None and notes:
        singable_events = singable(voice.events)
        event = next((e for e in voice.events if e.id == event_id), None)
        if event is not None:
            before = [e for e in singable_events if e.onset <= event.onset]
            target = before[-1].id if before else notes[0]
            return notes, target
        return notes, notes[0]

    all_voices = [v for staff in document.score.staves for v in staff.voices]
    for v in all_voices:
        v_notes = [e.id for e in singable(v.events)]
        if v_notes:
            return v_notes, v_notes[0]

    return [], None


def _note(document: Document, event_id: int) -> Event:
    event = next((e for e in document.score.events() if e.id == event_id), None)
    if event is None or event.kind is not EventKind.NOTE or event.span is None:
        raise EditError(N_("Only a written note can be sung"))
    return event


def _holds(events: Sequence[Event], event_id: int) -> bool:
    return any(event.id == event_id for event in events)


def _rewrite(start: int, end: int, syllables: Sequence[Syllable | None]) -> TextEdit:
    """The braces of a line of lyrics written out again with these syllables."""
    words = line_text(syllables)
    return TextEdit(start, end, "{ " + words + " }" if words else "{ }", start)


def _new_line(document: Document, event: Event, syllable: Syllable | None, verse: int) -> TextEdit:
    r"""A new ``\\addlyrics`` line for the voice of a note, after the music that holds it."""
    voice = next(v for staff in document.score.staves for v in staff.voices if event in v.events)
    notes = singable(voice.events)
    if event not in notes:
        raise EditError(N_("This note is sung on the syllable before it"))
    syllables: list[Syllable | None] = [None] * len(notes)
    syllables[notes.index(event)] = syllable
    words = line_text(syllables)
    if not words:
        raise EditError(N_("Type a syllable to sing on this note"))
    lines = _lines_of(document.score.lyrics, {note.id for note in notes})
    spans = [e.span for e in voice.events if e.span is not None]
    at = (
        max(line.body.end for line in lines)
        if lines
        else _after_block(document.text, spans[0].start, spans[-1].end)
    )
    insertion = " \\addlyrics { " + words + " }"
    return TextEdit(at, at, insertion, at + 1)


def _lines_of(lines: Sequence[LyricLine], notes: set[int]) -> list[LyricLine]:
    """The lines of lyrics already sung on a voice."""
    return [line for line in lines if notes.intersection(line.notes)]


def _after_block(text: str, start: int, end: int) -> int:
    """Just after the closing brace of the innermost braced block that holds start to end."""
    depth = 0
    for index in range(start - 1, -1, -1):
        if text[index] == "}":
            depth += 1
        elif text[index] == "{" and depth:
            depth -= 1
        elif text[index] == "{":
            close = _closing(text, index)
            if close >= end:
                return close + 1
    return len(text)


def _closing(text: str, opening: int) -> int:
    """Where the brace matching the one at ``opening`` is, or the end of the text."""
    depth = 0
    for index in range(opening, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return index
    return len(text)
