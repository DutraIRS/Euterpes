"""The head and the foot of a page: its titles, who made the music, and what is no music at all.

LilyPond sets a title block in rows, and other programs much the same: the dedication, the title
and its subtitles in the middle; then who wrote the words at the left, the instrument in the
middle and the composer at the right; under them the metre and the arranger; and right over the
music the name of the piece and its catalogue number. Each line is known by its row and its side.
"""

from __future__ import annotations

import re
import statistics
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field

from euterpes.core.importers import partwise
from euterpes.core.reading import names
from euterpes.core.reading.page import Box, Page, Word, once_a_page
from euterpes.core.reading.phrases import (
    POINT_MM,
    TEXT_LINES,
    Phrase,
    alone,
    goes_on,
    lines_of,
    phrases,
    within,
)
from euterpes.core.reading.staves import System, music_edges


@once_a_page
def said(page: Page, systems: Sequence[System]) -> tuple[Word, ...]:
    """The words of a page's music and its titles: all but bar and page numbers and the footer."""
    return tuple(word for word in page.words if not _is_nothing(page, systems, word))


def _is_nothing(page: Page, systems: Sequence[System], word: Word) -> bool:
    """A bar number, a page number or a footer: no part of the music's words."""
    box = word.box
    if word.text.isdigit() and alone(page, word):
        if any(
            box.left <= system.left + system.space  # over the clef, where no note is
            and 0 < system.staves[0].top - box.bottom < 8 * system.space
            for system in systems
        ):
            return True
        if not word.italic and (
            (box.right <= systems[0].left and box.bottom < systems[0].staves[0].top)
            or box.bottom < 12
            or box.top > page.height - 12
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
    space, over = systems[0].space, systems[0].staves[0].top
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
    raised = (first.staves[0].top - box.bottom) / first.space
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
    licence or has the page's number at an edge of the music, and takes every line below it.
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
            or (
                w.text.isdigit()
                and w.box.top > below + 4 * last.space
                and min(abs(w.box.left - left), abs(w.box.right - right)) <= 1
                and alone(page, w)
            )
        )
    ]
    return min(tops) - 0.5 if tops else float("inf")


def tempo_band(system: System) -> tuple[float, float]:
    """The heights over a line of music between which its tempo stands."""
    top = system.staves[0].top
    return top - 9 * system.space, top - 0.5 * system.space


@once_a_page
def title_block(page: Page, systems: Sequence[System]) -> tuple[Phrase, ...]:
    """The lines of text printed over the music of a page: its title, composer and the like.

    A sheet stacks them over the first system, so they are the lines in the middle of the sheet,
    those flush with its right edge, and whatever stands no lower than those. So is one flush
    with its left edge (a poet, a metre): what is said at a note begins after the clef. A line
    that goes on from one of them, close under it and in its column, is of the block too, and one
    too high over the staff to be a tempo. A metronome mark, and all under it, is the music's. A
    page with no title has none.
    """
    if not systems:
        return ()
    system = systems[0]
    top, space = system.staves[0].top, system.space
    over = [w for w in said(page, systems) if w.box.bottom < top - 2 * space]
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
        flush = line.box.right >= right - 1.5 or _is_flush_left(systems, line)
        if centred or (flush and (high or not line.italic)):
            found.append(line)
    low = max(max(line.box.bottom for line in found) + 0.5, tempo_band(system)[0])
    found += [line for line in lines if line.box.bottom <= low]
    for line in lines:  # from the top
        if any(goes_on(before, line) for before in found):
            found.append(line)
    return tuple(line for line in lines if line in found)


def title_size(page: Page, systems: Sequence[System]) -> float:
    """The size of the title over the first line of a page, in points; 0 when it has none."""
    lines = title_block(page, systems)
    title = _title(page, systems, lines) if lines else None
    return title.size if title is not None else 0.0


def _is_flush_left(systems: Sequence[System], line: Phrase) -> bool:
    """Whether a line of text begins where the first system does, or the lines under it."""
    lefts = (systems[0].left, min(system.left for system in systems))
    return any(abs(line.box.left - left) <= 0.7 for left in lefts)


def _middles(page: Page, systems: Sequence[System]) -> tuple[float, ...]:
    """Where the middle of the sheet may be: of its lines of music, or of the paper."""
    return sum(music_edges(systems)) / 2, page.width / 2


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
    others = [p.size for p in lines_of(page) if p.size != biggest.size]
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
    texts = _texts(rest, systems)
    rest = [line for line in rest if not any(line in text for text in texts)]
    middles = (title.box.middle_x, *_middles(page, systems))
    centred = [p for p in rest if any(abs(p.box.middle_x - middle) <= 3 for middle in middles)]
    right = _at_the_right([p for p in rest if p not in centred], systems)
    over = [p for p in rest if p.box.bottom <= title.box.top]
    makers = _makers([p for p in right if p not in over])
    left = [p for p in rest if not any(p in side for side in (centred, right, over))]
    makers |= _at_the_left(left, makers)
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


def whole_lines(found: Sequence[Phrase], apart: float = 0.9) -> list[Phrase]:
    """The phrases of one line that go on from one another in another font, each line as one.

    ``apart`` is the widest gap between two of them, in times their size.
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
        )
    return sorted(lines, key=lambda line: (round(line.box.bottom, 0), line.box.left))


def _is_beside(before: Phrase, phrase: Phrase, apart: float) -> bool:
    size = max(before.size, phrase.size) * POINT_MM
    gap = phrase.box.left - before.box.right
    return -_TOUCHING * size <= gap <= apart * size and level(before, phrase)


def level(one: Phrase | Word, other: Phrase | Word) -> bool:
    """Whether two pieces of text stand on one line."""
    shared = min(one.box.bottom, other.box.bottom) - max(one.box.top, other.box.top)
    return shared >= 0.5 * min(one.box.height, other.box.height)


def _texts(lines: Sequence[Phrase], systems: Sequence[System]) -> list[list[Phrase]]:
    """The texts among the lines over the music: three lines or more of one face in a column.

    Names and dates stand in a column too, but no text is as narrow as a third of the music.
    """
    texts: list[list[Phrase]] = []
    for line in lines:
        face = (line.size, line.bold, line.italic)
        text = next(
            (
                text
                for text in texts
                if _is_under(text[-1], line)
                and face == (text[-1].size, text[-1].bold, text[-1].italic)
            ),
            None,
        )
        if text is None:
            texts.append([line])
        else:
            text.append(line)
    left, right = music_edges(systems)
    narrow = (right - left) / 3
    return [
        text
        for text in texts
        if len(text) >= TEXT_LINES and max(line.box.right - line.box.left for line in text) > narrow
    ]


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
        elif composer and "poet" not in found and level(line, composer[0]):
            name = "poet"
        elif (
            _METRE.match(line.text)
            or (arranger and level(line, arranger[0]))
            or (last is not None and last in found.get("poet", ()) and goes_on(last, line))
        ):
            name = "meter"
        found.setdefault(name, []).append(line)
        last = line
    return found
