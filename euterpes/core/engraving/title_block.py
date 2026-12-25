r"""The titles of a file that places its own lines, set as LilyPond's ``bookTitleMarkup`` sets them.

Each row stands 3.5 spaces under the one before it, or lower where their letters would meet: the
dedication, the title, the subtitles, then the poet, the instrument and the composer side by side,
then the metre and the arranger. The first hangs by the top of its letters under the page's
header. Under them all, before the music, stand the piece's name and its opus.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from math import inf

from euterpes.core.engraving.canvas import TEXT_SIZE, text_width
from euterpes.core.engraving.letters import rise_of, tail_of
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.margin_lines import set_lines
from euterpes.core.engraving.primitives import (
    BOLD_WIDTH,
    Anchor,
    Primitive,
    Text,
    magnified,
    text_style,
)
from euterpes.core.model import FieldLook, FooterLine, Score

Measure = Callable[[str, float], float]
"""How wide words of a size are, in staff spaces."""

ROW = 3.5
"""From one row's line to the next's, in staff spaces: LilyPond's ``baseline-skip`` there."""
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
_ANCHORS = {"left": Anchor.LEFT, "center": Anchor.CENTRE, "right": Anchor.RIGHT}
_SHARES = {Anchor.LEFT: 0.0, Anchor.CENTRE: 0.5, Anchor.RIGHT: 1.0}
"""How much of the width of words stands before the place they are set at."""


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


def titles(score: Score, left: float, right: float, measure: Measure | None = None) -> list[Text]:
    """The titles and the names under them, between the edges of the page's lines."""
    rows = _rows(score, left, right, measure or _about)
    return [text for _names, line, row in rows for text in row.at(line)]


def row_lines(score: Score) -> dict[str, float]:
    """How far under the top margin the line of each row of the titles is, by its fields."""
    return {
        name: line for names, line, _row in _rows(score, 0.0, 0.0, _about) for name in names if name
    }


def _rows(
    score: Score, left: float, right: float, measure: Measure
) -> Iterator[tuple[tuple[str, str, str], float, _Row]]:
    """The rows of the titles that say something: their fields, their line and their words."""
    line = bottom = 0.0
    first = True
    for names in ROWS:
        row = _row(score, names, (left, right), measure)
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


def piece(
    score: Score, left: float, right: float, foot: float, measure: Measure | None = None
) -> list[Text]:
    """The piece's name and its opus, right over the music; ``foot`` is where the titles end."""
    row = _row(score, LAST_ROW, (left, right), measure or _about)
    room = BEFORE_PIECE if score.paragraph_padding is None else score.paragraph_padding
    return [] if row is None else row.at(foot + room + row.top)


def foot_of(header: Sequence[Primitive]) -> float:
    """How low the letters of the titles reach."""
    words = (each for each in header if isinstance(each, Text))
    return max((each.y + tail_of(each.text, each.size) for each in words), default=0.0)


def _row(
    score: Score, names: Sequence[str], edges: tuple[float, float], measure: Measure
) -> _Row | None:
    (left, right), words = edges, []
    for name, x, anchor in zip(names, (left, (left + right) / 2, right), _SIDES, strict=True):
        text = score.header_field(name) if name else ""
        if text:
            look = score.header_look(name)
            size, style = WORDS * magnified(look.steps), text_style(look.bold, look.italic)
            own = [Text(x, look.lower, text, size, anchor, style)]
            words += _in_column(own[0], look, measure) if look.lines else own
    return _Row(tuple(words)) if words else None


def _about(words: str, size: float) -> float:
    """About how wide words of a size are, in staff spaces, where the font is not known."""
    return text_width(words) * size / TEXT_SIZE


def _in_column(words: Text, look: FieldLook, measure: Measure) -> list[Text]:
    """The lines a field's words stand on, one under another, where the words would stand.

    They are as wide as the widest of them, and stand on one another by an edge or the middle.
    """
    looks = look.line_looks or (look,) * len(look.lines)
    lines = [
        replace(
            words,
            text=text,
            size=WORDS * magnified(own.steps),
            style=text_style(own.bold, own.italic),
        )
        for text, own in zip(look.lines, looks, strict=True)
    ]
    y, foot = words.y, -inf
    wide = max(
        measure(line.text, line.size) * (BOLD_WIDTH if own.bold else 1.0)
        for line, own in zip(lines, looks, strict=True)
    )
    left = words.x - wide * _SHARES[words.anchor]
    anchor = _ANCHORS[look.align]
    x = left + wide * _SHARES[anchor] if anchor is not words.anchor else words.x
    found: list[Text] = []
    for line in lines:
        y = max(y + ROW, foot + rise_of(line.text, line.size)) if found else y
        found.append(replace(line, x=x, y=y, anchor=anchor))
        foot = y + tail_of(line.text, line.size)
    return found


def head_foot(head: Sequence[FooterLine]) -> float:
    """How low the lines reach that the first page's header prints."""
    lines = set_lines([line for line in head if not line.later_only])
    return lines.rise + lines.foot if lines.texts else 0.0
