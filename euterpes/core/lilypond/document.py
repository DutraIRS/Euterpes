"""A LilyPond document: its text, and everything the program understands of it."""

from __future__ import annotations

import gc
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path

from euterpes.core.lilypond.interpreter import interpret
from euterpes.core.lilypond.lexer import Token, significant, tokenize
from euterpes.core.lilypond.parser import parse_scores, parse_tokens
from euterpes.core.lilypond.syntax import Diagnostic, NoteSyntax
from euterpes.core.model import Event, Score, Span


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
    missing_includes: tuple[tuple[str, ...], ...] = ()
    r"""The files an ``\include`` names that were not there to read: for each, the places
    looked for it, relative to the score's folder."""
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


@dataclass(slots=True)
class _Includes:
    folder: Path | None = None


_INCLUDES = _Includes()
r"""Where ``\include`` finds the files a score names; see :func:`include_from`."""


def include_from(folder: Path | None) -> None:
    r"""Read the files a score's ``\include`` names from ``folder`` (the score's own), or none.

    The score open sets it, so that every reading of its text, an edit's included, sees the
    same music. With none, an include is kept as written and not read. What was read before is
    forgotten, so a file that has changed since is read again.
    """
    _INCLUDES.folder = folder
    _parse.cache_clear()


def parse(text: str) -> Document:
    """Read LilyPond text. Never raises: what cannot be read becomes a diagnostic.

    The last two texts read are kept: one edit asks for the old text and the new one several
    times over. A document is never changed, so those who ask can share it.
    """
    return _parse(text, _INCLUDES.folder)


SCORE_TITLES = ("piece", "opus")
r"""The header fields LilyPond prints over each score of a book after the first: the book's
title is printed once, at its head, and again over each ``\bookpart`` with the part's own fields."""


def book(text: str) -> tuple[Score, ...]:
    r"""Every score of a file, as LilyPond prints them one after another on its pages.

    A file with one score gives it as :func:`parse` reads it. With several, each comes with
    the words written between it and the score before (the last also with those after it),
    and each after the first of its ``\bookpart`` with only its own piece and opus over it. A
    score for MIDI alone is not printed.
    """
    first = parse(text).score
    readings = parse_scores(significant(tokenize(text)), _INCLUDES.folder)
    printed = readings[0].printed
    if printed in ([], [0]):
        return (first,)
    scores: list[Score] = []
    for index in printed:
        score, _syntax = interpret(readings[index])
        if scores and scores[-1].part == score.part:
            titles = tuple((name, value) for name, value in score.header if name in SCORE_TITLES)
            score = replace(score, header=titles)
        scores.append(score)
    return tuple(scores)


@lru_cache(maxsize=2)
def _parse(text: str, folder: Path | None) -> Document:
    with _collection_paused():
        tokens = tokenize(text)
        parsed = parse_tokens(significant(tokens), folder)
        score, syntax = interpret(parsed)
        diagnostics = parsed.diagnostics
        if parsed.included:
            syntax, diagnostics = _own_text(text, parsed.included, score, syntax, diagnostics)
        diagnostics = sorted(diagnostics, key=lambda item: item.span.start)
        missing = tuple(parsed.missing.values())
        return Document(text, tokens, score, tuple(diagnostics), syntax, missing)


def _own_text(
    text: str,
    included: Sequence[tuple[int, int, Span]],
    score: Score,
    syntax: Mapping[int, NoteSyntax],
    diagnostics: Sequence[Diagnostic],
) -> tuple[dict[int, NoteSyntax], list[Diagnostic]]:
    r"""Keep edits to the score's own text, and report what is wrong where it is written.

    Notes read in by ``\include`` are not edited here, and what is wrong in an included file is
    reported where its ``\include`` stands.
    """
    foreign = {
        event.id
        for event in score.events()
        if event.span is not None and event.span.start >= len(text)
    }
    own = {key: value for key, value in syntax.items() if key not in foreign}
    moved = []
    for diagnostic in diagnostics:
        span = diagnostic.span
        # The last read first: an \include inside an included file leads back to the one
        # that read that file, which was placed before it.
        for start, end, written in reversed(included):
            if start <= span.start < end:
                span = written
        moved.append(replace(diagnostic, span=span) if span != diagnostic.span else diagnostic)
    return own, moved
