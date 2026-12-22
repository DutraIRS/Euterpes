"""Words: the title, the tempo, the words at notes and the lyrics of a page."""

from __future__ import annotations

import re
import statistics
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.reading import names
from euterpes.core.reading.notes import Chord, Found
from euterpes.core.reading.page import Box, Page, Stroke, Word
from euterpes.core.reading.staves import System, nearest

_POINT_MM = 25.4 / 72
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


def _continues(before: Word, word: Word) -> bool:
    if before.font != word.font or abs(before.size - word.size) > 0.05:
        return False
    overlap = min(before.box.bottom, word.box.bottom) - max(before.box.top, word.box.top)
    if overlap < 0.5 * min(before.box.height, word.box.height):
        return False
    size_mm = word.size * _POINT_MM
    gap = word.box.left - before.box.right
    return -0.2 * size_mm <= gap <= 0.9 * size_mm


def _phrase(words: list[Word]) -> Phrase:
    box = Box(
        min(w.box.left for w in words),
        min(w.box.top for w in words),
        max(w.box.right for w in words),
        max(w.box.bottom for w in words),
    )
    first = words[0]
    return Phrase(" ".join(w.text for w in words), box, first.size, first.bold, first.italic)


def phrases(words: Sequence[Word]) -> list[Phrase]:
    """Words joined into the pieces of text they make."""
    ordered = sorted(words, key=lambda w: (round(w.box.bottom, 0), w.box.left))
    runs: list[list[Word]] = []
    for word in ordered:
        if runs and _continues(runs[-1][-1], word):
            runs[-1].append(word)
        else:
            runs.append([word])
    return [_phrase(run) for run in runs]


def _is_nothing(page: Page, systems: Sequence[System], word: Word) -> bool:
    """A bar number, a page number or a footer: no part of the music's words."""
    first = systems[0]
    box = word.box
    if word.text.isdigit() and not word.italic:
        if box.right <= first.left + 2 * first.space and box.bottom < first.staves[0].top:
            return True
        if box.bottom < 12 or box.top > page.height - 12:
            return True
    last = systems[-1]
    below = box.top > last.staves[-1].bottom + 14 * last.space
    return below or _in_running_head(page, systems, word)


def _in_running_head(page: Page, systems: Sequence[System], word: Word) -> bool:
    """Whether the word is in a page's running head, on the line of its page number.

    The page number is set far over the first system, where a bar number never is.
    """
    first = systems[0]
    space = first.space
    for number in page.words:
        box = number.box
        if (
            number.text.isdigit()
            and box.right <= first.left + 2 * space
            and box.bottom < first.staves[0].top - 4 * space
            and abs(box.middle_y - word.box.middle_y) <= 0.5 * space
        ):
            return True
    return False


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
        if w.box.top > below and w.text.lower().strip(".,:;") in _FOOTER_WORDS
    ]
    return min(tops) - 0.5 if tops else float("inf")


def _tempo_band(system: System) -> tuple[float, float]:
    top = system.staves[0].top
    return top - 9 * system.space, top - 0.5 * system.space


def _tempo_phrases(page: Page, systems: Sequence[System], index: int) -> list[Phrase]:
    """The bold phrases over a system's first staff: tempo words, or a title on the first."""
    system = systems[index]
    low, high = _tempo_band(system)
    bold = [
        w
        for w in page.words
        if w.bold and not _is_nothing(page, systems, w) and _of_system(systems, index, w)
    ]
    found = [
        p
        for p in phrases(bold)
        if low <= p.box.bottom <= high and p.box.left >= system.left - 2 * system.space
    ]
    if index == 0 and found and page.words:
        biggest = max(p.size for p in phrases(page.words))
        found = [p for p in found if p.size < biggest]
    return found


def _of_system(systems: Sequence[System], index: int, word: Word) -> bool:
    place = nearest(systems, word.box.middle_x, word.box.middle_y)
    return place is not None and place[0] == index


def read_header(page: Page, systems: Sequence[System]) -> dict[str, str]:
    """The title, composer and the like printed over the first line of a page."""
    return {key: phrase.text for key, phrase in _header_phrases(page, systems).items()}


def _header_candidates(page: Page, systems: Sequence[System]) -> list[Phrase]:
    """The phrases over the first system that are neither a tempo nor a metronome mark."""
    system = systems[0]
    top = system.staves[0].top
    rows = [p.box.middle_y for p in _tempo_phrases(page, systems, 0)]
    rows += [w.box.middle_y for w in page.words if w.text.lstrip("(").startswith("=")]
    return phrases(
        [
            w
            for w in page.words
            if w.box.bottom < top - 2 * system.space
            and not _is_nothing(page, systems, w)
            and not any(abs(w.box.middle_y - y) <= 1.5 * system.space for y in rows)
        ]
    )


def _header_extras(page: Page, systems: Sequence[System]) -> list[Phrase]:
    """The title block's lines that name no field.

    An opus number set under the composer, the instrument under the title, the rest of a line
    whose other font made it two phrases.

    A line of the title block is flush with the right edge, centred, or shares its row with
    one that is; a tempo stands at the left, over its notes.
    """
    named = _header_phrases(page, systems) if systems else {}
    if "title" not in named:
        return []
    system = systems[0]
    middle = (system.left + system.right) / 2
    claimed = list(named.values())
    candidates = [p for p in _header_candidates(page, systems) if p not in claimed]
    block = claimed + [
        p
        for p in candidates
        if p.box.right >= system.right - 3 or abs(p.box.middle_x - middle) <= 10
    ]
    return [
        p
        for p in candidates
        if any(abs(p.box.middle_y - q.box.middle_y) <= 1.5 * system.space for q in block)
    ]


def _header_block(page: Page, systems: Sequence[System], index: int) -> list[Phrase]:
    """The title block's phrases over a system.

    Only the first system of a page has any, and only the first page of a score has lines that
    name no field.
    """
    if index != 0:
        return []
    block = list(_header_phrases(page, systems).values())
    return block + _header_extras(page, systems) if page.number == 0 else block


def _header_phrases(page: Page, systems: Sequence[System]) -> dict[str, Phrase]:
    if not systems:
        return {}
    system = systems[0]
    candidates = _header_candidates(page, systems)
    if not candidates:
        return {}
    middle = (system.left + system.right) / 2
    found: dict[str, Phrase] = {}
    left = list(candidates)
    biggest = max(left, key=lambda p: p.size)
    title: Phrase | None = None
    if biggest.bold or abs(biggest.box.middle_x - middle) <= 10:
        title = biggest
        found["title"] = title
        left.remove(title)
    if title is not None:
        under = sorted(
            (p for p in left if abs(p.box.middle_x - middle) <= 10 and p.box.top > title.box.top),
            key=lambda p: p.box.top,
        )
        if under:
            found["subtitle"] = under[0]
            left.remove(under[0])
    right = sorted((p for p in left if p.box.right >= system.right - 3), key=lambda p: p.box.top)
    if right:
        found["composer"] = right[0]
        left.remove(right[0])
    _dedication_and_poet(found, left, system, title)
    return found


def _dedication_and_poet(
    found: dict[str, Phrase], left: list[Phrase], system: System, title: Phrase | None
) -> None:
    ordered = sorted(left, key=lambda p: p.box.top)
    above = [p for p in ordered if title is not None and p.box.bottom <= title.box.top]
    flush = [p for p in ordered if p.box.left <= system.left + 3]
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


def read_words(
    page: Page, systems: Sequence[System], index: int, found: Found, taken: Collection[Word]
) -> SystemWords:
    """The words of one system; ``taken`` are words already read as something else."""
    system = systems[index]
    space = system.space
    header = _header_block(page, systems, index)
    footer = _footer_top(page, systems)
    mine = [
        w
        for w in page.words
        if w not in taken
        and w.box.top < footer
        and not _is_nothing(page, systems, w)
        and _of_system(systems, index, w)
        and not any(_within(w.box, p.box) for p in header)
    ]
    tempos, mark_words, metronome = _tempos(page, systems, index, found, mine)
    rest = [w for w in mine if w not in mark_words]
    bold_used = {w for p in _tempo_phrases(page, systems, index) for w in rest if _inside(w, p)}
    rest = [w for w in rest if w not in bold_used]
    syllables, lyric_words = _lyrics(page, system, found, rest)
    plain = [w for w in rest if w not in lyric_words]
    at_notes = _at_notes(system, found, plain, space)
    return SystemWords(tuple(tempos), tuple(at_notes), tuple(syllables), frozenset(metronome))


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
) -> tuple[list[TempoMark], set[Word], set[int]]:
    system = systems[index]
    space = system.space
    top = system.staves[0].top
    low, high = _tempo_band(system)
    phrases_found = _tempo_phrases(page, systems, index)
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
        chord = _metronome_chord(found, word, top, space)
        beat = _metronome_beat(page, word, top, space)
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


def _metronome_chord(found: Found, word: Word, top: float, space: float) -> int | None:
    best: tuple[float, int] | None = None
    for number, chord in enumerate(found.chords):
        if chord.rest is not None:
            continue
        above = all(head.glyph.y < top - 1.5 * space for head in chord.heads)
        if not (chord.small or above):
            continue
        gap = word.box.left - chord.x
        if 0 <= gap <= 4 * space and (best is None or gap < best[0]):
            best = (gap, number)
    return None if best is None else best[1]


def _metronome_beat(page: Page, word: Word, top: float, space: float) -> Fraction:
    """The note of a metronome mark, from the signs left of its ``=``; a quarter when none."""
    heads = [
        g
        for g in page.glyphs
        if names.head(g.name) is not None
        and 0 <= word.box.left - g.box.left <= 5 * space
        and abs(g.box.middle_y - word.box.middle_y) <= 3 * space
    ]
    if not heads:
        return Fraction(1, 4)
    head = max(heads, key=lambda g: g.box.left)
    value = names.head(head.name) or 0
    if value == 2:
        for glyph in page.glyphs:
            flag = names.flag(glyph.name)
            near = (
                abs(glyph.box.left - head.box.right) <= space and abs(glyph.y - head.y) <= 5 * space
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


def _at_notes(
    system: System, found: Found, words: list[Word], space: float
) -> list[tuple[int, str, bool, str]]:
    result: list[tuple[int, str, bool, str]] = []
    for phrase in phrases(words):
        if phrase.box.left < system.left - space:
            continue
        place = _staff_of(system, phrase)
        if place is None:
            continue
        staff = system.staves[place]
        gap = min(abs(phrase.box.top - staff.bottom), abs(phrase.box.bottom - staff.top))
        inside = staff.top <= phrase.box.middle_y <= staff.bottom
        if not inside and gap > 9 * space:
            continue
        below = phrase.box.middle_y > staff.lines[2]
        chord = _nearest_chord(found, place, phrase.box.left, 6 * space)
        if chord is None:
            chord = _nearest_chord(found, None, phrase.box.left, 6 * space)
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


def _nearest_chord(found: Found, staff: int | None, x: float, reach: float) -> int | None:
    best: tuple[float, int] | None = None
    for number, chord in enumerate(found.chords):
        if chord.small or (staff is not None and chord.staff != staff):
            continue
        distance = abs(_middle(chord) - x)
        if distance <= reach and (best is None or distance < best[0]):
            best = (distance, number)
    return None if best is None else best[1]


def _rows(system: System, found: Found, words: list[Word]) -> list[_Row]:
    space = system.space
    rows: list[_Row] = []
    for number, staff in enumerate(system.staves):
        if number + 1 < len(system.staves):
            nxt = system.staves[number + 1].top
        else:
            nxt = staff.bottom + 14 * space
        under = sorted(
            (
                w
                for w in words
                if not w.bold
                and w.box.top > staff.bottom + space
                and (w.box.bottom < nxt if number + 1 < len(system.staves) else w.box.top < nxt)
            ),
            key=lambda w: w.box.bottom,
        )
        current: list[Word] = []
        for word in under:
            if current and word.box.bottom - current[-1].box.bottom > 0.6 * space:
                rows.append(_Row(number, current))
                current = []
            current.append(word)
        if current:
            rows.append(_Row(number, current))
    rows = [row for row in rows if _is_lyrics(row, found, space)]
    return _in_the_lyrics_size(rows)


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
    if len(row.words) < 3:
        return False
    chords = [c for c in found.chords if c.staff == row.staff and not c.small]
    under = sum(
        1
        for word in row.words
        if any(c.x - space <= word.box.middle_x <= c.x + _width(c) + space for c in chords)
    )
    return 2 * under >= len(row.words)


def _level(stroke: Stroke) -> tuple[float, float, float] | None:
    box = stroke.box
    if box.width > box.height:
        return box.left, box.right, box.middle_y
    return None


def _lyrics(
    page: Page, system: System, found: Found, words: list[Word]
) -> tuple[list[Syllable], set[Word]]:
    space = system.space
    rows = _rows(system, found, words)
    verse_of: dict[int, int] = {}
    syllables: list[Syllable] = []
    used: set[Word] = set()
    for row in rows:
        verse_of[row.staff] = verse_of.get(row.staff, 0) + 1
        used.update(row.words)
        syllables.extend(_verse(page, found, row, verse_of[row.staff], space))
    return syllables, used


def _verse(page: Page, found: Found, row: _Row, verse: int, space: float) -> list[Syllable]:
    hyphen_words = [w for w in row.words if w.text in _HYPHENS]
    sung = sorted((w for w in row.words if w.text not in _HYPHENS), key=lambda w: w.box.left)
    low = min(w.box.top for w in row.words) - 0.3 * space
    high = max(w.box.bottom for w in row.words) + 0.3 * space
    hyphens = [(w.box.left, w.box.right) for w in hyphen_words]
    extenders: list[tuple[float, float]] = []
    for stroke in page.strokes:
        level = _level(stroke)
        if level is None or not (low <= stroke.box.top and stroke.box.bottom <= high):
            continue
        left, right, _y = level
        if right - left <= 1.5 * space:
            hyphens.append((left, right))
        else:
            extenders.append((left, right))
    claimed: dict[int, tuple[float, Word]] = {}
    for word in sung:
        chord = _chord_for(found, row.staff, word, 3 * space)
        if chord is None:
            continue
        distance = abs(_middle(found.chords[chord]) - word.box.middle_x)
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


def _chord_for(found: Found, staff: int, word: Word, reach: float) -> int | None:
    return _nearest_chord(found, staff, word.box.middle_x, reach)
