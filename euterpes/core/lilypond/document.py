"""A LilyPond document: its text, and everything the program understands of it."""

from __future__ import annotations

import gc
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import lru_cache

from euterpes.core.lilypond.interpreter import interpret
from euterpes.core.lilypond.lexer import Token, significant, tokenize
from euterpes.core.lilypond.parser import parse_tokens
from euterpes.core.lilypond.syntax import Diagnostic, NoteSyntax
from euterpes.core.model import Event, Score


@dataclass(frozen=True, slots=True)
class Document:
    """The text of a score, its tokens, its score model and what went wrong reading it.

    The text is the truth. Everything else is derived from it and rebuilt when it changes.
    """

    text: str
    tokens: tuple[Token, ...]
    score: Score
    diagnostics: tuple[Diagnostic, ...]
    syntax: Mapping[int, NoteSyntax] = field(default_factory=dict)
    _events_by_id: Mapping[int, Event] = field(init=False, repr=False, compare=False)
    _events_in_id_order: tuple[Event, ...] = field(init=False, repr=False, compare=False)
    _events_by_start: Mapping[int, tuple[Event, ...]] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        events = tuple(self.score.events())
        by_id: dict[int, Event] = {}
        starts: dict[int, list[Event]] = {}
        for event in events:
            by_id.setdefault(event.id, event)
            if event.span is not None:
                starts.setdefault(event.span.start, []).append(event)
        object.__setattr__(self, "_events_by_id", by_id)
        object.__setattr__(
            self, "_events_in_id_order", tuple(sorted(events, key=lambda event: event.id))
        )
        object.__setattr__(
            self,
            "_events_by_start",
            {start: tuple(found) for start, found in starts.items()},
        )

    def event_by_id(self, event_id: int) -> Event | None:
        """The score event with this id, or None if the document has no such event."""
        return self._events_by_id.get(event_id)

    def events_at_start(self, start: int) -> tuple[Event, ...]:
        """Events whose source starts at a text offset, in score traversal order."""
        return self._events_by_start.get(start, ())

    def events_in_id_order(self) -> tuple[Event, ...]:
        """All score events ordered by their stable id."""
        return self._events_in_id_order

    def event_at(self, offset: int) -> Event | None:
        """The event written at a text offset: the innermost whose text contains it."""
        best: tuple[int, Event] | None = None
        for event in self.score.events():
            for span in (event.span, *(note.span for note in event.notes)):
                if span is not None and span.contains(offset):
                    size = span.end - span.start
                    if best is None or size < best[0]:
                        best = (size, event)
        return best[1] if best else None

    def syntax_of(self, event_id: int) -> NoteSyntax | None:
        """How an event is written, or None for an event the text does not hold alone."""
        return self.syntax.get(event_id)

    def line_column(self, offset: int) -> tuple[int, int]:
        """The line (from 1) and column (from 0, in characters) of a text offset."""
        line_start = self.text.rfind("\n", 0, offset) + 1
        return self.text.count("\n", 0, offset) + 1, offset - line_start

    def offset_of(self, line: int, column: int) -> int:
        """The text offset of a line (from 1) and column (from 0), kept within the text."""
        start = 0
        for _ in range(line - 1):
            newline = self.text.find("\n", start)
            if newline < 0:
                return len(self.text)
            start = newline + 1
        end = self.text.find("\n", start)
        end = len(self.text) if end < 0 else end
        return min(start + max(column, 0), end)


@contextmanager
def _collection_paused() -> Iterator[None]:
    """Hold back Python's cycle collector for as long as the block runs.

    A long score is read into hundreds of thousands of objects that all stay alive, and the
    collector would look through them again and again while they are being made.
    """
    was_collecting = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if was_collecting:
            gc.enable()


@lru_cache(maxsize=2)
def parse(text: str) -> Document:
    """Read LilyPond text. Never raises: what cannot be read becomes a diagnostic.

    The last two texts read are kept: one edit asks for the old text and the new one several
    times over. A document is never changed, so those who ask can share it.
    """
    with _collection_paused():
        tokens = tokenize(text)
        parsed = parse_tokens(significant(tokens))
        score, syntax = interpret(parsed)
        diagnostics = sorted(parsed.diagnostics, key=lambda item: item.span.start)
        return Document(text, tokens, score, tuple(diagnostics), syntax)
