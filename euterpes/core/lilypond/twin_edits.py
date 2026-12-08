r"""A tremolo between two notes: ``c4 e4`` becomes ``\repeat tremolo 4 { c16 e }``, and back.

Over a run of notes, each two that follow each other become one: ``c4 e d f`` becomes
``\repeat tremolo 4 { c16 e } \repeat tremolo 4 { d16 f }``, as string parts write a tremolo
that moves.
"""

from __future__ import annotations

from collections.abc import Iterable
from itertools import pairwise

from euterpes.core.duration import Duration
from euterpes.core.lilypond.document import Document
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.lexer import significant, tokenize
from euterpes.core.lilypond.note_edits import (
    EditError,
    _duration_end,
    _event,
    _settle,
    one_edit,
    with_pitches_written,
)
from euterpes.core.lilypond.syntax import NoteSyntax
from euterpes.core.lilypond.words import duration_text
from euterpes.core.model import Event, EventKind
from euterpes.core.text import N_

_REPEAT = "\\repeat tremolo"

type _Edit = tuple[int, int, str]


def span_twin(document: Document, event_ids: Iterable[int]) -> TextEdit:
    r"""Make each two notes of a run a tremolo between them, or take the tremolos away.

    Two notes become ``\repeat tremolo n { a16 b }``: sixteenth notes, or shorter ones for
    notes shorter than an eighth. A longer run is taken two by two, each two of one length.
    Chosen again over tremolos only, the notes go back to plain ones.

    Raises:
        EditError: If the notes are not an even number that follow each other in a voice,
            each two of one length and written on their own.
    """
    ids = list(dict.fromkeys(event_ids))
    ready = with_pitches_written(document, ids)
    if ready is not document:  # a duration alone has no name to carry into the tremolo
        edit = span_twin(ready, ids)
        return one_edit(document.text, edit.apply(ready.text), edit.focus or 0)
    found = sorted((_event(document, event_id) for event_id in ids), key=lambda f: f[0].onset)
    if len(found) < 2 or len(found) % 2:
        raise EditError(N_("A tremolo between notes needs two notes, or a run of two by two"))
    events = [event for event, _syntax, _span in found]
    voice = next(
        (v for s in document.score.staves for v in s.voices if events[0] in v.events), None
    )
    if voice is None or any(event not in voice.events for event in events):
        raise EditError(N_("Both notes must be in one voice"))
    between = [e for e in voice.events if events[0].onset < e.onset < events[-1].onset]
    if len(between) != len(events) - 2 or any(a.end != b.onset for a, b in pairwise(events)):
        raise EditError(N_("The two notes must follow each other"))
    pairs = list(zip(events[::2], events[1::2], strict=True))
    if all((first.tremolo_pair, second.tremolo_pair) == (1, 2) for first, second in pairs):
        edits = [_undone(document, first, second) for first, second in pairs]
    else:
        edits = [_made(document, first, second) for first, second in pairs]
    return _settle(document, edits, {event.id for event in events}, edits[0][0])


def _made(document: Document, first: Event, second: Event) -> _Edit:
    """Two plain notes of one length written as a tremolo between them."""
    if any(e.kind is not EventKind.NOTE or e.tuplets or e.tremolo for e in (first, second)):
        raise EditError(N_("A tremolo between notes needs two plain notes of one length"))
    if first.duration != second.duration or first.duration.log2 > 5:
        raise EditError(N_("A tremolo between notes needs two plain notes of one length"))
    each = first.duration.length
    value = 16
    while each * value < 2:
        value *= 2
    count = int(each * value)
    _f, first_syntax, first_span = _event(document, first.id)
    _s, second_syntax, second_span = _event(document, second.id)
    text = document.text
    # Only the two notes are written anew: a comment between them is kept, before the tremolo;
    # anything else there (a clef, a bar line, the end of a repeat) cannot be moved out safely.
    gap = text[first_span.end : second_span.start]
    if second_span.start < first_span.end or significant(tokenize(gap)):
        raise EditError(N_("A tremolo between notes needs the two notes written side by side"))
    heads = (
        text[first_span.start : _written(first_syntax)],
        text[second_span.start : _written(second_syntax)],
    )
    marks = (
        text[_duration_end(first_syntax) : first_span.end],
        text[_duration_end(second_syntax) : second_span.end],
    )
    spelled = f"{heads[0]}{value}{marks[0]} {heads[1]}{marks[1]}"
    return first_span.start, second_span.end, f"{gap.lstrip()}{_REPEAT} {count} {{ {spelled} }}"


def _written(syntax: NoteSyntax) -> int:
    """Where the name of a note ends and its duration is, or would be, written."""
    return syntax.duration_span.start if syntax.duration_span else syntax.duration_at


def _undone(document: Document, first: Event, second: Event) -> _Edit:
    """A tremolo's two notes written again as plain notes of the length they last."""
    text = document.text
    assert first.span is not None and second.span is not None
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
    between = text[first_span.end : second_span.start] or " "
    return start, close + 1, f"{one}{between}{two}"
