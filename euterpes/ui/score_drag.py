"""A note dragged on the score: where it would land, up and down or along in time."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QPointF

from euterpes.core.editing import writing
from euterpes.core.engraving import Layout
from euterpes.core.model import Score
from euterpes.ui.score_panes import Pane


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

    def goes_sideways(self, end: QPointF, zoom: float) -> bool:
        """Whether let go at ``end`` it was dragged mostly sideways, by more than a note's width.

        A drag that already changed the pitch on the ghost is a pitch drag, whatever its drift.
        """
        if self.steps or self.cross is not None:
            return False
        across = (end.x() - self.start_x) / zoom
        return writing.goes_sideways(across, (end.y() - self.start_y) / zoom)


def drag_target(
    score: Score,
    layout: Layout,
    drag: NoteDrag,
    steps: int,
    selected: frozenset[int],
) -> tuple[int | None, int]:
    """Where a dragged note lands, as :func:`euterpes.core.editing.writing.drag_target` says.

    ``drag.landing`` is set to where the note would stand on the staff it goes to.
    """
    if drag.note is None:
        return None, steps
    cross, steps, drag.landing = writing.drag_target(
        score,
        layout,
        (drag.event_id, drag.note),
        (drag.staff, drag.system),
        steps,
        selected,
    )
    return cross, steps
