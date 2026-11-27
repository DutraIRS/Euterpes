"""The Read and Edit states as data: what each gesture may do in each (ADR 9 §1-3, §8).

The interface hit-tests and draws; the core decides. Every predicate here takes and gives
plain, Qt-free values (ADR 11), so the Qt desktop and the Android (Compose) app draw the same
decisions. Nothing in this module can change a score: Read especially returns plans whose
``changes_score`` is always False.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from euterpes.core.selection import ScoreState, Selection

READ_ONLY = "state.read-only"
"""Refusal reason: the gesture edits, and Read never edits (ADR 9 §1)."""

NEEDS_SELECTION = "change.needs-selection"
"""Refusal reason: a Change command with nothing selected (ADR 9 §3, 'Select notes first')."""

HINT_READ = "hint.read-state"
"""Hint line: Read is in force; a click puts the playback start."""

HINT_ARM = "hint.arm"
"""Hint line: nothing is armed; a click selects, and clicking a tool arms it (ADR 9 §3)."""

HINT_SELECTION_COMMANDS = "hint.selection-commands"
"""Hint line: a selection is present, and the commands above the ribbon act on it (ADR 9 §3)."""


class Gesture(Enum):
    """A pointer or key gesture the score view may hand to :func:`gesture_plan`."""

    CLICK = "click"
    """A click on the score: a note head, a mark, or a bar's empty space."""
    SHIFT_CLICK = "shift-click"
    """Shift held: extends the selection to a range (ADR 9 §2)."""
    DRAG = "drag"
    """A drag across the score: a selection box in Edit, a loop in Read (ADR 9 §1)."""
    STAMP_CLICK = "stamp-click"
    """A click with a Place tool armed: places one item (ADR 9 §4)."""
    SPACE = "space"
    """Play from the playback start."""
    TOGGLE_EDIT = "toggle-edit"
    """The pencil toggle, key E (ADR 9 §1)."""
    TAB = "tab"
    """Move the selection to the next note (ADR 9 §2)."""
    SHIFT_TAB = "shift-tab"
    """Move the selection to the previous note (ADR 9 §2)."""
    ESCAPE = "escape"
    """Clear the selection, or stop an armed tool (ADR 9 §2, §4)."""
    DELETE = "delete"
    """Delete what is selected, as :func:`~euterpes.core.editing.selection.delete_effect`
    describes (ADR 9 §2)."""
    INSERT_BAR = "insert-bar"
    """Ins: insert an empty bar before the selected bar (ADR 9 §6)."""
    DUPLICATE_BAR = "duplicate-bar"
    """Ctrl+D: duplicate the selected bar (ADR 9 §6)."""
    MOVE_BAR_LEFT = "move-bar-left"
    """Alt+Left: move the selected bar one to the left (ADR 9 §6)."""
    MOVE_BAR_RIGHT = "move-bar-right"
    """Alt+Right: move the selected bar one to the right (ADR 9 §6)."""


_KEYS = frozenset(
    g
    for g in Gesture
    if g not in (Gesture.CLICK, Gesture.SHIFT_CLICK, Gesture.DRAG, Gesture.STAMP_CLICK)
)
"""The gestures that are keys, as opposed to pointer gestures."""

_READ_KEYS = frozenset({Gesture.SPACE, Gesture.TOGGLE_EDIT})
"""The keys Read answers: play, and the pencil toggle. Nothing else edits (ADR 9 §1)."""


@dataclass(frozen=True, slots=True)
class GesturePlan:
    """What a gesture does in a state, as data the interface draws.

    Attributes:
        allowed: Whether the gesture does anything at all; False with a ``reason_id`` when
            the state or the selection forbids it.
        reason_id: Why the gesture is refused, as a status-line id the interface localises,
            or None when it is allowed.
        sets_playback_start: Whether the playback start moves to what was clicked (Read
            only; in Edit the playback cursor never moves — ADR 9 §1, amended).
        new_selection: Whether the gesture replaces the selection.
        extends_selection: Whether it extends the selection (Shift).
        clears_selection: Whether it clears the selection (Esc, ADR 9 §2).
        selects_loop: Whether it picks a playback loop by dragging bars (ADR 9 §1, Read).
        changes_score: Whether the gesture may change the score at all. Every plan of Read
            has this False; no read gesture can produce a change plan.
    """

    allowed: bool = False
    reason_id: str | None = None
    sets_playback_start: bool = False
    new_selection: bool = False
    extends_selection: bool = False
    clears_selection: bool = False
    selects_loop: bool = False
    changes_score: bool = False


def active_keys(state: ScoreState) -> frozenset[Gesture]:
    """The keys a state answers: Read only play and the toggle, Edit all of them (ADR 9 §1-2)."""
    return _READ_KEYS if state is ScoreState.READ else _KEYS


def is_pointer(gesture: Gesture) -> bool:
    """Whether the gesture is a pointer gesture rather than a key."""
    return gesture not in _KEYS


def gesture_plan(
    state: ScoreState, gesture: Gesture, selection: Selection | None = None
) -> GesturePlan:
    """What ``gesture`` does in ``state`` with ``selection``, as a plain plan.

    Read answers only click (playback start), drag (loop), Space and E; every other gesture
    is refused with :data:`READ_ONLY` and would change nothing. In Edit the click selects
    and the playback cursor never moves — it is placed in Read, so it is never in the way
    of editing (ADR 9 §1, amended); a Change key such as Delete is refused
    with :data:`NEEDS_SELECTION` when nothing is selected (ADR 9 §2-3).

    Args:
        state: The state the view is in.
        gesture: The pointer or key gesture received.
        selection: The current selection, in Edit. None means nothing selected.

    Returns:
        The plan the interface draws: what moves, what selects, and whether the score
        could change.
    """
    chosen = selection if selection is not None else Selection()
    if state is ScoreState.READ:
        return _read_plan(gesture)
    return _edit_plan(gesture, chosen)


def selection_commands_enabled(state: ScoreState, selection: Selection | None = None) -> bool:
    """Whether the selection commands are offered (ADR 9 §3, amended).

    Copy, Paste, Delete and Transpose act on the selection and nothing else: they are greyed
    with "Select notes first" when this is False. Tools never consult the selection.
    """
    chosen = selection if selection is not None else Selection()
    return state is ScoreState.EDIT and not chosen.is_empty


def hint_id(state: ScoreState, selection: Selection | None = None) -> str:
    """Which ribbon hint line is in force, as an id the interface localises (ADR 9 §3)."""
    if state is ScoreState.READ:
        return HINT_READ
    chosen = selection if selection is not None else Selection()
    if chosen.is_empty:
        return HINT_ARM
    return HINT_SELECTION_COMMANDS


def _read_plan(gesture: Gesture) -> GesturePlan:
    """Read changes nothing: a click puts the start, a drag picks a loop (ADR 9 §1)."""
    if gesture in (Gesture.CLICK, Gesture.SHIFT_CLICK):
        return GesturePlan(allowed=True, sets_playback_start=True)
    if gesture is Gesture.DRAG:
        return GesturePlan(allowed=True, selects_loop=True)
    if gesture in (Gesture.SPACE, Gesture.TOGGLE_EDIT):
        return GesturePlan(allowed=True)
    return GesturePlan(reason_id=READ_ONLY)


def _edit_plan(gesture: Gesture, selection: Selection) -> GesturePlan:
    """Edit: a click selects, the start never moves, Change keys need a selection (ADR 9 §1-3)."""
    if gesture in (Gesture.CLICK, Gesture.SHIFT_CLICK, Gesture.TAB, Gesture.SHIFT_TAB):
        return GesturePlan(
            allowed=True,
            new_selection=gesture is not Gesture.SHIFT_CLICK,
            extends_selection=gesture is Gesture.SHIFT_CLICK,
        )
    if gesture is Gesture.DRAG:
        return GesturePlan(allowed=True, new_selection=True)
    if gesture is Gesture.ESCAPE:
        return GesturePlan(allowed=True, clears_selection=True)
    if gesture is Gesture.STAMP_CLICK:
        return GesturePlan(allowed=True, changes_score=True)
    if gesture in (
        Gesture.DELETE,
        Gesture.INSERT_BAR,
        Gesture.DUPLICATE_BAR,
        Gesture.MOVE_BAR_LEFT,
        Gesture.MOVE_BAR_RIGHT,
    ):
        if selection.is_empty:
            return GesturePlan(reason_id=NEEDS_SELECTION)
        return GesturePlan(allowed=True, changes_score=True)
    return GesturePlan(allowed=True)
