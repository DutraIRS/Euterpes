r"""Set a :class:`~euterpes.core.model.MarkupBox` tree: words, columns and rules on the page.

As LilyPond stacks markups: what stands side by side shares the first baseline, a column's
lines come one under another, and ``\fill-line`` leaves the same room between its items, a
``\null`` counting as an item with no width.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from euterpes.core.engraving.primitives import (
    Anchor,
    Glyph,
    Line,
    Picture,
    Primitive,
    Text,
    magnified,
    text_style,
)
from euterpes.core.model import MarkupBox

RULE_WIDTH = 0.12
WORD_GAP = 0.6
GLYPH_WIDTH = 1.8
BOLD_WIDTH = 1.15
"""How much wider bold words are than the plain ones ``measure`` tells of."""
PICTURE_SHAPE = 0.75
"""The height per width taken for a picture whose file cannot be measured."""
_GLYPHS = {
    f"scripts.{side}{name}": glyph
    for name, glyph in (("downbow", "stringsDownBow"), ("upbow", "stringsUpBow"))
    for side in "ud"
}


@dataclass(frozen=True, slots=True)
class Set:
    """A box set with its first baseline at (0, 0): what to draw, its width and lowest ink.

    ``rise`` is how far its first line reaches above that baseline.
    """

    items: tuple[Primitive, ...]
    width: float
    bottom: float = 0.0
    rise: float = 0.0

    def moved(self, dx: float, dy: float) -> list[Primitive]:
        """The items, moved."""
        return [item.moved(dx, dy) for item in self.items]


def set_box(
    box: MarkupBox,
    size: float,
    pitch: float,
    measure: Callable[[str, float], float],
    width: float | None = None,
    ratio: Callable[[str], float] | None = None,
) -> Set:
    """Set ``box`` with words ``size`` tall on lines ``pitch`` apart, ``width`` wide if a fill.

    ``ratio`` tells how wide a picture is per unit of its height, from its path.
    """
    if not box.children:
        return _leaf(box, size, measure, ratio)
    parts = [set_box(child, size, pitch, measure, ratio=ratio) for child in box.children]
    if box.kind == "raise":  # what stands under it is measured from where it now stands
        items = tuple(item for part in parts for item in part.moved(0.0, -box.amount))
        wide = max(p.width for p in parts)
        return Set(
            items, wide, max(p.bottom - box.amount for p in parts), _rise(parts) + box.amount
        )
    if box.kind == "concat":  # end to end, with no space between
        return _across(parts, 0.0, sum(p.width for p in parts))
    if box.kind == "row":
        return _across(parts, WORD_GAP, sum(p.width for p in parts) + WORD_GAP * (len(parts) - 1))
    if box.kind == "fill":
        total = width if width is not None else sum(p.width for p in parts)
        room = max(total - sum(p.width for p in parts), 0.0)
        if len(parts) == 1:  # one item alone stands in the middle
            (only,) = parts
            return Set(tuple(only.moved(room / 2, 0.0)), total, only.bottom, only.rise)
        return _across(parts, room / (len(parts) - 1), total)
    if box.kind == "spread":  # \justify-line: the words stand apart to fill its width
        words = sum(p.width for p in parts)
        total = box.across or width or words + WORD_GAP * (len(parts) - 1)
        gap = max((total - words) / max(len(parts) - 1, 1), WORD_GAP / 2)
        return _across(parts, gap, total)
    if box.kind == "frame":
        return _frame(parts[0], size)
    return _column(box, parts, box.amount or pitch)


def _frame(inner: Set, size: float) -> Set:
    r"""``\box``: rules round what stands inside."""
    top, bottom, wide = -size, inner.bottom, inner.width
    edges = ((0.0, top, wide, top), (0.0, bottom, wide, bottom))
    sides = ((0.0, top, 0.0, bottom), (wide, top, wide, bottom))
    rules = tuple(Line(*ends, RULE_WIDTH) for ends in (*edges, *sides))
    return Set((*inner.items, *rules), wide, bottom, size)


def _leaf(
    box: MarkupBox,
    size: float,
    measure: Callable[[str, float], float],
    ratio: Callable[[str], float] | None,
) -> Set:
    """A box that holds no other: words, a glyph, a rule or room."""
    scale = magnified(box.size)
    if box.kind == "text":
        style = text_style(box.bold, box.italic)
        wide = measure(box.text, size * scale) * (BOLD_WIDTH if box.bold else 1.0)
        words = (Text(0.0, 0.0, box.text, size * scale, style=style, url=box.url),)
        return Set(words, wide, size * scale * 0.25, size * scale)
    if box.kind == "glyph":
        name = _GLYPHS.get(box.text)
        items = (Glyph(0.0, 0.0, name, 1.5 * scale),) if name else ()
        return Set(items, GLYPH_WIDTH, rise=size * scale)
    if box.kind == "rule":
        # draw-line goes up for a positive length, down for a negative one
        line = Line(0.0, 0.0, box.across, -box.amount, RULE_WIDTH)
        return Set(
            (line,), max(box.across, RULE_WIDTH), max(-box.amount, 0.0), max(box.amount, 0.0)
        )
    if box.kind == "image":
        by_width = bool(box.across)
        shape = 1.0 / ratio(box.text) if ratio else PICTURE_SHAPE  # height per width
        height = box.amount * (shape if by_width else 1.0)
        wide = box.amount / (1.0 if by_width else shape)
        picture = Picture(0.0, -size, height, box.text, Anchor.LEFT)
        return Set((picture,), wide, height - size, size)
    if box.kind == "space":  # \vspace counts in line spaces, two staff spaces each here
        return Set((), 0.0, box.amount * 2.0)
    return Set((), box.amount if box.kind == "null" else 0.0)  # \null, or \hspace


def _across(parts: list[Set], gap: float, total: float) -> Set:
    """Boxes side by side on one baseline, ``gap`` apart, ``total`` wide."""
    items: list[Primitive] = []
    x, bottom = 0.0, 0.0
    for part in parts:
        items += part.moved(x, 0.0)
        x += part.width + gap
        bottom = max(bottom, part.bottom)
    return Set(tuple(items), total, bottom, _rise(parts))


def _rise(parts: list[Set]) -> float:
    return max((part.rise for part in parts), default=0.0)


def _column(box: MarkupBox, parts: list[Set], pitch: float) -> Set:
    """Boxes one under another, aligned as the column's kind says."""
    wide = max(p.width for p in parts)
    items: list[Primitive] = []
    y, bottom, lines, rise = 0.0, 0.0, 0, 0.0
    for child, part in zip(box.children, parts, strict=True):
        if child.kind == "space":
            y += child.amount * 2.0  # \vspace counts in line spaces, two staff spaces each here
            continue
        if lines:
            y += max(pitch, bottom - y + part.rise)
        else:
            rise = part.rise - y
        room = wide - part.width
        x = {"left": 0.0, "center": room / 2, "right": room}[box.kind]
        items += part.moved(x, y)
        bottom = max(bottom, y + part.bottom)
        lines += 1
    return Set(tuple(items), wide, bottom, rise)
