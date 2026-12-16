r"""Giving a bar a second voice, for notes to be written in.

Usually ``<< { the bar } \\ { r1 } >>``. The two halves of ``\\`` are voices of their own, which
would lose the lyrics of the bar and cut a tie or slur that crosses the bar line. Such a bar
stays in its voice and gets the second one beside it:
``\stemUp << { the bar } \new Voice { \voiceTwo r1 } >> \stemNeutral``.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from fractions import Fraction

from euterpes.core.lilypond.document import Document, parse
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import (
    EditError,
    _event,
    _rest_words,
    _settle,
    whole_commands,
)
from euterpes.core.model import BeamMark, Event, EventKind, Score, Staff, Voice
from euterpes.core.text import N_


def _sounds(score: Score) -> Counter[tuple[int, Fraction, Fraction]]:
    """Every note of a score by pitch, place and length, whatever voice or staff it is in."""
    return Counter(
        (note.pitch.midi, event.onset, event.length)
        for event in score.events()
        for note in event.notes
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
    start, end = whole_commands(document.tokens, first.span.start, last.span.end)
    length = sum((e.length for e in inside if not e.grace), start=Fraction(0))
    rests = _rest_words("r", first.onset, length, first, document)
    if _one_voice_needed(staff, voice, inside):
        opening = "\\stemUp << { "
        closing = f" }} \\new Voice {{ \\voiceTwo {rests} }} >> \\stemNeutral"
    else:
        opening = "<< { "
        closing = f" }} \\\\ {{ {rests} }} >>"
    refused = N_("This bar cannot be given a second voice here; do it in the text")
    edits = [(start, start, opening), (end, end, closing)]
    try:
        # What follows may take its length from the last one written, which is now a rest's.
        edit = _settle(document, edits, set(), start)
    except EditError:
        raise EditError(refused) from None
    new = parse(edit.apply(document.text))
    if _sounds(new.score) != _sounds(score) or len(new.score.staves) != len(score.staves):
        raise EditError(refused)
    return edit


def _one_voice_needed(staff: Staff, voice: Voice, inside: Sequence[Event]) -> bool:
    r"""Whether ``\\`` would lose something: lyrics, or a tie or line that crosses a bar line."""
    if any(event.lyrics for other in staff.voices for event in other.events):
        return True
    first = voice.events.index(inside[0])
    after = voice.events.index(inside[-1]) + 1
    return _going_on(voice.events[:first]) or _going_on(voice.events[:after])


def _going_on(before: Sequence[Event]) -> bool:
    """Whether a tie, slur, beam or line begun in these events is still open after them."""
    if before and any(note.tie for note in before[-1].notes):
        return True
    slurs = beams = trills = words = 0
    hairpin = False
    for event in before:
        slurs += event.slur_starts - event.slur_ends + event.phrase_starts - event.phrase_ends
        beams += (event.beam is BeamMark.START) - (event.beam is BeamMark.END)
        trills += event.trill_span.count("start") - event.trill_span.count("stop")
        words += sum(-1 if each == "stop" else 1 for each in event.text_span)
        if event.hairpin_end or event.dynamic:
            hairpin = False
        hairpin = hairpin or bool(event.hairpin_start)
    return hairpin or max(slurs, beams, trills, words) > 0
