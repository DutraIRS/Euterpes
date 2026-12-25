"""The head and the foot of a page: its titles, who made the music, and what is no music at all.

LilyPond sets a title block in rows, and other programs much the same: the dedication, the title
and its subtitles in the middle; then who wrote the words at the left, the instrument in the
middle and the composer at the right; under them the metre and the arranger; and right over the
music the name of the piece and its catalogue number. Each line is known by its row and its side.
"""

from __future__ import annotations

import re
import statistics
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from math import inf

from euterpes.core.engraving.letters import tail_of
from euterpes.core.importers import partwise
from euterpes.core.jumps import is_jump
from euterpes.core.reading import names
from euterpes.core.reading.chord_names import chord_names, drawn_parts
from euterpes.core.reading.page import Box, Page, Word, once_a_page
from euterpes.core.reading.phrases import (
    POINT_MM,
    TEXT_LINES,
    Phrase,
    alone,
    goes_on,
    is_bar,
    lines_of,
    phrases,
    within,
)
from euterpes.core.reading.staves import System, music_edges

_WORDS = 2.2
"""How large the words of music are as a rule, in staff spaces: 11 points by staves of 20."""
_PLAIN = 1.2
"""How much larger than these the words of a text are, at the most."""
_FULL = 0.75
"""How much of the music's width the lines of a text fill."""
_SAID_UNDER = 0.4
"""How near a line of words is to the staff over it, against what is under it, when it is said
under that staff."""
_ON_THE_MIDDLE = 0.3
"""How near the middle of the page, in millimetres, that of a line is which is centred on it."""
_OVER = 0.25
"""How near the middle of a clef the middle of a mark over it is, in staff spaces."""


@once_a_page
def said(page: Page, systems: Sequence[System]) -> tuple[Word, ...]:
    """The words of a page's music and its titles: all but bar and page numbers and the footer."""
    return tuple(word for word in page.words if not _is_nothing(page, systems, word))


@once_a_page
def named_chords(page: Page, systems: Sequence[System]) -> tuple[tuple[str, list[Word]], ...]:
    """The names of the chords of a page, each with the words it is set in."""
    space = systems[0].space
    return tuple(chord_names([*said(page, systems), *drawn_parts(page, space)], space))


def _is_nothing(page: Page, systems: Sequence[System], word: Word) -> bool:
    """A bar number, a page number or a footer: no part of the music's words.

    The number of a bar that began on the line before stands in brackets.
    """
    box = word.box
    if word.text.strip("()").isdigit() and alone(page, word):
        if any(
            box.left <= system.left + system.space  # over the clef, where no note is
            and 0 < _top(system) - box.bottom < 8 * system.space
            for system in systems
        ):
            return True
        if (
            word.text.isdigit()
            and not word.italic
            and (
                (box.right <= systems[0].left and box.bottom < systems[0].staves[0].top)
                or box.bottom < 12
                or box.top > page.height - 12
            )
        ):
            return True
    last = systems[-1]
    below = box.top > last.staves[-1].bottom + 14 * last.space
    return below or _in_running_head(page, systems, word)


def _in_running_head(page: Page, systems: Sequence[System], word: Word) -> bool:
    """Whether the word is in a page's running head, on the line of its page number.

    On a page after the first the name of a part stands under it, flush with the staves' left
    edge and high over them: what is said at a note begins after the clef.
    """
    space, over = systems[0].space, _top(systems[0])
    if page.number > 0 and word.box.bottom < over - 4 * space:
        line = next((p for p in lines_of(page) if within(word.box, p.box)), None)
        if line is not None and _is_flush_left(systems, line):
            return True
    heights = _page_number_heights(page, systems)
    return any(abs(height - word.box.middle_y) <= space for height in heights)


@once_a_page
def _page_number_heights(page: Page, systems: Sequence[System]) -> tuple[float, ...]:
    """How high the numbers of a page stand that are over all else on it."""
    return tuple(
        number.box.middle_y
        for number in page.words
        if _is_page_number(systems, number)
        and alone(page, number)
        and not any(over.box.bottom < number.box.top for over in page.words)  # else: a year
    )


def _is_page_number(systems: Sequence[System], word: Word) -> bool:
    """A figure over the first system that begins or ends flush with the staves of the page.

    A bar number stands lower, just over its staff, and ends where the staff begins; a figure
    out in the margin is a page number only when it stands high.
    """
    if word.italic or not word.text.isdigit():
        return False
    first, box = systems[0], word.box
    left = min(system.left for system in systems)
    right = max(system.right for system in systems)
    flush = abs(box.left - left) <= 1 or abs(box.right - right) <= 1
    outside = box.left <= left or box.right >= right
    raised = (_top(first) - box.bottom) / first.space
    high = raised > (2.5 if flush else 4)
    return (flush or outside) and high


_FOOTER_WORDS = frozenset(
    {"mutopia", "mutopiaproject", "lilypond", "creative", "commons", "domain", "copyright"}
    | {"typeset", "license", "licence", "©"}
)
"""What a sheet's footer says: where it is printed, who typeset it and under which licence."""


@once_a_page
def footer_top(page: Page, systems: Sequence[System]) -> float:
    """Where the footer of a page begins; infinity when it has none.

    It begins at the first line under the last system that credits the typesetter, gives the
    licence or an address of the web, or has the page's number at an edge of the music, and takes
    every line below it.
    """
    last = systems[-1]
    below = last.staves[-1].bottom
    left, right = music_edges(systems)
    tops = [
        w.box.top
        for w in page.words
        if w.box.middle_y > below
        and (
            w.text.lower().strip(".,:;") in _FOOTER_WORDS
            or w.text.lower().startswith(("www.", "http:", "https:"))
            or (
                w.text.isdigit()
                and w.box.top > below + 4 * last.space
                and min(abs(w.box.left - left), abs(w.box.right - right)) <= 1
                and alone(page, w)
            )
        )
    ]
    return min(tops) - 0.5 if tops else float("inf")


def _top(system: System) -> float:
    """The height over which a line of music has only print: a drum's staff is half as high."""
    first = system.staves[0]
    return first.lines[1] if first.rhythm else first.top


def tempo_band(system: System) -> tuple[float, float]:
    """The heights over a line of music between which its tempo stands."""
    top = _top(system)
    return top - 9 * system.space, top - 0.5 * system.space


@once_a_page
def title_block(page: Page, systems: Sequence[System]) -> tuple[Phrase, ...]:
    """The lines of text printed over the music of a page: its title, composer and the like.

    A sheet stacks them over the first system, so they are the lines in the middle of the sheet,
    those flush with its right edge, and whatever stands no lower than those. So is one flush
    with its left edge (a poet, a metre): what is said at a note begins after the clef. A line
    that goes on from one of them, close under it and in its column, is of the block too, and one
    too high over the staff to be a tempo. A metronome mark, and all under it, is the music's, and
    so are the names of chords. A page with no title has none.
    """
    if not systems:
        return ()
    system = systems[0]
    top, space = _top(system), system.space
    chords = {word for _name, words in named_chords(page, systems) for word in words}
    over = [w for w in said(page, systems) if w.box.bottom < top - 2 * space and w not in chords]
    tempo = min((w.box.top for w in over if _METRONOME.match(w.text)), default=top)
    lines = phrases([w for w in over if w.box.bottom < tempo])
    title = _title(page, systems, lines)
    if title is None:
        return ()
    middles = _middles(page, systems)
    right = max(each.right for each in systems)
    found = [title]
    for line in lines:
        if line.italic and line.text.isdigit():
            continue  # a tuplet's
        high = line.box.bottom < top - 4 * space
        reach = 3.0 if high else 1.5
        centred = any(abs(line.box.middle_x - middle) <= reach for middle in middles)
        flush = line.box.right >= right - 1.5 or _begins_at(page, system, line)
        if centred or (flush and (high or not line.italic)):
            found.append(line)
    low = max(max(line.box.bottom for line in found) + 0.5, tempo_band(system)[0])
    found += [line for line in lines if line.box.bottom <= low]
    for line in lines:  # from the top
        if any(goes_on(before, line) for before in found):
            found.append(line)
    return tuple(line for line in lines if line in found)


def headings(
    page: Page, systems: Sequence[System], index: int, sung: Collection[Word] = ()
) -> tuple[Phrase, ...]:
    """The heading of a piece that begins at a line of a page, after others: its lines.

    ``sung`` are the words under the notes of the line before.
    A line in the middle, or flush with the music's right edge, is of the heading, and one that
    begins no further on than its staves: what is said at a note, and the tempo, begin after the
    clef. So are the lines beside these, and those close over them. What stands much nearer to
    the line of music before than to what follows it is said under that music. The lines of a
    text are given as one.
    """
    if index == 0:
        return tuple(whole_lines(title_block(page, systems)))
    system, before = systems[index], systems[index - 1].staves[-1]
    top, space = _top(system), system.space
    chords = {word for _name, words in named_chords(page, systems) for word in words}
    over = [
        word
        for word in said(page, systems)
        if before.bottom + space < word.box.top
        and word.box.bottom < top - space
        and word not in chords
        and word not in sung
    ]
    lines = whole_lines(phrases(over))
    middles = _middles(page, systems)
    right = music_edges(systems)[1]
    found = [
        line
        for line in lines
        if _begins_at(page, system, line)
        or abs(line.box.right - right) <= 1.5
        or any(abs(line.box.middle_x - middle) <= 1.5 for middle in middles)
    ]
    for line in sorted(found, key=lambda line: -line.box.bottom):
        under = min([top, *(o.box.top for o in found if o.box.top > line.box.bottom)])
        if line.box.top - before.bottom < _SAID_UNDER * (under - line.box.bottom):
            found = [other for other in found if other.box.bottom > line.box.bottom + 0.5]
            break
    for line in lines:  # from the top
        if any(_is_under(above, line) and _face(above) == _face(line) for above in found):
            found.append(line)
    low = max((line.box.bottom for line in found), default=0.0)
    for line in reversed(lines):  # what stands apart over them is said under the music before
        if line.box.bottom <= low + 0.5 and any(_is_close(line, other) for other in found):
            found.append(line)
    said_over = [line for line in lines if line in found]
    texts = _texts(said_over, systems)
    whole = {text[0]: as_one(text) for text in texts}
    later = {line for text in texts for line in text[1:]}
    return tuple(whole.get(line, line) for line in said_over if line not in later)


def _is_close(line: Phrase, other: Phrase) -> bool:
    """Whether a line of words is beside another, or no farther from it than the next line is."""
    apart = max(line.box.top, other.box.top) - min(line.box.bottom, other.box.bottom)
    return apart <= max(line.size, other.size) * POINT_MM


def as_one(text: Sequence[Phrase]) -> Phrase:
    """The lines of a text as one phrase, a line break between them."""
    first, box = text[0], Box.of(line.box for line in text)
    return Phrase("\n".join(line.text for line in text), box, first.size, first.bold, first.italic)


def texts_under(
    page: Page, systems: Sequence[System], sung: Collection[Word]
) -> list[list[Phrase]]:
    """The texts under the last music of a page, each its lines: more verses of a song, a remark.

    One has three lines at the least, or two where there are more such, or fills the music's
    width. What stands under the first of them is one too, however short: the last verse, who
    wrote them. So is a heading over it that begins where the music does, left of all notes, and
    without such a text a line of some words that begins there, or one that stands alone on the
    very middle of the page: a remark, what an example shows. ``sung`` are the words under the
    notes, which stand in lines as a text's do.
    """
    end, footer = systems[-1].staves[-1].bottom, footer_top(page, systems)
    words = [w for w in page.words if end < w.box.top and w.box.bottom < footer and w not in sung]
    lines = whole_lines(phrases(words))
    columns = [text for text in _in_columns(lines) if len(text) > 1]
    texts = [text for text in columns if len(text) >= TEXT_LINES or len(columns) > 1]
    texts += _texts(lines, systems)
    texts += [[line] for line in lines if _stands_apart(page, systems, line, [*lines, *sung])]
    top = min((line.box.top for text in texts for line in text), default=inf)
    if texts:
        top = min([top, *(line.box.top for line in lines if _is_flush_left(systems, line))])
    return _column_by_column(_in_columns([line for line in lines if line.box.top >= top]))


def _stands_apart(
    page: Page, systems: Sequence[System], line: Phrase, others: Iterable[Phrase | Word]
) -> bool:
    """Whether a line under the last music is said at none of its notes, by where it begins.

    It has a level of its own, which the number of a verse or the word *Refrain* has not.
    """
    if " " not in line.text or is_jump(line.text):
        return False
    middles = _middles(page, systems)
    centred = any(abs(line.box.middle_x - middle) <= _ON_THE_MIDDLE for middle in middles)
    if not centred and not _is_flush_left(systems[-1:], line):
        return False
    return not any(other is not line and level(other, line) for other in others)


def _column_by_column(texts: Iterable[list[Phrase]]) -> list[list[Phrase]]:
    """Texts in the order they are read: down each column, and on under those side by side."""
    read: list[list[Phrase]] = []
    columns: list[list[list[Phrase]]] = []

    def width(text: Iterable[Phrase]) -> Box:
        return Box.of(line.box for line in text)

    def end_columns() -> None:
        columns.sort(key=lambda column: width(column[0]).left)
        read.extend(text for column in columns for text in column)
        columns.clear()

    for text in texts:
        box = width(text)
        over = [
            column
            for column in columns
            if any(width(t).left < box.right and box.left < width(t).right for t in column)
        ]
        beside = any(width(column[-1]).bottom > box.top for column in columns)
        if len(over) > 1 or not (over or beside):
            end_columns()
        if len(over) == 1:
            over[0].append(text)
        else:
            columns.append([text])
    end_columns()
    return read


def side_of(page: Page, systems: Sequence[System], line: Phrase) -> str:
    """Where a line of a heading stands: at the ``left``, the ``center`` or the ``right``."""
    if any(abs(line.box.middle_x - middle) <= 3.0 for middle in _middles(page, systems)):
        return "center"
    return "right" if line.box.right >= music_edges(systems)[1] - 1.5 else "left"


def title_size(page: Page, systems: Sequence[System]) -> float:
    """The size of the title over the first line of a page, in points; 0 when it has none."""
    lines = title_block(page, systems)
    title = _title(page, systems, lines) if lines else None
    return title.size if title is not None else 0.0


def _is_flush_left(systems: Sequence[System], line: Phrase) -> bool:
    """Whether a line of text begins where the first system does, or left of it."""
    return line.box.left <= systems[0].left + 0.7


def _begins_at(page: Page, system: System, line: Phrase) -> bool:
    """Whether a line over a system is flush with its left edge, and no mark over its start.

    A mark (a rehearsal mark, the name of a variation) is centred on the clef it stands over,
    and so begins left of the staves when it is long.
    """
    staff = system.staves[0]
    clefs = [
        glyph.box
        for glyph in page.glyphs
        if names.clef(glyph.name) and staff.top - system.space < glyph.box.middle_y < staff.bottom
    ]
    first = min(clefs, key=lambda box: box.left, default=None)
    marks = first is not None and abs(line.box.middle_x - first.middle_x) <= _OVER * system.space
    return _is_flush_left([system], line) and not marks


def _middles(page: Page, systems: Sequence[System]) -> tuple[float, ...]:
    """Where the middle of the sheet may be: of its lines of music, or of the paper."""
    return sum(music_edges(systems)) / 2, page.width / 2


def _title(page: Page, systems: Sequence[System], lines: Sequence[Phrase]) -> Phrase | None:
    """The largest line of text over the music, in the middle of the sheet or bold.

    Out of the middle it must stand high: a tempo is bold too, right over its staff. On a page
    after the first, where a remark may stand in the middle, it is as bold and as high there too,
    or clearly larger than the other words, or than words by such staves are when there are none.
    Bold words that begin right at a note or a metre are a tempo, however high they stand.
    """
    named = [p for p in lines if any(map(str.isalpha, p.text))]
    if not named:
        return None
    biggest = max(named, key=lambda p: p.size)
    centred = any(abs(biggest.box.middle_x - m) <= 10 for m in _middles(page, systems))
    first, space = systems[0].staves[0], systems[0].space
    others = [line for line in lines_of(page) if line.size != biggest.size]

    def larger(than: Sequence[Phrase]) -> bool:
        sizes = [line.size for line in than] or [_WORDS * space / POINT_MM]
        return biggest.size > 1.2 * statistics.median(sizes)

    worded = [line for line in others if any(map(str.isalpha, line.text))]
    if centred and (page.number == 0 or larger(worded)):
        return biggest
    alone = sum(p.size == biggest.size for p in lines) == 1
    high = biggest.box.bottom < first.top - 4 * space
    at_a_note = any(
        abs(glyph.box.left - biggest.box.left) <= 0.3 * space
        and first.distance(glyph.y) <= (6 * space if names.head(glyph.name) is not None else 0)
        for glyph in page.glyphs
        if any(what(glyph.name) is not None for what in (names.head, names.digit, names.time_sign))
    )
    stands_out = biggest.bold and high and not at_a_note and larger(others)
    return biggest if stands_out and (centred or alone) else None


@dataclass(frozen=True, slots=True)
class Titles:
    """What the head of a first page says.

    Attributes:
        fields: The header's fields, by LilyPond's names for them.
        texts: The texts between the titles and the music, from the top.
        head: What stands over the title at an edge of the page: its running head.
        top: Where the title begins; None without one.
        lines: The lines of each field as they are printed, from the top, by the field's name.
    """

    fields: dict[str, str]
    texts: tuple[partwise.Text, ...] = ()
    head: tuple[Phrase, ...] = ()
    top: float | None = None
    lines: Mapping[str, tuple[Phrase, ...]] = field(default_factory=dict)


_DATES = re.compile(r"[\s(\[*†c.?]*\d{4}\b[\d\s()\[\]?*†c.,/\u2010-\u2014-]*")
"""When somebody lived, on a line of its own: ``(1797-1828)``."""
_CATALOGUE = re.compile(
    r"\b(?:[Oo]p(?:us)?|[A-Z][A-Za-z]{0,3}|[A-Z]{2,5})(?![A-Za-z])\.?\s*(?!(?:1[5-9]|20)\d\d\b)(?:\d|deest)"
)
"""A catalogue number: a short name and a number that is no year. ``Op. 39``, ``BWV 603``."""
_METRE = re.compile(r"\d+(?:[. ]+\d+)+")
"""The metre of a hymn, how many syllables its lines have: ``8.7. 8.7. 8 8.7.``"""
_METRONOME = re.compile(r"\(?=\s*(?:\d|$)")
_ON_THE_LINE = 0.05
"""How far apart the feet of the letters of one line of text are at most, in times its size."""
_NEAR = 0.9
"""The widest gap between two pieces of one line of text, in times their size."""
_TOUCHING = 0.12
"""The gap between two letters of one word in two fonts, at the most, in times their size."""
_SMALL = 0.63
"""LilyPond sets a subtitle at 0.71 times the title's size, and one under it at 0.56: smaller than
the names beside them."""


def read_titles(page: Page, systems: Sequence[System]) -> Titles:
    """The titles over the first line of a page, who made the music, and the texts there."""
    lines = whole_lines(title_block(page, systems))
    title = _title(page, systems, lines) if lines else None
    if title is None:
        return Titles({})
    rest = [line for line in lines if line is not title]
    texts = [
        text
        for text in _texts(rest, systems)
        if len(text) >= TEXT_LINES or text[0].box.top > title.box.top  # else: a long dedication
    ]
    rest = [line for line in rest if not any(line in text for text in texts)]
    middles = (title.box.middle_x, *_middles(page, systems))
    centred = [p for p in rest if any(abs(p.box.middle_x - middle) <= 3 for middle in middles)]
    right = _at_the_right([p for p in rest if p not in centred], systems)
    over = [p for p in rest if p.box.bottom <= title.box.top]
    makers = _makers([p for p in right if p not in over])
    left = [p for p in rest if not any(p in side for side in (centred, right, over))]
    makers |= _at_the_left(left, makers)
    texts += _over_the_piece(makers)
    middle = [p for p in centred if p not in over]
    row = [makers[name][0] for name in ("composer", "poet") if name in makers]
    instrument = [p for p in middle if any(p.box.bottom >= each.box.top for each in row)]
    under = [p for p in middle if p not in instrument]
    fields = {"dedication": [p for p in over if p in centred], "title": [title]}
    names_under = ["subtitle", "subsubtitle"]
    beside = [p.size for p in (*right, *left)] or [_SMALL * title.size]
    if len(under) == 1 and under[0].size <= min(beside):
        names_under.reverse()
    fields |= {name: [line] for name, line in zip(names_under, under, strict=False)}
    texts += [[line] for line in under[2:]]
    fields |= {"instrument": instrument, **makers}
    return Titles(
        {name: " ".join(p.text for p in found) for name, found in fields.items() if found},
        tuple(
            partwise.Text(
                tuple(line.text for line in text), text[0].bold, text[0].italic, _is_centred(text)
            )
            for text in sorted(texts, key=lambda text: text[0].box.top)
        ),
        tuple(p for p in over if p not in centred),
        title.box.top,
        {name: tuple(found) for name, found in fields.items() if found},
    )


def _over_the_piece(makers: dict[str, list[Phrase]]) -> list[list[Phrase]]:
    """The rows at the left that stand clear over the name of the piece, taken from it as texts.

    A worksheet has a row for the name of the pupil and the date there.
    """
    named = makers.get("piece", [])
    if not named:
        return []
    lowest = max(named, key=lambda line: line.box.bottom)
    makers["piece"] = [line for line in named if _is_close(line, lowest)]
    rows: list[list[Phrase]] = []
    for line in sorted(named, key=lambda line: (line.box.bottom, line.box.left)):
        if line in makers["piece"]:
            continue
        if rows and level(rows[-1][0], line):
            rows[-1].append(line)
        else:
            rows.append([line])
    return [[replace(as_one(row), text=" ".join(line.text for line in row))] for row in rows]


def whole_lines(found: Sequence[Phrase], apart: float = _NEAR) -> list[Phrase]:
    """The phrases of one line that go on from one another in another font, each line as one.

    ``apart`` is the widest gap between two of them, in times their size. Those of another size
    or weight stand nearer, and a bar drawn between two pieces of text belongs to neither.
    """
    lines: list[Phrase] = []
    for phrase in sorted(found, key=lambda p: p.box.left):
        before = next((line for line in lines if _is_beside(line, phrase, apart)), None)
        if before is None:
            lines.append(phrase)
            continue
        gap = phrase.box.left - before.box.right
        between = " " if gap > _TOUCHING * phrase.size * POINT_MM else ""
        lines[lines.index(before)] = Phrase(
            before.text + between + phrase.text,
            Box.of((before.box, phrase.box)),
            max(before.size, phrase.size),
            before.bold and phrase.bold,
            before.italic and phrase.italic,
            phrase.foot if before.foot is None else before.foot,
        )
    return sorted(lines, key=lambda line: (round(line.box.bottom, 0), line.box.left))


def _is_beside(before: Phrase, phrase: Phrase, apart: float) -> bool:
    if is_bar(before.text) or is_bar(phrase.text):
        return False
    if before.bold != phrase.bold or abs(before.size - phrase.size) > 0.05 * phrase.size:
        apart = min(apart, _NEAR)
    size = max(before.size, phrase.size) * POINT_MM
    gap = phrase.box.left - before.box.right
    if not -_TOUCHING * size <= gap <= apart * size or not level(before, phrase):
        return False
    if before.foot is None or phrase.foot is None:
        return True
    return abs(before.foot - phrase.foot) <= _ON_THE_LINE * size


def level(one: Phrase | Word, other: Phrase | Word) -> bool:
    """Whether two pieces of text stand on one line."""
    shared = min(one.box.bottom, other.box.bottom) - max(one.box.top, other.box.top)
    return shared >= 0.5 * min(one.box.height, other.box.height)


def _texts(lines: Sequence[Phrase], systems: Sequence[System]) -> list[list[Phrase]]:
    """The texts among the lines over the music: three lines or more of one face in a column.

    Names and dates stand in a column too, but no text is as narrow as a third of the music. One
    of a line or two fills the music's width, in plain words, as no title or name does.
    """
    left, right = music_edges(systems)
    plain = _PLAIN * _WORDS * systems[0].space / POINT_MM

    def is_text(text: list[Phrase]) -> bool:
        share = max(line.box.width for line in text) / (right - left)
        words = not text[0].bold and text[0].size <= plain
        return share > (1 / 3 if len(text) >= TEXT_LINES else _FULL if words else 1)

    return [text for text in _in_columns(lines) if is_text(text)]


def _in_columns(lines: Iterable[Phrase]) -> list[list[Phrase]]:
    """Lines of text, from the top, put with those of their face that they stand close under.

    The lines of one text are as far from one another all the way down.
    """
    texts: list[list[Phrase]] = []
    for line in lines:
        text = next((t for t in texts if _goes_on_with(t, line)), None)
        if text is None:
            texts.append([line])
        else:
            text.append(line)
    return texts


def _goes_on_with(text: Sequence[Phrase], line: Phrase) -> bool:
    if not _is_under(text[-1], line) or _face(text[-1]) != _face(line):
        return False
    if len(text) == 1:
        return True
    first, second, last, here = (stands_on(each) for each in (*text[:2], text[-1], line))
    return abs((here - last) - (second - first)) <= 0.1 * (second - first)


def stands_on(line: Phrase) -> float:
    """How far under the top of the page the line stands that the letters of a text are on."""
    return line.box.bottom - tail_of(line.text, line.size * POINT_MM)


def set_along(spans: Collection[tuple[float, float]]) -> str:
    """How lines that stand from here to there are set: along their left ends, middles or rights."""
    ends = {
        "left": [left for left, _right in spans],
        "center": [(left + right) / 2 for left, right in spans],
        "right": [right for _left, right in spans],
    }
    return min(ends, key=lambda side: max(ends[side]) - min(ends[side]))


def _face(line: Phrase) -> tuple[float, bool, bool]:
    return line.size, line.bold, line.italic


def _is_under(before: Phrase, line: Phrase) -> bool:
    """Whether a line is the next of a text, which may set the first line of a paragraph in."""
    shared = min(before.box.right, line.box.right) - max(before.box.left, line.box.left)
    close = 0 <= line.box.top - before.box.bottom <= 1.3 * line.size * POINT_MM
    return close and shared >= 0.8 * min(before.box.width, line.box.width)


def _is_centred(text: Sequence[Phrase]) -> bool:
    """Whether the lines of a text are set around one middle; a line alone is."""
    lefts, middles = ([getattr(p.box, side) for p in text] for side in ("left", "middle_x"))
    return max(middles) - min(middles) <= 1 and (len(text) == 1 or max(lefts) - min(lefts) > 1)


def _at_the_right(lines: Sequence[Phrase], systems: Sequence[System]) -> list[Phrase]:
    """The lines that end at the right edge of the music, and those of their columns."""
    found = [p for p in lines if p.box.right >= systems[0].right - 3]
    while more := [
        p
        for p in lines
        if p not in found and any(goes_on(p, each) or goes_on(each, p) for each in found)
    ]:
        found += more
    return [p for p in lines if p in found]


def _makers(right: Iterable[Phrase]) -> dict[str, list[Phrase]]:
    """The composer, the arranger and the catalogue number at the right, from the top."""
    found: dict[str, list[Phrase]] = {}
    last = ""
    for line in right:
        number = _CATALOGUE.search(re.sub(r"\(.*?\)", "", line.text))
        if last and _DATES.fullmatch(line.text):
            name = last
        elif number is not None and (last or not number.start()):
            name = "opus"
        else:
            name = "arranger" if "composer" in found else "composer"
        found.setdefault(name, []).append(line)
        last = name
    return found


def _at_the_left(
    left: Iterable[Phrase], makers: dict[str, list[Phrase]]
) -> dict[str, list[Phrase]]:
    """Who wrote the words, the metre and the name of the piece at the left, from the top.

    The poet stands level with the composer, the metre under the poet or level with the
    arranger, and the piece right over the music, level with the catalogue number.
    """
    composer, arranger = makers.get("composer"), makers.get("arranger")
    found: dict[str, list[Phrase]] = {}
    last: Phrase | None = None
    for line in left:
        name = "piece"
        if last is not None and _DATES.fullmatch(line.text):
            name = next(each for each, said in found.items() if last in said)
        elif composer and level(line, composer[0]):
            name = "instrument" if "poet" in found else "poet"
        elif (
            _METRE.match(line.text)
            or (arranger and level(line, arranger[0]))
            or (last is not None and last in found.get("poet", ()) and goes_on(last, line))
        ):
            name = "meter"
        found.setdefault(name, []).append(line)
        last = line
    return found
