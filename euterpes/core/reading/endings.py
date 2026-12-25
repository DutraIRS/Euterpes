"""The endings of a repeat: the brackets over the music with ``1.`` and ``2.`` in them.

A bracket is a thin level line over the top staff. It begins over a bar line with an upright that
turns down to the music, and the number stands just inside that corner, under the line. Where a
line of the page cuts an ending in two, the bracket goes on over the next with neither.
"""

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import pairwise

from euterpes.core.reading import names
from euterpes.core.reading.page import Box, Glyph, Page, Word
from euterpes.core.reading.staves import System

_LEAST = 3.0
"""How long a bracket is at least, in staff spaces."""
_HOOK = 0.6
"""How long the upright at its end is at least, in staff spaces."""
_NUMBER = re.compile(r"[1-9](?:[.,\-–—]*[1-9])*[.,]*")
_BETWEEN = {"period": ".", "comma": ",", "hyphen": "-"}


@dataclass(frozen=True, slots=True)
class Ending:
    """A bracket over one system.

    Attributes:
        numbers: The passes it is played on, such as ``1`` or ``1,2``; empty for a bracket that
            goes on from the line before.
        left: Its left end.
        right: Its right end.
        closed: Whether an upright closes it at the right.
        ink: The words its number is made of.
        box: The bounds of its number.
    """

    numbers: str
    left: float
    right: float
    closed: bool
    ink: tuple[Word, ...] = ()
    box: Box | None = None


def read_endings(page: Page, systems: Sequence[System], index: int, first: float) -> list[Ending]:
    """The endings over a system, from the left; a first one with no number goes on.

    ``first`` is where the system's first note stands: a bracket begins over a bar line, or
    before that note. (Half the bracket of a tuplet looks like it, and begins at a note.) High
    notes may push one that goes on nearer to the line of music above: it is then known by the
    next ending, which begins where it ends.
    """
    system = systems[index]
    space, top = system.space, system.staves[0].top
    over = max(
        (staff.bottom for other in systems[:index] for staff in other.staves if staff.bottom < top),
        default=0.0,
    )
    uprights = [
        (x0, *sorted((y0, y1)))
        for (x0, y0), (x1, y1) in _segments(page)
        if abs(x0 - x1) <= 0.05 and abs(y0 - y1) >= _HOOK * space
    ]
    found = []
    high: list[tuple[float, Ending]] = []
    heights: list[tuple[float, float]] = []
    for (x0, y0), (x1, y1) in _segments(page):
        left, right = sorted((x0, x1))
        if abs(y0 - y1) > 0.05 or right - left < _LEAST * space or not over < y0 < top:
            continue
        begins = left < first or any(
            line.left - space <= left <= line.right + space for line in system.boundaries
        )
        if not begins:
            continue
        near = 0.15 * space
        opened, closed = (
            any(abs(x - end) <= near and abs(y - y0) <= near for x, y, _ in uprights)
            for end in (left, right)
        )
        numbers, ink, box = _number(page, left, y0, space) if opened else ("", (), None)
        if _meets_figure(page, right, y0, space):
            continue
        ending = Ending(numbers, left, right, closed, ink, box)
        if numbers:
            heights.append((left, y0))
        if numbers or (not opened and left < first and y0 > (over + top) / 2):
            found.append(ending)
        elif not opened and left < first:
            high.append((y0, ending))
    found += [
        ending
        for y, ending in high
        if any(0 <= x - ending.right <= space and abs(y - y0) <= 0.05 for x, y0 in heights)
    ]
    found.sort(key=lambda ending: ending.left)
    return [ending for n, ending in enumerate(found) if ending.numbers or n == 0]


def _meets_figure(page: Page, right: float, y: float, space: float) -> bool:
    """Whether a line leads to a number at its own height: it is half the bracket of a tuplet."""
    return any(
        text.isdigit() and 0 <= box.left - right < 1.5 * space and box.top < y < box.bottom
        for box, text, _word in _letters(page)
    )


def _segments(page: Page) -> Iterator[tuple[tuple[float, float], tuple[float, float]]]:
    """The straight lines of a page, those of an open shape one by one."""
    for stroke in page.strokes:
        if stroke.shape != "curve" and not stroke.dashed and not stroke.filled:
            yield from pairwise(stroke.corners)


def _number(
    page: Page, left: float, y: float, space: float
) -> tuple[str, tuple[Word, ...], Box | None]:
    """The numbers just inside a bracket's corner, the words they are, and where they stand.

    What stands lower than they, under the bracket, is the name of a chord or a remark.
    """
    signs = sorted(
        (
            (box.left, box, text, word)
            for box, text, word in _letters(page)
            if left < box.left < left + 12 * space and y - 0.3 * space < box.top < y + 2.5 * space
        ),
        key=lambda sign: sign[0],
    )
    foot = min((box.bottom for _, box, _, _ in signs), default=0.0)
    signs = [sign for sign in signs if sign[1].top < foot]
    text, words, boxes, end = "", [], [], left + 1.5 * space
    for start, box, letters, word in signs:
        if start > end + space:
            break
        text, end = text + letters, box.right
        boxes.append(box)
        if word is not None:
            words.append(word)
    if not _NUMBER.fullmatch(text):
        return "", (), None
    around = Box.around(
        point for box in boxes for point in ((box.left, box.top), (box.right, box.bottom))
    )
    return _passes(text), tuple(words), around


def _letters(page: Page) -> Iterator[tuple[Box, str, Word | None]]:
    for word in page.words:
        yield word.box, word.text, word
    for glyph in page.glyphs:
        letter = _letter(glyph)
        if letter:
            yield glyph.box, letter, None


def _letter(glyph: Glyph) -> str:
    digit = names.digit(glyph.name)
    return str(digit) if digit is not None else _BETWEEN.get(glyph.name, "")


def _passes(text: str) -> str:
    """The passes a label names, with commas: ``1.–3.`` is ``1,2,3``."""
    numbers = [int(digit) for digit in re.findall(r"\d", text)]
    if len(numbers) == 2 and re.search(r"\d\.?[\-–—]+\d", text):
        numbers = list(range(numbers[0], numbers[1] + 1))
    return ",".join(map(str, numbers))
