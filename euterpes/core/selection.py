"""Selection and interaction state for the score (ADR 9 §1-3, §8).

What a selection is, and whether the score is being read or edited. Follows ADR 11: decide in
core, draw in the interface.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ScoreState(Enum):
    """The interaction state of the score view (ADR 9 §1)."""

    READ = "read"
    """Read: default when opened. Nothing changes the score. Click sets playback start."""
    EDIT = "edit"
    """Edit: toggled with 'E'. Click selects notes, bars, or marks; the playback start never
    moves here — it is placed in Read (ADR 9 §1, amended)."""


class SelectionKind(Enum):
    """What kind of item is currently selected in Edit mode."""

    NONE = "none"
    NOTE = "note"
    BAR = "bar"
    MARK = "mark"


@dataclass(frozen=True, slots=True)
class Selection:
    """The current selection in the score."""

    kind: SelectionKind = SelectionKind.NONE
    event_ids: tuple[int, ...] = ()
    bar_index: int | None = None
    mark_name: str = ""

    @property
    def is_empty(self) -> bool:
        """Whether there is no item selected."""
        return self.kind is SelectionKind.NONE or (
            self.kind is SelectionKind.NOTE and not self.event_ids
        )
