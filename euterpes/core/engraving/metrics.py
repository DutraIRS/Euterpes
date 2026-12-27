"""The metrics of the Bravura music font, in staff spaces.

``euterpes/resources/smufl/bravura.json`` holds, for every glyph the engraver draws, its box,
advance width and anchors, and the font's engraving defaults (line thicknesses and distances).
``tools/make_smufl_subset.py`` writes that file from the font's own metadata.

The font measures with y upwards, as SMuFL does. The engraver draws with y downwards, as screens
do, so :func:`box` and :func:`anchor` turn the numbers over here, in one place.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

METRICS_FILE = Path(__file__).resolve().parents[2] / "resources" / "smufl" / "bravura.json"


@dataclass(frozen=True, slots=True)
class Box:
    """A rectangle in staff spaces, y downwards."""

    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self) -> float:
        """How wide the box is."""
        return self.right - self.left

    @property
    def height(self) -> float:
        """How tall the box is."""
        return self.bottom - self.top

    @property
    def middle(self) -> float:
        """Where the box is half way down."""
        return (self.top + self.bottom) / 2

    def moved(self, dx: float, dy: float) -> Box:
        """The same box, moved."""
        return Box(self.left + dx, self.top + dy, self.right + dx, self.bottom + dy)

    def union(self, other: Box) -> Box:
        """The smallest box that holds both."""
        return Box(
            min(self.left, other.left),
            min(self.top, other.top),
            max(self.right, other.right),
            max(self.bottom, other.bottom),
        )

    def contains(self, x: float, y: float) -> bool:
        """Whether a point lies in the box, edges included."""
        return self.left <= x <= self.right and self.top <= y <= self.bottom


@cache
def _data() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(METRICS_FILE.read_text(encoding="utf-8"))
    return data


def codepoint(name: str) -> int:
    """The Unicode code point of a glyph in the font."""
    return int(_data()["glyphs"][name]["codepoint"])


@cache
def box(name: str) -> Box:
    """The box of a glyph around its origin, y downwards."""
    west, south, east, north = _data()["glyphs"][name]["box"]
    return Box(west, -north, east, -south)


LILYPOND_HEIGHTS: dict[str, tuple[float, float]] = {
    "gClef": (-4.799, 2.549),
    "gClef8vb": (-4.799, 3.512),
    "gClefChange": (-3.966, 2.039),
    "fClef": (-1.0, 2.499),
    "fClefChange": (-0.799, 1.999),
    "cClef": (-1.999, 1.999),
    "cClefChange": (-1.599, 1.599),
    "noteheadWhole": (-0.545, 0.545),
    "noteheadHalf": (-0.545, 0.545),
    "noteheadBlack": (-0.545, 0.545),
    "fingering0": (-1.122, 0.0),
    "fingering1": (-1.135, 0.0),
    "fingering2": (-1.122, 0.0),
    "fingering3": (-1.122, 0.0),
    "fingering4": (-1.124, 0.0),
    "fingering5": (-1.124, 0.0),
}
"""The top and the bottom of a glyph in LilyPond's own font, Emmentaler, around its origin, in
staff spaces, y downwards: the clefs, the heads and the fingering digits, whose heights set how
far a line's ink reaches and differ from Bravura's. Printed by LilyPond 2.26.0 for
``tests/fixtures/lilypond/extents.ly``; the treble clef with an 8 below keeps Bravura's foot."""


@cache
def layout_box(name: str) -> Box:
    """The box of a glyph as LilyPond's layout measures it: Emmentaler's height where it differs.

    A line placed by its Y-offset stands where LilyPond stands it only if its ink is measured
    as LilyPond measures it, though the glyph drawn is Bravura's; the width is Bravura's.
    """
    full = box(name)
    heights = LILYPOND_HEIGHTS.get(name)
    if heights is None:
        return full
    return Box(full.left, heights[0], full.right, heights[1])


def advance(name: str) -> float:
    """How far the pen moves after a glyph."""
    return float(_data()["glyphs"][name]["advance"])


def anchor(name: str, which: str) -> tuple[float, float]:
    """A named anchor of a glyph relative to its origin, y downwards. (0, 0) if it has none."""
    x, y = _data()["glyphs"][name]["anchors"].get(which, (0.0, 0.0))
    return float(x), -float(y)


def default(name: str) -> float:
    """One of the font's engraving defaults, such as ``stemThickness``."""
    return float(_data()["defaults"][name])


def text_font() -> str:
    """The name of the music font, for whoever paints the glyphs."""
    return str(_data()["font"])
