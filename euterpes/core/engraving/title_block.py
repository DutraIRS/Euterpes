r"""The titles of a file that places its own lines, set as LilyPond's ``bookTitleMarkup`` sets them.

Each row stands 3.5 spaces under the one before it, or lower where their letters would meet: the
dedication, the title, the subtitles, then the poet, the instrument and the composer side by side,
then the metre and the arranger. The first hangs by the top of its letters under the page's
header. Under them all, before the music, stand the piece's name and its opus.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.primitives import Anchor, Primitive, Text, magnified, text_style
from euterpes.core.model import FooterLine, Score

RISE, TAIL = 0.74, 0.2
"""How far letters reach over their line and hang under it, in times their size."""
SMALL_RISE = 0.48
"""...and those that are no higher than an x."""
_LOW = frozenset("acegmnopqrsuvwxyz.,:;-– ")
_HANGING = frozenset("gjpqyQ,;")

ROW = 3.5
"""From one row's line to the next's, in staff spaces: LilyPond's ``baseline-skip`` there."""
HEAD_ROW = 3.0
"""...and in the page's header."""
UNDER_TOP = 4.0
"""How far under the top margin the first row's letters begin, where the header leaves room."""
UNDER_HEAD = 1.0
"""The least room between the header and the titles, unless the file sets it."""
BEFORE_PIECE = 0.5
"""The room between the titles and the piece's name, unless the file sets it."""

ROWS = (
    ("", "dedication", ""),
    ("", "title", ""),
    ("", "subtitle", ""),
    ("", "subsubtitle", ""),
    ("poet", "instrument", "composer"),
    ("meter", "", "arranger"),
)
"""The fields of each row of the titles: at the left, in the middle and at the right."""
LAST_ROW = ("piece", "", "opus")
"""Those of the row right over the music, under all other words."""
_SIDES = (Anchor.LEFT, Anchor.CENTRE, Anchor.RIGHT)


def rise_of(words: str, size: float) -> float:
    """How far the letters of some words reach over their line."""
    return (SMALL_RISE if _LOW.issuperset(words) else RISE) * size


def tail_of(words: str, size: float) -> float:
    """How far they hang under it."""
    return 0.0 if _HANGING.isdisjoint(words) else TAIL * size


@dataclass(frozen=True, slots=True)
class _Row:
    """Words that share a line, each where it stands off that line."""

    words: tuple[Text, ...]

    @property
    def top(self) -> float:
        """How far the row reaches over its line."""
        return max(rise_of(each.text, each.size) - each.y for each in self.words)

    @property
    def bottom(self) -> float:
        """How far it reaches under its line."""
        return max(tail_of(each.text, each.size) + each.y for each in self.words)

    def at(self, y: float) -> list[Text]:
        """Its words, with the line at ``y``."""
        return [each.moved(0.0, y) for each in self.words]


def titles(score: Score, left: float, right: float) -> list[Text]:
    """The titles and the names under them, between the edges of the page's lines."""
    return [text for _names, line, row in _rows(score, left, right) for text in row.at(line)]


def row_lines(score: Score) -> dict[str, float]:
    """How far under the top margin the line of each row of the titles is, by its fields."""
    return {name: line for names, line, _row in _rows(score, 0.0, 0.0) for name in names if name}


def _rows(
    score: Score, left: float, right: float
) -> Iterator[tuple[tuple[str, str, str], float, _Row]]:
    """The rows of the titles that say something: their fields, their line and their words."""
    line = bottom = 0.0
    first = True
    for names in ROWS:
        row = _row(score, names, left, right)
        if row is None:
            continue
        if first:
            top = UNDER_TOP if score.title_top is None else score.title_top
            padding = UNDER_HEAD if score.title_padding is None else score.title_padding
            line = max(top, head_foot(score.head) + padding) + row.top
        else:
            line += max(ROW, bottom + row.top)
        yield names, line, row
        first, bottom = False, row.bottom


def piece(score: Score, left: float, right: float, foot: float) -> list[Text]:
    """The piece's name and its opus, right over the music; ``foot`` is where the titles end."""
    row = _row(score, LAST_ROW, left, right)
    room = BEFORE_PIECE if score.paragraph_padding is None else score.paragraph_padding
    return [] if row is None else row.at(foot + room + row.top)


def foot_of(header: Sequence[Primitive]) -> float:
    """How low the letters of the titles reach."""
    words = (each for each in header if isinstance(each, Text))
    return max((each.y + tail_of(each.text, each.size) for each in words), default=0.0)


def _row(score: Score, names: Sequence[str], left: float, right: float) -> _Row | None:
    words = []
    for name, x, anchor in zip(names, (left, (left + right) / 2, right), _SIDES, strict=True):
        text = score.header_field(name) if name else ""
        if text:
            look = score.header_look(name)
            size, style = WORDS * magnified(look.steps), text_style(look.bold, look.italic)
            words.append(Text(x, look.lower, text, size, anchor, style))
    return _Row(tuple(words)) if words else None


def head_foot(head: Sequence[FooterLine]) -> float:
    """How low the lines reach that the first page's header prints."""
    line = foot = 0.0
    number = 0
    for each in head:
        if each.later_only or not each.text:
            continue
        size = WORDS * magnified(each.size)
        if not number:
            line = rise_of(each.text, size)
        elif not each.beside:
            line += HEAD_ROW
        number += 1
        foot = max(foot, line + tail_of(each.text, size))
    return foot
