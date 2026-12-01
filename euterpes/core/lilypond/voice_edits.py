r"""Giving a bar a second voice: ``<< { the bar } \\ { r1 } >>``, for notes to be written in."""

from __future__ import annotations

from collections import Counter
from fractions import Fraction

from euterpes.core.lilypond.document import Document, parse
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import EditError, _event, _rest_words, one_edit
from euterpes.core.model import EventKind, Score
from euterpes.core.text import N_


def _sounds(score: Score) -> Counter[tuple[int, Fraction]]:
    """Every note of a score by pitch and length, whatever voice or staff it is in."""
    return Counter(
        (note.pitch.midi, event.length) for event in score.events() for note in event.notes
    )


def add_voice(document: Document, event_id: int) -> TextEdit:
    r"""Put the bar of an event into the first voice of two, the second holding rests.

    The rests fill what the bar holds in that voice, so that clicking one writes a note into
    the second voice, whose stems point down. Nothing sounds differently.

    Raises:
        EditError: If the bar already has two voices, or its notes are not written plainly one
            after the other, so that the text cannot be wrapped around them.
    """
    event, _syntax, _span = _event(document, event_id)
    score = document.score
    voice = next(
        (v for staff in score.staves for v in staff.voices if event in v.events),
        None,
    )
    bar = score.bar_at(event.onset)
    if voice is None or bar is None:
        raise EditError(N_("This note is not in a bar of its own staff"))
    staff = next(s for s in score.staves if voice in s.voices)
    if len(staff.voices) > 1 and any(
        other is not voice
        and any(e.length and bar.start <= e.onset < bar.end for e in other.events)
        for other in staff.voices
    ):
        raise EditError(N_("This bar has two voices already"))
    inside = [e for e in voice.events if bar.start <= e.onset < bar.end and e.span is not None]
    if not inside or any(e.kind is EventKind.MEASURE_REST for e in inside):
        raise EditError(N_("A voice is added to a bar that holds notes or rests"))
    first, last = inside[0], inside[-1]
    assert first.span is not None and last.span is not None
    text = document.text
    start, end = first.span.start, last.span.end
    end = _after_marks(text, end)
    length = sum((e.length for e in inside if not e.grace), start=type(first.length)(0))
    rests = _rest_words("r", first.onset, length, first, document)
    words = f"<< {{ {text[start:end]} }} \\\\ {{ {rests} }} >>"
    new = text[:start] + words + text[end:]
    if _sounds(parse(new).score) != _sounds(score):
        raise EditError(N_("This bar cannot be given a second voice here; do it in the text"))
    return one_edit(text, new, start)


def _after_marks(text: str, end: int) -> int:
    """``end`` moved past what is attached to the last note: slur ends, ties, articulations."""
    index = end
    while index < len(text):
        char = text[index]
        if char in ")]~":
            index += 1
        elif char in "-^_" and index + 1 < len(text) and not text[index + 1].isspace():
            index += 2
            while index < len(text) and (text[index].isalnum() or text[index] in "\\"):
                index += 1
        elif char == "\\" and index + 1 < len(text) and text[index + 1].isalpha():
            index += 1
            while index < len(text) and text[index].isalpha():
                index += 1
        else:
            break
    return index
