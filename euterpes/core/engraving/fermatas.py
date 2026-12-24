"""The fermatas of a file that places its own lines of music, as LilyPond sets them.

A fermata hangs outside all the ink of its staff there, slurs and ties and the notes of another
voice too, and the dynamics and the words after it keep off it in turn. Its dot and the ends of
its arch reach lowest: between them it may stand over something higher. A bow at the same note is
set past it, as far off.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from euterpes.core.engraving import metrics
from euterpes.core.engraving.canvas import Canvas
from euterpes.core.engraving.dynamic_lines import INK_PAD, Outline
from euterpes.core.engraving.primitives import Glyph
from euterpes.core.engraving.skyline import Roof

FERMATA = "fermata"
"""What the names of the fermatas' glyphs begin with."""
_END = 0.12
"""How wide the lowest part of each end of the arch is, in times the sign's width."""
_DOT = 0.1
"""How far the dot reaches to the side of its middle."""
_ARCH = 0.6
"""How far the arch between them is from the foot of the sign, in times its height."""


@dataclass(frozen=True, slots=True)
class Waiting:
    """A fermata, or a mark past one, that waits until the slurs are there.

    Attributes:
        glyph: The sign, as near its note as it can stand.
        staff: The number of its staff.
        above: Whether it stands over its note.
    """

    glyph: Glyph
    staff: int
    above: bool


def set_waiting(canvas: Canvas, marks: Sequence[Waiting]) -> None:
    """Draw each past all that is at its place, those of a note from the nearest on."""
    if not marks:
        return
    outline = Outline(canvas)
    for each in marks:
        away = -1.0 if each.above else 1.0
        reached = [
            away * (outline.edge(each.staff, each.above, left, right) - near) + INK_PAD
            for left, right, near in _feet(each)
        ]
        glyph = each.glyph.moved(0.0, away * max(0.0, *reached))
        canvas.add(glyph)
        outline.add(each.staff, glyph)


def _feet(mark: Waiting) -> Iterator[Roof]:
    """The edge of a mark that is nearest its note, in pieces."""
    glyph = mark.glyph
    ink = metrics.box(glyph.name).moved(glyph.x, glyph.y)
    near, far = (ink.bottom, ink.top) if mark.above else (ink.top, ink.bottom)
    if not glyph.name.startswith(FERMATA):
        yield ink.left, ink.right, near
        return
    middle, end, dot = (ink.left + ink.right) / 2, _END * ink.width, _DOT * ink.width
    yield ink.left, ink.left + end, near
    yield ink.left + end, ink.right - end, near + _ARCH * (far - near)
    yield middle - dot, middle + dot, near
    yield ink.right - end, ink.right, near
