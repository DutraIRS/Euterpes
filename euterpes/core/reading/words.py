"""Words: the title, the tempo, the words at notes and the lyrics of a page."""

from __future__ import annotations

import re
import statistics
from collections import Counter
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import pairwise

from euterpes.core.jumps import is_jump
from euterpes.core.reading import names
from euterpes.core.reading.chord_names import chord_names, is_part
from euterpes.core.reading.curves import Joins
from euterpes.core.reading.notes import Chord, Found, read_chords
from euterpes.core.reading.outlines import Outlines
from euterpes.core.reading.page import Box, Page, Stroke, Word
from euterpes.core.reading.staves import Boundary, System, nearest

_POINT_MM = 25.4 / 72
_Font = tuple[str, float]
"""A font's name and its size, in points."""
_HYPHENS = frozenset({"-", "\u2010", "\u2013"})


@dataclass(frozen=True, slots=True)
class Phrase:
    """Words that stand side by side in one font: read as one piece of text.

    Attributes:
        text: The words, a space between them.
        box: The box around them.
        size: Their size in points.
        bold: Whether they are bold.
        italic: Whether they are italic.
    """

    text: str
    box: Box
    size: float
    bold: bool
    italic: bool


@dataclass(frozen=True, slots=True)
class TempoMark:
    """A tempo over a line: where it stands, its words, and its metronome mark if it has one.

    Attributes:
        x: Where it begins.
        words: Its words; empty when it is a metronome mark alone.
        beat: The metronome's note, a whole note being 1; None without a metronome mark.
        per_minute: How many of them a minute; 0 without a metronome mark.
    """

    x: float
    words: str
    beat: Fraction | None = None
    per_minute: int = 0


@dataclass(frozen=True, slots=True)
class Syllable:
    """A syllable of the lyrics: (chord, verse from 1, text, syllabic, extender)."""

    chord: int
    verse: int
    text: str
    syllabic: str
    extender: bool


@dataclass(frozen=True, slots=True)
class SystemWords:
    """The words of one system.

    Attributes:
        tempos: Its tempo marks, from the left.
        at_notes: Words at a chord: (chord, text, whether under the staff, style).
        syllables: Its lyrics.
        metronome_chords: The chords (by index) that are a metronome mark's note, not music.
    """

    tempos: tuple[TempoMark, ...]
    at_notes: tuple[tuple[int, str, bool, str], ...]
    syllables: tuple[Syllable, ...]
    metronome_chords: frozenset[int]


def _continues(before: Word, word: Word, apart: float = 0.9) -> bool:
    """Whether a word goes on from another, no more than ``apart`` times its size after it."""
    if before.font != word.font or abs(before.size - word.size) > 0.05:
        return False
    overlap = min(before.box.bottom, word.box.bottom) - max(before.box.top, word.box.top)
    if overlap < 0.5 * min(before.box.height, word.box.height):
        return False
    size_mm = word.size * _POINT_MM
    gap = word.box.left - before.box.right
    return -0.2 * size_mm <= gap <= apart * size_mm


def _phrase(words: list[Word]) -> Phrase:
    box = Box(
        min(w.box.left for w in words),
        min(w.box.top for w in words),
        max(w.box.right for w in words),
        max(w.box.bottom for w in words),
    )
    first = words[0]
    return Phrase(" ".join(w.text for w in words), box, first.size, first.bold, first.italic)


def phrases(words: Sequence[Word], apart: float = 0.9) -> list[Phrase]:
    """Words joined into the pieces of text they make, line by line.

    A word goes on from the one that ends just before it on its line, whichever of them has a
    letter that hangs under the line.
    """
    runs: list[list[Word]] = []
    for word in sorted(words, key=lambda w: w.box.left):
        before = [run for run in runs if _continues(run[-1], word, apart)]
        if before:
            max(before, key=lambda run: run[-1].box.right).append(word)
        else:
            runs.append([word])
    return sorted(map(_phrase, runs), key=lambda p: (round(p.box.bottom, 0), p.box.left))


def _is_nothing(page: Page, systems: Sequence[System], word: Word) -> bool:
    """A bar number, a page number or a footer: no part of the music's words."""
    box = word.box
    if word.text.isdigit() and not word.italic and _alone(page, word):
        if box.right <= systems[0].left and box.bottom < systems[0].staves[0].top:
            return True
        if any(
            box.right <= system.left + 2 * system.space
            and 0 < system.staves[0].top - box.bottom < 8 * system.space
            for system in systems
        ):
            return True
        if box.bottom < 12 or box.top > page.height - 12:
            return True
    last = systems[-1]
    below = box.top > last.staves[-1].bottom + 14 * last.space
    return below or _in_running_head(page, systems, word)


def _in_running_head(page: Page, systems: Sequence[System], word: Word) -> bool:
    """Whether the word is in a page's running head, on the line of its page number.

    On a page after the first the name of a part stands under it, flush with the staves' left
    edge and high over them: what is said at a note begins after the clef.
    """
    space, over = systems[0].space, systems[0].staves[0].top
    if page.number > 0 and word.box.bottom < over - 4 * space:
        line = next((p for p in phrases(page.words) if _within(word.box, p.box)), None)
        if line is not None and _is_flush_left(systems, line):
            return True
    return any(
        abs(number.box.middle_y - word.box.middle_y) <= space
        for number in page.words
        if _is_page_number(systems, number) and _alone(page, number)
    )


def _alone(page: Page, word: Word) -> bool:
    """Whether a word has no other beside it that it makes a phrase with."""
    return not any(_continues(other, word) or _continues(word, other) for other in page.words)


def _is_page_number(systems: Sequence[System], word: Word) -> bool:
    """A figure over the first system that begins or ends flush with the staves of the page.

    A bar number stands lower, just over its staff, and ends where the staff begins; a figure
    out in the margin is a page number only when it stands high.
    """
    first, box = systems[0], word.box
    left = min(system.left for system in systems)
    right = max(system.right for system in systems)
    flush = abs(box.left - left) <= 1 or abs(box.right - right) <= 1
    outside = box.left <= left or box.right >= right
    raised = (first.staves[0].top - box.bottom) / first.space
    high = raised > (2.5 if flush else 4)
    return word.text.isdigit() and not word.italic and (flush or outside) and high


_FOOTER_WORDS = frozenset(
    {"mutopia", "mutopiaproject", "lilypond", "creative", "commons", "domain", "copyright"}
    | {"typeset", "license", "licence", "©"}
)
"""What a sheet's footer says: where it is printed, who typeset it and under which licence."""


def _footer_top(page: Page, systems: Sequence[System]) -> float:
    """Where the footer of a page begins; infinity when it has none.

    It begins at the first line under the last system that credits the typesetter or gives the
    licence, and takes every line below it.
    """
    below = systems[-1].staves[-1].bottom
    tops = [
        w.box.top
        for w in page.words
        if w.box.middle_y > below and w.text.lower().strip(".,:;") in _FOOTER_WORDS
    ]
    return min(tops) - 0.5 if tops else float("inf")


def _tempo_band(system: System) -> tuple[float, float]:
    top = system.staves[0].top
    return top - 9 * system.space, top - 0.5 * system.space


def _tempo_phrases(
    page: Page, systems: Sequence[System], index: int, outlines: Outlines
) -> list[Phrase]:
    """The bold phrases over a system's first staff: tempo words. One letter is a rehearsal mark."""
    system = systems[index]
    low, high = _tempo_band(system)
    block = _title_block(page, systems) if index == 0 else []
    bold = [
        w
        for w in page.words
        if w.bold
        and not _is_nothing(page, systems, w)
        and outlines.owner(w.box) == index
        and not any(_within(w.box, p.box) for p in block)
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
    over it, whichever is nearer.
    """
    mine: set[Word] = set()
    others: set[Word] = set()
    for phrase in phrases(page.words):
        height = phrase.box.middle_y
        above = [n for n, s in enumerate(systems) if s.staves[-1].bottom < height]
        below = [n for n, s in enumerate(systems) if s.staves[0].top > height]
        around = [*below[:1], *above[-1:]]  # over a line of music rather than under one
        owner = next((n for n in around if _bar_line_of(systems[n], phrase)), None)
        if owner is not None:
            (mine if owner == index else others).update(
                w for w in page.words if _within(w.box, phrase.box)
            )
    return mine, others


def read_header(page: Page, systems: Sequence[System]) -> dict[str, str]:
    """The title, composer and the like printed over the first line of a page."""
    return {key: phrase.text for key, phrase in _header_phrases(page, systems).items()}


def _title_block(page: Page, systems: Sequence[System]) -> list[Phrase]:
    """The lines of text printed over the music of a page: its title, composer and the like.

    A sheet stacks them over the first system, so they are the lines in the middle of the sheet,
    those flush with its right edge, and whatever stands no lower than those. So is one flush
    with its left edge (a poet, a metre): what is said at a note begins after the clef. A line
    that goes on from one of them, close under it and in its column, is of the block too, and one
    too high over the staff to be a tempo. A page with no title has none.
    """
    if not systems:
        return []
    system = systems[0]
    top, space = system.staves[0].top, system.space
    lines = phrases(
        [
            w
            for w in page.words
            if w.box.bottom < top - 2 * space and not _is_nothing(page, systems, w)
        ]
    )
    title = _title(page, systems, lines)
    if title is None:
        return []
    middles = _middles(page, systems)
    right = max(each.right for each in systems)
    found = [title]
    for line in lines:
        if line.italic and line.text.isdigit():
            continue  # a tuplet's
        high = line.box.bottom < top - 4 * space
        reach = 3.0 if high else 1.5
        centred = any(abs(line.box.middle_x - middle) <= reach for middle in middles)
        flush = line.box.right >= right - 1.5 or _is_flush_left(systems, line)
        if centred or (flush and (high or not line.italic)):
            found.append(line)
    low = max(max(line.box.bottom for line in found) + 0.5, _tempo_band(system)[0])
    found += [line for line in lines if line.box.bottom <= low]
    for line in lines:  # from the top
        if any(_goes_on(before, line) for before in found):
            found.append(line)
    return [line for line in lines if line in found]


def _is_flush_left(systems: Sequence[System], line: Phrase) -> bool:
    """Whether a line of text begins where the first system does, or the lines under it."""
    lefts = (systems[0].left, min(system.left for system in systems))
    return any(abs(line.box.left - left) <= 0.7 for left in lefts)


def _middles(page: Page, systems: Sequence[System]) -> tuple[float, ...]:
    """Where the middle of the sheet may be: of its lines of music, or of the paper."""
    left, right = min(s.left for s in systems), max(s.right for s in systems)
    return (left + right) / 2, page.width / 2


def _title(page: Page, systems: Sequence[System], lines: Sequence[Phrase]) -> Phrase | None:
    """The largest line of text over the music, in the middle of the sheet or bold.

    Out of the middle it must stand high: a tempo is bold too, right over its staff. On a page
    after the first, where a remark may stand in the middle, it is clearly larger than the rest
    of the text. Bold words that begin right at a note are a tempo, however high the note.
    """
    named = [p for p in lines if any(map(str.isalpha, p.text))]
    if not named:
        return None
    biggest = max(named, key=lambda p: p.size)
    others = [p.size for p in phrases(page.words) if p.size != biggest.size]
    larger = bool(others) and biggest.size > 1.2 * statistics.median(others)
    centred = any(abs(biggest.box.middle_x - m) <= 10 for m in _middles(page, systems))
    if centred if page.number == 0 else centred and larger:
        return biggest
    alone = sum(p.size == biggest.size for p in lines) == 1
    first, space = systems[0].staves[0], systems[0].space
    high = biggest.box.bottom < first.top - 4 * space
    at_a_note = any(
        names.head(glyph.name) is not None
        and abs(glyph.box.left - biggest.box.left) <= 0.3 * space
        and first.distance(glyph.y) <= 6 * space
        for glyph in page.glyphs
    )
    return biggest if biggest.bold and larger and alone and high and not at_a_note else None


_TEXT_LINES = 3
"""How many lines of words a text under the music has at least."""


def _goes_on(before: Phrase, line: Phrase) -> bool:
    """Whether a line of text is the next of a column of them: near, and lined up with it."""
    gap = line.box.top - before.box.bottom
    size_mm = line.size * _POINT_MM
    if not 0 <= gap <= 1.3 * size_mm:
        return False
    lined = min(
        abs(line.box.left - before.box.left),
        abs(line.box.middle_x - before.box.middle_x),
        abs(line.box.right - before.box.right),
    )
    return lined <= 0.7


def _header_phrases(page: Page, systems: Sequence[System]) -> dict[str, Phrase]:
    """The lines of the title block that name a field of the header, each by its field."""
    left = _title_block(page, systems)
    title = _title(page, systems, left) if left else None
    if title is None:
        return {}
    system = systems[0]
    middles = _middles(page, systems)
    found = {"title": title}
    left.remove(title)
    under = sorted(
        (
            p
            for p in left
            if any(abs(p.box.middle_x - middle) <= 10 for middle in middles)
            and p.box.top > title.box.top
        ),
        key=lambda p: p.box.top,
    )
    if under:
        found["subtitle"] = under[0]
        left.remove(under[0])
    right = [p for p in left if p.box.right >= system.right - 3]
    right += [p for p in left if any(_goes_on(p, under) for under in right)]
    if right:
        found["composer"] = min(right, key=lambda p: p.box.top)
        left.remove(found["composer"])
    _dedication_and_poet(found, left, system, title)
    return found


def _dedication_and_poet(
    found: dict[str, Phrase], left: list[Phrase], system: System, title: Phrase | None
) -> None:
    ordered = sorted(left, key=lambda p: p.box.top)
    above = [p for p in ordered if title is not None and p.box.bottom <= title.box.top]
    flush = [p for p in ordered if p.box.left <= system.left + 3]
    composer = found.get("composer")
    under = [
        p
        for p in ordered
        if composer is not None
        and p.box.top > composer.box.bottom
        and (p in flush or (title is not None and p.box.right < title.box.middle_x))
    ]
    if under:
        found["piece"] = under[-1]  # right over the music
        flush = [p for p in flush if p is not under[-1]]
        above = [p for p in above if p is not found["piece"]]
    dedication = (above or flush)[0] if (above or flush) else None
    if dedication is not None:
        found["dedication"] = dedication
    poets = [
        p
        for p in flush
        if p is not dedication and (dedication is None or p.box.top > dedication.box.top)
    ]
    if poets:
        found["poet"] = poets[0]


def _digits(text: str) -> int | None:
    found = re.search(r"\d+", text)
    return int(found.group()) if found else None


@dataclass(frozen=True, slots=True)
class _Row:
    staff: int
    words: list[Word]


def _middle(chord: Chord) -> float:
    glyph = chord.rest if chord.rest is not None else chord.heads[0].glyph
    return chord.x + glyph.box.width / 2


def _width(chord: Chord) -> float:
    glyph = chord.rest if chord.rest is not None else chord.heads[0].glyph
    return glyph.box.width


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
) -> SystemWords:
    """The words of one system.

    ``taken`` are words already read as something else, ``held`` the chords under a slur that
    carry on the syllable before them, and ``sung`` the fonts the piece's lyrics are set in
    (:func:`lyric_fonts`), found from this system alone when not given. ``dynamics`` are where
    its dynamics stand: (chord, left end, right end, height). ``outlines`` tell the owners of the
    page's marks; they are found when not given. ``unsung`` are the staves that nothing is sung
    under in the systems like this one (:func:`unsung_staves`).
    """
    outlines = outlines or Outlines(page, systems)
    if sung is None:
        sung = _sung_fonts([(system_rows(page, systems, index), found)], systems[index].space)
    system = systems[index]
    header = _title_block(page, systems) if index == 0 else []
    footer = _footer_top(page, systems)
    jumps, elsewhere = _jumps(page, systems, index)
    mine = [
        w
        for w in page.words
        if w not in taken
        and w.box.top < footer
        and not _is_nothing(page, systems, w)
        and (w in jumps or (w not in elsewhere and outlines.owner(w.box) == index))
        and not any(_within(w.box, p.box) for p in header)
    ]
    tempos, mark_words, metronome = _tempos(page, systems, index, found, mine, outlines)
    rest = [w for w in mine if w not in mark_words]
    bold = _tempo_phrases(page, systems, index, outlines)
    bold_used = {w for p in bold for w in rest if _inside(w, p)}
    rest = [w for w in rest if w not in bold_used]
    syllables, lyric_words = _lyrics(page, system, found, rest, (held, sung, unsung))
    text = _paragraph(page, systems, index)
    plain = [w for w in rest if w not in lyric_words and not any(_within(w.box, b) for b in text)]
    at_notes = _at_notes(system, found, plain, dynamics, (outlines, index))
    return SystemWords(tuple(tempos), tuple(at_notes), tuple(syllables), frozenset(metronome))


def _paragraph(page: Page, systems: Sequence[System], index: int) -> list[Box]:
    """The lines of a text under the last music of a page: three or more, one under the other."""
    end = systems[index].staves[-1].bottom
    if any(system.staves[-1].bottom > end for system in systems):
        return []
    lines = sorted(
        phrases([w for w in page.words if w.box.top > end]), key=lambda line: line.box.top
    )
    chain: list[Phrase] = []
    found: list[Box] = []
    for line in lines:
        if chain and not _goes_on(chain[-1], line):
            chain = []
        chain.append(line)
        if len(chain) >= _TEXT_LINES:
            found += [each.box for each in chain]
    return found


def _within(box: Box, outer: Box) -> bool:
    return (
        outer.left - 0.01 <= box.left
        and box.right <= outer.right + 0.01
        and outer.top - 0.01 <= box.top
        and box.bottom <= outer.bottom + 0.01
    )


def _inside(word: Word, phrase: Phrase) -> bool:
    box = phrase.box
    return (
        word.bold
        and box.left - 0.01 <= word.box.left
        and word.box.right <= box.right + 0.01
        and box.top - 0.01 <= word.box.top
        and word.box.bottom <= box.bottom + 0.01
    )


def _tempos(
    page: Page,
    systems: Sequence[System],
    index: int,
    found: Found,
    mine: list[Word],
    outlines: Outlines,
) -> tuple[list[TempoMark], set[Word], set[int]]:
    system = systems[index]
    space = system.space
    low, high = _tempo_band(system)
    phrases_found = _tempo_phrases(page, systems, index, outlines)
    marks: list[tuple[float, float, float, int, Fraction | None, int | None]] = []
    parts: set[Word] = set()
    metronome: set[int] = set()
    for word in mine:
        text = word.text.lstrip("(")
        if (
            not text.startswith("=")
            or not low - 1.5 * space <= word.box.middle_y <= high + 1.5 * space
        ):
            continue
        number, holder = _number(word, text, mine, space)
        if number is None or holder is None:
            continue
        chord = _metronome_chord(found, word, space)
        beat = _metronome_beat(page, word, space)
        if chord is not None:
            value = found.chords[chord]
            beat = Fraction(1, 2**value.value) * (Fraction(3, 2) if value.dots else 1)
            metronome.add(chord)
            start = value.x - 2 * space
        else:
            start = word.box.left - 4 * space
        end = holder.box.right + 2 * space
        height = word.box.middle_y
        marks.append((start, end, height, number, beat, chord))
    for start, end, height, _n, _b, _c in marks:
        for word in mine:
            if (
                not word.bold
                and abs(word.box.middle_y - height) <= 1.5 * space
                and start <= word.box.middle_x <= end
            ):
                parts.add(word)
    tempos = _pair(system, phrases_found, marks, mine)
    return tempos, parts, metronome


def _number(
    word: Word, text: str, mine: list[Word], space: float
) -> tuple[int | None, Word | None]:
    own = _digits(text[1:])
    if own is not None:
        return own, word
    after = sorted(
        (
            w
            for w in mine
            if 0 <= w.box.left - word.box.right <= 6 * space
            and abs(w.box.middle_y - word.box.middle_y) <= 1.5 * space
        ),
        key=lambda w: w.box.left,
    )
    for next_word in after:
        number = _digits(next_word.text)
        if number is not None:
            return number, next_word
    return None, None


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


def _metronome_beat(page: Page, word: Word, space: float) -> Fraction:
    """The note of a metronome mark, from the signs left of its ``=``; a quarter when none."""
    heads = [
        g
        for g in page.glyphs
        if names.head(g.name) is not None
        and 0 <= word.box.left - g.box.left <= 5 * space
        and abs(g.box.middle_y - word.box.middle_y) <= 1.5 * space
    ]
    if not heads:
        return Fraction(1, 4)
    head = max(heads, key=lambda g: g.box.left)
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
    dotted = any(
        names.is_dot(g.name)
        and 0 <= g.box.left - head.box.right <= 1.5 * space
        and abs(g.y - head.y) <= space
        for g in page.glyphs
    )
    return Fraction(1, 2**value) * (Fraction(3, 2) if dotted else 1)


def _pair(
    system: System,
    phrases_found: list[Phrase],
    marks: list[tuple[float, float, float, int, Fraction | None, int | None]],
    mine: list[Word],
) -> list[TempoMark]:
    space = system.space
    made: list[TempoMark] = []
    used: set[int] = set()
    for phrase in phrases_found:
        match = next(
            (
                n
                for n, mark in enumerate(marks)
                if n not in used and 0 <= _equals_left(mark, mine) - phrase.box.right <= 12 * space
            ),
            None,
        )
        if match is None:
            made.append(TempoMark(phrase.box.left, phrase.text))
            continue
        used.add(match)
        _s, _e, _h, number, beat, _c = marks[match]
        made.append(TempoMark(phrase.box.left, phrase.text, beat, number))
    for n, (start, _e, _h, number, beat, chord) in enumerate(marks):
        if n not in used:
            x = start + 2 * space if chord is not None else start + 4 * space
            made.append(TempoMark(x, "", beat, number))
    return sorted(made, key=lambda t: t.x)


def _equals_left(
    mark: tuple[float, float, float, int, Fraction | None, int | None], mine: list[Word]
) -> float:
    """Where a metronome mark's ``=`` begins: its span's start plus what was added to it."""
    start, _end, height, _n, _beat, chord = mark
    candidates = [
        w.box.left
        for w in mine
        if w.text.lstrip("(").startswith("=") and abs(w.box.middle_y - height) < 0.01
    ]
    return min(candidates) if candidates else start + (2 if chord is not None else 4)


_CATALOGUE = re.compile(r"(?:Op\.|Opus|BWV|KV|K\.|D\.|No\.|Nr\.|Hob\.) ?\d")
"""How a piece's number in a catalogue begins: ``Op. 4, No. 1``, printed over each of a set."""


def _at_notes(
    system: System,
    found: Found,
    words: list[Word],
    dynamics: Sequence[tuple[int, float, float, float]],
    where: tuple[Outlines, int],
) -> list[tuple[int, str, bool, str]]:
    """The words that are said at a note, each with the note it begins at.

    Words of two notes may stand nearer than the words of a title do, so only those a word
    space apart are one text. ``where`` is the outlines of the page and the system's number there:
    a word may stand far from its staff, under a note that is as far. A heading over the start of
    a line is centred there, and so begins left of the staff.
    """
    outlines, index = where
    space = system.space
    result: list[tuple[int, str, bool, str]] = []
    chords = chord_names(words, space)
    named = [replace(_phrase(run), text=text) for text, run in chords]
    used = {word for _text, run in chords for word in run}
    for phrase in [*named, *phrases([w for w in words if w not in used], apart=0.6)]:
        heading = phrase.box.right > system.left and phrase.box.bottom < system.staves[0].top
        if phrase.box.left < system.left - space and not heading:
            continue  # the name of an instrument
        if _CATALOGUE.match(phrase.text):
            continue
        place = _staff_of(system, phrase)
        if place is None:
            continue
        staff = system.staves[place]
        gap = min(abs(phrase.box.top - staff.bottom), abs(phrase.box.bottom - staff.top))
        gap = min(gap, outlines.gap(index, phrase.box))
        inside = staff.top <= phrase.box.middle_y <= staff.bottom
        if not inside and gap > 9 * space:
            continue
        below = phrase.box.middle_y > staff.lines[2]
        line = _bar_line_of(system, phrase)
        if line is not None:
            chord = _last_before(found, place, line.left)
        elif (beside := _by_dynamic(found, phrase, dynamics, space)) is not None:
            chord = beside
        else:
            chord = _chord_of_words(system, found, place, phrase.box.left)
        if chord is None:
            continue
        style = " ".join(
            name for name, on in (("bold", phrase.bold), ("italic", phrase.italic)) if on
        )
        result.append((chord, phrase.text, below, style))
    return sorted(result)


def _staff_of(system: System, phrase: Phrase) -> int | None:
    y = phrase.box.middle_y
    best = min(range(len(system.staves)), key=lambda n: system.staves[n].distance(y))
    return best


def _chord_of_words(system: System, found: Found, place: int, x: float) -> int | None:
    """The chord of the staff at ``place`` nearest to where words begin, or of any staff.

    Words start at their note, so a note of the bar before is theirs only when nothing in their
    own bar is near. Words over an empty stretch go to the nearest note of their bar. In a line
    with no bar line a note of any staff that they begin right at tells their bar.
    """
    if not system.boundaries:
        aligned = [
            (chord.staff != place, abs(chord.x - x), number)
            for number, chord in enumerate(found.chords)
            if abs(chord.x - x) <= 0.5 * system.space and not chord.small
        ]
        if aligned:
            return min(aligned)[2]
    opened = max((b.right for b in system.boundaries if b.right <= x), default=float("-inf"))
    closed = min((b.left for b in system.boundaries if b.left > x), default=float("inf"))
    near = 6 * system.space
    for staff, after in ((place, opened), (None, opened), (place, None), (None, None)):
        chord = _nearest_chord(found, staff, x, near, after)
        if chord is not None:
            return chord
    return _nearest_chord(found, None, x, closed - x, opened)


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


def _nearest_chord(
    found: Found, staff: int | None, x: float, reach: float, after: float | None = None
) -> int | None:
    best: tuple[float, int] | None = None
    for number, chord in enumerate(found.chords):
        if chord.small or (staff is not None and chord.staff != staff):
            continue
        if after is not None and chord.x < after:
            continue
        distance = abs(_middle(chord) - x)
        if distance <= reach and (best is None or distance < best[0]):
            best = (distance, number)
    return None if best is None else best[1]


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
    space = 1.0
    for page, systems in laid:
        for index, system in enumerate(systems):
            space = system.space
            under = system_rows(page, systems, index)
            if any(len(row.words) >= 3 for row in under):
                rows.append((under, read_chords(page, systems, index)))
            else:
                rows.append((under, None))
    return _sung_fonts(rows, space)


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
                if _is_long(row) and any(font in fonts for font in _by_font(row)):
                    sung.setdefault(len(system.staves), set()).add(row.staff)
    return frozenset(
        (count, staff) for count, those in sung.items() for staff in set(range(count)) - those
    )


def _is_long(row: _Row) -> bool:
    """Whether a row has three words or more, or a hyphen, as only lyrics have between words."""
    return len(row.words) >= 3 or any(word.text in _HYPHENS for word in row.words)


def system_rows(page: Page, systems: Sequence[System], index: int) -> list[_Row]:
    """The rows of words under the staves of a system, the footer left out."""
    footer = _footer_top(page, systems)
    words = [
        w
        for w in page.words
        if w.box.top < footer
        and not _is_nothing(page, systems, w)
        and _of_system(systems, index, w)
    ]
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
    return sum(_least_off(found, row.staff, word) <= 0.25 * space for word in words)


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
    that is at notes too, but its words are set as a sentence.
    """
    if len(row.words) < 3 or _is_a_sentence(row):
        return False
    return _set_at_notes(row, found, space)


def _is_a_sentence(row: _Row) -> bool:
    """Whether one even space stands between the words of a row, as in a line of text."""
    pairs = list(pairwise(sorted(row.words, key=lambda word: word.box.left)))
    gaps = [after.box.left - word.box.right for word, after in pairs]
    even = max(gaps) - min(gaps) < 0.1 * row.words[0].size * _POINT_MM
    return even and all(_continues(word, after) for word, after in pairs)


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
) -> tuple[list[Syllable], set[Word]]:
    """The lyrics of a system; ``known`` are the held chords, the fonts and the staves not sung."""
    space = system.space
    held, fonts, unsung = known
    rows = _in_the_lyrics_size(
        [
            _Row(row.staff, kept)
            for row in _sung_rows(system, words, found)
            if (row.staff not in unsung or _is_long(row))
            and (kept := _sung_words(row, found, fonts, space))
        ]
    )
    verse_of: dict[int, int] = {}
    syllables: list[Syllable] = []
    used: set[Word] = set()
    for row in rows:
        verse_of[row.staff] = verse_of.get(row.staff, 0) + 1
        used.update(row.words)
        syllables.extend(_verse(page, found, row, verse_of[row.staff], held, space))
    return syllables, used


def _whole_syllables(
    row: _Row, found: Found, held: Collection[int], space: float
) -> tuple[list[Word], list[Word]]:
    """The syllables of a row, and the hyphens between them.

    Two words said on one note (``'mid the``) are one syllable, set as a whole at its note:
    the second stands at none, and with it the first stands truer. So it is with a hyphen that
    is part of the syllable before it.
    """
    sung: list[Word] = []
    hyphens: list[Word] = []
    for word in sorted(row.words, key=lambda w: w.box.left):
        before = sung[-1] if sung else None
        hyphen = word.text in _HYPHENS
        if before is not None and word.box.left - before.box.right <= 0.5 * word.size * _POINT_MM:
            box = Box.around(
                (x, y)
                for each in (before, word)
                for x, y in ((each.box.left, each.box.top), (each.box.right, each.box.bottom))
            )
            whole = replace(before, text=before.text + " " * (not hyphen) + word.text, box=box)
            off, own, last = (_least_off(found, row.staff, w, held) for w in (whole, before, word))
            apart = (hyphen or last > 0.3 * space) and (own > 0.3 * space or not hyphen)
            if off <= 0.15 * space and apart:
                sung[-1] = whole
                continue
        (hyphens if hyphen else sung).append(word)
    return sung, hyphens


def _least_off(found: Found, staff: int, word: Word, held: Collection[int] = ()) -> float:
    """How far a word is from being set at a chord of a staff as a syllable is."""
    return min(
        (
            _off(chord, word)
            for number, chord in enumerate(found.chords)
            if chord.staff == staff and not chord.small and number not in held
        ),
        default=float("inf"),
    )


def _verse(
    page: Page, found: Found, row: _Row, verse: int, held: Collection[int], space: float
) -> list[Syllable]:
    sung, hyphen_words = _whole_syllables(row, found, held, space)
    low = min(w.box.top for w in row.words) - 0.3 * space
    high = max(w.box.bottom for w in row.words) + 0.3 * space
    hyphens = [(w.box.left, w.box.right) for w in hyphen_words]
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
        extender = any(0 <= left - word.box.right <= 1.5 * space for left, _r in extenders)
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
        result.append(Syllable(chord, verse, word.text, syllabic, extender))
    return result


def _hyphen_between(
    word: Word, following: float | None, hyphens: list[tuple[float, float]], space: float
) -> bool:
    size_mm = word.size * _POINT_MM
    if following is not None and following - word.box.right < 0.12 * size_mm:
        return True
    limit = following if following is not None else word.box.right + 3 * space
    return any(word.box.right - 0.05 <= left and right <= limit + 0.05 for left, right in hyphens)


def _off(chord: Chord, word: Word) -> float:
    """How far a syllable is from where it is set at a chord: centred on it, or flush left.

    A syllable is centred on its note; one held over several notes begins at its first note.
    """
    return min(abs(_middle(chord) - word.box.middle_x), abs(chord.x - word.box.left))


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
