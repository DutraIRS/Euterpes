r"""A tremolo between two notes: ``c4 e4`` becomes ``\repeat tremolo 4 { c16 e }``, and back."""

from __future__ import annotations

from collections.abc import Iterable

from euterpes.core.duration import Duration
from euterpes.core.lilypond.document import Document
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import EditError, _duration_end, _event, _settle
from euterpes.core.lilypond.syntax import NoteSyntax
from euterpes.core.lilypond.words import duration_text
from euterpes.core.model import EventKind
from euterpes.core.text import N_

_REPEAT = "\\repeat tremolo"


def span_twin(document: Document, event_ids: Iterable[int]) -> TextEdit:
    r"""Make two neighbouring notes of one length a tremolo between them, or take it away.

    The two notes become ``\repeat tremolo n { a16 b }``: sixteenth notes, or shorter ones for
    notes shorter than an eighth. Chosen again, they go back to two plain notes.

    Raises:
        EditError: If the notes are not exactly two that follow each other in a voice, of one
            length, written on their own.
    """
    ids = list(dict.fromkeys(event_ids))
    events = [_event(document, event_id) for event_id in ids]
    if len(events) != 2:
        raise EditError(N_("A tremolo between notes needs exactly two notes"))
    (first, first_syntax, first_span), (second, second_syntax, second_span) = sorted(
        events, key=lambda found: found[0].onset
    )
    voice = next((v for s in document.score.staves for v in s.voices if first in v.events), None)
    if voice is None or second not in voice.events:
        raise EditError(N_("Both notes must be in one voice"))
    between = [e for e in voice.events if first.onset < e.onset < second.onset]
    if between or first.end != second.onset:
        raise EditError(N_("The two notes must follow each other"))
    if first.tremolo_pair == 1 and second.tremolo_pair == 2:
        return _undo(document, first, second)
    if any(e.kind is not EventKind.NOTE or e.tuplets or e.tremolo for e in (first, second)):
        raise EditError(N_("A tremolo between notes needs two plain notes of one length"))
    if first.duration != second.duration or first.duration.log2 > 5:
        raise EditError(N_("A tremolo between notes needs two plain notes of one length"))
    each = first.duration.length
    value = 16
    while each * value < 2:
        value *= 2
    count = int(each * value)
    heads = (
        document.text[first_span.start : _written(first_syntax)],
        document.text[second_span.start : _written(second_syntax)],
    )
    marks = (
        document.text[_duration_end(first_syntax) : first_span.end],
        document.text[_duration_end(second_syntax) : second_span.end],
    )
    spelled = f"{heads[0]}{value}{marks[0]} {heads[1]}{marks[1]}"
    words = f"{_REPEAT} {count} {{ {spelled} }}"
    end = second_span.end
    return _settle(
        document,
        [(first_span.start, end, words)],
        {first.id, second.id},
        first_span.start,
    )


def _written(syntax: NoteSyntax) -> int:
    """Where the name of a note ends and its duration is, or would be, written."""
    return syntax.duration_span.start if syntax.duration_span else syntax.duration_at


def _undo(document: Document, first, second) -> TextEdit:  # type: ignore[no-untyped-def]
    """The tremolo's two notes written again as plain notes of the length they last."""
    text = document.text
    start = text.rfind(_REPEAT, 0, first.span.start)
    close = text.find("}", second.span.end)
    if start < 0 or close < 0:
        raise EditError(N_("This tremolo is not written in a form that can be undone here"))
    shape: Duration = first.duration
    value = duration_text(shape)
    _f, first_syntax, first_span = _event(document, first.id)
    _s, second_syntax, second_span = _event(document, second.id)
    one = (
        text[first_span.start : _written(first_syntax)]
        + value
        + text[_duration_end(first_syntax) : first_span.end]
    )
    two = (
        text[second_span.start : _written(second_syntax)]
        + value
        + text[_duration_end(second_syntax) : second_span.end]
    )
    return _settle(document, [(start, close + 1, f"{one} {two}")], {first.id, second.id}, start)
