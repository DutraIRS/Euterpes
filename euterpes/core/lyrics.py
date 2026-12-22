r"""Lyrics: which notes are sung on a syllable of their own, and a line written out again.

LilyPond's ``\lyricsto`` gives each note a syllable except rests, grace notes, a note tied over
from the one before, and the notes of a slur or of a beam written by hand (``[`` ``]``) after
its first: those continue the syllable already going (a melisma). The reader aligns lyrics that
way and the editor writes them so.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from euterpes.core.model import BeamMark, Event, EventKind, Syllable

_PLAIN = re.compile(r"[^\s\d\"{}\\#$%|~_<>=-][^\s\"{}\\#$%|~]*")
"""A syllable that can be written as it is; anything else is written in quotes."""


def singable(events: Sequence[Event]) -> list[Event]:
    """The notes of a voice that take a syllable of their own, in the order given."""
    found: list[Event] = []
    depth = 0
    tied: set[int] = set()
    beamed = False  # inside a beam written by hand
    for event in events:
        if event.grace:
            continue
        if event.kind is not EventKind.NOTE:
            beamed = _beamed_after(event, beamed)
            continue
        held = bool(tied) and all(note.pitch.midi in tied for note in event.notes)
        if depth == 0 and not held and not beamed:
            found.append(event)
        beamed = _beamed_after(event, beamed)
        depth = max(depth + event.slur_starts - event.slur_ends, 0)
        tied = {note.pitch.midi for note in event.notes if note.tie}
    return found


def _beamed_after(event: Event, beamed: bool) -> bool:
    """Whether a beam written by hand is open after an event."""
    if event.beam is BeamMark.START:
        return True
    return False if event.beam is BeamMark.END else beamed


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
