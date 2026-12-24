"""Lines of text on a page: words joined into phrases, and which line goes on from which."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from euterpes.core.reading.page import Box, Page, Word, once_a_page

POINT_MM = 25.4 / 72
"""A point, the unit of a font's size, in mm."""

_HANGING = frozenset("gjpqyçşţJQ,;()[]/_&fßβγζηµμξρφχψруфцщдД")
"""What hangs under the line that a word stands on, in some font or other."""


@dataclass(frozen=True, slots=True)
class Phrase:
    """Words that stand side by side in one font: read as one piece of text.

    Attributes:
        text: The words, a space between them.
        box: The box around them.
        size: Their size in points.
        bold: Whether they are bold.
        italic: Whether they are italic.
        foot: The line their letters stand on; None if each has a letter that hangs under it.
    """

    text: str
    box: Box
    size: float
    bold: bool
    italic: bool
    foot: float | None = None


def is_bar(text: str) -> bool:
    """Whether a piece of text is an upright line between others, drawn with letters."""
    return not text.strip("|\u01c0\u2502\u2758 ")


def continues(before: Word, word: Word, apart: float = 0.9) -> bool:
    """Whether a word goes on from another, no more than ``apart`` times its size after it."""
    if before.font != word.font or abs(before.size - word.size) > 0.05:
        return False
    overlap = min(before.box.bottom, word.box.bottom) - max(before.box.top, word.box.top)
    if overlap < 0.5 * min(before.box.height, word.box.height):
        return False
    size_mm = word.size * POINT_MM
    gap = word.box.left - before.box.right
    return -0.2 * size_mm <= gap <= apart * size_mm


def with_raised_letters(page: Page) -> Page:
    """The page with the small raised letters of ``3rd``, ``Nos`` or ``Mme`` in their words."""
    words = list(page.words)
    raised = [w for w in words if w.text.islower() and w.text.isalpha() and len(w.text) <= 3]
    for small in raised:
        base = next((word for word in words if _is_raised_after(word, small)), None)
        if base is not None:
            box = Box.of((base.box, small.box))
            words[words.index(base)] = replace(base, text=base.text + small.text, box=box)
            words.remove(small)
    return page if len(words) == len(page.words) else replace(page, words=tuple(words))


def with_blanks(page: Page) -> Page:
    """The page with its blanks to write in, all underscores, as tall as the letters beside them.

    Their ink is under the line of the letters, and so on no line of text.
    """
    if not any(_is_blank(word) for word in page.words):
        return page
    tall = [
        replace(word, box=replace(word.box, top=word.box.top - 0.75 * word.size * POINT_MM))
        if _is_blank(word)
        else word
        for word in page.words
    ]
    return replace(page, words=tuple(tall))


def _is_blank(word: Word) -> bool:
    return not word.text.strip("_")


def _is_raised_after(word: Word, small: Word) -> bool:
    """Whether some small letters stand right after a word, off the line it stands on.

    The word is a number, or an ``N`` or an ``M``: other letters with small ones after them are
    the name of a chord.
    """
    if small.size > 0.85 * word.size or not (word.text[-1:].isdigit() or word.text in ("N", "M")):
        return False
    size_mm = word.size * POINT_MM
    gap = small.box.left - word.box.right
    rise = word.box.bottom - small.box.bottom
    return -0.05 * size_mm <= gap <= 0.12 * size_mm and 0.2 * size_mm <= rise <= 0.6 * size_mm


def as_phrase(words: Sequence[Word]) -> Phrase:
    """Words of one font as one piece of text, a space between them."""
    box, first = Box.of(w.box for w in words), words[0]
    text = " ".join(w.text for w in words)
    feet = [w.box.bottom for w in words if w.text[-1:].isalnum() and _HANGING.isdisjoint(w.text)]
    foot = max(feet, default=None)
    return Phrase(text, box, first.size, first.bold, first.italic, foot)


def phrases(words: Sequence[Word], apart: float = 0.9) -> list[Phrase]:
    """Words joined into the pieces of text they make, line by line.

    A word goes on from the one that ends just before it on its line, whichever of them has a
    letter that hangs under the line.
    """
    runs: list[list[Word]] = []
    for word in sorted(words, key=lambda w: w.box.left):
        before = [run for run in runs if continues(run[-1], word, apart)]
        if before:
            max(before, key=lambda run: run[-1].box.right).append(word)
        else:
            runs.append([word])
    return sorted(map(as_phrase, runs), key=lambda p: (round(p.box.bottom, 0), p.box.left))


@once_a_page
def lines_of(page: Page) -> tuple[Phrase, ...]:
    """All the words of a page, joined into the pieces of text they make."""
    return tuple(phrases(page.words))


def alone(page: Page, word: Word) -> bool:
    """Whether a word has no other beside it that it makes a phrase with."""
    return not any(continues(other, word) or continues(word, other) for other in page.words)


TEXT_LINES = 3
"""How many lines of words a text has at least."""


def goes_on(before: Phrase, line: Phrase) -> bool:
    """Whether a line of text is the next of a column of them: near, and lined up with it."""
    gap = line.box.top - before.box.bottom
    size_mm = line.size * POINT_MM
    if not 0 <= gap <= 1.3 * size_mm:
        return False
    lined = min(
        abs(line.box.left - before.box.left),
        abs(line.box.middle_x - before.box.middle_x),
        abs(line.box.right - before.box.right),
    )
    return lined <= 0.7


def within(box: Box, outer: Box) -> bool:
    """Whether one box is inside another."""
    return (
        outer.left - 0.01 <= box.left
        and box.right <= outer.right + 0.01
        and outer.top - 0.01 <= box.top
        and box.bottom <= outer.bottom + 0.01
    )
