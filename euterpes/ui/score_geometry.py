"""Coordinate transforms and hit testing for the score view's panes."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from PySide6.QtCore import QPointF, QRectF

from euterpes.core.engraving import Anchor, CursorPlace, Layout, Text, metrics
from euterpes.core.engraving.notation import ledger_positions, y_of
from euterpes.core.model import Score
from euterpes.ui.score_panes import SHEET_GAP, Pane, pane_at, pane_of

BLANK_REACH = 2.0
"""How far beyond a sheet's music its signs still answer to the pointer, in staff spaces."""


def text_holds(words: Text, x: float, y: float) -> bool:
    """Whether a layout point is on a line of words, whose width is estimated."""
    width = len(words.text) * 0.52 * words.size
    shift = {Anchor.CENTRE: width / 2, Anchor.RIGHT: width}.get(words.anchor, 0.0)
    left = words.x - shift
    return left <= x <= left + width and words.y - words.size <= y <= words.y + 0.4


def words_at(layout: Layout, x: float, y: float) -> Text | None:
    """The line of words set under the music at a layout point, if there is one."""
    last = layout.systems[-1] if layout.systems else None
    if last is None or not last.staff_tops or y < max(last.staff_tops) + 8.0:
        return None
    return next(
        (
            item
            for item in last.items
            if isinstance(item, Text)
            and item.event_id is None
            and item.size >= 1.0
            and text_holds(item, x, y)
        ),
        None,
    )


def chord_name_at(score: Score, layout: Layout, x: float, y: float) -> int | None:
    """The event whose chord name is at a layout point, if any."""
    found = [
        item
        for system in layout.systems
        for item in system.items
        if isinstance(item, Text) and item.event_id is not None and text_holds(item, x, y)
    ]
    if not found:
        return None
    events = {event.id: event for event in score.events()}
    for item in found:
        event = events.get(item.event_id or 0)
        if event and any(mark.text == item.text and not mark.below for mark in event.texts):
            return event.id
    return None


def view_point(panes: Sequence[Pane], x: float, y: float, zoom: float) -> QPointF:
    """Convert a layout point to a point in the nearest pane's view coordinates."""
    pane = min(
        panes,
        key=lambda item: max(item.top - y, y - item.bottom, 0.0),
        default=None,
    )
    dx, dy = (pane.dx, pane.dy) if pane is not None else (0.0, 0.0)
    return QPointF(x * zoom + dx, y * zoom + dy)


@dataclass(frozen=True, slots=True)
class Spot:
    """A point of the view told by the music near it, to find it again in another layout.

    Attributes:
        position: The written position it is nearest to on its line; None up by the title.
        across: How far right of that position it is, in staff spaces; by the title, its share of
            the layout's width.
        down: How far below the top of the line, in staff spaces; by the title, of the layout.
    """

    position: Fraction | None
    across: float
    down: float


def spot_at(layout: Layout, panes: Sequence[Pane], point: QPointF, zoom: float) -> Spot | None:
    """What the music near a view point says of where it is; None where there is none."""
    pane = pane_at(panes, point)
    if pane is None:
        return None
    x, y = pane.to_layout(point, zoom)
    lines = [system for system in pane.systems if system.stops]
    if not lines or (pane.header and y < lines[0].top):
        return Spot(None, x / layout.width, y)
    line = min(lines, key=lambda system: max(system.top - y, y - system.bottom, 0.0))
    inside = min(max(x, line.left), line.right)
    position = layout.position_at(inside, (line.top + line.bottom) / 2)
    place = layout.cursor(position) if position is not None else None
    if place is None:
        return None
    return Spot(position, x - place.x, y - layout.systems[place.system].top)


def point_of(spot: Spot, layout: Layout, panes: Sequence[Pane], zoom: float) -> QPointF | None:
    """Where a spot is in the view now; None when its music is no longer there."""
    if spot.position is None:
        pane, x, y = next(iter(panes), None), spot.across * layout.width, spot.down
    else:
        place = layout.cursor(spot.position)
        if place is None:
            return None
        pane = pane_of(panes, place.system)
        x, y = place.x + spot.across, layout.systems[place.system].top + spot.down
    return None if pane is None else QPointF(x * zoom + pane.dx, y * zoom + pane.dy)


GHOST_LEDGER_REACH = 14
"""The farthest staff position, in half spaces from the middle line, given ghost ledger lines:
five lines beyond the staff. A pointer farther out is between the staves, not writing there."""

LEDGER_THICKNESS = metrics.default("legerLineThickness")
"""How thick a ledger line is drawn, in staff spaces."""

_HEAD_HALF = metrics.box("noteheadBlack").width / 2 + metrics.default("legerLineExtension")


def ghost_ledgers(
    panes: Sequence[Pane], point: QPointF, zoom: float
) -> list[tuple[float, float, float]]:
    """The ledger lines a note written at a view point would stand on, as the view draws them.

    Each is ``(left, right, y)`` in the view's pixels, centred on the pointer, at the staff
    position a click there writes (the nearest staff, as :meth:`Layout.place_at` takes it).
    Empty inside the staff, off the music, or too far from any staff to be writing on it.
    """
    pane = pane_at(panes, point)
    if pane is None:
        return []
    x, y = pane.to_layout(point, zoom)
    system = min(
        (s for s in pane.systems if s.staff_tops),
        key=lambda s: 0.0 if s.top <= y <= s.bottom else min(abs(y - s.top), abs(y - s.bottom)),
        default=None,
    )
    if system is None or not system.stops or not system.left <= x <= system.right:
        return []
    top = min(system.staff_tops, key=lambda staff_top: abs(staff_top + 2 - y))
    step = round((top + 2 - y) * 2)
    if abs(step) > GHOST_LEDGER_REACH:
        return []
    half = _HEAD_HALF * zoom
    return [
        (point.x() - half, point.x() + half, y_of(ledger, top) * zoom + pane.dy)
        for ledger in ledger_positions(step)
    ]


def layout_point(panes: Sequence[Pane], point: QPointF, zoom: float) -> tuple[float, float] | None:
    """Convert a view point to layout coordinates, or return None away from the music."""
    pane = pane_at(panes, point)
    return pane.to_layout(point, zoom) if pane is not None else None


def in_blank(panes: Sequence[Pane], point: QPointF, zoom: float) -> bool:
    """Whether a view point is in the blank of a sheet, away from its music.

    The blank of a sheet has the heights of other sheets' music, so nothing is to be looked up
    under a point there.
    """
    pane = pane_at(panes, point)
    if pane is None or pane.sheet is None:
        return False
    y = pane.to_layout(point, zoom)[1]
    return not pane.top - BLANK_REACH <= y <= pane.bottom + BLANK_REACH


def cursor_rect(place: CursorPlace | None, panes: Sequence[Pane], zoom: float) -> QRectF | None:
    """Return the view rectangle occupied by a playback cursor."""
    pane = pane_of(panes, place.system) if place is not None else None
    if place is None or pane is None:
        return None
    top = place.top * zoom + pane.dy
    return QRectF(
        place.x * zoom + pane.dx - 40,
        top,
        80,
        (place.bottom - place.top) * zoom,
    )


def event_rect(
    layout: Layout | None, panes: Sequence[Pane], event_id: int, zoom: float
) -> QRectF | None:
    """Return where an event's heads or rest are drawn in view coordinates."""
    if layout is None:
        return None
    box = layout.box_of(event_id)
    if box is None:
        return None
    centre = (box.top + box.bottom) / 2
    pane = next(
        (
            item
            for item in panes
            if any(system.top <= centre <= system.bottom for system in item.systems)
        ),
        None,
    )
    if pane is None:
        return None
    return QRectF(
        box.left * zoom + pane.dx,
        box.top * zoom + pane.dy,
        (box.right - box.left) * zoom,
        (box.bottom - box.top) * zoom,
    )


def events_in_rect(
    layout: Layout, left: float, top: float, right: float, bottom: float
) -> list[int]:
    """Return event ids whose drawn boxes touch a layout-coordinate rectangle."""
    return [
        event_id
        for event_id, box in layout.boxes.items()
        if box.right >= left and box.left <= right and box.bottom >= top and box.top <= bottom
    ]


def page_at(panes: Sequence[Pane], top: int, viewport_height: int) -> int:
    """Return the sheet containing the page probe below the viewport's top."""
    probe = top + viewport_height / 3
    for index, pane in enumerate(panes):
        if pane.sheet is not None and pane.sheet.bottom() + SHEET_GAP / 2 >= probe:
            return index
    return len(panes) - 1


def turned_page(page: int, step: int, together: int, page_count: int) -> int:
    """Calculate a bounded page target, moving spreads together for one-page steps."""
    target = page // together * together + step * together if abs(step) == 1 else page + step
    return min(max(target, 0), page_count - 1)
