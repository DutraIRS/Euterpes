r"""Editing notes on the staff, as edits of the text that keep every other note as it was.

Each edit says what it changes in the text: a pitch, a duration, a mark, a note added. Then it
is settled: the new text is read, and any note the edit did not mean to touch is compared with
what it was. In LilyPond a change can spread: in ``\relative`` mode the octave of a note
depends on the one read before it, a note without a duration takes the one before it, and a
duration without a note takes the pitches before it. Such a note gets its octave marks, its
duration or its pitches written out, and the text is read again, until every untouched note
keeps its pitch and length. An edit that cannot be settled is refused.

The order in which ``\relative`` reads notes is not the order of a voice: the interpreter
records every reading (:class:`.syntax.PitchUse`), and octave marks are worked out along that.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from functools import wraps
from typing import Concatenate

from euterpes.core.duration import Duration
from euterpes.core.engraving.notation import MIDDLE_LINE, TOP_LINE
from euterpes.core.importers.notate import note_values, pieces
from euterpes.core.lilypond.document import Document, parse
from euterpes.core.lilypond.editing import TextEdit, note_language
from euterpes.core.lilypond.interpreter import (
    ABSOLUTE_OCTAVE,
    RELATIVE_START,
    checked_reference,
    relative_pitch,
)
from euterpes.core.lilypond.lexer import Token, TokenKind, significant, tokenize
from euterpes.core.lilypond.names import DUTCH, note_name, spell
from euterpes.core.lilypond.staff_head import quoted
from euterpes.core.lilypond.syntax import NoteSyntax, PitchMode, PitchSyntax, PitchUse
from euterpes.core.lilypond.words import (
    PEDAL_FORMS_OF,
    duration_text,
    pitch_text,
    tonic_of,
)
from euterpes.core.model import (
    Clef,
    Event,
    EventKind,
    Score,
    Span,
    Staff,
    Tuplet,
    Voice,
    slur_pairs,
)
from euterpes.core.pitch import Interval, Key, Pitch
from euterpes.core.text import N_

REPAIRS = 8
"""How many follow-up repairs an edit may need before it is refused."""

ARTICULATION_FORMS = {
    "staccato": ("-.", "^.", "_.", r"\staccato"),
    "accent": ("->", "^>", "_>", r"\accent"),
    "tenuto": ("--", "^-", "_-", r"\tenuto"),
    "marcato": ("-^", "^^", "_^", r"\marcato"),
    "staccatissimo": ("-!", "^!", "_!", r"\staccatissimo"),
    "fermata": (r"\fermata", r"-\fermata", r"^\fermata", r"_\fermata"),
    "trill": (r"\trill", r"-\trill", r"^\trill", r"_\trill"),
    "breathe": (r"\breathe",),
    "caesura": (r"\caesura", r"-\caesura"),
    "mordent": (r"\mordent", r"-\mordent", r"^\mordent", r"_\mordent"),
    "prallprall": (r"\prallprall", r"-\prallprall", r"^\prallprall", r"_\prallprall"),
    "turn": (r"\turn", r"-\turn", r"^\turn", r"_\turn"),
    "segno": (r"\segno", r"-\segno", r"^\segno", r"_\segno"),
    "coda": (r"\coda", r"-\coda", r"^\coda", r"_\coda"),
    "portato": ("-_", "^_", "__", r"\portato"),
    "shortfermata": (r"\shortfermata", r"-\shortfermata", r"^\shortfermata"),
    "longfermata": (r"\longfermata", r"-\longfermata", r"^\longfermata"),
    "arpeggio": (r"\arpeggio", r"-\arpeggio"),
    "glissando": (r"\glissando", r"-\glissando"),
    "upbow": (r"\upbow", r"-\upbow", r"^\upbow", r"_\upbow"),
    "downbow": (r"\downbow", r"-\downbow", r"^\downbow", r"_\downbow"),
    "flageolet": (r"\flageolet", r"-\flageolet", r"^\flageolet", r"_\flageolet"),
    "stopped": (r"\stopped", r"-\stopped", "-+", "^+", "_+"),
    "open": (r"\open", r"-\open", r"^\open", r"_\open"),
    "snappizzicato": (r"\snappizzicato", r"-\snappizzicato", r"^\snappizzicato"),
}
"""How each articulation the staff offers may be written; the first form is the one added."""

_Edit = tuple[int, int, str]


class EditError(ValueError):
    """An edit that cannot be made on the staff. The message is marked for translation."""


def apply_edits(text: str, edits: list[_Edit]) -> str:
    """The text with the edits made.

    Edits at one place keep the order they were given in, except that octave marks go first:
    a pitch's marks are written before its duration.
    """

    def place(item: tuple[int, _Edit]) -> tuple[int, int, int]:
        index, (start, _end, new) = item
        return start, 0 if new and set(new) <= {"'", ","} else 1, index

    ordered = sorted(enumerate(edits), key=place, reverse=True)
    for _index, (start, end, new) in ordered:
        text = text[:start] + new + text[end:]
    return text


def _moved(offset: int, edits: list[_Edit], before: bool = True) -> int:
    """Where an offset of the old text is in the new one.

    Text inserted exactly at the offset lands before it, as it does before a note written
    there; with ``before`` false it lands after, as for the start of text an edit adds.
    """
    return offset + sum(
        len(new) - (end - start)
        for start, end, new in edits
        if end <= offset and (start < offset or (before and start == end == offset))
    )


def _touched(start: int, end: int, edits: list[_Edit]) -> bool:
    return any((s < end and start < e) if s != e else start < s < end for s, e, _new in edits)


def _placed(edits: list[_Edit]) -> list[int]:
    """Where the text of each edit starts once :func:`apply_edits` has made them all."""

    def place(index: int) -> tuple[int, int, int]:
        start, _end, new = edits[index]
        return start, 0 if new and set(new) <= {"'", ","} else 1, index

    found = [0] * len(edits)
    shift = 0
    for index in sorted(range(len(edits)), key=place):
        start, end, new = edits[index]
        found[index] = start + shift
        shift += len(new) - (end - start)
    return found


def apart(text: str, edit: _Edit) -> _Edit:
    """The edit with a space after it where two words would run together.

    ``g'r`` is a note and a rest; without its octave mark it must be written ``g r``.
    """
    start, end, new = edit
    last = new[-1:] or text[max(start - 1, 0) : start]
    if (new or end > start) and last.isalpha() and text[end : end + 1].isalpha():
        return (start, end, new + " ")
    return edit


def one_edit(old: str, new: str, focus: int) -> TextEdit:
    """The smallest single replacement that turns ``old`` into ``new``."""
    start = 0
    limit = min(len(old), len(new))
    while start < limit and old[start] == new[start]:
        start += 1
    end_old, end_new = len(old), len(new)
    while end_old > start and end_new > start and old[end_old - 1] == new[end_new - 1]:
        end_old -= 1
        end_new -= 1
    return TextEdit(start, end_old, new[start:end_new], focus)


_MOVES_OTHERS = N_("This change would move other notes; make it in the text instead")


def _settle(
    document: Document,
    edits: list[_Edit],
    touched: set[int],
    focus: int,
    skip: int = 0,
    meant: Mapping[int, Sequence[Pitch]] | None = None,
) -> TextEdit:
    """Make the edits, repairing every note they disturb; refuse what cannot be repaired.

    ``focus`` is where the changed music starts in the old text, and ``skip`` how far past it
    the music to select begins in the new text. ``meant`` says, for an edit by its place in
    ``edits``, what the pitches written in its text are to sound, in the order of that text.
    """
    edits = [apart(document.text, edit) for edit in edits]
    text = apply_edits(document.text, edits)
    layers = [edits]
    for _ in range(REPAIRS):
        fixes = _repairs(document, parse(text), layers, touched, meant or {})
        if not fixes:
            for layer in layers:
                focus = _moved(focus, layer, before=False)
            return one_edit(document.text, text, focus + skip)
        text = apply_edits(text, fixes)
        layers.append(fixes)
    raise EditError(_MOVES_OTHERS)


def _forward(offset: int, layers: Sequence[list[_Edit]]) -> int:
    """Where a place of the old text is after the edit and its repairs.

    What the edit itself inserts at the place comes before it.
    """
    return _repaired(_moved(offset, layers[0]), layers[1:])


def _repaired(offset: int, repairs: Sequence[list[_Edit]]) -> int:
    """Where a place is after repairs.

    What a repair inserts at the start of a note, the pitches of a duration alone, is part of
    that note.
    """
    for layer in repairs:
        offset = _moved(offset, layer, before=False)
    return offset


def _repairs(
    old: Document,
    new: Document,
    layers: Sequence[list[_Edit]],
    touched: set[int],
    meant: Mapping[int, Sequence[Pitch]],
) -> list[_Edit]:
    """What to change next in ``new`` to give every note back what the edits took from it.

    A length or a lost pitch is written out one at a time, as what follows may depend on it;
    the octave marks are then worked out all at once. Empty when nothing is left to mend.
    """
    wanted: dict[int, Pitch] = {}
    seen: dict[int, int] = defaultdict(int)
    for event in old.events_in_id_order():
        span = event.span
        if span is None or event.id in touched or _touched(span.start, span.end, layers[0]):
            continue
        if span.start >= len(old.text):
            continue  # read in by \include: the edit cannot have moved it
        index = seen[span.start]
        seen[span.start] += 1
        twins = new.events_at_start(_forward(span.start, layers))
        if index >= len(twins):
            raise EditError(_MOVES_OTHERS)
        fix = _mend(old, event, new, twins[index], layers, wanted)
        if fix is not None:
            return [fix]
    _meant_readings(new, layers, meant, wanted)
    try:
        return _tuned(new, wanted)
    except _ClashError:
        raise EditError(_MOVES_OTHERS) from None


def _mend(
    old: Document,
    before: Event,
    new: Document,
    after: Event,
    layers: Sequence[list[_Edit]],
    wanted: dict[int, Pitch],
) -> _Edit | None:
    """The length or the pitches to write out for one note, if the edits took them from it.

    Otherwise notes down in ``wanted``, by reading, the pitches it is to keep.
    """
    was, now = old.syntax_of(before.id), new.syntax_of(after.id)
    if was is None or now is None:
        if before.kind is not after.kind or before.length != after.length:
            raise EditError(_MOVES_OTHERS)
        return None
    heard = _heard(old, before)
    lost = was.repeat and before.kind is EventKind.NOTE and after.kind is EventKind.REST
    if lost:  # a q or a duration alone whose chord or note is gone
        return written_out(after, now, heard)
    if before.kind is not after.kind:
        raise EditError(_MOVES_OTHERS)
    if before.duration != after.duration or before.length != after.length:
        return _length_written(before, now)
    if now.repeat and not now.uses:
        if _heard(new, after) == heard or _follows(was, now, layers):
            return None
        return written_out(after, now, heard)
    if len(now.uses) == len(heard):
        wanted.update((use.order, pitch) for use, pitch in zip(now.uses, heard, strict=True))
    elif _heard(new, after) != heard:  # a chord partly copied
        raise EditError(_MOVES_OTHERS)
    return None


def _length_written(before: Event, now: NoteSyntax) -> _Edit:
    """The edit writing a note's old length out, where it took it from the note before."""
    if now.duration_span is not None or now.duration_at < 0:
        raise EditError(_MOVES_OTHERS)
    return (now.duration_at, now.duration_at, duration_text(before.duration))


def _follows(was: NoteSyntax, now: NoteSyntax, layers: Sequence[list[_Edit]]) -> bool:
    """Whether a ``q`` still repeats the chord it did, and so changes along with it."""
    sources = {_forward(use.written.name_span.start, layers) for use in was.copies}
    return not now.bare and sources <= {use.written.name_span.start for use in now.copies}


def _meant_readings(
    new: Document,
    layers: Sequence[list[_Edit]],
    meant: Mapping[int, Sequence[Pitch]],
    wanted: dict[int, Pitch],
) -> None:
    """Note down in ``wanted`` what the pitches the edits wrote are to sound."""
    if not meant:
        return
    starts = _placed(layers[0])
    readings = _readings(new)
    for index, pitches in meant.items():
        low = _repaired(starts[index], layers[1:])
        high = _repaired(starts[index] + len(layers[0][index][2]), layers[1:])
        inside = [use for use in readings if low <= use.written.name_span.start < high]
        places = sorted({use.written.name_span.start for use in inside})
        if len(places) != len(pitches):
            raise EditError(_MOVES_OTHERS)
        by_place = dict(zip(places, pitches, strict=True))
        wanted.update((use.order, by_place[use.written.name_span.start]) for use in inside)


def _marks_text(marks: int) -> str:
    return "'" * marks if marks > 0 else "," * -marks


# Pitches as they are read -----------------------------------------------------------------


class _ClashError(Exception):
    """One written pitch would have to be written two ways at once."""


def _readings(document: Document) -> list[PitchUse]:
    """Every reading of every written pitch, in the order LilyPond reads them."""
    found = {use.order: use for syntax in document.syntax.values() for use in syntax.uses}
    return [found[order] for order in sorted(found)]


def _sounding(pitch: Pitch, transpositions: Sequence[Interval]) -> Pitch:
    """What a pitch read from the text sounds inside these transpositions."""
    for interval in transpositions:
        try:
            pitch = pitch.transposed(interval)
        except ValueError:
            continue  # as the interpreter does: too many accidentals, left as it was
    return pitch


def _heard(document: Document, event: Event) -> tuple[Pitch, ...]:
    """The sounding pitches of an event, or the heights of a pitched rest."""
    if event.kind is EventKind.NOTE:
        return tuple(note.pitch for note in event.notes)
    syntax = document.syntax_of(event.id)
    uses = syntax.uses if syntax is not None else ()
    return tuple(_sounding(use.pitch, use.transpositions) for use in uses)


def _read(use: PitchUse, step: int, alter: int, marks: int, reference: Pitch) -> Pitch:
    """What a name and its octave marks mean where this reading is written."""
    if use.mode is PitchMode.ABSOLUTE:
        return Pitch(step, alter, ABSOLUTE_OCTAVE + marks)
    if use.mode is PitchMode.FIXED:
        return Pitch(step, alter, use.fixed_octave + marks)
    return relative_pitch(reference, step, alter, marks)


def _as_pitch(written: PitchSyntax) -> Pitch:
    return Pitch(written.step, written.alter, ABSOLUTE_OCTAVE + written.marks)


def _measured_from(use: PitchUse, read: Mapping[int, Pitch], anchors: Mapping[int, Pitch]) -> Pitch:
    r"""What a relative reading is measured from, given the readings before it.

    ``anchors`` gives new pitches for the ``\relative`` and ``\octaveCheck`` pitches that are
    being changed, by where they are written.
    """
    if use.after is not None:
        reference = read[use.after]
    elif use.start is not None:
        reference = anchors.get(use.start.name_span.start, _as_pitch(use.start))
    else:
        reference = RELATIVE_START
    for check in use.checks:
        pitch = anchors.get(check.name_span.start, _as_pitch(check))
        reference = checked_reference(reference, pitch)
    return reference


def _respelled(written: PitchSyntax, language: str, pitch: Pitch, marks: int) -> _Edit | None:
    """The smallest change of a written pitch to this name and these octave marks."""
    if (pitch.step, pitch.alter) != (written.step, written.alter):
        word = pitch_text(pitch, marks, language or DUTCH)
        return (written.name_span.start, written.marks_span.end, word)
    if marks != written.marks:
        return (written.marks_span.start, written.marks_span.end, _marks_text(marks))
    return None


def _tuned(
    document: Document, wanted: Mapping[int, Pitch], anchors: Mapping[int, Pitch] | None = None
) -> list[_Edit]:
    """The changes of written pitches after which every reading in ``wanted`` sounds so.

    ``wanted`` maps the ``order`` of a reading to its sounding pitch; a reading not named
    stays as it is written. One pass along the order of reading is enough, since each
    reading is measured from one before it.

    Raises:
        _ClashError: If a pitch read twice would have to be written two ways.
        EditError: If a pitch cannot be written where it is.
    """
    anchors = anchors or {}
    read: dict[int, Pitch] = {}
    spelled: dict[int, tuple[tuple[int, int, int], _Edit | None]] = {}
    anchored: dict[int, _Edit] = {}
    for use in _readings(document):
        reference = _measured_from(use, read, anchors)
        anchored.update(_anchor_changes(use, anchors))
        written = use.written
        now = _read(use, written.step, written.alter, written.marks, reference)
        if written.check is not None:
            now = Pitch(now.step, now.alter, ABSOLUTE_OCTAVE + written.check)
        target = wanted.get(use.order)
        if target is None:
            read[use.order] = now
            continue
        if target == _sounding(use.pitch, use.transpositions):
            pitch = use.pitch
        else:
            pitch = _untransposed(target, use.transpositions)
        read[use.order] = pitch
        if written.check is not None and pitch != use.pitch:
            raise EditError(N_("A note with an octave check must be changed in the text"))
        marks = written.marks
        if now != pitch:
            marks = pitch.octave - _read(use, pitch.step, pitch.alter, 0, reference).octave
        shape = (pitch.step, pitch.alter, marks)
        change = _respelled(written, use.language, pitch, marks)
        known = spelled.setdefault(written.name_span.start, (shape, change))
        if known[0] != shape:
            raise _ClashError
    changes = [change for _shape, change in spelled.values() if change] + list(anchored.values())
    return [apart(document.text, change) for change in changes]


def _anchor_changes(use: PitchUse, anchors: Mapping[int, Pitch]) -> dict[int, _Edit]:
    r"""The new text of the ``\relative`` and ``\octaveCheck`` pitches a reading starts from."""
    changes: dict[int, _Edit] = {}
    for anchor in (use.start, *use.checks):
        if anchor is not None and anchor.name_span.start in anchors:
            pitch = anchors[anchor.name_span.start]
            change = _respelled(anchor, use.language, pitch, pitch.octave - ABSOLUTE_OCTAVE)
            if change is not None:
                changes[change[0]] = change
    return changes


# Where commands begin and end -------------------------------------------------------------

_WRAPPERS = frozenset(
    {"\\tuplet", "\\times", "\\grace", "\\acciaccatura", "\\appoggiatura", "\\slashedGrace"}
)
"""The commands whose music takes its length from them."""


def whole_commands(tokens: Sequence[Token], start: int, end: int) -> tuple[int, int]:
    """``start`` to ``end`` widened until no tuplet or grace command is cut in two."""
    words = [t for t in tokens if t.kind not in (TokenKind.SPACE, TokenKind.COMMENT)]
    pairs = _brace_pairs(words)
    while True:
        first = next((i for i, t in enumerate(words) if t.start >= start), len(words))
        wrapper = None
        if first and words[first - 1].text in _WRAPPERS:
            wrapper = first - 1
        for brace in sorted((i for i, close in pairs.items() if i < first <= close), reverse=True):
            command = _command_of(words, brace)
            if command is not None:
                wrapper = command
                end = max(end, words[pairs[brace]].end)
                break
        if wrapper is None:
            break
        start = words[wrapper].start
    for brace, close in sorted(pairs.items()):
        if start <= words[brace].start < end:  # opened inside: take it to its end
            end = max(end, words[close].end)
    return start, end


def _brace_pairs(words: Sequence[Token]) -> dict[int, int]:
    """Each opening brace among ``words``, and the brace that closes it, by their places."""
    pairs: dict[int, int] = {}
    open_ones: list[int] = []
    for index, token in enumerate(words):
        if token.kind is TokenKind.OPEN_BRACE:
            open_ones.append(index)
        elif token.kind is TokenKind.CLOSE_BRACE and open_ones:
            pairs[open_ones.pop()] = index
    return pairs


def _command_of(words: Sequence[Token], brace: int) -> int | None:
    r"""Where the tuplet or grace command of the braces at ``brace`` is, if they have one."""
    index = brace - 1
    while index >= 0 and words[index].kind in (TokenKind.NUMBER, TokenKind.PUNCTUATION):
        index -= 1
    return index if index >= 0 and words[index].text in _WRAPPERS else None


def _taken_from(document: Document, start: int) -> int:
    r"""Where a command that is to stand before the note at ``start`` may be written.

    That is at the note, unless a tuplet or grace command takes the note alone, without
    braces: ``\grace b16`` and ``\tuplet 3/2 c8`` take the one piece of music that follows
    them, so what is written between such a command and its note is taken in the note's place
    and the note becomes a plain one. Then it is before that command.
    """
    words = significant(document.tokens)
    at = next((index for index, token in enumerate(words) if token.start >= start), len(words))
    command = _command_of(words, at)
    while command is not None:
        at, start = command, words[command].start
        command = _command_of(words, at)
    return start


# What an edit needs to know about a note ------------------------------------------------


def _event(document: Document, event_id: int) -> tuple[Event, NoteSyntax, Span]:
    event = document.event_by_id(event_id)
    syntax = document.syntax_of(event_id)
    if event is None or syntax is None or event.span is None:
        raise EditError(N_("This note is not written in the text on its own"))
    return event, syntax, event.span


def _untransposed(pitch: Pitch, transpositions: Sequence[Interval]) -> Pitch:
    r"""The pitch to write for a sounding pitch, undoing any ``\transpose`` around it."""
    try:
        for interval in reversed(transpositions):
            pitch = pitch.transposed(-interval)
    except ValueError as error:
        raise EditError(N_("This note cannot be spelled inside its transposition")) from error
    return pitch


def _written(pitch: Pitch, syntax: NoteSyntax) -> Pitch:
    r"""The pitch to write for a sounding pitch of this note."""
    return _untransposed(pitch, syntax.transpositions)


def _marks(target: Pitch, syntax: NoteSyntax, reference: Pitch | None) -> int:
    """The octave marks that make a written name mean ``target`` where it is written."""
    if syntax.mode is PitchMode.ABSOLUTE:
        return target.octave - ABSOLUTE_OCTAVE
    if syntax.mode is PitchMode.FIXED:
        return target.octave - syntax.fixed_octave
    base = reference or Pitch(3, 0, 3)
    return target.octave - relative_pitch(base, target.step, target.alter, 0).octave


def _spelled(pitch: Pitch, syntax: NoteSyntax, reference: Pitch | None) -> str:
    written = _written(pitch, syntax)
    return pitch_text(written, _marks(written, syntax, reference), syntax.language or "nederlands")


def _reference_after(event: Event, syntax: NoteSyntax) -> Pitch | None:
    """The pitch the next note is measured from in relative mode."""
    if event.kind is EventKind.NOTE and event.notes:
        return _written(event.notes[0].pitch, syntax)
    return syntax.reference


def written_out(event: Event, syntax: NoteSyntax, pitches: Sequence[Pitch]) -> _Edit:
    """``q`` or a duration alone, given its pitches in writing."""
    assert event.span is not None
    words = []
    reference = syntax.reference
    for pitch in pitches:
        words.append(_spelled(pitch, syntax, reference))
        reference = _written(pitch, syntax)
    word = words[0] if len(words) == 1 else f"<{' '.join(words)}>"
    return (event.span.start, syntax.duration_at, word)


def _on_written_pitches[**P](
    operation: Callable[Concatenate[Document, int, P], TextEdit],
) -> Callable[Concatenate[Document, int, P], TextEdit]:
    """Let an edit that works on written pitches take a duration alone: write them first."""

    @wraps(operation)
    def run(document: Document, event_id: int, /, *args: P.args, **options: P.kwargs) -> TextEdit:
        ready = with_pitches_written(document, [event_id])
        edit = operation(ready, event_id, *args, **options)
        if ready is document:
            return edit
        return one_edit(document.text, edit.apply(ready.text), edit.focus or 0)

    return run


def with_pitches_written(document: Document, event_ids: Iterable[int]) -> Document:
    """The score with the pitches of any duration alone among these events written out."""
    edits: list[_Edit] = []
    meant: dict[int, Sequence[Pitch]] = {}
    ids = set(event_ids)
    for event in document.events_in_id_order():
        syntax = document.syntax_of(event.id)
        if event.id in ids and syntax and syntax.bare and event.kind is EventKind.NOTE:
            pitches = _heard(document, event)
            meant[len(edits)] = pitches
            edits.append(written_out(event, syntax, pitches))
    if not edits:
        return document
    return parse(_settle(document, edits, ids, 0, meant=meant).apply(document.text))


def _duration_end(syntax: NoteSyntax) -> int:
    return syntax.duration_span.end if syntax.duration_span is not None else syntax.duration_at


def _rest_words(
    word: str, onset: Fraction, length: Fraction, event: Event, document: Document
) -> str:
    """Rests that fill ``length`` from ``onset``: bar by bar outside a tuplet, plain inside one."""
    if length <= 0:
        return ""
    if event.tuplets:
        values = note_values(length)
    else:
        lines = [bar.end for bar in document.score.bars]
        values = [piece.duration for piece in pieces(onset, length, lines)]
    return " ".join(word + duration_text(value) for value in values)


# Pitches ----------------------------------------------------------------------------------


def set_pitch(document: Document, event_id: int, note: int, pitch: Pitch) -> TextEdit:
    """Change one note of a note or chord to another pitch.

    Raises:
        EditError: If the note is not written on its own, or the change cannot be settled.
    """
    event, syntax, span = _event(document, event_id)
    if event.kind is not EventKind.NOTE or note >= len(event.notes):
        raise EditError(N_("Only a written note can be moved"))
    if note < len(syntax.pitches) and syntax.pitches[note].check is not None:
        raise EditError(N_("This note has an octave check; change it in the text"))
    pitches = list(_heard(document, event))
    pitches[note] = pitch
    changes: dict[int, tuple[Pitch, ...]] = {event_id: tuple(pitches)}
    focus = span.start
    if len(syntax.uses) == len(event.notes):
        use = syntax.uses[note]
        focus = use.written.name_span.start
        changes |= _same_text(document, event_id, use, event.notes[note].pitch, pitch)
    try:
        return _repitched(document, changes, focus)
    except _ClashError:
        raise EditError(_MOVES_OTHERS) from None


def _same_text(
    document: Document, event_id: int, use: PitchUse, old: Pitch, new: Pitch
) -> dict[int, tuple[Pitch, ...]]:
    """What the other readings of one written pitch become when it changes from ``old``."""
    was = _untransposed(old, use.transpositions)
    now = _untransposed(new, use.transpositions)
    found: dict[int, tuple[Pitch, ...]] = {}
    for event in document.events_in_id_order():
        syntax = document.syntax_of(event.id)
        if event.id == event_id or syntax is None:
            continue
        heard = _heard(document, event)
        if len(heard) != len(syntax.uses):
            continue
        pitches = list(heard)
        for index, other in enumerate(syntax.uses):
            if other.written.name_span.start == use.written.name_span.start:
                pitches[index] = _moved_alike(heard[index], other, was, now)
        if tuple(pitches) != heard:
            found[event.id] = tuple(pitches)
    return found


def _repitched(
    document: Document,
    changes: Mapping[int, tuple[Pitch, ...]],
    focus: int,
    anchors: Mapping[int, Pitch] | None = None,
    interval: Interval | None = None,
) -> TextEdit:
    r"""Give events other pitches, by their ids, and leave every other pitch as it is.

    ``interval`` transposes the key signatures as well, and ``anchors`` are new ``\relative``
    and ``\octaveCheck`` pitches. The new text is read and every note of it compared with what
    it should be.

    Raises:
        _ClashError: If a pitch read twice would have to be written two ways.
        EditError: If the notes cannot be written to sound as they should.
    """
    wanted, spelled = _spelling_needed(document, changes)
    ready = parse(apply_edits(document.text, spelled)) if spelled else document
    readings: dict[int, Pitch] = {}
    for event in ready.events_in_id_order():
        syntax = ready.syntax_of(event.id)
        if syntax is None or not syntax.uses:
            continue
        pitches = wanted.get(event.id, ())
        if len(pitches) == len(syntax.uses):  # not so for a chord partly copied: only checked
            readings.update((use.order, p) for use, p in zip(syntax.uses, pitches, strict=True))
    edits = _tuned(ready, readings, anchors)
    if interval is not None:
        edits += _key_edits(ready, interval)
    text = apply_edits(ready.text, edits)
    _check_pitches(document, parse(text), wanted)
    focus = _moved(_moved(focus, spelled, before=False), edits, before=False)
    return one_edit(document.text, text, focus)


def _spelling_needed(
    document: Document, changes: Mapping[int, tuple[Pitch, ...]]
) -> tuple[dict[int, tuple[Pitch, ...]], list[_Edit]]:
    """What every event is to sound, and the ``q`` and durations alone to write out for it.

    A ``q`` that is not changed itself follows its chord; a duration alone keeps its pitches.
    """
    wanted: dict[int, tuple[Pitch, ...]] = {}
    edits: dict[int, _Edit] = {}
    owners: dict[int, tuple[int, int]] = {}  # a reading's order -> its event and note
    spelled_out = -1  # the last event written out, which what follows would now repeat
    for event in document.events_in_id_order():
        syntax = document.syntax_of(event.id)
        old = _heard(document, event)
        pitches = changes.get(event.id, old)
        if syntax is not None:
            owners.update((use.order, (event.id, i)) for i, use in enumerate(syntax.uses))
        if syntax is not None and syntax.repeat and not syntax.uses and old:
            sources = [owners[use.order] for use in syntax.copies if use.order in owners]
            sound = tuple(wanted[source][note] for source, note in sources)
            if sources and spelled_out > max(source for source, _note in sources):
                sound = wanted[spelled_out]
            if not syntax.bare and event.id not in changes:
                pitches = sound
            elif pitches != sound and event.span is not None:
                edits.setdefault(event.span.start, written_out(event, syntax, pitches))
                spelled_out = event.id
        wanted[event.id] = pitches
    return wanted, list(edits.values())


def _check_pitches(old: Document, new: Document, wanted: Mapping[int, tuple[Pitch, ...]]) -> None:
    """Refuse a change of pitches after which any note or rest is not as it should be."""
    before, after = old.events_in_id_order(), new.events_in_id_order()
    if len(before) != len(after):
        raise EditError(_MOVES_OTHERS)
    for was, now in zip(before, after, strict=True):
        same = (was.id, was.kind, was.onset, was.length) == (
            now.id,
            now.kind,
            now.onset,
            now.length,
        )
        if not same or _heard(new, now) != wanted[was.id]:
            raise EditError(_MOVES_OTHERS)


def move_in_time(
    document: Document,
    event_id: int,
    target_id: int,
    steps: int = 0,
    note: int | None = None,
    block: Collection[int] = (),
) -> TextEdit:
    """Move a note, chord or run of them to another beat of its voice, and up or down (A19).

    The note ``event_id`` lands on ``target_id``; the other events of ``block``, which with it
    must follow each other in the voice, keep their distance from it. Each takes the place of
    a note or rest as long as itself, and what is left behind becomes rests, so every bar still
    adds up. ``steps`` also moves the pitches along the staff, as :func:`move` does: only note
    ``note`` of a single chord when one is named.

    Raises:
        EditError: If the events are not in one voice or not next to each other, a landing
            place is missing or of another length, or one is not written on its own.
    """
    if event_id == target_id:
        raise EditError(N_("Drop the note on another beat"))
    event = _event(document, event_id)[0]
    target, _syntax, target_span = _event(document, target_id)
    if event.kind is not EventKind.NOTE or not event.notes:
        raise EditError(N_("Only a written note can be moved"))
    if target.kind not in (EventKind.NOTE, EventKind.REST):
        raise EditError(N_("Drop the note on a note or a rest"))
    for staff in document.score.staves:
        for voice in staff.voices:
            if event in voice.events and target in voice.events:
                moving = {event_id, *block}
                run = _run(voice, moving)
                landing = _landing(document, voice, run, target.onset - event.onset)
                only = note if len(moving) == 1 else None
                edits, meant = _moved_words(document, staff, voice, run, landing, (steps, only))
                touched = moving | set(landing)
                return _settle(document, edits, touched, target_span.start, meant=meant)
    raise EditError(N_("A note moves along its own voice only"))


def _run(voice: Voice, ids: set[int]) -> list[Event]:
    """These events of a voice, which must follow each other in it."""
    places = [index for index, each in enumerate(voice.events) if each.id in ids]
    if len(places) != len(ids) or places[-1] - places[0] != len(places) - 1:
        raise EditError(N_("Only notes that follow each other can be moved together"))
    return [voice.events[index] for index in places]


def _landing(
    document: Document, voice: Voice, run: Sequence[Event], distance: Fraction
) -> dict[int, Event]:
    """Which event of the run takes the place of each event ``distance`` further on."""
    at = {each.onset: each for each in voice.events if not each.grace}
    movable = (EventKind.NOTE, EventKind.REST)
    landing: dict[int, Event] = {}
    for source in run:
        there = at.get(source.onset + distance)
        if (
            there is None
            or there.kind not in movable
            or source.kind not in movable
            or (source.length, source.tuplets) != (there.length, there.tuplets)
        ):
            raise EditError(N_("Drop the note on a note or rest as long as itself"))
        if any(written.check is not None for written in _event(document, source.id)[1].pitches):
            raise EditError(N_("This note has an octave check; change it in the text"))
        landing[there.id] = source
    return landing


def _moved_words(
    document: Document,
    staff: Staff,
    voice: Voice,
    run: Sequence[Event],
    landing: dict[int, Event],
    pitch_move: tuple[int, int | None],
) -> tuple[list[_Edit], dict[int, Sequence[Pitch]]]:
    """Notes where the run lands and rests where it leaves, and what the notes are to sound.

    ``pitch_move`` is the steps along the staff, and the one note of a chord they move, or
    None for all of them. The octave marks written here are a first guess, put right when
    the edit is settled.
    """
    steps, only = pitch_move
    affected = {each.id for each in run} | set(landing)
    edits: list[_Edit] = []
    meant: dict[int, Sequence[Pitch]] = {}
    chain: Pitch | None = None
    previous = -2
    for index, each in enumerate(voice.events):
        if each.id not in affected:
            continue
        _found, here, span = _event(document, each.id)
        # in relative mode a note is read from the one before, which may be one just written
        reference = chain if index == previous + 1 else here.reference
        previous, chain = index, reference
        source = landing.get(each.id)
        words = []
        sounds = []
        for number, written in enumerate(source.notes if source else ()):
            pitch = written.pitch
            if steps and only in (None, number):
                pitch = _stepped(pitch, steps, staff, each.onset)
            sounds.append(pitch)
            words.append(_spelled(pitch, here, reference))
            reference = _written(pitch, here)
            if number == 0:
                chain = reference
        text = "r" if not words else words[0] if len(words) == 1 else f"<{' '.join(words)}>"
        if sounds:
            meant[len(edits)] = sounds
        edits.append((span.start, here.duration_at, text))
    return edits, meant


def _stepped(pitch: Pitch, steps: int, staff: Staff, position: Fraction) -> Pitch:
    """A pitch moved along the staff, taking the key's accidental; an octave keeps its own."""
    if steps % 7 == 0:
        return Pitch(pitch.step, pitch.alter, pitch.octave + steps // 7)
    diatonic = pitch.diatonic + steps
    return Pitch.from_diatonic(diatonic, staff.key_at(position).alteration(diatonic % 7))


def move(document: Document, event_id: int, note: int, steps: int) -> TextEdit:
    """Move a note up or down the staff by steps, taking the accidental of the key signature.

    Seven steps move it an octave and keep its accidental.

    Raises:
        EditError: As :func:`set_pitch` does.
    """
    event, _syntax, _span = _event(document, event_id)
    if not event.notes or note >= len(event.notes):
        raise EditError(N_("Only a written note can be moved"))
    current = event.notes[note].pitch
    staff = next(s for s in document.score.staves for v in s.voices if event in v.events)
    return set_pitch(document, event_id, note, _stepped(current, steps, staff, event.onset))


LEDGER_LINES = 5
"""The most ledger lines a dragged note may need before the move is refused."""

STAFF_REACH = TOP_LINE + LEDGER_LINES * 2
"""How far from the middle line, in half spaces, a note may sit on any staff."""


def _staff_step(pitch: Pitch, clef: Clef) -> int:
    """Where a pitch sits on a staff of this clef, in half spaces above the middle line."""
    return pitch.diatonic - MIDDLE_LINE[clef]


def _bar_note_words(
    document: Document, event: Event, syntax: NoteSyntax, pitch: Pitch, duration: Duration | None
) -> tuple[str, int, set[int]]:
    """The words a bar rest becomes when a note of ``duration`` is put into it.

    Answers the words, where the note starts among them, and the events the words stand for
    (a bar rest may stand for several bars, ``R1*4``). No duration takes the whole bar.
    """
    span = event.span
    assert span is not None
    twins = sorted(
        (e for e in document.events_at_start(span.start) if e.span == span),
        key=lambda e: e.onset,
    )
    index = twins.index(event)
    each = event.duration
    bar_length = event.length
    length = min(duration.length if duration else bar_length, bar_length)
    value = Duration.from_length(length) or each
    words = []
    if index:
        words.append("R" + duration_text(Duration(each.log2, each.dots, each.multiplier * index)))
    focus_at = len(" ".join(words)) + (1 if words else 0)
    words.append(_spelled(pitch, syntax, syntax.reference) + duration_text(value))
    rests = _rest_words("r", event.onset + length, bar_length - length, event, document)
    if rests:
        words.append(rests)
    after = len(twins) - index - 1
    if after:
        words.append("R" + duration_text(Duration(each.log2, each.dots, each.multiplier * after)))
    return " ".join(words), focus_at, {e.id for e in twins}


def _sounding_at(target: Staff, position: Fraction) -> Event:
    """The one event of a staff that holds a position; refused when there is none, or two."""
    found = [
        event
        for voice in target.voices
        for event in voice.events
        if event.length and event.onset <= position < event.onset + event.length
    ]
    if not found:
        raise EditError(N_("The other staff has no music at this moment"))
    if len(found) > 1:
        raise EditError(N_("The other staff has several voices here; move it in the text"))
    return found[0]


def _landing_edits(
    document: Document, target: Staff, position: Fraction, pitch: Pitch, moved: Event
) -> tuple[list[_Edit], set[int], int]:
    """The edits that put a note of ``pitch`` and ``moved``'s length into ``target``.

    A rest there gives its place to the note (a bar rest is split around it); a note there
    is a collision and refuses. Answers the edits, the events they touch, and where the
    note begins in the text.
    """
    event, syntax, span = _event(document, _sounding_at(target, position).id)
    if event.kind is EventKind.NOTE:
        raise EditError(N_("The other staff has a note at this moment"))
    touched = {event.id}
    if event.kind is EventKind.MEASURE_REST:
        words, at, ids = _bar_note_words(document, event, syntax, pitch, moved.duration)
        return [(span.start, _duration_end(syntax), words)], touched | ids, span.start + at
    word = _spelled(pitch, syntax, syntax.reference) + duration_text(moved.duration)
    edits: list[_Edit] = [(span.start, _duration_end(syntax), word)]
    if moved.duration.length < event.duration.length:
        scale = event.length / event.duration.length if event.duration.length else Fraction(1)
        rests = _rest_words(
            "s" if event.kind is EventKind.SKIP else "r",
            event.onset + moved.duration.length * scale,
            event.duration.length - moved.duration.length,
            event,
            document,
        )
        if rests:
            edits.append((span.end, span.end, " " + rests))
    return edits, touched, span.start


@_on_written_pitches
def move_to_staff(document: Document, event_id: int, staff_index: int, steps: int = 0) -> TextEdit:
    """Move a written note to another staff: a rest takes its place, the pitch comes along.

    The pitch keeps its sound, or moves by ``steps`` (taking the key's accidental, as
    :func:`move` does), and is spelled anew for the staff it lands on; the rest left behind
    fills the bar as the notation asks. Refused when the note already lives there,
    when it would need more than five ledger lines on the other staff, or when the other
    staff has a note or several voices at the moment.

    Raises:
        EditError: If the note is not written on its own, the staff is unknown, or the
            change cannot be settled.
    """
    event, syntax, span = _event(document, event_id)
    if event.kind is not EventKind.NOTE or not syntax.pitches:
        raise EditError(N_("Only a written note can change staff"))
    staves = document.score.staves
    if not 0 <= staff_index < len(staves):
        raise EditError(N_("There is no such staff"))
    staff = next((s for s in staves for v in s.voices if event in v.events), None)
    if staff is None:
        raise EditError(N_("The note is not in any staff of the score"))
    target = staves[staff_index]
    if target is staff:
        raise EditError(N_("The note is on this staff already"))
    position = event.onset
    pitch = event.notes[0].pitch
    if steps:
        diatonic = pitch.diatonic + steps
        pitch = Pitch.from_diatonic(diatonic, target.key_at(position).alteration(diatonic % 7))
    if abs(_staff_step(pitch, target.clef_at(position))) > STAFF_REACH:
        raise EditError(N_("Too far from the staff to read; move it in two steps"))
    landed, touched, focus = _landing_edits(document, target, position, pitch, event)
    leaving = _rest_words("r", position, event.duration.length, event, document)
    edits: list[_Edit] = [(span.start, _duration_end(syntax), leaving)]
    meant = {1: [pitch]}  # the first of the landing edits writes the note
    return _settle(document, [*edits, *landed], {event_id} | touched, focus, meant=meant)


def set_alteration(document: Document, event_id: int, note: int, alter: int) -> TextEdit:
    """Give a note a sharp (1), a flat (-1), a natural (0) or a double accidental.

    Raises:
        EditError: As :func:`set_pitch` does.
    """
    event, _syntax, _span = _event(document, event_id)
    if not event.notes or note >= len(event.notes):
        raise EditError(N_("Only a written note can be moved"))
    current = event.notes[note].pitch
    return set_pitch(document, event_id, note, Pitch(current.step, alter, current.octave))


REMINDER_SIGNS = ("!", "?")
"""What may follow a written pitch: ``!`` prints its accidental, ``?`` prints it in brackets."""


_TREMOLO = re.compile(r"\s*:\d*")


def toggle_tremolo(document: Document, event_id: int, value: int | str) -> TextEdit:
    """Tremble a note in values of ``value`` (``c4:32``), change the value, or stop.

    Raises:
        EditError: If the event is a rest, or the note is not written on its own.
    """
    event, syntax, span = _event(document, event_id)
    if event.kind is not EventKind.NOTE:
        raise EditError(N_("Only a note can have a tremolo"))
    start = _duration_end(syntax)
    written = _TREMOLO.match(document.text, start, span.end)
    if event.tremolo and written is None:
        raise EditError(N_("This mark is written somewhere the staff cannot change"))
    new = "" if event.tremolo == int(value) else f":{int(value)}"
    end = written.end() if written is not None else start
    return _settle(document, [(start, end, new)], {event_id}, span.start)


_FINGERING = re.compile(r"[-^_]\s*([0-5])(?!\d)")


def toggle_finger(document: Document, event_id: int, finger: int | str, note: int = 0) -> TextEdit:
    """Write, change or take away the finger of one note: ``c4-1``, ``<c-1 e>``.

    Raises:
        EditError: If the event is a rest, or the note is not written on its own.
    """
    event, syntax, span = _event(document, event_id)
    if event.kind is not EventKind.NOTE or (not syntax.pitches and syntax.chord):
        raise EditError(N_("Only a written note can have a fingering"))
    note = note if 0 <= note < len(event.notes) else 0
    if syntax.chord:  # inside the chord, right after the pitch
        start = syntax.pitches[note].marks_span.end
        while document.text[start] in "!?":
            start += 1
        following = syntax.pitches[note + 1 :]
        end = (
            following[0].name_span.start
            if following
            else document.text.rfind(">", start, _duration_end(syntax))
        )
    else:  # after the duration, and after a tremolo's value
        start, end = _duration_end(syntax), span.end
        trembled = _TREMOLO.match(document.text, start, end)
        start = trembled.end() if trembled is not None else start
    written = _FINGERING.search(document.text, start, max(start, end))
    if event.notes[note].finger is not None and written is None:
        raise EditError(N_("This mark is written somewhere the staff cannot change"))
    if written is None:
        edit = (start, start, f"-{int(finger)}")
    elif int(written.group(1)) == int(finger):
        edit = (written.start(), written.end(), "")
    else:
        edit = (written.start(1), written.end(1), str(int(finger)))
    return _settle(document, [edit], {event_id}, span.start)


@_on_written_pitches
def toggle_reminder(
    document: Document, event_id: int, sign: str, note: int | None = None
) -> TextEdit:
    """Print a note's accidental even where the key or the bar implies it, or stop doing so.

    ``!`` prints it plainly (a reminder natural, say), ``?`` in brackets, as a courtesy. The
    sign is put on every note of a chord, or taken off all of them if all have it; with
    ``note``, only on that one.

    Raises:
        EditError: If the event is not a written note.
    """
    event, syntax, span = _event(document, event_id)
    if event.kind is not EventKind.NOTE or not syntax.pitches:
        raise EditError(N_("Only a note can have an accidental"))
    chosen = syntax.pitches if note is None else syntax.pitches[note : note + 1]
    present = all((p.forced if sign == "!" else p.cautionary) for p in chosen)
    edits: list[_Edit] = []
    for written in chosen:
        at = written.marks_span.end
        signs = len(document.text[at : at + 2]) - len(document.text[at : at + 2].lstrip("!?"))
        edits.append((at, at + signs, "" if present else sign))
    return _settle(document, edits, {event_id}, span.start)


# Durations --------------------------------------------------------------------------------


def _duration_edits(
    document: Document, event: Event, syntax: NoteSyntax, duration: Duration
) -> list[_Edit]:
    """Write another note value, and rests after it for what a shorter one leaves."""
    if event.kind is EventKind.MEASURE_REST:
        raise EditError(N_("A bar rest takes the whole bar; put a note into it instead"))
    assert event.span is not None
    start = syntax.duration_span.start if syntax.duration_span else syntax.duration_at
    edits: list[_Edit] = [(start, _duration_end(syntax), duration_text(duration))]
    left = event.duration.length - duration.length
    if left > 0 and not event.grace:
        word = "s" if event.kind is EventKind.SKIP else "r"
        scale = event.length / event.duration.length if event.duration.length else Fraction(1)
        onset = event.onset + duration.length * scale
        rests = _rest_words(word, onset, left, event, document)
        edits.append((event.span.end, event.span.end, " " + rests))
    return edits


def set_duration(document: Document, event_id: int, duration: Duration) -> TextEdit:
    """Give a note or rest another note value. A shorter one leaves rests to keep the bar full.

    Raises:
        EditError: If the note is not written on its own.
    """
    event, syntax, span = _event(document, event_id)
    return _settle(
        document, _duration_edits(document, event, syntax, duration), {event_id}, span.start
    )


def rest_of(document: Document, event_id: int, duration: Duration) -> TextEdit:
    """Turn a note or a rest into a rest of a given value; a shorter one leaves rests after it.

    Raises:
        EditError: If the event is not written on its own, or is a bar rest.
    """
    event, syntax, span = _event(document, event_id)
    if event.grace:
        return _without_grace(document, event_id, span)
    edits = _duration_edits(document, event, syntax, duration)
    if event.kind is EventKind.NOTE:
        edits.insert(0, (span.start, syntax.duration_at, "r"))
    return _settle(document, edits, {event_id}, span.start)


def toggle_dot(document: Document, event_id: int) -> TextEdit:
    """Add a dot to a note value, or take it away.

    Raises:
        EditError: As :func:`set_duration` does.
    """
    event, _syntax, _span = _event(document, event_id)
    current = event.duration
    dots = 0 if current.dots else 1
    return set_duration(document, event_id, Duration(current.log2, dots, current.multiplier))


# Rests and new notes ----------------------------------------------------------------------


def to_rest(document: Document, event_id: int) -> TextEdit:
    """Turn a note into a rest of the same length; a rest is taken out altogether.

    Raises:
        EditError: If the note is not written on its own.
    """
    event, syntax, span = _event(document, event_id)
    if event.grace:
        return _without_grace(document, event_id, span)
    if event.kind is EventKind.NOTE:
        edit = (span.start, syntax.duration_at, "r")
        return _settle(document, [edit], {event_id}, span.start)
    twins = [e for e in document.events_at_start(span.start) if e.span == span]
    if event.kind is EventKind.MEASURE_REST and len(twins) > 1:
        each = event.duration
        fewer = Duration(each.log2, each.dots, each.multiplier * (len(twins) - 1))
        start = syntax.duration_span.start if syntax.duration_span else syntax.duration_at
        edit = (start, _duration_end(syntax), duration_text(fewer))
        return _settle(document, [edit], {e.id for e in twins}, span.start)
    end = span.end
    text = document.text
    while end < len(text) and text[end] == " ":
        end += 1
    return _settle(document, [(span.start, end, "")], {event_id}, span.start)


_GRACE_BEFORE = re.compile(r"\\(?:acciaccatura|appoggiatura|slashedGrace|grace)\s*$")
"""The command that makes the one note after it a grace note."""


def _without_grace(document: Document, event_id: int, span: Span) -> TextEdit:
    r"""A grace note taken out, with the command before it: a grace note has no rest.

    In a group (``\grace { c16 d }``) only the note goes; the group's other notes stay.
    """
    text = document.text
    command = _GRACE_BEFORE.search(text, 0, span.start)
    start = command.start() if command is not None else span.start
    end = span.end
    while end < len(text) and text[end] == " ":
        end += 1
    return _settle(document, [(start, end, "")], {event_id}, start)


def fill_rest(
    document: Document, event_id: int, pitch: Pitch, duration: Duration | None = None
) -> TextEdit:
    """Put a note where a rest was: the whole rest, or ``duration`` of it and rests after.

    Raises:
        EditError: If the rest is not written on its own.
    """
    event, syntax, span = _event(document, event_id)
    if event.kind is EventKind.NOTE:
        raise EditError(N_("There is a note here already"))
    if event.kind is EventKind.MEASURE_REST:
        return _fill_bar(document, event, syntax, pitch, duration)
    note = _spelled(pitch, syntax, syntax.reference)
    meant = {0: [pitch]}
    if duration is None or duration.length >= event.duration.length:
        edit = (span.start, syntax.duration_at, note)
        return _settle(document, [edit], {event_id}, span.start, meant=meant)
    word = "s" if event.kind is EventKind.SKIP else "r"
    scale = event.length / event.duration.length if event.duration.length else Fraction(1)
    rests = _rest_words(
        word,
        event.onset + duration.length * scale,
        event.duration.length - duration.length,
        event,
        document,
    )
    edits: list[_Edit] = [
        (span.start, _duration_end(syntax), note + duration_text(duration)),
        (span.end, span.end, " " + rests),
    ]
    return _settle(document, edits, {event_id}, span.start, meant=meant)


def _fill_bar(
    document: Document, event: Event, syntax: NoteSyntax, pitch: Pitch, duration: Duration | None
) -> TextEdit:
    """A note in one bar of a bar rest, which may stand for several bars (``R1*4``)."""
    span = event.span
    assert span is not None
    words, at, ids = _bar_note_words(document, event, syntax, pitch, duration)
    edit = (span.start, _duration_end(syntax), words)
    return _settle(document, [edit], ids, span.start + at, meant={0: [pitch]})


def insert_after(
    document: Document, event_id: int, pitch: Pitch | None, duration: Duration
) -> TextEdit:
    """Write a note (or a rest, for no pitch) after a note or rest of the same voice.

    Raises:
        EditError: If the note is not written on its own, or the change cannot be settled.
    """
    event, syntax, span = _event(document, event_id)
    word = "r" if pitch is None else _spelled(pitch, syntax, _reference_after(event, syntax))
    edit = (span.end, span.end, " " + word + duration_text(duration))
    meant = {} if pitch is None else {0: [pitch]}
    added = _settle(document, [edit], {event_id}, span.end, skip=1, meant=meant)
    if _past_a_second_voice(document, event, added):
        return _into_the_next_bar(document, event, pitch, duration)
    return added


def _past_a_second_voice(document: Document, event: Event, added: TextEdit) -> bool:
    """Whether a note added after a full second voice pushed the music of the other voice on."""
    bar = document.score.bar_at(event.onset)
    voice = next(v for s in document.score.staves for v in s.voices if event in v.events)
    if voice.number < 2 or bar is None or event.end < bar.end:
        return False

    def others(score: Score) -> Counter[tuple[int, Fraction]]:
        return Counter(
            (note.pitch.midi, each.onset)
            for staff in score.staves
            for other in staff.voices
            if other.number != voice.number
            for each in other.events
            for note in each.notes
        )

    return bool(others(document.score) - others(parse(added.apply(document.text)).score))


def _into_the_next_bar(
    document: Document, event: Event, pitch: Pitch | None, duration: Duration
) -> TextEdit:
    """Carry a second voice on: give the next bar one, and write the note at its start."""
    from euterpes.core.lilypond.voice_edits import add_voice  # which builds on this module

    full = N_("The second voice of this bar is full")
    bar = document.score.bar_at(event.onset)
    assert bar is not None
    staff, voice = next(
        (s, v) for s in document.score.staves for v in s.voices if event in v.events
    )
    there = [(v.number, e) for v in staff.voices for e in v.events if e.onset == bar.end]
    if any(number == voice.number for number, _e in there) or not there:
        raise EditError(full)
    ready = parse(add_voice(document, there[0][1].id).apply(document.text))
    rest = next(
        (
            e
            for s in ready.score.staves
            if s.number == staff.number
            for v in s.voices
            if v.number == 2
            for e in v.events
            if e.onset == bar.end and e.kind is EventKind.REST
        ),
        None,
    )
    if rest is None or rest.span is None:
        raise EditError(full)
    if pitch is None:
        return one_edit(document.text, ready.text, rest.span.start)
    written = fill_rest(ready, rest.id, pitch, duration)
    return one_edit(document.text, written.apply(ready.text), written.focus or 0)


@_on_written_pitches
def make_triplet(document: Document, event_id: int) -> TextEdit:
    r"""Split a note or rest into a triplet of the same length: the note, then two rests.

    ``c4`` becomes ``\tuplet 3/2 { c8 r8 r8 }``, so the bar stays full.

    Raises:
        EditError: If the event is dotted, a grace note, in a tuplet already, a whole bar's
            rest, too short to split, or not written on its own.
    """
    event, syntax, span = _event(document, event_id)
    plain = event.kind in (EventKind.NOTE, EventKind.REST) and not event.grace
    shape = event.duration
    if not plain or event.tuplets or shape.dots or shape.multiplier != 1 or shape.log2 >= 7:
        raise EditError(N_("Only a plain note or rest, outside a tuplet, makes a triplet"))
    value = duration_text(Duration(shape.log2 + 1))
    written = syntax.duration_span.start if syntax.duration_span else syntax.duration_at
    first = document.text[span.start : written] + value
    first += document.text[_duration_end(syntax) : span.end]
    opening = "\\tuplet 3/2 { "
    words = f"{opening}{first} r{value} r{value} }}"
    edit = (span.start, span.end, words)
    meant = {0: _heard(document, event)} if syntax.uses else {}
    return _settle(document, [edit], {event_id}, span.start, skip=len(opening), meant=meant)


GRACE_KINDS = ("acciaccatura", "appoggiatura")


def add_grace(document: Document, event_id: int, kind: str) -> TextEdit:
    r"""Write a grace note before a note, a step above it: ``\acciaccatura d8 c4``.

    The grace note is then moved to its pitch like any note.

    Raises:
        EditError: If the event is not a note written on its own.
    """
    event, syntax, span = _event(document, event_id)
    if event.kind is not EventKind.NOTE or event.grace or kind not in GRACE_KINDS:
        raise EditError(N_("A grace note goes before a note"))
    top = max((note.pitch for note in event.notes), key=lambda pitch: pitch.diatonic)
    above = top.diatonic + 1
    key = next(
        staff.key_at(event.onset)
        for staff in document.score.staves
        for voice in staff.voices
        if event in voice.events
    )
    pitch = Pitch.from_diatonic(above, key.alteration(above % 7))
    words = f"\\{kind} {_spelled(pitch, syntax, syntax.reference)}8 "
    edit = (span.start, span.start, words)
    return _settle(document, [edit], set(), span.start, skip=len(words), meant={0: [pitch]})


_BAR_LINE = re.compile(r'\s*\\bar\s*"([^"]*)"')


def set_bar_line(document: Document, event_id: int, sign: str) -> TextEdit:
    r"""End the bar of a note with a bar line (``||``, ``|.``); the same again takes it away.

    Raises:
        EditError: If the note is not written on its own, or the bar's last note is not.
    """
    event, _syntax, _span = _event(document, event_id)
    bars = document.score.bars
    if not bars:
        raise EditError(N_("This note is not in a bar of its own staff"))
    # Grace notes after the last note stand past the last bar: theirs is the last bar.
    bar = document.score.bar_at(event.onset) or bars[-1]
    voice = next(
        voice for staff in document.score.staves for voice in staff.voices if event in voice.events
    )
    inside = [e for e in voice.events if e.onset < bar.end and e.span is not None]
    last = inside[-1] if inside else event
    _last, _written_as, span = _event(document, last.id)
    found = _BAR_LINE.match(document.text, span.end)
    if found is None:
        edit = (span.end, span.end, f' \\bar "{sign}"')
    elif found.group(1) == sign:
        edit = (found.start(), found.end(), "")
    else:
        edit = (found.start(1), found.end(1), sign)
    return _settle(document, [edit], set(), _span.start)


@_on_written_pitches
def add_to_chord(document: Document, event_id: int, pitch: Pitch) -> TextEdit:
    """Add a pitch to a note, making it a chord, or to a chord.

    Raises:
        EditError: If the note is not written on its own, or already has this pitch.
    """
    event, syntax, span = _event(document, event_id)
    if event.kind is not EventKind.NOTE or not syntax.pitches:
        raise EditError(N_("A pitch can only be added to a written note or chord"))
    if any(note.pitch == pitch for note in event.notes):
        raise EditError(N_("The chord has this note already"))
    word = _spelled(pitch, syntax, _written(event.notes[-1].pitch, syntax))
    text = document.text
    if syntax.chord:
        closing = syntax.duration_at - 1
        edit = (closing, closing, " " + word)
        return _settle(document, [edit], {event_id}, span.start, meant={0: [pitch]})
    written = text[span.start : syntax.duration_at]
    edit = (span.start, syntax.duration_at, f"<{written} {word}>")
    meant = {0: [event.notes[0].pitch, pitch]}
    return _settle(document, [edit], {event_id}, span.start, meant=meant)


# Marks ------------------------------------------------------------------------------------


def _find(region: str, forms: tuple[str, ...]) -> tuple[int, str] | None:
    """The first place one of ``forms`` is written in ``region``, longest forms first."""
    found = []
    for form in sorted(forms, key=len, reverse=True):
        at = region.find(form)
        while at >= 0:
            after = region[at + len(form) : at + len(form) + 1]
            if not (form[-1].isalpha() and after.isalpha()):  # \trill is not \trillSpan
                found.append((at, form))
                break
            at = region.find(form, at + 1)
    return min(found) if found else None


def toggle_mark(document: Document, event_id: int, mark: str) -> TextEdit:
    """Add an articulation (``staccato``, ``fermata``...) or a tie, or take it away.

    Raises:
        EditError: If the note is not written on its own, or a rest is to be tied.
    """
    event, syntax, span = _event(document, event_id)
    if mark == "tie":
        if event.kind is not EventKind.NOTE:
            raise EditError(N_("Only a note can be tied"))
        forms: tuple[str, ...] = ("~",)
        present = all(note.tie for note in event.notes)
    else:
        forms = ARTICULATION_FORMS[mark]
        present = mark in event.articulations
    start = _duration_end(syntax)
    if not present:
        edit = (span.end, span.end, forms[0])
        return _settle(document, [edit], {event_id}, span.start)
    found = _find(document.text[start : span.end], forms)
    if found is None:
        raise EditError(N_("This mark is written somewhere the staff cannot change"))
    at, form = found
    edit = (start + at, start + at + len(form), "")
    return _settle(document, [edit], {event_id}, span.start)


PEDAL_FORMS = {
    "down": r"\sustainOn",
    "up": r"\sustainOff",
    "change": r"\sustainOff\sustainOn",
    "sostenuto down": r"\sostenutoOn",
    "sostenuto up": r"\sostenutoOff",
    "una corda": r"\unaCorda",
    "tre corde": r"\treCorde",
}
"""How each use of a pedal is written after a note: a change lifts the sustain and presses it."""

_PEDAL_FAMILIES = (
    (r"\sustainOff", r"\sustainOn"),
    (r"\sostenutoOff", r"\sostenutoOn"),
    (r"\treCorde", r"\unaCorda"),
)
_PEDAL_KINDS = {
    ("down",): "down",
    ("up",): "up",
    ("up", "down"): "change",
    ("sostenuto down",): "sostenuto down",
    ("sostenuto up",): "sostenuto up",
    ("una corda",): "una corda",
    ("tre corde",): "tre corde",
}


def set_pedal(document: Document, event_id: int, kind: str) -> TextEdit:
    """Put a pedal down at a note, lift it, or change it; the same again takes it away.

    The sustain, sostenuto and una corda pedals are separate: setting one leaves the others.

    Raises:
        EditError: If the event is not written on its own.
    """
    event, syntax, span = _event(document, event_id)
    start = _duration_end(syntax)
    region = document.text[start : span.end]
    own = PEDAL_FORMS[kind]
    family = next(forms for forms in _PEDAL_FAMILIES if forms[0] in own or forms[1] in own)
    edits: list[_Edit] = []
    for form in family:
        at = region.find(form)
        while at >= 0:
            edits.append((start + at, start + at + len(form), ""))
            at = region.find(form, at + len(form))
    here = tuple(move for move in event.pedal if PEDAL_FORMS_OF[move] in family)
    if _PEDAL_KINDS.get(here) != kind:
        edits.append((span.end, span.end, own))
    return _settle(document, edits, {event_id}, span.start)


def set_dynamic(document: Document, event_id: int, dynamic: str) -> TextEdit:
    """Put a dynamic such as ``mf`` on a note, replace the one it has, or take the same away.

    Raises:
        EditError: If the note is not written on its own.
    """
    event, syntax, span = _event(document, event_id)
    start = _duration_end(syntax)
    if not event.dynamic:
        edit = (span.end, span.end, "\\" + dynamic)
        return _settle(document, [edit], {event_id}, span.start)
    found = _find(document.text[start : span.end], ("\\" + event.dynamic,))
    if found is None:
        raise EditError(N_("This mark is written somewhere the staff cannot change"))
    at, form = found
    new = "" if dynamic == event.dynamic else "\\" + dynamic
    if not new and at > 0 and document.text[start + at - 1] in "^_-":
        at -= 1  # ^\mf goes with its sign
        form = document.text[start + at] + form
    edit = (start + at, start + at + len(form), new)
    return _settle(document, [edit], {event_id}, span.start)


COMMAND_LENGTHS = {"clef": 2, "key": 3}
r"""How many words a clef and a key take: ``\key g \major`` takes three. A time has no count."""


def insert_command(document: Document, event_id: int, command: str) -> TextEdit:
    r"""Place ``\clef``, ``\key`` or ``\time`` before a note, replacing one of its kind there.

    A clef belongs to its staff. A time or key signature belongs to the whole score: it goes to
    the first note of the bar, where a musician looks for it, on every staff that has one there,
    and a transposing staff gets the key it reads (concert D major is E major for a clarinet in
    B flat). ``command`` names its tonic in Dutch; the text gets it in its own note names.

    Raises:
        EditError: If the note is not written on its own, or there is no note at the start
            of the bar for a time signature.
    """
    event, _syntax, span = _event(document, event_id)
    kind = command.split()[0].lstrip("\\")
    if kind not in ("time", "key"):
        edit = _command_edit(document, span.start, kind, command)
        return _settle(document, [edit], set(), span.start, skip=_to_the_note(edit))
    event = _bar_start(document, event, kind)
    assert event.span is not None
    concert = _key_of(command) if kind == "key" else None
    edits: dict[int, _Edit] = {}
    for staff, first in _bar_starts(document.score, event):
        assert first.span is not None
        written = command
        if concert is not None:
            syntax = document.syntax_of(first.id)
            language = syntax.language if syntax else note_language(document.text)
            written = _key_command(command, concert, staff.sounding, language or DUTCH)
        edits.setdefault(first.span.start, _command_edit(document, first.span.start, kind, written))
    mine = _to_the_note(edits[event.span.start])
    return _settle(document, sorted(edits.values()), set(), event.span.start, skip=mine)


def _command_edit(document: Document, offset: int, kind: str, command: str) -> _Edit:
    """Write a command before ``offset``, replacing one of its kind already there."""
    before = _command_before(document, offset, kind)
    if before is not None:
        return (before[0], before[1], command)
    return (offset, offset, command + " ")


def _to_the_note(edit: _Edit) -> int:
    """How far past its old place a note begins that :func:`_command_edit` wrote before.

    A command written new stands where the note began and pushes it on by its own length. One
    that takes the place of another ends before the note, as that one did: nothing is added.
    """
    start, end, new = edit
    return len(new) if start == end else 0


def _bar_starts(score: Score, event: Event) -> list[tuple[Staff, Event]]:
    """The first written event of ``event``'s bar on each staff, ``event`` itself first."""
    found: list[tuple[Staff, Event]] = []
    for staff in score.staves:
        firsts = [e for v in staff.voices for e in v.events if e.onset == event.onset and e.span]
        if event in firsts:
            found.insert(0, (staff, event))
        elif firsts:
            found.append((staff, firsts[0]))
    return found


def _key_of(command: str) -> Key:
    r"""The key a ``\key`` command sets."""
    staves = parse(f"{{ {command} c1 }}").score.staves
    return staves[0].key_at(Fraction(0)) if staves else Key(0)


def _written_key(concert: Key, sounding: int) -> Key:
    """The key a staff reads whose notes sound ``sounding`` semitones from what is written."""
    if not sounding:
        return concert
    fifths = concert.fifths + (-sounding * 7) % 12
    fifths = min((fifths - 12, fifths, fifths + 12), key=lambda f: (abs(f), -f))
    return Key(fifths, concert.mode)


def _key_command(command: str, concert: Key, sounding: int, language: str) -> str:
    r"""A ``\key`` command, given in Dutch, as a staff reads it that names notes in ``language``.

    ``sounding`` is how far the staff's notes sound from what is written, in semitones.
    """
    word, name, *mode = command.split()
    found = note_name(name, DUTCH)
    if found is None or (not sounding and note_name(name, language) == found):
        return command
    step, alter = found
    fifths = (0, 2, 4, -1, 1, 3, 5)[step] + 7 * alter  # the tonic's place among the fifths
    tonic = tonic_of(Key(fifths + _written_key(concert, sounding).fifths - concert.fifths))
    return " ".join((word, spell(tonic.step, tonic.alter, language), *mode))


def _bar_start(document: Document, event: Event, kind: str = "time") -> Event:
    bar = document.score.bar_at(event.onset)
    if bar is None or bar.start == event.onset:
        return event
    voice = next(v for s in document.score.staves for v in s.voices if event in v.events)
    first = next((e for e in voice.events if e.onset == bar.start and e.span), None)
    if first is None:
        if kind == "key":
            raise EditError(N_("A key signature goes at the start of a bar"))
        raise EditError(N_("A time signature goes at the start of a bar"))
    return first


def _command_before(document: Document, offset: int, kind: str) -> tuple[int, int] | None:
    r"""Where a command of this kind is written just before ``offset``, among such commands."""
    tokens = [t for t in document.tokens if t.end <= offset and t.text.strip()]
    tokens = [t for t in tokens if not t.text.startswith("%")]
    index = len(tokens)
    while index > 0:
        start = _command_start(tokens, index)
        if start is None:
            return None
        if tokens[start].text == "\\" + kind:
            return tokens[start].start, tokens[index - 1].end
        index = start
    return None


def _command_start(tokens: Sequence[Token], end: int) -> int | None:
    r"""Where the ``\clef``, ``\key`` or ``\time`` begins whose last word stands before ``end``."""
    for name, words in COMMAND_LENGTHS.items():
        start = end - words
        if start >= 0 and tokens[start].text == "\\" + name and _plain(tokens[start:end]):
            return start
    return _time_start(tokens, end)


def _time_start(tokens: Sequence[Token], end: int) -> int | None:
    r"""Where the ``\time`` begins whose fraction ends before ``end``.

    The fraction is three words as the text is cut, ``3``, ``/`` and ``4``, so no count of words
    finds it. How the beats are grouped may stand before it: ``\time 2,2,3 8/8``.
    """
    start = end - 3
    if start < 1 or tokens[start + 1].text != "/":
        return None
    if not (tokens[start].kind is tokens[end - 1].kind is TokenKind.NUMBER):
        return None
    while start > 0 and _groups_beats(tokens[start - 1]):
        start -= 1
    return start - 1 if start > 0 and tokens[start - 1].text == "\\time" else None


def _groups_beats(token: Token) -> bool:
    return token.kind in (TokenKind.NUMBER, TokenKind.SCHEME) or token.text == ","


def _plain(tokens: Sequence[Token]) -> bool:
    return all(t.text != "{" and t.text != "}" for t in tokens)


# Several notes at once -----------------------------------------------------------------------

Change = Callable[[Pitch, Staff, Event], Pitch]
"""How a batch edit changes each pitch: the old pitch, its staff and event, the new pitch."""


def _changed(
    document: Document, event_ids: Collection[int], change: Change, rests: bool = False
) -> dict[int, tuple[Pitch, ...]]:
    """What the notes become when ``change`` is made to the chosen events, by event id.

    An event written by the same text as a chosen one (a variable used twice, a repeat) changes
    with it. ``rests`` moves pitched rests too.
    """
    staves = {
        e.id: staff for staff in document.score.staves for v in staff.voices for e in v.events
    }
    kinds = (EventKind.NOTE, EventKind.REST) if rests else (EventKind.NOTE,)
    events = [e for e in document.events_in_id_order() if e.kind in kinds and e.id in staves]
    written: dict[int, tuple[Pitch, Pitch]] = {}  # a written pitch: what it was and becomes
    copies: dict[int, tuple[Pitch, ...]] = {}  # the same for a q or a duration alone
    for event in events:
        syntax = document.syntax_of(event.id)
        if event.id not in event_ids or syntax is None or event.span is None:
            continue
        old = _heard(document, event)
        new = tuple(change(pitch, staves[event.id], event) for pitch in old)
        if len(syntax.uses) != len(old):
            copies.setdefault(event.span.start, new)
            continue
        for use, was, now in zip(syntax.uses, old, new, strict=True):
            pair = _untransposed(was, use.transpositions), _untransposed(now, use.transpositions)
            written.setdefault(use.written.name_span.start, pair)
    return _following(document, events, written, copies)


def _following(
    document: Document,
    events: Sequence[Event],
    written: Mapping[int, tuple[Pitch, Pitch]],
    copies: Mapping[int, tuple[Pitch, ...]],
) -> dict[int, tuple[Pitch, ...]]:
    """What every event written by a changed text becomes, by event id.

    ``written`` tells, for each written pitch by its place, what it was and becomes;
    ``copies`` does the same for a ``q`` or a duration alone.
    """
    changes: dict[int, tuple[Pitch, ...]] = {}
    for event in events:
        syntax = document.syntax_of(event.id)
        if syntax is None or event.span is None:
            continue
        old = _heard(document, event)
        new = old
        if len(syntax.uses) != len(old):
            new = copies.get(event.span.start, old)
        else:
            pitches = list(old)
            for index, use in enumerate(syntax.uses):
                if use.written.name_span.start in written:
                    was, now = written[use.written.name_span.start]
                    pitches[index] = _moved_alike(old[index], use, was, now)
            new = tuple(pitches)
        if new != old:
            changes[event.id] = new
    return changes


def _moved_alike(heard: Pitch, use: PitchUse, was: Pitch, now: Pitch) -> Pitch:
    """What a reading sounds once its written pitch has gone from ``was`` to ``now``."""
    had = _untransposed(heard, use.transpositions)
    moved = Pitch(now.step, now.alter, had.octave + now.octave - was.octave)
    return _sounding(moved, use.transpositions)


def _first_span(document: Document, event_ids: Iterable[int]) -> int:
    r"""Where the first of these events starts in the score's own text, to put the focus on."""
    ids = set(event_ids)
    starts = [
        event.span.start
        for event in document.score.events()
        if event.id in ids and event.span is not None and document.syntax_of(event.id)
    ]
    return min(starts, default=0)


def _check_written(document: Document, event_ids: Collection[int]) -> None:
    r"""Refuse a selection of which nothing is written in the text, as notes of an ``\include``.

    Raises:
        EditError: If no chosen event is written here on its own.
    """
    if all(document.syntax_of(event_id) is None for event_id in event_ids):
        raise EditError(N_("This note is not written in the text on its own"))


def _shifted(steps: int) -> Change:
    def change(pitch: Pitch, staff: Staff, event: Event) -> Pitch:
        if steps % 7 == 0:
            return Pitch(pitch.step, pitch.alter, pitch.octave + steps // 7)
        diatonic = pitch.diatonic + steps
        return Pitch.from_diatonic(diatonic, staff.key_at(event.onset).alteration(diatonic % 7))

    return change


def _transposed(interval: Interval) -> Change:
    def change(pitch: Pitch, _staff: Staff, _event: Event) -> Pitch:
        try:
            return pitch.transposed(interval)
        except ValueError as error:
            raise EditError(
                N_("This needs more than a double sharp or flat; not transposed")
            ) from error

    return change


def move_many(document: Document, event_ids: Iterable[int], steps: int) -> TextEdit:
    """Move every note of the chosen events up or down the staff by steps (7 is an octave).

    Raises:
        EditError: If a note is not written on its own, or the change cannot be settled.
    """
    ids = set(event_ids)
    if not any(e.id in ids and e.kind is EventKind.NOTE for e in document.score.events()):
        raise EditError(N_("Select some notes first"))
    _check_written(document, ids)
    changes = _changed(document, ids, _shifted(steps))
    try:
        return _repitched(document, changes, _first_span(document, ids))
    except _ClashError:
        raise EditError(_MOVES_OTHERS) from None


def delete_many(document: Document, event_ids: Iterable[int]) -> TextEdit:
    """Turn every chosen note into a rest of the same length.

    Raises:
        EditError: If nothing is selected, or the change cannot be settled.
    """
    ids = set(event_ids)
    edits: list[_Edit] = []
    for event in document.score.events():
        syntax = document.syntax_of(event.id)
        if event.id in ids and event.kind is EventKind.NOTE and syntax and event.span:
            edits.append((event.span.start, syntax.duration_at, "r"))
    if not edits:
        raise EditError(N_("Select some notes first"))
    return _settle(document, edits, ids, _first_span(document, ids))


def transpose(
    document: Document, interval: Interval, event_ids: Iterable[int] | None = None
) -> TextEdit:
    """Transpose the chosen events, or every note of the score, by an interval.

    For the whole score the key signatures are transposed too. Spellings follow the interval:
    a major third up from B flat is D.

    Raises:
        EditError: If a note cannot be spelled, or the change cannot be settled.
    """
    whole = event_ids is None
    ids = {e.id for e in document.score.events()} if whole else set(event_ids or ())
    notes = any(e.id in ids and e.kind is EventKind.NOTE for e in document.score.events())
    if not notes and not (whole and _key_edits(document, interval)):
        raise EditError(N_("Select some notes first"))
    if not whole:
        _check_written(document, ids)
    changes = _changed(document, ids, _transposed(interval), rests=whole)
    focus = _first_span(document, ids)
    key = interval if whole else None
    # The \relative starting pitches stay if they can; a pitch read twice, from two places,
    # may need them to move along with the music.
    for starts in (False, True) if whole else (False,):
        anchors = _anchors(document, interval, starts) if whole else None
        try:
            return _repitched(document, changes, focus, anchors, key)
        except _ClashError:
            continue
    raise EditError(_MOVES_OTHERS)


def _anchors(document: Document, interval: Interval, starts: bool) -> dict[int, Pitch]:
    r"""The ``\octaveCheck`` pitches transposed, and with ``starts`` the ``\relative`` ones."""
    found: dict[int, Pitch] = {}
    for use in _readings(document):
        for written in (*use.checks, use.start if starts else None):
            if written is None:
                continue
            try:
                found[written.name_span.start] = _as_pitch(written).transposed(interval)
            except ValueError as error:
                raise EditError(
                    N_("This needs more than a double sharp or flat; not transposed")
                ) from error
    return found


def _key_edits(document: Document, interval: Interval) -> list[_Edit]:
    r"""Edits that transpose the tonic of every ``\key`` in the text."""
    tokens = [t for t in document.tokens if t.kind is not TokenKind.SPACE]
    language = next(
        (s.language for e in document.score.events() if (s := document.syntax_of(e.id))), DUTCH
    )
    edits: list[_Edit] = []
    for index, token in enumerate(tokens[:-1]):
        if token.text != "\\key":
            continue
        name = note_name(tokens[index + 1].text, language)
        if name is None:
            continue
        try:
            tonic = Pitch(name[0], name[1], 4).transposed(interval)
        except ValueError as error:
            raise EditError(
                N_("This needs more than a double sharp or flat; not transposed")
            ) from error
        edits.append(
            (
                tokens[index + 1].start,
                tokens[index + 1].end,
                spell(tonic.step, tonic.alter, language),
            )
        )
    return edits


def key_interval(origin: Key, target: Key) -> Interval:
    """The smallest interval, up or down, that takes one key's tonic to another's."""
    start, end = tonic_of(origin), tonic_of(target)
    interval = Interval.between(start, end)
    if interval.semitones > 6:
        interval = Interval(interval.steps - 7, interval.semitones - 12)
    return interval


TRANSPOSE_INTERVALS = (
    (N_("Minor second"), 1, 1),
    (N_("Major second"), 1, 2),
    (N_("Minor third"), 2, 3),
    (N_("Major third"), 2, 4),
    (N_("Perfect fourth"), 3, 5),
    (N_("Augmented fourth"), 3, 6),
    (N_("Perfect fifth"), 4, 7),
    (N_("Minor sixth"), 5, 8),
    (N_("Major sixth"), 5, 9),
    (N_("Minor seventh"), 6, 10),
    (N_("Major seventh"), 6, 11),
    (N_("Octave"), 7, 12),
)
"""The intervals the Transpose dialog offers: name, diatonic steps and semitones."""


# Copy and paste --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Clip:
    """What copying keeps of an event: its pitches (none for a rest), length and marks."""

    pitches: tuple[Pitch, ...]
    duration: Duration
    tie: bool = False
    articulations: tuple[str, ...] = ()
    dynamic: str = ""
    tuplets: tuple[Tuplet, ...] = ()
    """The tuplets it stood under, outermost first."""
    silence: str = "r"
    """What is written without pitches: a rest ``r``, a bar rest ``R`` or a skip ``s``."""


_SILENCES = {EventKind.REST: "r", EventKind.MEASURE_REST: "R", EventKind.SKIP: "s"}


def copy_events(document: Document, event_ids: Iterable[int]) -> list[Clip]:
    """What to paste for the chosen events of one voice, in the order they are played.

    Raises:
        EditError: If nothing is chosen, or the events are on more than one staff or voice.
    """
    ids = set(event_ids)
    homes = {
        (staff.number, voice.number, index)
        for staff in document.score.staves
        for voice in staff.voices
        for index, event in enumerate(voice.events)
        if event.id in ids
    }
    voices = {(staff, number) for staff, number, _index in homes}
    if not homes:
        raise EditError(N_("Select some notes first"))
    if len(voices) > 1:
        raise EditError(N_("Copy notes from one staff at a time"))
    events = sorted(
        (e for e in document.score.events() if e.id in ids and not e.grace),
        key=lambda e: e.onset,
    )
    return [
        Clip(
            tuple(note.pitch for note in e.notes),
            e.duration,
            all(note.tie for note in e.notes) if e.notes else False,
            e.articulations,
            e.dynamic,
            e.tuplets,
            _SILENCES.get(e.kind, "r"),
        )
        for e in events
        if e.kind is EventKind.NOTE or e.kind in _SILENCES
    ]


def clips_text(clips: Sequence[Clip]) -> str:
    r"""The clips as LilyPond text that stands alone: ``\fixed c' { c4 e g }``."""
    words = []
    for clip in clips:
        pitches = [pitch_text(p, p.octave - 4) for p in clip.pitches]
        body = _clip_body(clip, pitches)
        words.append(body + duration_text(clip.duration) + ("~" if clip.tie else ""))
    return "\\fixed c' { " + " ".join(_bracketed(clips, words)) + " }"


def _clip_body(clip: Clip, pitches: Sequence[str]) -> str:
    """A clip without its length: a note, a chord or a silence."""
    if not pitches:
        return clip.silence
    return pitches[0] if len(pitches) == 1 else f"<{' '.join(pitches)}>"


def _bracketed(clips: Sequence[Clip], words: Sequence[str], depth: int = 0) -> list[str]:
    r"""The words of the clips, with ``\tuplet n/d { }`` around those that shared a bracket."""
    found: list[str] = []
    index = 0
    while index < len(clips):
        if len(clips[index].tuplets) <= depth:
            found.append(words[index])
            index += 1
            continue
        bracket = clips[index].tuplets[depth]
        end = index
        while end < len(clips) and [t.id for t in clips[end].tuplets[depth : depth + 1]] == [
            bracket.id
        ]:
            end += 1
        found.append(f"\\tuplet {bracket.numerator}/{bracket.denominator} {{")
        found += _bracketed(clips[index:end], words[index:end], depth + 1)
        found.append("}")
        index = end
    return found


def paste_after(document: Document, event_id: int, clips: Sequence[Clip]) -> TextEdit:
    """Write copied notes after an event, spelled to fit where they land.

    Raises:
        EditError: If there is nothing to paste or the event is not written on its own.
    """
    if not clips:
        raise EditError(N_("There is nothing copied to paste"))
    event, syntax, span = _event(document, event_id)
    reference = _reference_after(event, syntax)
    words: list[str] = []
    for clip in clips:
        spelled = []
        chain = reference
        for pitch in clip.pitches:
            spelled.append(_spelled(pitch, syntax, chain))
            chain = _written(pitch, syntax)
        if clip.pitches:
            reference = _written(clip.pitches[0], syntax)
        marks = "".join(
            ARTICULATION_FORMS[a][0] for a in clip.articulations if a in ARTICULATION_FORMS
        )
        words.append(
            _clip_body(clip, spelled)
            + duration_text(clip.duration)
            + ("~" if clip.tie else "")
            + marks
            + (f"\\{clip.dynamic}" if clip.dynamic else "")
        )
    # Inside a tuplet the copies would be shortened by it: they go after the whole of it.
    after = whole_commands(document.tokens, span.start, span.end)[1] if event.tuplets else span.end
    edit = (after, after, " " + " ".join(_bracketed(clips, words)))
    pitches = [pitch for clip in clips for pitch in clip.pitches]
    return _settle(document, [edit], {event_id}, after, skip=1, meant={0: pitches})


HAIRPIN_FORMS = {
    "cresc": (r"\<",),
    "dim": (r"\>",),
    "cresc text": (r"\cresc",),
    "dim text": (r"\decresc", r"\dim"),
}
"""How each hairpin is written: the signs, and the words with a dashed line."""


def _hairpin_kind(event: Event) -> str:
    """The kind of hairpin an event begins, as :data:`HAIRPIN_FORMS` names it, or empty."""
    words = " text" if event.hairpin_text else ""
    return event.hairpin_start + words if event.hairpin_start else ""


def toggle_hairpin(document: Document, event_id: int, kind: str) -> TextEdit:
    r"""Start ``\<`` or ``\>`` on a note, or take the hairpin that starts there away.

    Raises:
        EditError: If the note is not written on its own.
    """
    event, _syntax, span = _event(document, event_id)
    if _hairpin_kind(event) == kind:
        forms = HAIRPIN_FORMS[kind]
        found = _find(document.text[span.start : span.end], forms)
        if found is None:
            raise EditError(N_("This mark is written somewhere the staff cannot change"))
        at, form = found
        edit = (span.start + at, span.start + at + len(form), "")
        return _settle(document, [edit], {event_id}, span.start)
    if event.hairpin_start:
        forms = HAIRPIN_FORMS[_hairpin_kind(event)]
        found = _find(document.text[span.start : span.end], forms)
        if found is None:
            raise EditError(N_("This mark is written somewhere the staff cannot change"))
        at, form = found
        edit = (span.start + at, span.start + at + len(form), HAIRPIN_FORMS[kind][0])
        return _settle(document, [edit], {event_id}, span.start)
    edit = (span.end, span.end, HAIRPIN_FORMS[kind][0])
    return _settle(document, [edit], {event_id}, span.start)


def span_hairpin(document: Document, event_ids: Iterable[int], kind: str) -> TextEdit:
    r"""One hairpin across the chosen notes: ``\<`` on the first, ``\!`` on the last.

    Each voice gets its own. A note with a dynamic ends a hairpin by itself, so the last note
    needs no ``\!`` then. Choosing the same hairpin again takes it away.

    Raises:
        EditError: If a note is not written on its own.
    """
    ids = set(event_ids)
    edits: list[_Edit] = []
    chosen: list[Event] = []
    for staff in document.score.staves:
        for voice in staff.voices:
            events = [e for e in voice.events if e.id in ids and not e.grace]
            if events:
                edits += _hairpin_edits(document, events, kind)
                chosen += events
    if not chosen:
        raise EditError(N_("Select some notes first"))
    first = _event(document, min(chosen, key=lambda e: e.onset).id)[2]
    return _settle(document, edits, {e.id for e in chosen}, first.start)


def _hairpin_edits(document: Document, events: list[Event], kind: str) -> list[_Edit]:
    """What :func:`span_hairpin` changes in one voice's run of notes."""
    first, last = events[0], events[-1]
    removing = (
        _hairpin_kind(first) == kind
        and last.hairpin_end
        and not any(e.hairpin_start for e in events[1:])
    )
    edits: list[_Edit] = []
    for event in events:
        edits += _hairpin_removals(document, event, event is last or removing)
    if removing:
        return edits
    edits.append((_event(document, first.id)[2].end,) * 2 + (HAIRPIN_FORMS[kind][0],))
    if last is not first and not last.dynamic:
        edits.append((_event(document, last.id)[2].end,) * 2 + (r"\!",))
    return edits


def _hairpin_removals(document: Document, event: Event, ends: bool) -> list[_Edit]:
    r"""Take away the hairpin starting on a note and, with ``ends``, the ``\!`` on it."""
    _found, syntax, span = _event(document, event.id)
    start = _duration_end(syntax)
    region = document.text[start : span.end]
    wanted: list[tuple[str, ...]] = []
    if event.hairpin_start:
        wanted.append(HAIRPIN_FORMS[_hairpin_kind(event)])
    if ends and r"\!" in region:
        wanted.append((r"\!",))
    edits: list[_Edit] = []
    for forms in wanted:
        found = _find(region, forms)
        if found is None:
            raise EditError(N_("This mark is written somewhere the staff cannot change"))
        edits.append((start + found[0], start + found[0] + len(found[1]), ""))
    return edits


def span_slur(document: Document, event_ids: Iterable[int]) -> TextEdit:
    r"""One slur over the chosen notes: ``(`` on the first, ``)`` on the last.

    Each voice gets its own. Notes of any pitch join, across barlines. Choosing the
    notes of a slur again takes it away. LilyPond allows one slur and one phrasing slur
    at a time, so a slur that runs over another is written ``\\(`` ... ``\\)``.

    Raises:
        EditError: If a voice's run holds fewer than two notes, both kinds of slur are
            there already, or a note is not written on its own.
    """
    ids = set(event_ids)
    edits: list[_Edit] = []
    chosen: list[Event] = []
    for staff in document.score.staves:
        for voice in staff.voices:
            events = [e for e in voice.events if e.id in ids and not e.grace]
            if events:
                edits += _slur_edits(document, voice.events, events)
                chosen += events
    if not chosen:
        raise EditError(N_("Select some notes first"))
    first = _event(document, min(chosen, key=lambda e: e.onset).id)[2]
    return _settle(document, edits, {e.id for e in chosen}, first.start)


_SLUR_FORMS = (("(", ")"), (r"\(", r"\)"))
"""How a slur and a phrasing slur are written: the start and the end of each."""


def _slur_edits(document: Document, voice: Sequence[Event], events: list[Event]) -> list[_Edit]:
    """What :func:`span_slur` changes in one voice's run of notes, ``events`` of ``voice``."""
    first, last = events[0], events[-1]
    taken: set[bool] = set()  # the kinds of slur already running over some of these notes
    for start, end, phrase in slur_pairs(voice):
        if start.id == first.id and end.id == last.id:
            return _slur_removals(document, first, last, _SLUR_FORMS[phrase])
        if max(start.onset, first.onset) < min(end.onset, last.onset):
            taken.add(phrase)
    if len(events) < 2:
        raise EditError(N_("Legato needs two notes"))
    if len(taken) == len(_SLUR_FORMS):
        raise EditError(N_("These notes already have a slur and a phrasing slur"))
    forms = _SLUR_FORMS[False in taken]
    return [
        (_event(document, event.id)[2].end,) * 2 + (form,)
        for event, form in zip((first, last), forms, strict=True)
    ]


def _slur_removals(
    document: Document, first: Event, last: Event, forms: tuple[str, str]
) -> list[_Edit]:
    """Take a slur's start off the first note and its end off the last."""
    edits: list[_Edit] = []
    for event, form in zip((first, last), forms, strict=True):
        _found, syntax, span = _event(document, event.id)
        start = _duration_end(syntax)
        tokens = tokenize(document.text[start : span.end])  # not a parenthesis in words
        found = next((token for token in tokens if token.text == form), None)
        if found is None:
            raise EditError(N_("This mark is written somewhere the staff cannot change"))
        edits.append((start + found.start, start + found.end, ""))
    return edits


_LINES = {
    "pedal": (r"\sustainOn", r"\sustainOff"),
    "trill": (r"\startTrillSpan", r"\stopTrillSpan"),
}
"""The lines drawn from one note to another: what is written on the first and on the last."""


def span_line(document: Document, event_ids: Iterable[int], kind: str) -> TextEdit:
    r"""A pedal or trill line from the first of the chosen notes to the last.

    Each voice gets its own. Choosing the notes of a line again takes it away.

    Raises:
        EditError: If a voice's run holds fewer than two notes, or a note is not
            written on its own.
    """
    ids = set(event_ids)
    edits: list[_Edit] = []
    chosen: list[Event] = []
    for staff in document.score.staves:
        for voice in staff.voices:
            events = [e for e in voice.events if e.id in ids and not e.grace]
            if events:
                edits += _line_edits(document, events, _LINES[kind])
                chosen += events
    if not chosen:
        raise EditError(N_("Select some notes first"))
    first = _event(document, min(chosen, key=lambda e: e.onset).id)[2]
    return _settle(document, edits, {e.id for e in chosen}, first.start)


def _line_edits(document: Document, events: list[Event], marks: tuple[str, str]) -> list[_Edit]:
    """What :func:`span_line` changes in one voice's run of notes."""
    if len(events) < 2:
        raise EditError(N_("A line needs two notes"))
    written: list[tuple[int, int]] = []  # where each end's mark stands, or would go
    for event, mark in zip((events[0], events[-1]), marks, strict=True):
        _found, syntax, span = _event(document, event.id)
        start = _duration_end(syntax)
        at = document.text[start : span.end].find(mark)
        written.append((start + at if at >= 0 else span.end, len(mark) if at >= 0 else 0))
    if all(length for _at, length in written):  # the whole line is there: take it away
        return [(at, at + length, "") for at, length in written]
    return [(at, at, mark) for (at, length), mark in zip(written, marks, strict=True) if not length]


_OTTAVA_BEFORE = re.compile(r"\\ottava\s*#?-?\d\s*$")
_OTTAVA_AFTER = re.compile(r"\s*\\ottava\s*#?0(?!\d)")


def span_ottava(document: Document, event_ids: Iterable[int], shift: int) -> TextEdit:
    r"""Print the chosen notes an octave away: ``\ottava #1`` before them, ``#0`` after.

    The notes sound as before; only where they are printed changes. Choosing the same octave
    sign over its own notes again takes it away.

    Raises:
        EditError: If nothing is chosen, a note is not written on its own, or the notes
            already stand under another octave sign.
    """
    ids = set(event_ids)
    edits: list[_Edit] = []
    chosen: list[Event] = []
    for staff in document.score.staves:
        for voice in staff.voices:
            events = [e for e in voice.events if e.id in ids and not e.grace]
            if events:
                edits += _ottava_edits(document, events, shift)
                chosen += events
    if not chosen:
        raise EditError(N_("Select some notes first"))
    first = _event(document, min(chosen, key=lambda e: e.onset).id)[2]
    return _settle(document, edits, {e.id for e in chosen}, first.start)


def _ottava_edits(document: Document, events: list[Event], shift: int) -> list[_Edit]:
    """What :func:`span_ottava` changes in one voice's run of notes."""
    start = _event(document, events[0].id)[2].start
    end = _event(document, events[-1].id)[2].end
    if all(e.ottava == shift for e in events):
        opening = _OTTAVA_BEFORE.search(document.text, 0, start)
        closing = _OTTAVA_AFTER.match(document.text, end)
        if opening is None or closing is None:
            raise EditError(N_("Take the whole octave sign: click its first and last note"))
        return [(opening.start(), start, ""), (end, closing.end(), "")]
    if any(e.ottava for e in events):
        raise EditError(N_("These notes already stand under an octave sign"))
    return [(start, start, f"\\ottava #{shift} "), (end, end, r" \ottava #0")]


_MARKUP_START = r"^\markup"
_MARKUP_FORMS = (_MARKUP_START, r"-\markup")
r"""How a text above a note is found: as written now, and as Euterpes wrote it before 1.3.0,
which LilyPond sets below the note unless the voice puts it above."""
_MARKUP_SIGNS = re.compile(r'[#$\\{}"%]|<<|>>')
"""What LilyPond would read in a markup as something other than words."""
_WORD_PIECES = frozenset({TokenKind.WORD, TokenKind.PUNCTUATION, TokenKind.NUMBER})
"""The tokens one unquoted word of a markup may be written as: ``D.C.`` is four of them."""


def set_text_mark(document: Document, event_id: int, text: str) -> TextEdit:
    r"""Put a text annotation above a note, replace the one it has, or take it away.

    The text is wrapped as ``^\markup { text }`` after the note. An empty string removes it.
    Emoji and unicode are passed through to LilyPond as-is.

    Raises:
        EditError: If the note is not written on its own.
    """
    _ev = _event(document, event_id)
    syntax, span = _ev[1], _ev[2]
    start = _duration_end(syntax)
    existing = _find(document.text[start : span.end], _MARKUP_FORMS)
    if existing is not None:
        at = start + existing[0]
        body = _markup_body(document.text, at, span.end)
        if body is not None:
            edit = (*body, f"{{ {_as_markup(text)} }}") if text else (at, body[1], "")
            return _settle(document, [edit], {event_id}, span.start)
    if not text:
        return _settle(document, [], {event_id}, span.start)
    edit = (span.end, span.end, f"{_MARKUP_START} {{ {_as_markup(text)} }}")
    return _settle(document, [edit], {event_id}, span.start)


def toggle_text_mark(document: Document, event_id: int, text: str) -> TextEdit:
    r"""Put words above a note, or take them away if the note already says exactly them.

    Raises:
        EditError: If the note is not written on its own.
    """
    _item, syntax, span = _event(document, event_id)
    start = _duration_end(syntax)
    existing = _find(document.text[start : span.end], _MARKUP_FORMS)
    if existing is not None:
        body = _markup_body(document.text, start + existing[0], span.end)
        if body is not None:
            said = document.text[body[0] : body[1]]
            said = said[1:-1] if said.startswith("{") else said
            if said.split() == _as_markup(text).split():
                return set_text_mark(document, event_id, "")
    return set_text_mark(document, event_id, text)


def _as_markup(text: str) -> str:
    r"""Typed words as the inside of a ``\markup``.

    Markup of one's own, which begins with a backslash, is left to work. Other words are written
    bare, or in quotes if LilyPond would read part of them as something else: ``"F#m7"``.
    """
    if text.startswith("\\") or not _MARKUP_SIGNS.search(text):
        return text
    return quoted(text)


def _markup_body(text: str, at: int, end: int) -> tuple[int, int] | None:
    r"""Where what the ``^\markup`` written at ``at`` says is: its braces, or its one word.

    None if there is neither before ``end``, where the note's own text stops.
    """
    tokens = significant(tokenize(text[at:end]))
    for index, token in enumerate(tokens):
        if token.kind is TokenKind.OPEN_BRACE:
            depth = 0
            for later in tokens[index:]:
                depth += {TokenKind.OPEN_BRACE: 1, TokenKind.CLOSE_BRACE: -1}.get(later.kind, 0)
                if depth == 0:
                    return at + token.start, at + later.end
            return None
        if token.kind is TokenKind.STRING:
            return at + token.start, at + token.end
        # A word, unless it is the second part of a command's name: \with-color.
        if token.kind is TokenKind.WORD and not (index and tokens[index - 1].text == "-"):
            stop = token.end
            for later in tokens[index + 1 :]:
                if later.start != stop or later.kind not in _WORD_PIECES:
                    break
                stop = later.end
            return at + token.start, at + stop
    return None


def toggle_rehearsal(document: Document, event_id: int) -> TextEdit:
    """Put the next rehearsal letter above a note, or take away the one it has.

    Raises:
        EditError: If the note is not written on its own.
    """
    event = _event(document, event_id)[0]
    if any(mark.boxed for mark in event.texts):
        return set_text_mark(document, event_id, "")
    return set_text_mark(document, event_id, rehearsal_markup(document.score))


def rehearsal_markup(score: Score) -> str:
    r"""The markup of the next rehearsal mark: the letter after those already boxed in the score.

    A, B, ... Z, then AA, AB: ``\box \bold { C }`` for a score with two marks.
    """
    count = sum(1 for event in score.events() for mark in event.texts if mark.boxed)
    letters = ""
    while True:
        count, index = divmod(count, 26)
        letters = chr(ord("A") + index) + letters
        if count == 0:
            break
        count -= 1
    return f"\\box \\bold {{ {letters} }}"


# Tempo -------------------------------------------------------------------------------------

TEMPO_WORDS = (
    "Grave",
    "Largo",
    "Adagio",
    "Andante",
    "Moderato",
    "Allegretto",
    "Allegro",
    "Vivace",
    "Presto",
)
"""Tempo words offered, slowest first."""

CROTCHET = Duration(2)
"""The beat a metronome mark counts unless told otherwise."""

_TEMPO_BEFORE = re.compile(
    r'\\tempo(?:\s+"(?:[^"\\]|\\.)*")?(?:\s+\d+\.*\s*=\s*\d+(?:\s*-\s*\d+)?)?\s*$'
)
r"""A ``\tempo`` written straight before a note: its word, its beat and number, or both."""


def tempo_text(word: str, per_minute: int | None, beat: Duration = CROTCHET) -> str:
    r"""A tempo mark as LilyPond writes it: ``\tempo "Allegro" 4 = 120``."""
    parts = ["\\tempo"]
    if word:
        parts.append(quoted(word))
    if per_minute is not None:
        parts.append(f"{duration_text(beat)} = {per_minute}")
    return " ".join(parts)


def set_tempo(
    document: Document,
    event_id: int,
    word: str,
    per_minute: int | None = None,
    beat: Duration = CROTCHET,
) -> TextEdit:
    r"""Mark the tempo from a note on: ``\tempo`` before it, replacing one already there.

    With neither a word nor a number, the mark before the note is taken away. Before a grace
    note or a tuplet written without braces, the mark goes before its command.

    Raises:
        EditError: If the note is not written on its own.
    """
    span = _event(document, event_id)[2]
    place = _taken_from(document, span.start)
    found = _TEMPO_BEFORE.search(document.text, 0, place)
    start = found.start() if found else place
    mark = tempo_text(word, per_minute, beat) + " " if word or per_minute is not None else ""
    to_note = len(mark) + span.start - place  # the note stays the one selected
    return _settle(document, [(start, place, mark)], {event_id}, start, to_note)


# Repeats -----------------------------------------------------------------------------------


def _balanced(document: Document, start: int, end: int) -> bool:
    """Whether the text from ``start`` to ``end`` opens and closes its braces and ``<< >>``."""
    depth = 0
    for token in document.tokens:
        if start <= token.start < end:
            if token.kind in (TokenKind.OPEN_BRACE, TokenKind.OPEN_SIMULTANEOUS):
                depth += 1
            elif token.kind in (TokenKind.CLOSE_BRACE, TokenKind.CLOSE_SIMULTANEOUS):
                depth -= 1
            if depth < 0:
                return False
    return depth == 0


def _stretch(document: Document, events: Sequence[Event], low: Fraction, high: Fraction) -> Span:
    """Where a voice's music from ``low`` to ``high`` is written, or an empty span if nowhere.

    Raises:
        EditError: If a note crosses either end, or the music is not written plainly in order.
    """
    inside = [e for e in events if low <= e.onset and e.onset + e.length <= high and e.length]
    if any(
        e.onset < low < e.onset + e.length or e.onset < high < e.onset + e.length for e in events
    ):
        raise EditError(N_("A note crosses the start or end of the repeat"))
    if not inside:
        return Span(0, 0)
    if any(e.span is None for e in inside):
        raise EditError(N_("Make this repeat in the text: some notes are not written on their own"))
    start = min(e.span.start for e in inside if e.span)
    end = max(e.span.end for e in inside if e.span)
    if not _balanced(document, start, end):
        raise EditError(N_("The repeat would cross a brace of the text; make it in the text"))
    return Span(start, end)


def _repeat_ranges(
    document: Document, event_ids: Iterable[int], endings: bool
) -> list[tuple[Fraction, Fraction]]:
    """The stretches of time a repeat is made of: the body, then the two endings if asked."""
    ids = set(event_ids)
    chosen = [e for e in document.score.events() if e.id in ids]
    if not chosen:
        raise EditError(N_("Select the notes to repeat first"))
    start = min(e.onset for e in chosen)
    end = max(e.onset + e.length for e in chosen)
    opening = document.score.bar_at(start)
    closing = document.score.bar_at(end - Fraction(1, 1024))
    if opening is not None and closing is not None:
        start, end = opening.start, closing.end  # a repeat is of whole bars
    if not endings:
        return [(start, end)]
    last = document.score.bar_at(end - Fraction(1, 1024))
    after = document.score.bar_at(end)
    if last is None or last.start <= start:
        raise EditError(N_("Select two bars or more: the last one becomes the first ending"))
    if after is None or after.start != end:
        raise EditError(N_("The second ending is the bar after the selection; there is none"))
    return [(start, last.start), (last.start, end), (end, after.end)]


def _joined_parts(document: Document, before: Span, after: Span, joint: str) -> _Edit:
    """Close one part of a repeat and open the next, in place of a bar check between them."""
    if document.text[before.end : after.start].strip() in ("", "|"):
        return (before.end, after.start, joint)
    return (before.end, before.end, joint.rstrip())


def make_repeat(document: Document, event_ids: Iterable[int], endings: bool = False) -> TextEdit:
    r"""Repeat the selected music once, in every staff: ``\repeat volta 2 { ... }``.

    With ``endings``, the last selected bar becomes the first ending and the bar after the
    selection the second: ``\repeat volta 2 { ... } \alternative { { ... } { ... } }``.

    Raises:
        EditError: If nothing is selected, a note crosses the ends of the repeat, the music
            is not written plainly, or there is no bar for the second ending.
    """
    ranges = _repeat_ranges(document, event_ids, endings)
    edits: list[_Edit] = []
    for staff in document.score.staves:
        for voice in staff.voices:
            spans = [_stretch(document, voice.events, low, high) for low, high in ranges]
            written = [span for span in spans if span.end]
            if not written:
                continue
            if len(written) < len(spans):
                raise EditError(N_("Every voice needs music in each part of the repeat"))
            edits.append((spans[0].start, spans[0].start, r"\repeat volta 2 { "))
            if endings:
                edits.append(_joined_parts(document, spans[0], spans[1], r" } \alternative { { "))
                edits.append(_joined_parts(document, spans[1], spans[2], " } { "))
                edits.append((spans[2].end, spans[2].end, " } }"))
            else:
                edits.append((spans[0].end, spans[0].end, " }"))
    if not edits:
        raise EditError(N_("Select the notes to repeat first"))
    return _settle(document, edits, set(), min(start for start, _end, _new in edits))
