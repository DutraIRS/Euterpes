"""Selection and interaction state for the score (ADR 9 §1-3, §8).

Computes what a selection is, what commands are offered, what Delete does,
and the status text. Follows ADR 11: decide in core, draw in the interface.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from euterpes.core.model import Score
from euterpes.core.text import N_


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


def describe_selection(selection: Selection, score: Score) -> tuple[str, str]:
    """Return (description, delete_action) in English templates.

    For example:
    - ("Bar 14 of 32 selected", "Delete removes the bar")
    - ("4 notes selected", "Delete replaces with rests")
    - ("1 note selected", "Delete replaces with a rest")
    - ("", "") when nothing is selected.
    """
    if selection.kind is SelectionKind.NONE or selection.is_empty:
        return "", ""

    if selection.kind is SelectionKind.BAR:
        idx = selection.bar_index if selection.bar_index is not None else 0
        total_bars = len(score.bars)
        bar_number = score.bars[idx].number if 0 <= idx < total_bars else idx + 1
        desc = N_("Bar {number} of {total} selected").format(number=bar_number, total=total_bars)
        action = N_("Delete removes the bar")
        return desc, action

    if selection.kind is SelectionKind.NOTE:
        count = len(selection.event_ids)
        if count == 1:
            desc = N_("1 note selected")
            action = N_("Delete replaces with a rest")
        else:
            desc = N_("{count} notes selected").format(count=count)
            action = N_("Delete replaces with rests")
        return desc, action

    if selection.kind is SelectionKind.MARK:
        desc = N_("Mark '{name}' selected").format(name=selection.mark_name)
        action = N_("Delete removes it")
        return desc, action

    return "", ""
