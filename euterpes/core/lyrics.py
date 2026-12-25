r"""Lyrics: which notes are sung on a syllable of their own, and a line written out again.

LilyPond's ``\lyricsto`` gives each note a syllable except rests, grace notes, a note tied over
from the one before, and the notes after the first of a slur, of a ``\melisma`` or of a beam
written by hand (``[`` ``]``) under ``\autoBeamOff``: those continue the syllable already going
(a melisma), which the end of a slur or a beam among grace notes ends too. The reader aligns
lyrics that way and the editor writes them so.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from euterpes.core.model import Event, EventKind, Syllable

_PLAIN = re.compile(r"[^\s\d\"{}\\#$%|~_<>=-][^\s\"{}\\#$%|~]*")
"""A syllable that can be written as it is; anything else is written in quotes."""


def singable(events: Sequence[Event]) -> list[Event]:
    """The notes of a voice that take a syllable of their own, in the order given."""
    found: list[Event] = []
    depth = 0
    tied: set[int] = set()
    holding = 0
    for event in events:
        if event.grace:
            depth = 0 if event.slur_ends else depth
            holding = max(holding + min(event.melisma, 0), 0)
            continue
        before, holding = holding, max(holding + event.melisma, 0)
        if event.kind is not EventKind.NOTE:
            continue
        held = bool(tied) and all(note.pitch.midi in tied for note in event.notes)
        if depth == 0 and not held and not before:
            found.append(event)
        depth = max(depth + event.slur_starts - event.slur_ends, 0)
        tied = {note.pitch.midi for note in event.notes if note.tie}
    return found


@dataclass(frozen=True, slots=True)
class Sung:
    """A syllable and the notes it is sung on.

    Attributes:
        syllable: The syllable.
        event: The note it begins at.
        held: The notes after that one that it is held over: tied or slurred to it, under a beam
            by hand, or given nothing to sing by a line that goes on after them.
    """

    syllable: Syllable
    event: Event
    held: tuple[Event, ...] = ()

    @property
    def last(self) -> Event:
        """The last note it is sung on."""
        return self.held[-1] if self.held else self.event


def sung(events: Sequence[Event]) -> list[Sung]:
    """The syllables under the notes of a voice, each with the notes it is held over."""
    notes = [event for event in events if event.kind is EventKind.NOTE and not event.grace]
    own = {event.id for event in singable(events)}
    lines: dict[int, list[tuple[int, Syllable]]] = {}
    for at, event in enumerate(notes):
        for syllable in event.lyrics:
            lines.setdefault(syllable.verse, []).append((at, syllable))
    found: list[Sung] = []
    for line in lines.values():
        for (at, syllable), after in zip(line, [*line[1:], None], strict=True):
            end = at + 1
            if after is not None:
                end = after[0]
            else:  # the line is over: only what holds the last one belongs to it
                while end < len(notes) and notes[end].id not in own:
                    end += 1
            found.append(Sung(syllable, notes[at], tuple(notes[at + 1 : end])))
    return found


def word(text: str) -> str:
    """A syllable as LilyPond reads it back: plain, or in quotes when it must be."""
    if _PLAIN.fullmatch(text):
        return text
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def line_text(syllables: Sequence[Syllable | None]) -> str:
    """A line of lyrics written out: ``_`` for a note sung on nothing, no trailing skips."""
    last = max((i for i, s in enumerate(syllables) if s is not None), default=-1)
    parts: list[str] = []
    for syllable in syllables[: last + 1]:
        if syllable is None:
            parts.append("_")
            continue
        parts.append(word(syllable.text))
        if syllable.hyphen:
            parts.append("--")
        elif syllable.extender:
            parts.append("__")
    return " ".join(parts)
