r"""The lines of a page's header or footer, set one under another as LilyPond sets them.

In a ``\column`` each line stands 3 spaces under the one before it (``baseline-skip``), or lower
where their letters would meet. A header hangs from the top margin by the top of its letters; a
footer stands on the bottom margin by the foot of its own.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from euterpes.core.engraving.letters import rise_of, tail_of
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.primitives import (
    Anchor,
    MixedText,
    Piece,
    Text,
    TextStyle,
    magnified,
    text_style,
)
from euterpes.core.model import FooterLine, TextRun

ROW = 3.0
"""From one line to the next, in staff spaces, unless the file sets it."""
_ANCHORS = {"left": Anchor.LEFT, "center": Anchor.CENTRE, "right": Anchor.RIGHT}


@dataclass(frozen=True, slots=True)
class SetLines:
    """Lines of words set with the first of them at a height of 0.

    Attributes:
        texts: The words.
        rise: How far the first line reaches over where it stands.
        foot: How far under it the lowest letters reach.
    """

    texts: tuple[Text, ...] = ()
    rise: float = 0.0
    foot: float = 0.0


def set_lines(lines: Sequence[FooterLine], left: float = 0.0, right: float = 0.0) -> SetLines:
    """The lines of a header or a footer between two edges, in staff spaces."""
    texts: list[Text] = []
    y = foot = rise = 0.0
    rows = _rows(lines)
    for number, row in enumerate(rows):
        over = max(rise_of(run.text, _size(run)) for line in row for run in _runs(line))
        if not number or not _in_one_column(rows[number - 1], row):
            over += row[0].pad
        ends = number == len(rows) - 1 or not _in_one_column(row, rows[number + 1])
        under = row[0].pad if ends else 0.0
        if number:
            y += max(row[0].gap or ROW, foot - y + over)
        else:
            rise = over
        for line in row:
            x = {"left": left + line.indent, "center": (left + right) / 2, "right": right}
            text = Text(
                x[line.side],
                y,
                line.text,
                WORDS * magnified(line.size),
                _ANCHORS[line.side],
                _style(line.style),
                justify=line.spread,
            )
            texts.append(_in_pieces(text, line) if line.runs else text)
            foot = max(foot, y + tail(line) + under)
    return SetLines(tuple(texts), rise, foot)


def tail(line: FooterLine) -> float:
    """How far under where a line stands its letters reach, in staff spaces."""
    return max(tail_of(run.text, _size(run)) for run in _runs(line))


def _in_pieces(text: Text, line: FooterLine) -> MixedText:
    return MixedText(
        text.x,
        text.y,
        text.text,
        text.size,
        text.anchor,
        text.style,
        pieces=tuple(map(_piece, line.runs)),
    )


def _piece(run: TextRun) -> Piece:
    return Piece(run.text, _size(run), _style(run.style), run.gap, run.word_space)


def _runs(line: FooterLine) -> tuple[TextRun, ...]:
    return line.runs or (TextRun(line.text, line.size, line.style),)


def _size(run: TextRun) -> float:
    return WORDS * run.scale


def _style(written: str) -> TextStyle:
    return text_style("bold" in written, "italic" in written)


def _in_one_column(row: Sequence[FooterLine], below: Sequence[FooterLine]) -> bool:
    """Whether two lines are of one column that leaves room around itself."""
    return pages_of(row[0]) == pages_of(below[0]) and row[0].pad == below[0].pad


def pages_of(line: FooterLine) -> str:
    """Which pages print a line: ``first``, ``later``, ``last`` or ``all``."""
    if line.last_only:
        return "last"
    return "first" if line.first_only else "later" if line.later_only else "all"


def with_number(lines: Sequence[FooterLine], number: str, side: str) -> list[FooterLine]:
    """The lines with a page's number on a side of the last that has room there, or under all."""
    rows = _rows(lines)
    own = FooterLine(number, side)
    at = next((n for n in reversed(range(len(rows))) if all(e.side != side for e in rows[n])), None)
    if at is None:
        rows.append([own])
    else:
        rows[at].append(replace(own, beside=True))
    return [line for row in rows for line in row]


def _rows(lines: Sequence[FooterLine]) -> list[list[FooterLine]]:
    """The lines that say something, those that stand level together."""
    rows: list[list[FooterLine]] = []
    for line in lines:
        if line.beside and rows:
            rows[-1].append(line)
        elif line.text:
            rows.append([line])
    return rows
