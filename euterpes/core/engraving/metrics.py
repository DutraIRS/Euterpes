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
