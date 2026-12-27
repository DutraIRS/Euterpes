"""What the score view paints over the music: cursor, loop, selection, drag ghosts, effects."""

from __future__ import annotations

import math
from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass, replace
from fractions import Fraction

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen

from euterpes.core.engraving import Box, CursorPlace, Layout, Primitive
from euterpes.core.engraving.notation import y_of
from euterpes.ui import burst_effects, theme, verdicts
from euterpes.ui.practice_display import PracticeDisplay
from euterpes.ui.score_drag import NoteDrag
from euterpes.ui.score_painter import Colours, ScorePainter
from euterpes.ui.score_panes import Pane

BOUNCE_SPACES = 2.2
"""How high the bouncing cursor rises between two notes, in staff spaces."""

BURST_HEAD = 0.9
"""The least radius a note's burst starts from, in staff spaces: big enough to see."""


@dataclass(frozen=True, slots=True)
class CursorLook:
    """How the playback cursor looks.

    Attributes:
        style: 'bar', 'dot', 'bounce', 'emoji' or 'bounce_emoji'.
        size: How big the dot or emoji is, in percent of the usual.
        emoji: The emoji of the two emoji styles.
    """

    style: str = "bar"
    size: int = 100
    emoji: str = "🎵"


def bounce(layout: Layout, cursor: Fraction, place: CursorPlace) -> float:
    """How high the bouncing cursor is, from 0 on a note's onset to 1 between two notes."""
    stops = layout.systems[place.system].stops
    at = bisect_right(stops, cursor, key=lambda stop: stop.position) - 1
    if at < 0 or at + 1 >= len(stops):
        return 0.0
    span = stops[at + 1].position - stops[at].position
    share = float((cursor - stops[at].position) / span) if span else 0.0
    return math.sin(math.pi * share)


def paint_cursor(
    painter: QPainter, place: CursorPlace, zoom: float, look: CursorLook, rise: float
) -> None:
    """The cursor at its place; ``rise`` is how high a bouncing one is, from 0 to 1."""
    z = zoom
    x = place.x * z
    top = place.top * z
    bottom = place.bottom * z
    colour = QColor(theme.score_theme().cursor)
    style = look.style
    size = look.size / 100.0
    if style == "dot":
        colour.setAlpha(220)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        painter.drawEllipse(QPointF(x, top + 0.6 * z), 0.45 * z * size, 0.45 * z * size)
    elif style == "bounce":
        # The ball lands on each note as it sounds and arcs up between two notes.
        lift = rise * BOUNCE_SPACES * z
        colour.setAlpha(225)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        painter.drawEllipse(QPointF(x, top + 0.6 * z - lift), 0.5 * z * size, 0.5 * z * size)
    elif style in ("emoji", "bounce_emoji"):
        lift = rise * BOUNCE_SPACES * z if style == "bounce_emoji" else 0.0
        font = QFont()
        font.setPixelSize(max(int(2.2 * z * size), 12))
        painter.setFont(font)
        painter.setPen(colour)
        painter.drawText(
            QRectF(x - 1.5 * z * size, top - 2.2 * z * size - lift, 3.0 * z * size, 2.6 * z * size),
            Qt.AlignmentFlag.AlignCenter,
            look.emoji,
        )
    else:  # "bar"
        colour.setAlpha(210)
        painter.setPen(QPen(colour, 2.5))
        painter.drawLine(QPointF(x, top), QPointF(x, bottom))


def paint_loop(
    painter: QPainter, layout: Layout, zoom: float, pane: Pane, span: tuple[Fraction, Fraction]
) -> None:
    """A translucent band behind the bars of a span, such as those that are repeated."""
    fill = QColor(theme.score_theme().accent)
    fill.setAlpha(40)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(fill)
    for band in loop_bands(layout, zoom, pane, span):
        painter.drawRect(band)


def loop_bands(
    layout: Layout, zoom: float, pane: Pane, span: tuple[Fraction, Fraction]
) -> list[QRectF]:
    """The bars of a span on the lines of a pane, one band a line, in pixels of the layout."""
    z = zoom
    return [
        QRectF(left * z, top * z, (right - left) * z, (bottom - top) * z)
        for left, top, right, bottom in layout.bands(*span)
        if bottom >= pane.top and top <= pane.bottom
    ]


def paint_selection_rectangle(painter: QPainter, start: QPointF, end: QPointF) -> None:
    """The rectangle being dragged to select notes."""
    rect = QRectF(start, end).normalized()
    fill = QColor(theme.score_theme().accent)
    fill.setAlpha(45)
    painter.setPen(QPen(theme.score_theme().q("accent"), 1.2))
    painter.setBrush(fill)
    painter.drawRect(rect)


@dataclass(frozen=True, slots=True)
class HeldSigns:
    """The clefs, key and time that follow mode holds still at the left edge.

    Attributes:
        items: What draws them.
        right: Where they end, in staff spaces.
        dy: The offset of the line they belong to, in pixels.
    """

    items: Sequence[Primitive]
    right: float
    dy: float


def paint_held_signs(
    painter: QPainter,
    music: ScorePainter,
    held: HeldSigns,
    zoom: float,
    height: int,
    colours: Colours,
) -> None:
    """Hold the signs still at the left over the moving bars, with a fade at their edge."""
    z = zoom
    edge = held.right * z
    painter.fillRect(QRectF(0.0, 0.0, edge, height), colours.paper)
    fade = QLinearGradient(edge, 0.0, edge + 1.5 * z, 0.0)
    fade.setColorAt(0.0, colours.paper)
    clear = QColor(colours.paper)
    clear.setAlpha(0)
    fade.setColorAt(1.0, clear)
    painter.fillRect(QRectF(edge, 0.0, 1.5 * z, height), fade)
    painter.save()
    painter.translate(0.0, held.dy)
    for item in held.items:
        music.primitive(painter, item, z, colours)
    painter.restore()


# Drag ghosts ----------------------------------------------------------------------------------


def paint_ghost(
    painter: QPainter, layout: Layout, zoom: float, drag: NoteDrag, selected: frozenset[int]
) -> None:
    """Every note being dragged, where it would land, with the ledger lines it would need."""
    if drag.cross is not None:
        _paint_crossing_ghost(painter, layout, zoom, drag)
        return
    steps = 0 if drag.shift and abs(drag.ghost_y - drag.start_y) < zoom else drag.steps
    if not steps and not drag.shift:
        return
    moving = (
        selected if drag.event_id in selected and len(selected) > 1 else frozenset({drag.event_id})
    )
    for box, event_id, note in layout.targets:
        if event_id not in moving or note is None:
            continue
        if len(moving) == 1 and note != drag.note and not drag.shift:
            continue
        top = _staff_top_of(layout, box)
        if top is None:
            continue
        middle = (box.top + box.bottom) / 2
        alone = len(moving) == 1 and note != drag.note  # a chord moves whole in time
        position = round((top + 2.0 - middle) * 2) + (0 if alone else steps)
        across = replace(box, left=box.left + drag.shift, right=box.right + drag.shift)
        _ghost_head(painter, zoom, across, top, position)


def _staff_top_of(layout: Layout, box: Box) -> float | None:
    """The top line of the staff a head's box sits on, in staff spaces."""
    middle = (box.top + box.bottom) / 2
    system = next((s for s in layout.systems if s.top - 6 <= middle <= s.bottom + 6), None)
    if system is None or not system.staff_tops:
        return None
    return min(system.staff_tops, key=lambda top: abs(top + 2.0 - middle))


def _ghost_head(painter: QPainter, zoom: float, box: Box, top: float, position: int) -> None:
    """A see-through head at a staff position, and its ledger lines beyond the staff."""
    z = zoom
    colour = QColor(theme.score_theme().accent)
    colour.setAlpha(150)
    y = y_of(position, top)
    height = box.bottom - box.top
    width = box.right - box.left
    painter.setPen(QPen(colour, max(z * 0.12, 1.2)))
    outside = range(-6, position - 1, -2) if position <= -6 else range(6, position + 1, 2)
    for line in outside if abs(position) >= 6 else ():
        ledger = y_of(line, top) * z
        painter.drawLine(
            QPointF((box.left - 0.35) * z, ledger), QPointF((box.right + 0.35) * z, ledger)
        )
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(colour)
    painter.drawEllipse(QRectF(box.left * z, (y - height / 2) * z, width * z, height * z))


def _paint_crossing_ghost(painter: QPainter, layout: Layout, zoom: float, drag: NoteDrag) -> None:
    """The head of a note going to its other staff, drawn there at the pitch it lands on."""
    box = next(
        (
            b
            for b, event_id, note in layout.targets
            if (event_id, note) == (drag.event_id, drag.note)
        ),
        None,
    )
    if box is None:
        return
    system = layout.systems[drag.system]
    row = next(
        (i for i, n in enumerate(system.staff_numbers) if n == drag.cross),
        None,
    )
    if row is None:
        return
    _ghost_head(painter, zoom, box, system.staff_tops[row], drag.landing)


# Effects --------------------------------------------------------------------------------------


def paint_bursts(
    painter: QPainter,
    layout: Layout,
    zoom: float,
    pane: Pane,
    practice: PracticeDisplay,
    view: QRectF,
) -> None:
    """Burst the notes just hit, every chosen effect at once, free to fly past the lines.

    They are clipped to the sheet in page mode and to the view otherwise, not to the
    pane's lines, and drawn only by the pane whose lines hold the note.
    """
    bursts = practice.bursts()
    if not bursts:
        return
    z = zoom
    palette = theme.score_theme()
    painter.save()
    painter.setClipRect(pane.sheet if pane.sheet is not None else view)
    painter.translate(pane.dx, pane.dy)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    for event_id, progress, verdict in bursts:
        box = layout.boxes.get(event_id)
        if box is None or not pane.top <= (box.top + box.bottom) / 2 <= pane.bottom:
            continue
        cx = (box.left + box.right) / 2 * z
        cy = (box.top + box.bottom) / 2 * z
        radius = max((box.right - box.left) / 2, BURST_HEAD) * z
        burst = burst_effects.Burst(
            QPointF(cx, cy), radius, progress, verdicts.verdict_colour(palette, verdict), event_id
        )
        burst_effects.paint(painter, practice.effects, burst)
    painter.restore()
