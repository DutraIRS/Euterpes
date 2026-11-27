"""What a click selects, Tab stepping, and what Delete will do (ADR 9 §2, §8).

The interface does the hit-testing and hands over plain :class:`HitData`; the core decides
what it selects and what Delete will do, as data (ADR 11). The selection itself is
:class:`~euterpes.core.selection.Selection`, which the interface already draws.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from euterpes.core.model import Event, EventKind, Score
from euterpes.core.selection import Selection, SelectionKind

DELETE_NOTHING = "delete.nothing"
"""Status reason: nothing is selected, so Delete does nothing (ADR 9 §2, last row)."""

DELETE_NOTE_TO_REST = "delete.note-to-rest"
"""Status reason: Delete overwrites the note with a rest of the same length (ADR 9 §2, §5)."""

DELETE_ON_REST = "delete.nothing-on-rest"
"""Status reason: Delete on a rest does nothing (ADR 9 §5)."""

DELETE_REMOVES_BAR = "delete.removes-bar"
"""Status reason: Delete removes the bar in every staff and closes the gap (ADR 9 §2, §6)."""

DELETE_REMOVES_MARK = "delete.removes-mark"
"""Status reason: Delete removes the mark, text or chord symbol (ADR 9 §2)."""


@dataclass(frozen=True, slots=True)
class HitData:
    """What the interface hit-tested under the pointer, as plain values.

    The core reads the fields in the order of the ADR 9 §2 table: a note head first, then a
    mark, text or chord symbol, then the empty space of a bar, then nothing.

    Attributes:
        event_id: The id of the note head clicked, or None.
        bar_index: The index of the bar whose empty space was clicked, or None.
        mark_name: The name of the mark, text or chord symbol clicked, or empty.
    """

    event_id: int | None = None
    bar_index: int | None = None
    mark_name: str = ""


@dataclass(frozen=True, slots=True)
class RestSpec:
    """A rest Delete will leave where a note was, of the same length (ADR 9 §5)."""

    onset: Fraction
    """The written position the note started at."""
    length: Fraction
    """The note's length, which the rest takes over."""


class DeleteKind(Enum):
    """What Delete will do, one value per row of the ADR 9 §2 table."""

    NONE = "none"
    """Nothing is selected, or the selection holds no deletable item."""
    NOTE_TO_REST = "note-to-rest"
    """Overwrite the selected note or notes with rests of the same lengths."""
    REMOVE_BAR = "remove-bar"
    """Remove the bar in every staff and close the gap."""
    REMOVE_MARK = "remove-mark"
    """Remove the mark, text or chord symbol."""


@dataclass(frozen=True, slots=True)
class DeletePlan:
    """What Delete will do with the current selection, as data (ADR 9 §2).

    The interface shows ``reason_id`` in its status line, localised; it never invents one.
    A plan is one Undo unit, except ``NONE``, which is no command at all.

    Attributes:
        kind: Which row of the §2 table applies.
        reason_id: The status-line id saying what Delete will do.
        event_ids: The events Delete touches, for ``NOTE_TO_REST``.
        rests: The rests Delete leaves, one per note of ``event_ids``.
        bar_index: The bar Delete removes, for ``REMOVE_BAR``.
        every_staff: Whether the bar goes from every staff, always True for ``REMOVE_BAR``.
        mark_name: The mark Delete removes, for ``REMOVE_MARK``.
        undo_units: How many Undo units the command is: 1, or 0 for ``NONE``.
    """

    kind: DeleteKind = DeleteKind.NONE
    reason_id: str = DELETE_NOTHING
    event_ids: tuple[int, ...] = ()
    rests: tuple[RestSpec, ...] = ()
    bar_index: int | None = None
    every_staff: bool = False
    mark_name: str = ""
    undo_units: int = 0


def click_to_selection(hit: HitData, score: Score) -> Selection:
    """The selection a click brings, from plain hit data (ADR 9 §2).

    A note head selects that note; a mark, text or chord symbol selects the item; the empty
    space of a bar selects the whole bar, tinted; nothing selects nothing. A hit naming an
    event or a bar the score does not have selects nothing: the interface drew it from an
    older reading of the score.

    Args:
        hit: What the interface hit-tested under the pointer.
        score: The score shown.

    Returns:
        The selection in the core's own shape.
    """
    if hit.event_id is not None and any(e.id == hit.event_id for e in score.events()):
        return Selection(kind=SelectionKind.NOTE, event_ids=(hit.event_id,))
    if hit.mark_name:
        return Selection(kind=SelectionKind.MARK, mark_name=hit.mark_name)
    if hit.bar_index is not None and 0 <= hit.bar_index < len(score.bars):
        return Selection(kind=SelectionKind.BAR, bar_index=hit.bar_index)
    return Selection()


def tab_step(selection: Selection, score: Score, back: bool = False) -> Selection:
    """The selection Tab or Shift+Tab brings: the next or previous note (ADR 9 §2).

    Notes are ordered by onset; grace notes take no step of their own. From an empty
    selection Tab selects the first note and Shift+Tab the last; at either end of the piece
    the step stops where it is.

    Args:
        selection: The current selection.
        score: The score shown.
        back: Whether to step to the previous note (Shift+Tab).

    Returns:
        The selection moved to one note, or the first or last when nothing was selected.
    """
    notes = _steppable(score)
    if not notes:
        return selection
    current = next((i for i in selection.event_ids if _index_of(notes, i) is not None), None)
    if current is None:
        return _select(notes, len(notes) - 1 if back else 0)
    position = _index_of(notes, current)
    if position is None:  # pragma: no cover - current came from _index_of above
        return selection
    step = -1 if back else 1
    return _select(notes, min(max(position + step, 0), len(notes) - 1))


def delete_effect(selection: Selection, score: Score) -> DeletePlan:
    """What Delete will do with the selection, exactly as the ADR 9 §2 table states.

    A note: overwrite, leaving a rest of the same length. A bar: remove it in every staff
    and close the gap. A mark: remove it. Nothing: do nothing. Delete on a rest does
    nothing (ADR 9 §5).

    Args:
        selection: The current selection.
        score: The score shown.

    Returns:
        The plan the status line shows and Delete carries out.
    """
    if selection.kind is SelectionKind.BAR and selection.bar_index is not None:
        return _bar_effect(selection.bar_index)
    if selection.kind is SelectionKind.MARK:
        return DeletePlan(
            kind=DeleteKind.REMOVE_MARK,
            reason_id=DELETE_REMOVES_MARK,
            mark_name=selection.mark_name,
            undo_units=1,
        )
    if selection.kind is SelectionKind.NOTE:
        return _note_effect(selection.event_ids, score)
    return DeletePlan()


def _steppable(score: Score) -> list[Event]:
    """The notes Tab steps between: pitched, not grace, in onset order."""
    notes = [e for e in score.events() if e.kind is EventKind.NOTE and not e.grace]
    return sorted(notes, key=lambda e: (e.onset, e.id))


def _index_of(notes: list[Event], event_id: int) -> int | None:
    """Where a note sits in the step order, or None when the id names no steppable note."""
    return next((i for i, e in enumerate(notes) if e.id == event_id), None)


def _select(notes: list[Event], index: int) -> Selection:
    """A selection holding the note at ``index`` of the step order."""
    return Selection(kind=SelectionKind.NOTE, event_ids=(notes[index].id,))


def _bar_effect(bar_index: int) -> DeletePlan:
    """Delete on a bar: it goes from every staff and the gap closes (ADR 9 §2, §6)."""
    return DeletePlan(
        kind=DeleteKind.REMOVE_BAR,
        reason_id=DELETE_REMOVES_BAR,
        bar_index=bar_index,
        every_staff=True,
        undo_units=1,
    )


def _note_effect(event_ids: tuple[int, ...], score: Score) -> DeletePlan:
    """Delete on notes: each becomes a rest of its own length; rests are left alone (§5)."""
    by_id = {e.id: e for e in score.events()}
    chosen = [by_id[i] for i in event_ids if i in by_id]
    if not chosen:  # every id is stale: the interface drew an older reading
        return DeletePlan()
    notes = [e for e in chosen if e.kind is EventKind.NOTE]
    if not notes:
        return DeletePlan(reason_id=DELETE_ON_REST)
    return DeletePlan(
        kind=DeleteKind.NOTE_TO_REST,
        reason_id=DELETE_NOTE_TO_REST,
        event_ids=tuple(e.id for e in notes),
        rests=tuple(RestSpec(e.onset, e.length) for e in notes),
        undo_units=1,
    )
