"""A note dragged on the score: where it would land, up and down or along in time."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QPointF

from euterpes.core.engraving import Layout
from euterpes.core.engraving.notation import MIDDLE_LINE, TOP_LINE
from euterpes.core.model import GroupKind, Score
from euterpes.ui.score_panes import Pane

LEDGER_REACH = 14
"""How far from the middle line a dragged note may go, in half spaces: five ledger lines."""

SHIFT_MINIMUM = 1.5
"""How far sideways, in staff spaces, a drag must go to move a note to another beat."""


@dataclass(eq=False)
class NoteDrag:
    """A note held by the mouse, and how many steps it has been dragged."""

    event_id: int
    note: int | None
    start_y: float
    steps: int = 0
    system: int = -1
    """The line of music the note is on, for crossing between the staves of a system."""
    staff: int = -1
    """Which staff of that line the note lives on."""
    pane: Pane | None = None
    """The pane the note was pressed in: its offset turns the mouse into layout points."""
    cross: int | None = None
    """The other staff the note would land on, once its pitch sits better there."""
    landing: int = 0
    """Where the note would land on the staff it goes to: half spaces above the middle line."""
    ghost_y: float = 0.0
    """Where the mouse is, in pixels of the view: the crossing ghost follows it."""
    start_x: float = 0.0
    """Where the press was across, in pixels: a drag mostly sideways moves the note in time."""

    shift: float = 0.0
    """How far across the ghost has gone, in staff spaces, once the note moves in time."""

    def goes_sideways(self, end: QPointF, zoom: float) -> bool:
        """Whether let go at ``end`` the note moves in time: well across, by over a note's width.

        A drag that is mostly up or down changes only the pitch, and so does one that takes the
        note to another staff.
        """
        if self.cross is not None:
            return False
        across = abs(end.x() - self.start_x)
        return across >= SHIFT_MINIMUM * zoom and 2 * across >= abs(end.y() - self.start_y)

    def pitch_steps(self, end: QPointF, zoom: float) -> int:
        """The steps of pitch a drag let go at ``end`` asks for.

        A move in time that strays up or down by less than a staff space keeps the pitch.
        """
        if self.goes_sideways(end, zoom) and abs(end.y() - self.start_y) < zoom:
            return 0
        return self.steps


def drag_target(
    score: Score,
    layout: Layout,
    drag: NoteDrag,
    steps: int,
    selected: frozenset[int],
) -> tuple[int | None, int]:
    """Where a dragged note lands: the other staff of its instrument or None, and its steps.

    The pitch follows the mouse a step at a time. Once another staff under the same brace
    (a piano's two hands) shows that pitch with fewer ledger lines than the note's own, the
    note goes there, as written music would have it. No staff takes it further than five
    ledger lines. Several notes dragged together stay on their staves.

    ``drag.landing`` is set to where the note would stand on the staff it goes to.
    """
    event = next((e for e in score.events() if e.id == drag.event_id), None)
    if event is None or drag.note is None or drag.note >= len(event.notes):
        return None, steps
    if drag.event_id in selected and len(selected) > 1:
        return None, steps
    staves = {staff.number: staff for staff in score.staves}
    if drag.staff not in staves:
        return None, steps
    target = event.notes[drag.note].pitch.diatonic + steps

    def middle(number: int) -> int:
        return MIDDLE_LINE[staves[number].clef_at(event.onset)]

    def ledgers(number: int) -> int:
        return max(abs(target - middle(number)) - TOP_LINE, 0)

    family = _braced_with(score, layout, drag.staff, drag.system)
    best = min(family, key=lambda number: (ledgers(number), number != drag.staff))
    position = target - middle(best)
    reached = min(max(position, -LEDGER_REACH), LEDGER_REACH)
    drag.landing = reached
    return (best if best != drag.staff else None), steps + reached - position


def _braced_with(score: Score, layout: Layout, staff: int, system: int) -> list[int]:
    """The staves of the line under the same brace as ``staff``; itself when unbraced."""
    shown = layout.systems[system].staff_numbers if 0 <= system < len(layout.systems) else ()
    for group in score.groups:
        if group.kind is GroupKind.BRACE and staff in group.staves:
            return [number for number in group.staves if number in shown] or [staff]
    return [staff]
