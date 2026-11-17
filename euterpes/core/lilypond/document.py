"""A LilyPond document: its text, and everything the program understands of it."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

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


def parse(text: str) -> Document:
    """Read LilyPond text. Never raises: what cannot be read becomes a diagnostic."""
    tokens = tokenize(text)
    parsed = parse_tokens(significant(tokens))
    score, syntax = interpret(parsed)
    diagnostics = sorted(parsed.diagnostics, key=lambda item: item.span.start)
    return Document(text, tokens, score, tuple(diagnostics), syntax)
