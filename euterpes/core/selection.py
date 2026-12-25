"""Whether the score is being read or edited (ADR 9 §1). Kept in core, drawn by the interface."""

from __future__ import annotations

from enum import Enum


class ScoreState(Enum):
    """The interaction state of the score view (ADR 9 §1)."""

    READ = "read"
    """Read: default when opened. Nothing changes the score. Click sets playback start."""
    EDIT = "edit"
    """Edit: toggled with 'E'. Click selects notes, bars, or marks; the playback start never
    moves here — it is placed in Read (ADR 9 §1, amended)."""
