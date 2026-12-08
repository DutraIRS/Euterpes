r"""Lyrics written on the staff: the syllable of one note, changed as one edit of the text.

A note's syllable is changed where it is written; the comments, commands and other syllables of
its line stay as they are. A voice with no line yet gets one: ``\addlyrics { ... }`` straight
after the block of music that holds the voice, with ``_`` for the notes before the one sung, as
LilyPond reads it.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from euterpes.core.lilypond.document import Document, parse
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import EditError, apply_edits, one_edit
from euterpes.core.lyrics import line_text, singable, word
from euterpes.core.model import Event, EventKind, LyricLine, Span, Syllable
from euterpes.core.text import N_

_Edit = tuple[int, int, str]

_LENGTH_AFTER = re.compile(r".*?[^\d.](\d+\.*)")
"""A syllable written with its length, as in ``lo8``: the length is kept when it changes."""


def set_syllable(
    document: Document, event_id: int, text: str, hyphen: bool = False, verse: int = 0
) -> TextEdit:
    """Sing ``text`` on a note in a verse; an empty text takes its syllable away.

    Raises:
        EditError: For a rest, a note a slur or a tie keeps on the syllable before it, or a
            syllable that cannot be changed from the staff.
    """
    event = _note(document, event_id)
    syllable = Syllable(text, verse, hyphen) if text else None
    line = next(
        (line for line in document.score.lyrics if line.verse == verse and event_id in line.notes),
        None,
    )
    if line is not None:
        return _changed_line(document, line, line.notes.index(event_id), syllable)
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


def _changed_line(
    document: Document, line: LyricLine, index: int, syllable: Syllable | None
) -> TextEdit:
    """The edit that gives note ``index`` of a line this syllable, or none."""
    text = document.text
    written, mark = line.places[index]
    old = line.syllables[index]
    if syllable is not None and old is not None and old.extender and not syllable.hyphen:
        syllable = Syllable(syllable.text, syllable.verse, extender=True)
    edits: list[_Edit] = []
    if syllable is None and old is None:
        return TextEdit(line.body.start, line.body.start, "", line.body.start)
    if syllable is None:
        assert written is not None
        if any(s is not None for s in line.syllables[index + 1 :]):
            edits.append((written.start, written.end, "_"))
        else:  # nothing is sung after it: no skip is needed to hold its place
            edits.append((_before_gap(text, written.start), written.end, ""))
        if mark is not None:
            edits.append((_before_gap(text, mark.start), mark.end, ""))
    else:
        sign = " --" if syllable.hyphen else " __" if syllable.extender else ""
        if written is None:
            edits.append(_appended(line, index, word(syllable.text) + sign))
        else:
            edits.append((written.start, written.end, _spelled(text, written, old, syllable)))
            if mark is None:
                edits.append((written.end, written.end, sign))
            elif not sign:
                edits.append((_before_gap(text, mark.start), mark.end, ""))
            elif text[mark.start : mark.end] != sign.strip():
                edits.append((mark.start, mark.end, sign.strip()))
    new = apply_edits(text, edits)
    _check(parse(new), line, index, syllable)
    return one_edit(text, new, written.start if written is not None else line.body.start)


def _spelled(text: str, written: Span, old: Syllable | None, new: Syllable) -> str:
    """The new syllable as it replaces what was written, with any length written after it."""
    before = text[written.start : written.end]
    length = _LENGTH_AFTER.fullmatch(before) if old is not None and before[0] != '"' else None
    if old is not None and new.text == old.text:
        return before
    return word(new.text) + (length.group(1) if length else "")


def _appended(line: LyricLine, index: int, words: str) -> _Edit:
    """A syllable for a note the line stops short of, with ``_`` for the notes between."""
    last = max((i for i in range(index) if line.places[i][0] is not None), default=-1)
    skips = "_ " * (index - last - 1)
    if last < 0:
        at = line.body.start + 1
    else:
        written, mark = line.places[last]
        assert written is not None
        at = max(written.end, mark.end if mark is not None else 0)
    return at, at, f" {skips}{words}"


def _before_gap(text: str, start: int) -> int:
    """``start`` moved back over the spaces before it on its line."""
    while start > 0 and text[start - 1] in " \t":
        start -= 1
    return start


def _check(new: Document, line: LyricLine, index: int, syllable: Syllable | None) -> None:
    """Refuse an edit after which the line is not sung as it should be."""
    expected = list(line.syllables)
    expected[index] = syllable
    found = [
        list(other.syllables)
        for other in new.score.lyrics
        if other.verse == line.verse and other.notes == line.notes
    ]
    if expected not in found:
        raise EditError(N_("This syllable cannot be changed from the staff; change it in the text"))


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
