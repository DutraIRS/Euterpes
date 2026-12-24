r"""The marks of the notes that a file moves by its own ``extra-offset``.

LilyPond moves them once everything has its place: what stands round them makes them no room, and
closes no gap.
"""

from __future__ import annotations

from collections.abc import Sequence

from euterpes.core.engraving.analysis import Analysis
from euterpes.core.engraving.canvas import Drawn
from euterpes.core.engraving.primitives import Glyph
from euterpes.core.engraving.scripts import MARK_OF

FINGERING = "fingering"
"""What the names of the glyphs of the fingerings begin with, their digit after it."""


def object_of(glyph: str) -> str:
    """The LilyPond object a glyph is of, with its own name: ``Script.accent``; else nothing."""
    if glyph.startswith(FINGERING):
        return f"Fingering.{glyph.removeprefix(FINGERING)}"
    return f"Script.{MARK_OF[glyph]}" if glyph in MARK_OF else ""


def move_tweaked(analysis: Analysis, lines: Sequence[Drawn]) -> None:
    r"""Move the marks and the fingerings that a ``\tweak`` or an override moves."""
    moving = {item.event.id: item.event for item in analysis.placed if item.event.offsets}
    if not moving:
        return
    for line in lines:
        for index, item in enumerate(line.items):
            if not isinstance(item, Glyph) or item.event_id not in moving:
                continue
            shift = moving[item.event_id].offset(object_of(item.name))
            if shift == (0.0, 0.0):
                continue
            line.moved[index] = shift
