"""Live engraving: Score model to display list.

Converts a Score to a list of drawing primitives (glyphs, lines, curves) with
layout information for the UI to render. Layout invariants ensure correctness.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import NamedTuple

__all__ = [
    "Glyph",
    "Line",
    "DisplayList",
    "engraver",
]


class Glyph(NamedTuple):
    """A music symbol to be drawn."""

    x: float
    y: float
    codepoint: str
    scale: float = 1.0


class Line(NamedTuple):
    """A straight line to be drawn."""

    x1: float
    y1: float
    x2: float
    y2: float
    width: float = 1.0
    color: str = "#000000"


@dataclass(frozen=True, slots=True)
class DisplayList:
    """The drawing instructions for a Score."""

    glyphs: list[Glyph]
    lines: list[Line]
    width: float
    height: float
    note_positions: dict[Fraction, float]
    """Map of note onset (written time) to x pixel position."""


def engraver(score, tempo_map=None, width: float = 1000, height: float = 600):
    """Convert a Score to a DisplayList.

    Args:
        score: The Score to engrave.
        tempo_map: TempoMap for playback cursor position (optional).
        width: Available width in pixels.
        height: Available height in pixels.

    Returns:
        DisplayList with glyphs, lines and layout information.
    """
    # Placeholder: returns empty display list for now
    # Phase 1 task: implement full engraving pipeline
    return DisplayList(
        glyphs=[],
        lines=[],
        width=width,
        height=height,
        note_positions={},
    )
