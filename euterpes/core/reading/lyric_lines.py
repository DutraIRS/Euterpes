"""How the lyrics of a piece are set: their letters, and how far under its staff each verse is."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from statistics import median

from euterpes.core.engraving.letters import tail_of
from euterpes.core.importers import partwise
from euterpes.core.reading.page import Word
from euterpes.core.reading.phrases import POINT_MM
from euterpes.core.reading.staves import Staff

_LEVEL = 0.1
"""How far apart two lines of lyrics are that stand equally far from their staves, in spaces."""


@dataclass(frozen=True, slots=True)
class SungAt:
    """A syllable where it is printed: its word, its verse from 1, its staff and its page."""

    word: Word
    verse: int
    staff: Staff
    page: int

    @property
    def under(self) -> float:
        """How far the line it stands on is below the top line of its staff, in staff spaces."""
        base = self.word.box.bottom - tail_of(self.word.text, self.word.size * POINT_MM)
        return (base - self.staff.top) / self.staff.space


def read_lyric_lines(sung: Sequence[SungAt]) -> partwise.LyricLines | None:
    """How the syllables of a piece are set, as most of them are; None when nothing is sung.

    A line that a low note pushes down, or a near staff up, is out of the place of the others:
    a verse stands where the most of its lines do. Lines over their staff, as a choir has them,
    say nothing of those under it.
    """
    if not sung:
        return None
    fonts = Counter((each.word.size, each.word.bold, each.word.italic) for each in sung)
    size, bold, italic = fonts.most_common(1)[0][0]
    heights: dict[tuple[int, Staff], dict[int, list[float]]] = defaultdict(dict)
    for each in sung:
        if each.word.box.bottom > each.staff.bottom:
            heights[each.page, each.staff].setdefault(each.verse, []).append(each.under)
    lines = [{verse: median(line) for verse, line in own.items()} for own in heights.values()]
    first = [line[1] for line in lines if 1 in line]
    apart = [line[verse] - line[verse - 1] for line in lines for verse in line if verse - 1 in line]
    if not first:
        return partwise.LyricLines(size, bold, italic)
    under, step = most_common(first), most_common(apart) if apart else 0.0
    verses = max(each.verse for each in sung) if apart else 1
    return partwise.LyricLines(
        size, bold, italic, tuple(under + step * verse for verse in range(verses))
    )


def first_verses(sung: Sequence[SungAt], staves: Sequence[Staff]) -> dict[int, float]:
    """How far under the top line of each staff of a line of music, by its number, verse 1 is."""
    heights = {
        number: [each.under for each in sung if each.staff == staff and each.verse == 1]
        for number, staff in enumerate(staves)
    }
    return {number: median(own) for number, own in heights.items() if own}


def most_common(heights: Iterable[float]) -> float:
    """Where the most of some lines are, those as good as level taken as one."""
    every = sorted(heights)
    level = [[other for other in every if abs(other - each) <= _LEVEL] for each in every]
    largest = max(level, key=len)
    return median(largest)
