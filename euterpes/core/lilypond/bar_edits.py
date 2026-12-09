r"""Whole bars inserted, copied, taken out, emptied and moved, as edits of the text (ADR 9 §6).

The bars of a score are shared by its staves. An edit works on every staff, or on one staff:
then only that staff's music moves, and rests fill the end of whichever staves come up short,
so the staves stay the same length.

Every edit is checked before it is offered. It says which old bar each new bar of each staff
should be; the new text is read, notes whose octave or length the change disturbed get them
written out (in ``\relative`` mode and with inherited durations they depend on what stands
before), and unless every bar of every staff then holds exactly the notes it should, the edit
is refused.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from difflib import SequenceMatcher
from fractions import Fraction

from euterpes.core.lilypond.bar_places import Places, Stretch
from euterpes.core.lilypond.document import Document, parse
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import (
    EditError,
    apart,
    apply_edits,
    one_edit,
    written_out,
)
from euterpes.core.lilypond.syntax import Severity
from euterpes.core.lilypond.words import duration_text
from euterpes.core.model import Bar, Event, EventKind, LyricLine, Syllable
from euterpes.core.text import N_

_Edit = tuple[int, int, str]

_Order = list[list[int | None]]
"""For each staff, for each bar wanted: the old bar it holds, or None for silence."""

_Placed = tuple[Fraction, Event]
"""A note or rest and its place in its bar."""

_NO_BAR = N_("There is no bar there")
_REFUSED = N_("These bars cannot be changed from the staff; change them in the text")

SPARE_REPAIRS = 24
"""How many notes may need their octave or length written out, beyond two for each change."""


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
    change = _Change.of(document, staff)
    count = len(change.bars)
    if not 0 <= index <= count or not count:
        raise EditError(_NO_BAR)
    if index == 0 and change.bars[0].length < change.metre(0):
        raise EditError(N_("No bar can go before the pickup; write it in the text"))
    length = change.metre(max(index - 1, 0))
    for number in range(change.staves):
        at = index if number in change.scope else count
        change.write(number, at, [bar_rest(length)])
        change.order[number].insert(at, None)
    lengths = [bar.length for bar in change.bars]
    lengths.insert(index, length)
    return change.settled(lengths)


def duplicate_bars(document: Document, first: int, last: int, staff: int | None = None) -> TextEdit:
    """Write bars ``first`` to ``last`` (indices) again after themselves.

    With ``staff``, only that staff's bars are written again; the other staves get as many
    empty bars at their end.

    Raises:
        EditError: If the text does not let the bars be copied.
    """
    change = _Change.of(document, staff, first, last)
    for stretch in change.stretches(first, last):
        piece = document.text[stretch.start : stretch.end]
        after = _past_check(document.text, stretch.end)
        change.edits.append((after, after, f" {piece}" + (" |" if after > stretch.end else "")))
    count = len(change.bars)
    rests = [bar_rest(change.metre(count - 1))] * (last - first + 1)
    for number in range(change.staves):
        if number in change.scope:
            change.order[number][last + 1 : last + 1] = range(first, last + 1)
        else:
            change.write(number, count, rests)
            change.order[number] += [None] * len(rests)
    lengths = [bar.length for bar in change.bars]
    lengths[last + 1 : last + 1] = lengths[first : last + 1]
    return change.settled(lengths)


def delete_bars(document: Document, first: int, last: int, staff: int | None = None) -> TextEdit:
    """Take bars ``first`` to ``last`` (indices) out of every staff, or of one.

    From one staff, its later music moves up and rests fill its end.

    Raises:
        EditError: If that is every bar, or the text does not let the bars be taken out.
    """
    change = _Change.of(document, staff, first, last)
    count = len(change.bars)
    if len(change.scope) == change.staves and first == 0 and last == count - 1:
        raise EditError(N_("A score keeps at least one bar"))
    if len(change.scope) < change.staves and last == count - 1:
        return clear_bars(document, first, last, staff)  # at the end, the rests stay put
    for stretch in change.stretches(first, last):
        end = _past_check(document.text, stretch.end)
        rest = document.text[end:]
        end += len(rest) - len(rest.lstrip(" \t"))
        change.edits.append((stretch.start, end, ""))
    gone = [bar_rest(change.metre(index)) for index in range(first, last + 1)]
    for number in change.scope:
        del change.order[number][first : last + 1]
        if len(change.scope) < change.staves:
            change.write(number, count, gone)
            change.order[number] += [None] * len(gone)
    lengths = [bar.length for bar in change.bars]
    if len(change.scope) == change.staves:
        del lengths[first : last + 1]
    return change.settled(lengths)


def clear_bars(document: Document, first: int, last: int, staff: int | None = None) -> TextEdit:
    """Make bars rests, on every staff or one.

    Raises:
        EditError: If the text does not let the bars be emptied.
    """
    change = _Change.of(document, staff, first, last)
    for stretch in change.stretches(first, last):
        held = sorted({bar for _staff, bar in stretch.homes})
        rests = " | ".join(bar_rest(change.bars[index].length) for index in held)
        change.edits.append((stretch.start, stretch.end, rests))
    for number in change.scope:
        change.order[number][first : last + 1] = [None] * (last - first + 1)
    return change.settled([bar.length for bar in change.bars])


def move_bars(
    document: Document, first: int, last: int, to: int, staff: int | None = None
) -> TextEdit:
    """Move bars ``first`` to ``last`` (indices) so that the first of them becomes bar ``to``.

    The bars between change places with them. What is written between bars, such as a change
    of key or a repeat sign, stays where it is.

    Raises:
        EditError: If there is no such place, or the text does not let the bars move.
    """
    change = _Change.of(document, staff, first, last)
    count = last - first + 1
    if to == first or not 0 <= to <= len(change.bars) - count:
        raise EditError(N_("There is no place there to move the bars to"))
    sequence = [i for i in range(len(change.bars)) if not first <= i <= last]
    sequence[to:to] = range(first, last + 1)
    moved = [index for index, source in enumerate(sequence) if index != source]
    written = {index: change.stretches(index, index) for index in moved}
    for index in moved:
        taken = written[sequence[index]]
        if len(taken) != len(written[index]):
            raise EditError(_REFUSED)
        for slot, source in zip(written[index], taken, strict=True):
            piece = document.text[source.start : source.end]
            change.edits.append((slot.start, slot.end, piece))
    for number in change.scope:
        change.order[number] = list(sequence)
    lengths = [change.bars[source].length for source in sequence]
    return change.settled(lengths)


@dataclass
class _Change:
    """One edit of whole bars being put together."""

    document: Document
    places: Places
    scope: tuple[int, ...]
    order: _Order
    edits: list[_Edit]
    filled: set[int] = field(default_factory=set)
    """The staves whose short last bar was made whole with a rest."""

    @classmethod
    def of(cls, document: Document, staff: int | None, first: int = 0, last: int = 0) -> _Change:
        staves = len(document.score.staves)
        bars = len(document.score.bars)
        if not 0 <= first <= last < bars:
            raise EditError(_NO_BAR)
        scope = tuple(range(staves)) if staff is None else (staff,)
        order: _Order = [list(range(bars)) for _ in range(staves)]
        return cls(document, Places(document), scope, order, [])

    @property
    def bars(self) -> tuple[Bar, ...]:
        return self.document.score.bars

    @property
    def staves(self) -> int:
        return len(self.document.score.staves)

    def metre(self, index: int) -> Fraction:
        """The full length of a bar of the metre at a bar (a pickup is shorter)."""
        time = self.document.score.time_at(self.bars[index].start)
        return Fraction(time.numerator, time.denominator)

    def stretches(self, first: int, last: int) -> list[Stretch]:
        """Where the scoped staves write bars ``first`` to ``last``.

        Raises:
            EditError: If nothing there can be cut out of the text.
        """

        def wanted(home: tuple[int, int]) -> bool:
            return home[0] in self.scope and first <= home[1] <= last

        found = self.places.stretches(wanted)
        if not found:
            raise EditError(_REFUSED)
        return found

    def write(self, staff: int, bar: int, rests: list[str]) -> None:
        """Write rests into a staff before a bar of it, in each of its voices there.

        After a last bar shorter than its metre, the rest of that bar is written first.
        """
        text = self.document.text
        last = len(self.bars) - 1
        missing = self.metre(last) - self.bars[last].length if bar > last else Fraction(0)
        for offset in self.places.boundary(staff, bar):
            if bar <= last:
                words = "".join(f"{rest} | " for rest in rests)
            else:
                checked = text[:offset].rstrip().endswith("|")
                if missing > 0:
                    words = f" {bar_rest(missing)} | " + " | ".join(rests) + " |"
                else:
                    words = (" " if checked else " | ") + " | ".join(rests) + " |"
            if (offset, offset, words) not in self.edits:  # two staves may share their text
                self.edits.append((offset, offset, words))
        if missing > 0:
            self.filled.add(staff)

    def settled(self, lengths: list[Fraction]) -> TextEdit:
        """The edit, once every bar holds what it should; refused if that cannot be had.

        ``lengths`` are those of the bars wanted. An edit of one staff leaves the lengths
        of the bars the score had as they were.
        """
        if not self.edits:
            raise EditError(_REFUSED)
        old = self.document
        wanted = [
            [None if source is None else _bar_events(old, number, source) for source in order]
            for number, order in enumerate(self.order)
        ]
        focus = min(start for start, _end, _new in self.edits)
        sung = self._sung()
        words = list(  # two lines may share their text, and one edit then does for both
            dict.fromkeys(
                edit for line, sources in sung for edit in _word_edits(old.text, line, sources)
            )
        )
        if _overlapping(words, self.edits):
            raise EditError(_REFUSED)
        text = apply_edits(old.text, [*self.edits, *words])
        # Lyrics written above the music move it along.
        cursor = focus + sum(len(new) - (end - at) for at, end, new in words if end <= focus)
        grown = {
            (staff, self.order[staff].index(len(self.bars) - 1))
            for staff in self.filled
            if len(self.bars) - 1 in self.order[staff]
        }
        for _ in range(2 * len(self.edits) + SPARE_REPAIRS):
            new = parse(text)
            if len(new.score.staves) != self.staves:
                break
            fixes = _next_repair(new, wanted, grown)
            if fixes is None:
                break
            if not fixes:
                # A duration alone with its note gone is an error until a repair writes it out.
                short = not self._grid_kept(new, lengths, {bar for _staff, bar in grown})
                if short or _errors(new) > _errors(old) or not _sung_as_before(new, sung):
                    break
                return one_edit(old.text, text, cursor)
            text = apply_edits(text, fixes)
        raise EditError(_REFUSED)

    def _sung(self) -> list[tuple[LyricLine, list[int]]]:
        """Each line of lyrics, with its notes (by index) in the order the new bars hold them."""
        score = self.document.score
        homes = {
            event.id: number
            for number, staff in enumerate(score.staves)
            for voice in staff.voices
            for event in voice.events
        }
        found = []
        for line in score.lyrics:
            held: dict[int, list[int]] = {}
            for index, event_id in enumerate(line.notes):
                event = self.document.event_by_id(event_id)
                bar = None if event is None else score.bar_at(event.onset)
                if bar is not None:
                    held.setdefault(bar.index, []).append(index)
            order = self.order[homes[line.notes[0]]] if line.notes else []
            sources = [i for at in order if at is not None for i in held.get(at, [])]
            found.append((line, sources))
        return found

    def _grid_kept(self, new: Document, lengths: list[Fraction], grown: set[int]) -> bool:
        """Whether the new score has the bars wanted, and as long as wanted.

        An edit of one staff leaves the others holding the bars as they were.
        """
        found = [bar.length for bar in new.score.bars]
        if len(found) != len(self.order[0]):
            return False
        if len(self.scope) < self.staves:
            kept = len(self.bars) - 1
            return found[:kept] == [bar.length for bar in self.bars][:kept]
        whole = self.metre(len(self.bars) - 1)  # filled with rests, a short bar is whole
        return found == [whole if i in grown else length for i, length in enumerate(lengths)]


def _word_edits(text: str, line: LyricLine, sources: list[int]) -> list[_Edit]:
    """The edits that give a line of lyrics its words in the order its notes now have.

    Only what changes is touched: words of notes taken out go, those of notes written again are
    written again, and comments, commands and the other words stay as they are.
    """
    slots = [
        (written.start, max(written.end, mark.end if mark is not None else 0))
        for written, mark in line.places
        if written is not None
    ]
    new: list[int | None] = [index if index < len(slots) else None for index in sources]
    while new and new[-1] is None:
        new.pop()
    if not slots:
        return []

    def word(index: int | None) -> str:
        return "_" if index is None else text[slice(*slots[index])]

    edits: list[_Edit] = []
    old: list[int | None] = list(range(len(slots)))
    for tag, first, last, begin, end in SequenceMatcher(None, old, new, False).get_opcodes():
        if tag == "equal":
            continue
        words = [word(index) for index in new[begin:end]]
        paired = min(last - first, len(words))
        for offset in range(paired):  # one word in the place of another
            edits.append((*slots[first + offset], words[offset]))
        for start, stop in slots[first + paired : last]:
            while start > 0 and text[start - 1] in " \t":
                start -= 1
            edits.append((start, stop, ""))
        rest = " ".join(words[paired:])
        if rest:
            after = first + paired
            at = slots[after - 1][1] if after else slots[0][0]
            edits.append((at, at, f" {rest}" if after else f"{rest} "))
    return edits


def _overlapping(words: list[_Edit], music: list[_Edit]) -> bool:
    """Whether an edit of the lyrics would change what another edit changes."""
    for index, (start, end, _new) in enumerate(words):
        others = words[index + 1 :] + music
        if any(first < end and start < last for first, last, _text in others):
            return True
    return False


def _sung_as_before(new: Document, sung: list[tuple[LyricLine, list[int]]]) -> bool:
    """Whether every note still has the word it had."""
    if len(new.score.lyrics) != len(sung):
        return False

    def trimmed(syllables: list[Syllable | None]) -> list[Syllable | None]:
        while syllables and syllables[-1] is None:
            syllables.pop()
        return syllables

    return all(
        trimmed(list(found.syllables)) == trimmed([line.syllables[i] for i in sources])
        for found, (line, sources) in zip(new.score.lyrics, sung, strict=True)
    )


def _bar_events(document: Document, staff: int, bar: int) -> list[_Placed]:
    """The notes and rests of one bar of a staff, as written: each with its place in the bar."""
    where = document.score.bars[bar]
    found = [
        (event.onset - where.start, event)
        for voice in document.score.staves[staff].voices
        for event in voice.events
        if where.start <= event.onset < where.end
    ]
    return sorted(found, key=lambda item: item[1].span.start if item[1].span else -1)


def _next_repair(
    new: Document, wanted: list[list[list[_Placed] | None]], grown: set[tuple[int, int]]
) -> list[_Edit] | None:
    r"""How to mend the note written earliest among those that are not as wanted.

    One at a time: in ``\relative`` mode what stands later depends on it. ``grown`` names
    the bars, as staff and index, that may have gained rests, having been short before.
    Returns an empty list when every bar holds what it should, and None when something
    cannot be mended.
    """
    mends: list[tuple[int, _Edit]] = []
    sound = True
    for number, bars in enumerate(wanted):
        for index, expected in enumerate(bars):
            if index >= len(new.score.bars):
                sound = False
                break
            found = _bar_events(new, number, index)
            if _holds(found, expected, (number, index) in grown):
                continue
            sound = False
            wrong = next(
                (
                    (got, want)
                    for got, want in zip(found, expected or [], strict=False)
                    if _shape(*got) != _shape(*want)
                ),
                None,
            )
            if wrong is not None and wrong[0][1].span is not None:
                fix = _mend(new, wrong[0][1], wrong[1][1])
                if fix is not None:
                    mends.append((wrong[0][1].span.start, fix))
            break
    if sound:
        return []
    return [min(mends)[1]] if mends else None


def _holds(found: list[_Placed], expected: list[_Placed] | None, grown: bool) -> bool:
    """Whether a bar holds what it should: those notes and rests, or for None no note."""
    if expected is None:
        return all(event.kind is not EventKind.NOTE for _place, event in found)
    extra = found[len(expected) :] if grown else []
    kept = found[: len(found) - len(extra)]
    return [_shape(*item) for item in kept] == [_shape(*item) for item in expected] and all(
        event.kind is not EventKind.NOTE for _place, event in extra
    )


def _shape(place: Fraction, event: Event) -> tuple[object, ...]:
    """What must stay the same about a note or rest of a bar."""
    pitches = tuple(note.pitch for note in event.notes)
    return place, event.kind, event.length, event.grace, pitches


def _mend(new: Document, got: Event, want: Event) -> _Edit | None:
    """Writing out what a note lost with its surroundings; None if it cannot be had.

    That is its length, an octave, or for a ``q`` or a duration alone its pitches.
    """
    syntax = new.syntax_of(got.id)
    if syntax is None:
        return None
    if got.duration != want.duration:
        if got.kind is not want.kind or syntax.duration_span is not None or syntax.duration_at < 0:
            return None
        return syntax.duration_at, syntax.duration_at, duration_text(want.duration)
    pitches = tuple(note.pitch for note in want.notes)
    lost = pitches != tuple(note.pitch for note in got.notes)
    if lost and pitches and syntax.repeat and not syntax.uses:
        return written_out(got, syntax, pitches)
    if got.kind is not want.kind or len(got.notes) != len(want.notes):
        return None
    for written, was, now in zip(syntax.pitches, want.notes, got.notes, strict=False):
        if was.pitch != now.pitch:
            if (was.pitch.step, was.pitch.alter) != (now.pitch.step, now.pitch.alter):
                return None
            marks = written.marks + was.pitch.octave - now.pitch.octave
            octaves = "'" * marks if marks > 0 else "," * -marks
            return apart(new.text, (written.marks_span.start, written.marks_span.end, octaves))
    return None


def _errors(document: Document) -> int:
    return sum(item.severity is Severity.ERROR for item in document.diagnostics)


def _past_check(text: str, offset: int) -> int:
    """The offset after the bar check that follows ``offset``, or ``offset`` without one."""
    rest = text[offset:]
    gap = len(rest) - len(rest.lstrip(" \t"))
    return offset + gap + 1 if rest[gap : gap + 1] == "|" else offset
