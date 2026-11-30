r"""Whole bars added, taken out and emptied, as edits of the text (ADR 9 §6).

The bars of a score are shared by its staves. An edit works on every staff, or on one staff:
then only that staff's music moves, and rests fill the end of whichever staves come up short,
so the staves stay the same length.
"""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

from euterpes.core.lilypond.document import Document, parse
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.lexer import TokenKind
from euterpes.core.lilypond.note_edits import EditError, _bar_regions, _Edit, _settle
from euterpes.core.model import Bar, Event, Staff, Voice
from euterpes.core.text import N_

_CLOSERS = (TokenKind.BAR_CHECK, TokenKind.CLOSE_BRACE, TokenKind.CLOSE_SIMULTANEOUS)
"""What may stand after a bar's last note and still belong to the music before."""


def bar_rest(length: Fraction) -> str:
    """A rest filling a bar of a length: ``R1``, ``R2.``, or ``R1*5/4``."""
    for log2 in range(6):
        value = Fraction(1, 2**log2)
        if length == value:
            return f"R{2**log2}"
        if length == value * 3 / 2:
            return f"R{2**log2}."
    return f"R1*{length.numerator}/{length.denominator}"


def insert_bar(document: Document, index: int, staff: int | None = None) -> TextEdit:
    """Write an empty bar before the bar at ``index``; past the last bar, after it.

    With ``staff`` (an index into the score's staves) only that staff's later music moves on a
    bar, and the other staves get their empty bar at the end.

    Raises:
        EditError: If there is no such place, or the text does not let a bar in there.
    """
    bars = document.score.bars
    if not 0 <= index <= len(bars) or not bars:
        raise EditError(N_("There is no bar there"))
    edits: list[_Edit] = []
    for number, item in enumerate(document.score.staves):
        at = index if staff is None or staff == number else len(bars)
        for voice in _main_voices(item, bars):
            edits.append(_rest_at(document, (number, voice), at))
    return _checked(document, edits, len(bars) + 1)


def delete_staff_bars(document: Document, first: int, last: int, staff: int) -> TextEdit:
    """Take bars out of one staff: its later music moves up and rests fill its end.

    Raises:
        EditError: If the bars are not written on their own.
    """
    bars = document.score.bars
    regions = _bar_regions(document, first, last, staff)
    gone = [bar_rest(_metre(document, bar)) for bar in bars[first : last + 1]]
    edits: list[_Edit] = []
    touched: set[int] = set()
    at_end = last == len(bars) - 1
    for start, end, events in regions:
        edits.append((start, end, " | ".join(gone) if at_end else ""))
        touched.update(event.id for event in events)
    if not at_end:
        for voice in _main_voices(document.score.staves[staff], bars):
            edits.append(_after_music(document, (staff, voice), len(bars), " | ".join(gone)))
    return _settle(document, edits, touched, regions[0][0])


def clear_bars(document: Document, first: int, last: int, staff: int | None = None) -> TextEdit:
    """Make bars rests, on every staff or one.

    Raises:
        EditError: If the bars are not written on their own.
    """
    bars = document.score.bars
    edits: list[_Edit] = []
    touched: set[int] = set()
    for start, end, events in _bar_regions(document, first, last, staff):
        mine = [
            bar
            for bar in bars[first : last + 1]
            if any(bar.start <= event.onset < bar.end for event in events)
        ]
        rests = " ".join(f"{bar_rest(bar.length)} |" for bar in mine)
        edits.append((start, end, rests))
        touched.update(event.id for event in events)
    return _settle(document, edits, touched, edits[0][0])


def _metre(document: Document, bar: Bar) -> Fraction:
    """The full length of a bar of the metre where ``bar`` stands (a pickup is shorter)."""
    time = document.score.time_at(bar.start)
    return Fraction(time.numerator, time.denominator)


def _main_voices(staff: Staff, bars: Sequence[Bar]) -> list[int]:
    """The voices that run through the whole piece; failing that, the longest one."""
    written = [n for n, v in enumerate(staff.voices) if any(e.span for e in v.events)]
    if not written:
        return []
    whole = [
        n
        for n in written
        if staff.voices[n].events[0].onset < bars[0].end
        and staff.voices[n].events[-1].onset >= bars[-1].start
    ]
    return whole or [max(written, key=lambda n: len(staff.voices[n].events))]


def _ends(document: Document, voice: Voice, index: int) -> list[int]:
    """Where text may go on after the voice's music before bar ``index``, innermost first.

    Right after the last note, and after each bar check or closing bracket that follows it.
    """
    start = document.score.bars[index].start if index < len(document.score.bars) else None
    before: list[Event] = [
        e for e in voice.events if e.span is not None and (start is None or e.onset < start)
    ]
    found = [max(e.span.end for e in before if e.span)]
    for token in document.tokens:
        if token.start < found[0] or token.kind is TokenKind.SPACE:
            continue
        if token.kind not in _CLOSERS:
            break
        found.append(token.end)
    return found


def _after_music(document: Document, home: tuple[int, int], index: int, rests: str) -> _Edit:
    """The edit writing ``rests`` into a voice after its music before bar ``index``.

    The outermost place that still writes into that voice is taken, so a rest goes after a
    repeat that ends there, and never outside the voice's own music.

    Raises:
        EditError: If no place writes into the voice.
    """
    staff, number = home
    voice = document.score.staves[staff].voices[number]
    for offset in reversed(_ends(document, voice, index)):
        checked = document.text[:offset].rstrip().endswith("|")
        words = f" {rests} |" if checked else f" | {rests}"
        if index < len(document.score.bars) and not checked:
            words += " |"
        after = parse(document.text[:offset] + words + document.text[offset:]).score
        if (
            len(after.staves) == len(document.score.staves)
            and number < len(after.staves[staff].voices)
            and len(after.staves[staff].voices[number].events) > len(voice.events)
        ):
            return (offset, offset, words)
    raise EditError(N_("A bar cannot be added here from the staff; write it in the text"))


def _rest_at(document: Document, home: tuple[int, int], index: int) -> _Edit:
    """The edit writing an empty bar into a voice before bar ``index``."""
    bars = document.score.bars
    if index:
        return _after_music(document, home, index, bar_rest(_metre(document, bars[index - 1])))
    if bars[0].length < _metre(document, bars[0]):
        raise EditError(N_("No bar can go before the pickup; write it in the text"))
    voice = document.score.staves[home[0]].voices[home[1]]
    first = min((e.span for e in voice.events if e.span), key=lambda span: span.start)
    return (first.start, first.start, f"{bar_rest(_metre(document, bars[0]))} | ")


def _checked(document: Document, edits: list[_Edit], expected: int) -> TextEdit:
    """The settled edit, refused unless the score then holds ``expected`` bars."""
    if not edits:
        raise EditError(N_("There is no music to add a bar to"))
    edit = _settle(document, edits, set(), min(start for start, _end, _new in edits))
    if len(parse(edit.apply(document.text)).score.bars) != expected:
        raise EditError(N_("A bar cannot be added here from the staff; write it in the text"))
    return edit
