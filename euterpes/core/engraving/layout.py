"""Layout engine: positions staves and measures on a page."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import NamedTuple

__all__ = [
    "StaffLayout",
    "SystemLayout",
    "PageLayout",
    "layout_score",
]

STAFF_LINE_SPACING = 4.0
"""Distance between staff lines (line to line), in pixels."""
STAFF_HEIGHT = STAFF_LINE_SPACING * 4
"""Height from top line to bottom line of a staff."""
INTER_STAFF_SPACING = 20.0
"""Space between the last line of one staff and the first line of the next."""
MARGIN_LEFT = 20.0
MARGIN_RIGHT = 20.0
MARGIN_TOP = 30.0
MARGIN_BOTTOM = 30.0
MEASURE_MIN_WIDTH = 40.0
"""Minimum width of a measure, in pixels."""
MEASURE_MAX_WIDTH = 200.0
"""Maximum width of a measure, in pixels."""


class StaffLayout(NamedTuple):
    """Where a single staff is drawn."""

    y_top: float
    """Y position of the top line."""
    height: float
    """Total height from top to bottom line."""
    clef: str
    """Clef type: 'treble', 'bass', etc."""


class SystemLayout(NamedTuple):
    """Where staves are positioned in a system."""

    staves: list[StaffLayout]
    y_top: float
    total_height: float
    measures: list[MeasureLayout]


class MeasureLayout(NamedTuple):
    """Where a measure is positioned."""

    x: float
    width: float
    start: Fraction
    duration: Fraction


@dataclass(frozen=True, slots=True)
class PageLayout:
    """Full page layout with systems and measures."""

    width: float
    height: float
    systems: list[SystemLayout]
    measures: list[MeasureLayout]
    content_end: Fraction
    """The latest written position in the score."""


def layout_score(
    score,
    width: float = 1000,
    height: float = 600,
    constant_speed: bool = False,
    speed_scale: float = 1.0,
) -> PageLayout:
    """Calculate the layout of a score on a page.

    Args:
        score: The Score to lay out.
        width: Available width in pixels.
        height: Available height in pixels.
        constant_speed: If True, measure width is proportional to duration.
        speed_scale: If constant_speed, pixels per second (default 1.0).

    Returns:
        PageLayout with positions of all staves and measures.

    Layout invariants:
        - All staves are within page bounds.
        - Measures do not overlap.
        - Within a system, x increases monotonically.
        - If constant_speed, measure width is proportional to duration.
    """
    # Placeholder: returns minimal layout for now
    # Phase 1 task: implement full layout calculation
    systems = []
    if score.events:
        staves = [
            StaffLayout(
                y_top=MARGIN_TOP,
                height=STAFF_HEIGHT,
                clef="treble",
            )
        ]
        systems = [
            SystemLayout(
                staves=staves,
                y_top=MARGIN_TOP,
                total_height=STAFF_HEIGHT + INTER_STAFF_SPACING,
                measures=[],
            )
        ]

    return PageLayout(
        width=width,
        height=height,
        systems=systems,
        measures=[],
        content_end=Fraction(0),
    )
