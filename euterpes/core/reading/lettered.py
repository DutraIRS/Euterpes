"""Note heads with the names of their notes in them, as books for beginners have them."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import replace

from euterpes.core.reading.page import Box, Glyph, Page, Stroke
from euterpes.core.reading.staves import System, find_systems, nearest

_NAMES = frozenset("ABCDEFGH")
_SIZE = 10.3
"""How large a music font is set, in points, for each millimetre of such a head's height."""


def has_lettered_heads(page: Page) -> bool:
    """Whether a page shows such heads."""
    return with_lettered_heads(page, find_systems(page)) is not page


def with_lettered_heads(page: Page, systems: Sequence[System]) -> Page:
    """The page with each disc or ring that holds one letter, and is as large as a head, as one.

    A disc is a quarter note's head or a shorter one's; a ring is a half note's when a stem
    stands at its side, and a whole note's when none does. A ring that is larger holds a
    rehearsal letter.
    """
    letters = [n for n, word in enumerate(page.words) if word.text in _NAMES]
    if not letters:
        return page
    heads: list[Glyph] = []
    drawn: set[int] = set()
    said: set[int] = set()
    for number, stroke in enumerate(page.strokes):
        box = stroke.box
        inside = next((n for n in letters if _is_amid(page.words[n].box, box)), None)
        place = nearest(systems, box.middle_x, box.middle_y) if inside is not None else None
        if place is None or stroke.shape != "curve":
            continue
        space = systems[place[0]].staves[place[1]].space
        if not 0.6 * space <= box.height <= 1.5 * space:
            continue
        name = _head(stroke, page.strokes, space)
        heads.append(Glyph(name, box, box.left, box.middle_y, _SIZE * box.height, ""))
        drawn.add(number)
        said.update(n for n in letters if _is_amid(page.words[n].box, box))
    if not heads:
        return page
    return replace(
        page,
        glyphs=(*page.glyphs, *heads),
        strokes=tuple(s for n, s in enumerate(page.strokes) if n not in drawn),
        words=tuple(w for n, w in enumerate(page.words) if n not in said),
    )


def _is_amid(letter: Box, box: Box) -> bool:
    """Whether a letter stands in the middle of something round that is little larger."""
    round_ = abs(box.width - box.height) < 0.1 * box.height
    aside = max(abs(letter.middle_x - box.middle_x), abs(letter.middle_y - box.middle_y))
    return round_ and aside < 0.15 * box.height and letter.height > 0.4 * box.height


def _head(stroke: Stroke, strokes: Iterable[Stroke], space: float) -> str:
    """What the head is called whose outline is ``stroke``."""
    if stroke.filled:
        return "noteheads.s2"
    box = stroke.box
    stemmed = any(
        each.box.width < 0.3 * space
        and each.box.height > 2 * space
        and each.box.top - 0.5 * space <= box.middle_y <= each.box.bottom + 0.5 * space
        and min(abs(each.box.middle_x - side) for side in (box.left, box.right)) < 0.3 * space
        for each in strokes
    )
    return "noteheads.s1" if stemmed else "noteheads.s0"
