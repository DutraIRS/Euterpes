"""Words: the tempo, the words at notes and the lyrics of a page."""

from __future__ import annotations

import math
import re
import statistics
from collections import Counter
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import pairwise

from euterpes.core.importers.partwise import WordLook
from euterpes.core.jumps import is_jump
from euterpes.core.reading import names
from euterpes.core.reading.chord_names import is_part
from euterpes.core.reading.curves import Joins
from euterpes.core.reading.notes import Chord, Found, read_chords, written_length
from euterpes.core.reading.outlines import Outlines
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word
from euterpes.core.reading.phrases import (
    POINT_MM,
    Phrase,
    as_phrase,
    continues,
    lines_of,
    phrases,
    within,
)
from euterpes.core.reading.staves import Boundary, System, nearest
from euterpes.core.reading.titles import (
    footer_top,
    headings,
    named_chords,
    said,
    stands_on,
    tempo_band,
    texts_under,
    title_block,
    whole_lines,
)
from euterpes.core.reading.word_lines import WordLines, read_word_lines

_Font = tuple[str, float]
"""A font's name and its size, in points."""
_HYPHENS = frozenset({"-", "\u2010", "\u2013"})
_DASHES = ("-", "\u2010", "\u2013", "\u2014")
_RANGE = re.compile(r"(\d+)(?:\s*[-\u2010\u2013\u2014]\s*(\d+))?")
"""The number of a metronome mark, and the other end of a range: ``44 - 52``."""
_NOTE_LETTERS = {
    "\U0001d15d": 0,  # a whole note
    "\U0001d15e": 1,  # a half note
    "\u2669": 2,
    "\U0001d15f": 2,
    "\u266a": 3,
    "\U0001d160": 3,
    "\U0001d161": 4,
    "\U0001d162": 5,
}
"""The notes a text is set with, as in ``♩ = 120``: 0 whole, 1 half, 2 quarter, 3 eighth, …"""
_VERSE_NUMBER = re.compile(r"\d{1,2}[.)]?")
_NOTES_A_WORD = 4
"""How many notes a word of a song may stand for, on an average, where none has a line after it."""
PLAYER = re.compile(r"(?:primo|secondo)\.?", re.IGNORECASE)
"""Which of two players at one piano a page is for, as it says over its music."""


@dataclass(frozen=True, slots=True)
class TempoMark:
    """A tempo over a line: where it stands, its words, and its metronome mark if it has one.

    Attributes:
        x: Where it begins.
        words: Its words; empty when it is a metronome mark alone.
        beat: The metronome's note, a whole note being 1; None without a metronome mark.
        per_minute: How many of them a minute; 0 without a metronome mark.
        up_to: The other end of a range (``44 - 52``); 0 for one number.
        size: The size of its letters in points; 0 where it is not known.
        base: The line its letters stand on, under the top of the page.
    """

    x: float
    words: str
    beat: Fraction | None = None
    per_minute: int = 0
    up_to: int = 0
    size: float = 0.0
    base: float = 0.0


@dataclass(frozen=True, slots=True)
class _Metronome:
    """A note, ``=`` and a number: where they begin, end and stand in height, and what they say.

    ``chord`` is the note when it was read as one of the music. ``left`` is where the note's
    head begins, None if it was not found, and ``digits`` the last word of the number.
    """

    start: float
    equals: float
    end: float
    height: float
    number: int
    up_to: int
    beat: Fraction
    chord: int | None
    left: float | None
    digits: Word


@dataclass(frozen=True, slots=True)
class Syllable:
    """A syllable of the lyrics: (chord, verse from 1, text, syllabic, extender), as printed."""

    chord: int
    verse: int
    text: str
    syllabic: str
    extender: bool
    word: Word


type AtNote = tuple[int, str, bool, WordLook]
"""Words said at a chord: its number, what they say, whether under the staff, and their look."""


@dataclass(frozen=True, slots=True)
class SystemWords:
    """The words of one system.

    Attributes:
        tempos: Its tempo marks, from the left.
        at_notes: Words at a chord: (chord, text, whether under the staff, look and place).
        syllables: Its lyrics.
        metronome_chords: The chords (by index) that are a metronome mark's note, not music.
        texts: The texts under the page's last system, each its lines.
        sung: The words its lyrics are read from.
        lines: The words that a dashed line carries on, which are not among those at a chord.
    """

    tempos: tuple[TempoMark, ...]
    at_notes: tuple[AtNote, ...]
    syllables: tuple[Syllable, ...]
    metronome_chords: frozenset[int]
    texts: tuple[tuple[Phrase, ...], ...] = ()
    sung: frozenset[Word] = frozenset()
    lines: WordLines = field(default_factory=WordLines)


def _tempo_phrases(
    page: Page,
    systems: Sequence[System],
    index: int,
    outlines: Outlines,
    taken: Collection[Word],
) -> list[Phrase]:
    """The bold phrases over a system's first staff: tempo words. One letter is a rehearsal mark.

    ``taken`` are words that are something else.
    """
    system = systems[index]
    low, high = tempo_band(system)
    block = title_block(page, systems) if index == 0 else ()
    bold = [
        w
        for w in said(page, systems)
        if w.bold
        and not w.italic
        and w not in taken
        and outlines.owner(w.box) == index
        and not any(within(w.box, p.box) for p in block)
    ]
    return [
        p
        for p in phrases(bold)
        if low <= p.box.bottom <= high
        and p.box.left >= system.left - 2 * system.space
        and len(p.text) > 1
    ]


def _of_system(systems: Sequence[System], index: int, word: Word) -> bool:
    place = nearest(systems, word.box.middle_x, word.box.middle_y)
    return place is not None and place[0] == index


def _bar_line_of(system: System, phrase: Phrase) -> Boundary | None:
    """The double or final bar line these words are said of: they end at it or are centred on it."""
    if not is_jump(phrase.text):
        return None
    for line in system.boundaries:
        middle, box = (line.left + line.right) / 2, phrase.box
        off = min(abs(box.right - middle), abs(box.middle_x - middle))
        if (line.count > 1 or line.thick) and off <= system.space:
            return line
    return None


def _jumps(page: Page, systems: Sequence[System], index: int) -> tuple[set[Word], set[Word]]:
    """The words of the jumps that are this system's by their bar line, and those of another's.

    ``Da Capo`` between two lines of music belongs to the one with a double bar line under or
    over it, whichever is nearer. Between the staves of one line it is that line's.
    """
    mine: set[Word] = set()
    others: set[Word] = set()
    for phrase in lines_of(page):
        height = phrase.box.middle_y
        if any(s.staves[0].top <= height <= s.staves[-1].bottom for s in systems):
            continue
        above = [n for n, s in enumerate(systems) if s.staves[-1].bottom < height]
        below = [n for n, s in enumerate(systems) if s.staves[0].top > height]
        around = [*below[:1], *above[-1:]]  # over a line of music rather than under one
        owner = next((n for n in around if _bar_line_of(systems[n], phrase)), None)
        if owner is not None:
            (mine if owner == index else others).update(
                w for w in page.words if within(w.box, phrase.box)
            )
    return mine, others


def _digits(text: str) -> int | None:
    found = re.search(r"\d+", text)
    return int(found.group()) if found else None


@dataclass(frozen=True, slots=True)
class _Row:
    staff: int
    words: list[Word]


def held_chords(found: Found, joins: Joins) -> frozenset[int]:
    """The chords a slur holds the syllable before them over: all under it but its first.

    Where two voices share the staff, one's slur holds no syllable of the other's.
    """
    held: set[int] = set()
    for ends in joins.slurs:
        first, last = (None if end is None else found.chords[end] for end in ends)
        one = first or last
        if one is None or one.small:
            continue  # that of a grace note holds nothing
        left = first.x if first else float("-inf")
        right = last.x if last else float("inf")
        under = {
            number: chord
            for number, chord in enumerate(found.chords)
            if chord.staff == one.staff and not chord.small and left <= chord.x <= right
        }
        mine = [chord for chord in under.values() if chord.stem == one.stem]
        shared = one.stem and any(
            chord.stem == -one.stem and any(_in_a_column(chord, each) for each in mine)
            for chord in under.values()
        )
        held.update(
            number
            for number, chord in under.items()
            if number != ends[0] and not (shared and chord.stem == -one.stem)
        )
    return frozenset(held)


def _in_a_column(one: Chord, other: Chord) -> bool:
    """Whether two chords are played together: one above the other, or side by side."""
    return bool(one.heads) and abs(one.x - other.x) <= 1.1 * one.heads[0].glyph.box.width


def read_words(
    page: Page,
    systems: Sequence[System],
    index: int,
    found: Found,
    taken: Collection[Word],
    held: Collection[int] = (),
    sung: Collection[_Font] | None = None,
    dynamics: Sequence[tuple[int, float, float, float]] = (),
    outlines: Outlines | None = None,
    unsung: Collection[int] = (),
    last: bool = False,
    coming: Collection[int] = (),
) -> SystemWords:
    """The words of one system.

    ``taken`` are words already read as something else, ``held`` the chords under a slur that
    carry on the syllable before them, and ``sung`` the fonts the piece's lyrics are set in
    (:func:`lyric_fonts`), found from this system alone when not given. ``dynamics`` are where
    its dynamics stand: (chord, left end, right end, height). ``outlines`` tell the owners of the
    page's marks; they are found when not given. ``unsung`` are the staves that nothing is sung
    under in the systems like this one (:func:`unsung_staves`). ``last`` is whether a piece ends
    with it, so that what stands over the next begins another, and ``coming`` the staves on
    which a line of words comes from the system before.
    """
    outlines = outlines or Outlines(page, systems)
    if sung is None:
        sung = _sung_fonts([(system_rows(page, systems, index), found)], systems[index].space)
    system = systems[index]
    header = title_block(page, systems)  # it reaches over a second score in the first one's row
    footer = footer_top(page, systems)
    player = _player(page, systems, found) if index == 0 else []
    jumps, elsewhere = _jumps(page, systems, index)
    mine = [
        w
        for w in said(page, systems)
        if w not in taken
        and w.box.top < footer
        and (w in jumps or (w not in elsewhere and outlines.owner(w.box) == index))
        and not any(within(w.box, p.box) for p in (*header, *(line for line, _chord in player)))
    ]
    marks, mark_words = _metronomes(page, system, found, mine)
    bold = _tempo_phrases(page, systems, index, outlines, {*taken, *mark_words})
    tempos = _pair(system, bold, marks)
    metronome = {mark.chord for mark in marks if mark.chord is not None}
    rest = [w for w in mine if w not in mark_words]
    bold_used = {w for p in bold for w in rest if w.bold and w.box.within(p.box, 0.01)}
    rest = [w for w in rest if w not in bold_used]
    syllables, lyric_words, numbers = _lyrics(page, system, found, rest, (held, sung, unsung))
    used = {*lyric_words, *taken}
    under = []
    if index == len(systems) - 1:
        under = [tuple(text) for text in texts_under(page, systems, used)]
    text = [line.box for lines in under for line in lines]
    if last and index < len(systems) - 1:
        text += [line.box for line in headings(page, systems, index + 1, used)]
    plain = [w for w in rest if w not in lyric_words and not any(within(w.box, b) for b in text)]
    texts = _texts(page, systems, plain)
    lines = read_word_lines(page, system, found.chords, texts, coming, last)
    lined = [*(text for _chord, text in lines.begun), *lines.again]
    texts = [text for text in texts if not any(text is each for each in lined)]
    at_notes = _at_notes(system, found, texts, dynamics, (outlines, index))
    at_notes += [_at_note(system, found, chord, line, False) for line, chord in player]
    at_notes += [_at_note(system, found, chord, as_phrase([w]), True) for chord, w in numbers]
    return SystemWords(
        tuple(tempos),
        tuple(at_notes),
        tuple(syllables),
        frozenset(metronome),
        tuple(under),
        frozenset(lyric_words),
        lines,
    )


def _player(page: Page, systems: Sequence[System], found: Found) -> list[tuple[Phrase, int]]:
    """Whose page one after the first is, of two at a piano, with its first note: it is said there.

    It stands in the middle of the page, however high over the music.
    """
    notes = [number for number, chord in enumerate(found.chords) if not chord.small]
    first = min(notes, key=lambda number: (found.chords[number].x, number), default=None)
    if page.number == 0 or first is None:
        return []
    top = systems[0].staves[0].top
    lines = (line for line in lines_of(page) if line.box.bottom < top)
    return [(line, first) for line in lines if PLAYER.fullmatch(line.text)]


def _at_note(system: System, found: Found, chord: int, words: Phrase, below: bool) -> AtNote:
    """Words with the chord they are said at: how they are printed, and how far from it."""
    note = found.chords[chord]
    staff = system.staves[note.staff]
    base = stands_on(words) if words.foot is None else words.foot
    look = WordLook(
        words.bold,
        words.italic,
        words.size,
        beside=(words.box.left - note.x) / staff.space,
        across=(words.box.middle_x - note.middle) / staff.space,
        under=(base - staff.lines[0]) / staff.space,
    )
    return chord, words.text, below, look


def _metronomes(
    page: Page, system: System, found: Found, mine: list[Word]
) -> tuple[list[_Metronome], set[Word]]:
    """The metronome marks over a system, and the words they are made of.

    One set in bold as the tempo's words are has no more than its note, its sign and its number.
    """
    space = system.space
    low, high = tempo_band(system)
    marks: list[_Metronome] = []
    parts: set[Word] = set()
    for word in mine:
        text = word.text.lstrip("(." + "".join(_NOTE_LETTERS))
        if (
            not text.startswith("=")
            or not low - 1.5 * space <= word.box.middle_y <= high + 1.5 * space
        ):
            continue
        said = _numbers(word, text, mine, space)
        if said is None:
            parts |= _equation(mine, word, space)
            continue
        number, up_to, holder = said
        chord = _metronome_chord(found, word, space)
        letter = _note_letter(mine, word, space)
        beat = _metronome_beat(page, word, space, letter)
        note = letter or _metronome_head(page, word, space)
        left = None if note is None else note.box.left
        if chord is not None:
            value = found.chords[chord]
            beat, left = value.written, value.x
            start = value.x - 2 * space
        else:
            start = word.box.left - 4 * space
        end = holder.box.right + 2 * space
        height = word.box.middle_y
        marks.append(
            _Metronome(
                start, word.box.left, end, height, number, up_to, beat, chord, left, holder
            )
        )
        parts |= {word, holder} | ({letter} if letter else set())
    for mark in marks:
        for word in mine:
            box = word.box
            own = mark.equals <= box.left and box.right <= mark.end - 2 * space
            beside = not word.bold and mark.start <= box.middle_x <= mark.end
            if abs(box.middle_y - mark.height) <= 1.5 * space and (own or beside):
                parts.add(word)
    return marks, parts


def _equation(mine: Sequence[Word], word: Word, space: float) -> set[Word]:
    """The signs of what tells how to play a rhythm: a ``=`` between notes, and its brackets.

    Two eighths for a quarter and an eighth of a triplet, as jazz has it after *Swing*: it is no
    metronome mark, and nothing that is said.
    """
    return {
        each
        for each in mine
        if not any(letter.isalnum() for letter in each.text)
        and abs(each.box.middle_y - word.box.middle_y) <= 1.5 * space
        and abs(each.box.middle_x - word.box.middle_x) <= 12 * space
    }


def _note_letter(mine: Sequence[Word], word: Word, space: float) -> Word | None:
    """The note of a metronome mark set as a letter: the sign right before its ``=``."""
    if any(sign in _NOTE_LETTERS for sign in word.text):
        return word
    before = [
        each
        for each in mine
        if -0.5 * space <= word.box.left - each.box.right <= 3 * space
        and abs(each.box.middle_y - word.box.middle_y) <= 2.5 * space
        and not any(letter.isalnum() for letter in each.text)
    ]
    return max(before, key=lambda each: each.box.right, default=None)


def _numbers(word: Word, text: str, mine: list[Word], space: float) -> tuple[int, int, Word] | None:
    """The number after a ``=``, the end of its range (0 for none), and the last word of it all."""
    after = sorted(
        (
            w
            for w in mine
            if 0 <= w.box.left - word.box.right <= 12 * space
            and abs(w.box.middle_y - word.box.middle_y) <= 1.5 * space
        ),
        key=lambda w: w.box.left,
    )
    written, holder = text[1:], word
    for each in after:
        if _digits(written) is None:
            if each.box.left - word.box.right > 6 * space:
                break
        elif each.box.left - holder.box.right > 2 * space or not (
            written.endswith(_DASHES) or each.text.startswith(_DASHES)
        ):
            break  # only a range goes on after its number
        written, holder = written + each.text, each
    found = _RANGE.search(written)
    return (int(found[1]), int(found[2] or 0), holder) if found else None


def _metronome_chord(found: Found, word: Word, space: float) -> int | None:
    """The note of a metronome mark, when it was read as a chord: left of the ``=`` and level."""
    best: tuple[float, int] | None = None
    for number, chord in enumerate(found.chords):
        if chord.rest is not None or any(
            abs(head.glyph.y - word.box.middle_y) > 1.5 * space for head in chord.heads
        ):
            continue
        gap = word.box.left - chord.x
        if 0 <= gap <= 4 * space and (best is None or gap < best[0]):
            best = (gap, number)
    return None if best is None else best[1]


def _metronome_beat(page: Page, word: Word, space: float, letter: Word | None = None) -> Fraction:
    """The note of a metronome mark, from the signs left of its ``=``; a quarter when none.

    ``letter`` is the note when it is set as one.
    """
    for sign in letter.text if letter else "":
        if letter and sign in _NOTE_LETTERS:
            foot = letter.box.bottom - 0.5 * space
            dotted = "." in letter.text or _is_dotted(page, letter.box.right, foot, space)
            return written_length(_NOTE_LETTERS[sign], int(dotted))
    head = _metronome_head(page, word, space)
    if head is None:
        return Fraction(1, 4)
    value = names.head(head.name) or 0
    if value == 2:
        for glyph in page.glyphs:
            flag = names.flag(glyph.name)
            near = (
                abs(glyph.box.left - head.box.right) <= space
                and 0 < head.y - glyph.y <= 5 * space  # on its stem, which goes up
            )
            if flag is not None and near:
                value = flag[0]
    return written_length(value, int(_is_dotted(page, head.box.right, head.y, space)))


def _metronome_head(page: Page, word: Word, space: float) -> Glyph | None:
    """The head of the small note left of a metronome mark's ``=``."""
    heads = [
        g
        for g in page.glyphs
        if names.head(g.name) is not None
        and 0 <= word.box.left - g.box.left <= 5 * space
        and abs(g.box.middle_y - word.box.middle_y) <= 1.5 * space
    ]
    return max(heads, key=lambda g: g.box.left, default=None)


def _is_dotted(page: Page, right: float, height: float, space: float) -> bool:
    """Whether a dot stands right after a note that ends at ``right``, its head this high."""
    return any(
        names.is_dot(g.name)
        and 0 <= g.box.left - right <= 1.5 * space
        and abs(g.box.middle_y - height) <= space
        for g in page.glyphs
    )


def _pair(
    system: System,
    phrases_found: list[Phrase],
    marks: list[_Metronome],
) -> list[TempoMark]:
    space = system.space
    made: list[TempoMark] = []
    left = list(marks)
    for phrase in phrases_found:
        mark = next((m for m in left if 0 <= m.equals - phrase.box.right <= 12 * space), None)
        base = stands_on(phrase) if phrase.foot is None else phrase.foot
        said = TempoMark(phrase.box.left, phrase.text, size=phrase.size, base=base)
        if mark is not None:
            left.remove(mark)
            said = replace(said, beat=mark.beat, per_minute=mark.number, up_to=mark.up_to)
        made.append(said)
    for mark in left:
        # Of a note that was not found, only the bar it is in is told.
        x, size = (mark.equals, 0.0) if mark.left is None else (mark.left, mark.digits.size)
        base = mark.digits.box.bottom
        made.append(TempoMark(x, "", mark.beat, mark.number, mark.up_to, size, base))
    return sorted(made, key=lambda t: t.x)


_CATALOGUE = re.compile(r"(?:Op\.|Opus|BWV|KV|K\.|D\.|No\.|Nr\.|Hob\.) ?\d")
"""How a piece's number in a catalogue begins: ``Op. 4, No. 1``, printed over each of a set."""


def _texts(page: Page, systems: Sequence[System], words: Sequence[Word]) -> list[Phrase]:
    """The texts that some words of a system make, a chord's name being one.

    Words of two notes may stand nearer than the words of a title do, so only those a word
    space apart are one text. It may go on in another font: *Bourdon*, then *senza rep.*
    """
    names = [
        (name, run)
        for name, run in named_chords(page, systems)
        if all(word in words for word in run if word.font)
    ]
    used = {word for _name, run in names for word in run}
    others = whole_lines(phrases([word for word in words if word not in used], 0.6), 0.6)
    return [*(replace(as_phrase(run), text=name) for name, run in names), *others]


def _at_notes(
    system: System,
    found: Found,
    texts: Sequence[Phrase],
    dynamics: Sequence[tuple[int, float, float, float]],
    where: tuple[Outlines, int],
) -> list[AtNote]:
    """The texts that are said at a note, each with the note it begins at.

    ``where`` is the outlines of the page and the system's number there: a word may stand far
    from its staff, under a note that is as far. A heading over the start of a line is centred
    there, and so begins left of the staff.
    """
    outlines, index = where
    space = system.space
    result: list[AtNote] = []
    for phrase in texts:
        heading = phrase.box.right > system.left and phrase.box.bottom < system.staves[0].top
        if phrase.box.left < system.left - space and not heading:
            continue  # the name of an instrument
        if _CATALOGUE.match(phrase.text):
            continue
        place, *beyond = _staves_by(system, phrase)
        staff = system.staves[place]
        gap = min(abs(phrase.box.top - staff.bottom), abs(phrase.box.bottom - staff.top))
        gap = min(gap, outlines.gap(index, phrase.box))
        inside = staff.top <= phrase.box.middle_y <= staff.bottom
        if not inside and gap > 9 * space:
            continue
        line = _bar_line_of(system, phrase)
        if line is not None:
            chord = _last_before(found, place, line.left)
        elif (beside := _by_dynamic(found, phrase, dynamics, space)) is not None:
            chord = beside
        else:
            chord = _chord_of_words(system, found, (place, *beyond), phrase.box.left)
        if chord is None:
            continue
        if found.chords[chord].staff in beyond:
            staff = system.staves[found.chords[chord].staff]
        below = phrase.box.middle_y > staff.lines[2]
        result.append(_at_note(system, found, chord, phrase, below))
    return sorted(result, key=lambda each: each[:3])


def _staves_by(system: System, phrase: Phrase) -> list[int]:
    """The staff nearest to a text, and the one on its other side when it is between two."""
    y = phrase.box.middle_y
    near = sorted(range(len(system.staves)), key=lambda n: system.staves[n].distance(y))[:2]
    between = len(near) == 2 and system.staves[min(near)].bottom < y < system.staves[max(near)].top
    return near if between else near[:1]


def _chord_of_words(system: System, found: Found, near: Sequence[int], x: float) -> int | None:
    """The chord of a staff ``near`` words that is nearest to where they begin, or of any staff.

    Words start at their note, so a note of the bar before is theirs only when nothing in their
    own bar is near. Words over an empty stretch go to the nearest note of their bar. In a line
    with no bar line a note of any staff that they begin right at tells their bar.
    """
    if not system.boundaries:
        aligned = [
            (chord.staff != near[0], abs(chord.x - x), number)
            for number, chord in enumerate(found.chords)
            if abs(chord.x - x) <= 0.5 * system.space and not chord.small
        ]
        if aligned:
            return min(aligned)[2]
    opened = max((b.right for b in system.boundaries if b.right <= x), default=-math.inf)
    closed = min((b.left for b in system.boundaries if b.left > x), default=math.inf)
    for after in (opened, -math.inf):
        for staff in (*near, None):
            chord = found.nearest(x, 6 * system.space, staff, after)
            if chord is not None:
                return chord
    return found.nearest(x, closed - x, after=opened)


def _by_dynamic(
    found: Found,
    phrase: Phrase,
    dynamics: Sequence[tuple[int, float, float, float]],
    space: float,
) -> int | None:
    """The chord of the dynamic these words are beside on its line: ``p cantabile``, ``poco f``.

    Words before it that begin right at a note are said there: ``sempre pp`` set as a remark.
    """
    box = phrase.box
    for chord, left, right, y in dynamics:
        if not box.top - space <= y <= box.bottom + space:
            continue
        aligned = any(abs(each.x - box.left) <= 0.3 * space for each in found.chords)
        if 0 <= box.left - right <= 1.2 * space:
            return chord
        if 0 <= left - box.right <= 1.2 * space and not aligned:
            return chord
    return None


def _last_before(found: Found, staff: int, x: float) -> int | None:
    """The last chord or rest of a staff before a bar line."""
    before = [
        (chord.x, number)
        for number, chord in enumerate(found.chords)
        if chord.staff == staff and not chord.small and chord.x < x
    ]
    return max(before)[1] if before else None


def _sung_rows(system: System, words: Sequence[Word], found: Found) -> list[_Row]:
    """The words of a system, a row for each line of them, each of the staff whose notes it is at.

    A line of verse is under its notes as a rule. In a choir, those of the higher of the voices
    on two staves are over its staff.
    """
    space = system.space
    top = system.staves[0].top
    over = [
        _Row(0, row.words)
        for row in _in_rows(0, [w for w in words if w.box.bottom < top and not w.bold], space)
        if _is_lyrics(row, found, space)
    ]
    under = []
    for row in _rows(system, words):
        lower = _Row(row.staff + 1, row.words)
        if lower.staff < len(system.staves) and _is_lyrics(lower, found, space):
            at_upper, at_lower = (_at_its_notes(each, found, space) for each in (row, lower))
            row = lower if at_lower > at_upper + 1 else row
        under.append(row)
    return over + under


def _in_rows(staff: int, words: Sequence[Word], space: float) -> list[_Row]:
    """Words over or under a staff, a row for each line of them."""
    rows: list[_Row] = []
    for word in sorted(words, key=lambda w: w.box.bottom):
        if rows and word.box.bottom - rows[-1].words[-1].box.bottom <= 0.6 * space:
            rows[-1].words.append(word)
        else:
            rows.append(_Row(staff, [word]))
    return rows


def _rows(system: System, words: Sequence[Word]) -> list[_Row]:
    """The words under each staff, a row for each line of them; not the bold ones."""
    space = system.space
    rows: list[_Row] = []
    for number, staff in enumerate(system.staves):
        if number + 1 < len(system.staves):
            nxt = system.staves[number + 1].top
        else:
            nxt = staff.bottom + 14 * space
        under = [
            w
            for w in words
            if not w.bold
            and w.box.top > staff.bottom
            and (w.box.bottom < nxt if number + 1 < len(system.staves) else w.box.top < nxt)
        ]
        rows += _in_rows(number, under, space)
    return rows


def font_of(word: Word) -> _Font:
    """A word's font and its size, as they tell the lyrics from other words."""
    return word.font, round(word.size, 1)


def _by_font(row: _Row) -> dict[_Font, _Row]:
    """The words of a row, but for its hyphens, font by font."""
    fonts: dict[_Font, _Row] = {}
    for word in row.words:
        if word.text not in _HYPHENS:
            fonts.setdefault(font_of(word), _Row(row.staff, [])).words.append(word)
    return fonts


def _sung_words(row: _Row, found: Found, fonts: Collection[_Font], space: float) -> list[Word]:
    """The words of a row that are lyrics, and the hyphens between them.

    They are those in a font of the lyrics, most of them set at the notes; a remark for the
    player may stand on the row in a font of its own.
    """
    sung = [
        word
        for font, own in _by_font(row).items()
        if font in fonts and _set_at_notes(own, found, space)
        for word in own.words
    ]
    return sung + [w for w in row.words if w.text in _HYPHENS] if sung else []


def lyric_fonts(laid: Iterable[tuple[Page, Sequence[System]]]) -> frozenset[_Font]:
    """The fonts the lyrics of a piece are set in, each with its size."""
    rows: list[tuple[list[_Row], Found | None]] = []
    long: list[tuple[Page, Found, _Row]] = []
    space = 1.0
    for page, systems in laid:
        for index, system in enumerate(systems):
            space = system.space
            under = system_rows(page, systems, index)
            if any(len(row.words) >= 3 for row in under):
                found = read_chords(page, systems, index)
                rows.append((under, found))
                long += [(page, found, row) for row in under if len(row.words) >= 3]
            else:
                rows.append((under, None))
    return frozenset(f for f in _sung_fonts(rows, space) if not _leaves_notes_bare(f, long, space))


def _leaves_notes_bare(font: _Font, rows: Iterable[tuple[Page, Found, _Row]], space: float) -> bool:
    """Whether the words of a font are at few of the notes they stand over, with none held.

    A syllable sung on many notes has hyphens after it, or a line. Without any, a word for more
    than some notes each is a remark, though chance has set three in a line right at their notes.
    """
    words = notes = 0
    for page, found, row in rows:
        own = _by_font(row).get(font)
        if own is None:
            continue
        hyphens, lines = _lines_in(page, own, space)
        if hyphens or any(_is_held(word, lines, space) for word in own.words):
            return False
        ends = Box.of(word.box for word in own.words)
        words += len(own.words)
        notes += sum(
            chord.staff == row.staff and chord.rest is None and ends.left <= chord.x <= ends.right
            for chord in found.chords
        )
    return notes > _NOTES_A_WORD * words


def unsung_staves(
    laid: Iterable[tuple[Page, Sequence[System]]], fonts: Collection[_Font]
) -> frozenset[tuple[int, int]]:
    """The staves that never have a line of lyrics under them, where others of their system do.

    Each is told by how many staves its systems have and its place among them. A word or two
    there, in the font of the lyrics and at a note as it may happen, is a remark for the player.
    """
    sung: dict[int, set[int]] = {}
    for page, systems in laid:
        for index, system in enumerate(systems):
            for row in system_rows(page, systems, index):
                known = any(font in fonts for font in _by_font(row))
                if known and _is_long(page, row, system.space):
                    sung.setdefault(len(system.staves), set()).add(row.staff)
    return frozenset(
        (count, staff) for count, those in sung.items() for staff in set(range(count)) - those
    )


def _is_long(page: Page, row: _Row, space: float) -> bool:
    """Whether a row has three words or more, or a hyphen, as only lyrics have between words."""
    if len(row.words) >= 3 or any(word.text in _HYPHENS for word in row.words):
        return True
    begins = min(word.box.right for word in row.words)
    ends = max(word.box.left for word in row.words)
    return any(begins <= left < right <= ends for left, right in _lines_in(page, row, space)[0])


def system_rows(page: Page, systems: Sequence[System], index: int) -> list[_Row]:
    """The rows of words under the staves of a system, the footer left out."""
    footer = footer_top(page, systems)
    words = [w for w in said(page, systems) if w.box.top < footer and _of_system(systems, index, w)]
    return _rows(systems[index], words)


def _sung_fonts(
    read: Iterable[tuple[Sequence[_Row], Found | None]], space: float
) -> frozenset[_Font]:
    """The fonts most of whose words, over a whole piece, stand in rows that are sung.

    So a line of remarks that happens to fall under the notes makes no lyrics of the others in
    its font. A font used for nothing but the names of chords is not sung.
    """
    every: dict[_Font, list[str]] = {}
    sung: Counter[_Font] = Counter()
    for rows, found in read:
        for row in rows:
            for font, own in _by_font(row).items():
                every.setdefault(font, []).extend(word.text for word in own.words)
                if found is not None and _is_lyrics(own, found, space):
                    sung[font] += len(own.words)
    return frozenset(
        font
        for font, count in sung.items()
        if 2 * count > len(every[font]) and not all(map(is_part, every[font]))
    )


def _set_at_notes(row: _Row, found: Found, space: float) -> bool:
    """Whether most words are set as syllables are: centred on a note, or flush with its left.

    Two words sung on one note are one syllable, which other syllables beside it bear out: a
    remark of two words alone (``dolce express.``) may stand at a note too.
    """
    words, _hyphens = _whole_syllables(row, found, (), space)
    count = len(row.words) if len(words) == 1 else len(words)
    return 2 * _at_its_notes(row, found, space) > count


def _at_its_notes(row: _Row, found: Found, space: float) -> int:
    """How many of a row's syllables are set at notes of its staff."""
    words, _hyphens = _whole_syllables(row, found, (), space)
    if len(words) == 1:
        words = row.words
    return sum(_least_off(found, row.staff, word)[0] <= 0.25 * space for word in words)


def _in_the_lyrics_size(rows: list[_Row]) -> list[_Row]:
    """The rows not set smaller than the lyrics: smaller text beneath them is a credit or footer.

    Lyrics are set in one size. The size is the largest of the size of the row nearest each
    staff, since the first line under a staff is its first verse.
    """
    size: dict[int, float] = {}
    for row in rows:
        size.setdefault(row.staff, statistics.median(w.size for w in row.words))
    if not size:
        return rows
    lyrics = max(size.values())
    return [r for r in rows if statistics.median(w.size for w in r.words) >= 0.85 * lyrics]


def _is_lyrics(row: _Row, found: Found, space: float) -> bool:
    """Whether words under a staff are sung: three or more, and most of them set at its notes.

    A remark for the player (``a poco dim.``) stands where it falls. In a passage of quick notes
    that is at notes too, but its words are set as a sentence. Several remarks side by side each
    begin at a note; syllables are centred on theirs, but for those held over several notes.
    Under even notes syllables are as evenly spaced as a sentence: then all are centred.
    """
    if len(row.words) < 3 or (_is_a_sentence(row) and not _all_centred(row, found, space)):
        return False
    return _set_at_notes(row, found, space) and not _are_remarks(row, found, space)


def _all_centred(row: _Row, found: Found, space: float) -> bool:
    """Whether every word of a row stands on the very middle of a note."""
    middles = [chord.middle for chord in found.chords if chord.staff == row.staff]
    return all(
        any(abs(middle - word.box.middle_x) <= 0.1 * space for middle in middles)
        for word in row.words
    )


def _are_remarks(row: _Row, found: Found, space: float) -> bool:
    """Whether the words of a row begin at notes, a third of them at most centred on one."""
    middles = [chord.middle for chord in found.chords if chord.staff == row.staff]
    centred = sum(
        any(abs(middle - word.box.middle_x) <= 0.25 * space for middle in middles)
        for word in _whole_syllables(row, found, (), space)[0]
    )
    return 3 * centred <= _at_its_notes(row, found, space)


def _is_a_sentence(row: _Row) -> bool:
    """Whether one even space stands between the words of a row, as in a line of text."""
    pairs = list(pairwise(sorted(row.words, key=lambda word: word.box.left)))
    gaps = [after.box.left - word.box.right for word, after in pairs]
    even = max(gaps) - min(gaps) < 0.1 * row.words[0].size * POINT_MM
    return even and all(continues(word, after) for word, after in pairs)


def _level(stroke: Stroke) -> tuple[float, float, float] | None:
    box = stroke.box
    if box.width > box.height:
        return box.left, box.right, box.middle_y
    return None


def _lyrics(
    page: Page,
    system: System,
    found: Found,
    words: list[Word],
    known: tuple[Collection[int], Collection[_Font], Collection[int]],
) -> tuple[list[Syllable], set[Word], list[tuple[int, Word]]]:
    """The lyrics of a system, the words they are, and the numbers of its verses, each at a note.

    ``known`` are the held chords, the fonts and the staves not sung.
    """
    space = system.space
    held, fonts, unsung = known
    rows = _in_the_lyrics_size(
        [
            _Row(row.staff, kept)
            for row in _sung_rows(system, words, found)
            if (row.staff not in unsung or _is_long(page, row, space))
            and (kept := _sung_words(row, found, fonts, space))
        ]
    )
    verse_of: dict[int, int] = {}
    syllables: list[Syllable] = []
    used: set[Word] = set()
    numbers: list[tuple[int, Word]] = []
    for row in rows:
        verse_of[row.staff] = verse_of.get(row.staff, 0) + 1
        used.update(row.words)
        verse = _verse(page, found, row, verse_of[row.staff], held, space)
        syllables.extend(verse)
        number = _verse_number(words, row, space) if verse else None
        if number is not None:
            used.add(number)
            numbers.append((min(each.chord for each in verse), number))
    return syllables, used, numbers


def _verse_number(words: Sequence[Word], row: _Row, space: float) -> Word | None:
    """The number of a verse (``2.``), before the first word of its line."""
    first = min(row.words, key=lambda word: word.box.left)
    return next(
        (
            word
            for word in words
            if _VERSE_NUMBER.fullmatch(word.text)
            and 0 < first.box.left - word.box.right <= 12 * space
            and any(abs(word.box.bottom - other.box.bottom) <= 0.3 * space for other in row.words)
        ),
        None,
    )


def _whole_syllables(
    row: _Row, found: Found, held: Collection[int], space: float
) -> tuple[list[Word], list[Word]]:
    """The syllables of a row, and the hyphens between them.

    Two words said on one note (``'mid the``) are one syllable, set as a whole at its note:
    the second stands at none, and with it the first stands truer, or at the same note. So it is
    with a hyphen that is part of the syllable before it.
    """
    sung: list[Word] = []
    hyphens: list[Word] = []
    for word in sorted(row.words, key=lambda w: w.box.left):
        before = sung[-1] if sung else None
        hyphen = word.text in _HYPHENS
        if before is not None and word.box.left - before.box.right <= 0.5 * word.size * POINT_MM:
            box = Box.around(
                (x, y)
                for each in (before, word)
                for x, y in ((each.box.left, each.box.top), (each.box.right, each.box.bottom))
            )
            whole = replace(before, text=before.text + " " * (not hyphen) + word.text, box=box)
            (off, at), (own, own_at), (last, _) = (
                _least_off(found, row.staff, w, held) for w in (whole, before, word)
            )
            apart = (hyphen or last > 0.3 * space) and (own > 0.3 * space or not hyphen)
            if off <= 0.15 * space and apart and (own > 0.15 * space or own_at == at):
                sung[-1] = whole
                continue
        (hyphens if hyphen else sung).append(word)
    return sung, hyphens


def _least_off(
    found: Found, staff: int, word: Word, held: Collection[int] = ()
) -> tuple[float, int]:
    """How far a word is from being set at a chord of a staff as a syllable is, and at which."""
    return min(
        (
            (_off(chord, word), number)
            for number, chord in enumerate(found.chords)
            if chord.staff == staff and not chord.small and number not in held
        ),
        default=(float("inf"), -1),
    )


def _lines_in(
    page: Page, row: _Row, space: float
) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """The hyphens drawn in a row of lyrics and the lines after its words, by their two ends."""
    low = min(w.box.top for w in row.words) - 0.3 * space
    high = max(w.box.bottom for w in row.words) + 0.3 * space
    hyphens: list[tuple[float, float]] = []
    extenders: list[tuple[float, float]] = []
    line = statistics.median_low([w.box.bottom for w in row.words])
    for stroke in page.strokes:
        level = _level(stroke)
        if level is None or not (low <= stroke.box.top and stroke.box.bottom <= high):
            continue
        left, right, y = level
        if right - left <= 1.5 * space and y < line - 0.2 * space:  # the longer lie on the line
            hyphens.append((left, right))
        else:
            extenders.append((left, right))
    return hyphens, extenders


def _is_held(word: Word, lines: Iterable[tuple[float, float]], space: float) -> bool:
    """Whether a line begins right after a word, which is sung on through the notes over it."""
    return any(0 <= left - word.box.right <= 1.5 * space for left, _right in lines)


def _verse(
    page: Page, found: Found, row: _Row, verse: int, held: Collection[int], space: float
) -> list[Syllable]:
    sung, hyphen_words = _whole_syllables(row, found, held, space)
    hyphens, extenders = _lines_in(page, row, space)
    hyphens += [(w.box.left, w.box.right) for w in hyphen_words]
    claimed: dict[int, tuple[float, Word]] = {}
    singers = _singers(found, row.staff, sung, held, space)
    for word in sung:
        chord = _sung_chord(found, row.staff, word, (held, singers), 3 * space)
        if chord is None:
            continue
        distance = _off(found.chords[chord], word)
        if chord not in claimed or distance < claimed[chord][0]:
            claimed[chord] = (distance, word)
    kept = sorted(((w, c) for c, (_d, w) in claimed.items()), key=lambda pair: pair[0].box.left)
    result: list[Syllable] = []
    after = False
    for place, (word, chord) in enumerate(kept):
        following = kept[place + 1][0].box.left if place + 1 < len(kept) else None
        has_next = _hyphen_between(word, following, hyphens, space)
        extender = _is_held(word, extenders, space)
        before = after
        after = has_next
        syllabic = (
            "middle"
            if before and has_next
            else "begin"
            if has_next
            else "end"
            if before
            else "single"
        )
        result.append(Syllable(chord, verse, word.text, syllabic, extender, word))
    return result


def _hyphen_between(
    word: Word, following: float | None, hyphens: list[tuple[float, float]], space: float
) -> bool:
    size_mm = word.size * POINT_MM
    if following is not None and following - word.box.right < 0.17 * size_mm:
        return True
    limit = following if following is not None else word.box.right + 3 * space
    return any(word.box.right - 0.05 <= left and right <= limit + 0.05 for left, right in hyphens)


def _off(chord: Chord, word: Word) -> float:
    """How far a syllable is from where it is set at a chord: centred on it, or flush left.

    A syllable is centred on its note; one held over several notes begins at its first note.
    """
    return min(abs(chord.middle - word.box.middle_x), abs(chord.x - word.box.left))


def _singers(
    found: Found, staff: int, sung: Sequence[Word], held: Collection[int], space: float
) -> int:
    """Which of two voices sings a line, by its stems: the one with a note at most syllables.

    A line of verse follows one voice; the upper one, when both have a note at every syllable.
    """

    def notes_at(stem: int) -> int:
        chords = [
            chord
            for number, chord in enumerate(found.chords)
            if (chord.staff, chord.stem) == (staff, stem)
            and not chord.small
            and chord.rest is None
            and number not in held
        ]
        return sum(any(_off(chord, w) <= 0.25 * space for chord in chords) for w in sung)

    return max((1, -1), key=notes_at)


def _sung_chord(
    found: Found, staff: int, word: Word, singers: tuple[Collection[int], int], reach: float
) -> int | None:
    """The chord of a staff that a syllable is set at.

    ``singers`` are the held chords, which sing only when no other does, and the stems of the
    voice the line follows, whose note it is where the voices have one each.
    """
    held, stems = singers
    near = [
        (
            off > reach / 12 or chord.stem != stems or number in held,
            off + reach * (number in held),
            number,
        )
        for number, chord in enumerate(found.chords)
        if chord.staff == staff
        and not chord.small
        and chord.rest is None
        and (off := _off(chord, word)) <= reach
    ]
    return min(near)[2] if near else None
