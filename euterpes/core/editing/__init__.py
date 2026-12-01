"""The Read and Edit decision machinery as pure data (ADR 9 §8, ADR 11).

The interface hit-tests and draws; this package decides. States, selections, placements
and bar operations all take and give plain, Qt-free values, so the Qt desktop and the
Android (Compose) app draw the same decisions instead of each deciding its own.
"""

from __future__ import annotations

from euterpes.core.editing import (
    armed,
    bar_tools,
    bars,
    placing,
    selection,
    states,
    tools,
    writing,
)

__all__ = [
    "armed",
    "bar_tools",
    "bars",
    "placing",
    "selection",
    "states",
    "tools",
    "writing",
]
