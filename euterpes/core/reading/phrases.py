"""Lines of text on a page: words joined into phrases, and which line goes on from which."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from euterpes.core.reading.page import Box, Page, Word, once_a_page

POINT_MM = 25.4 / 72
"""A point, the unit of a font's size, in mm."""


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


def as_phrase(words: Sequence[Word]) -> Phrase:
    """Words of one font as one piece of text, a space between them."""
    box, first = Box.of(w.box for w in words), words[0]
    return Phrase(" ".join(w.text for w in words), box, first.size, first.bold, first.italic)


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
