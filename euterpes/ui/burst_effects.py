"""The bursts of a note you hit while practicing, painted with QPainter.

The halo and the glow take the colour of the verdict (green in time, amber early or late), so
they say how the note went. The particles (sparks, stars, hearts and fireworks) shine in every
colour: each has a white-hot core and a bright hue, and the hues turn from one note to the next.
Fireworks shoot up from the note, spread, and fall away along parabolas as if under gravity,
each spark trailing light behind it.

Each function takes the note's centre and radius in pixels and the burst's progress: 0 when the
note is hit, 1 when the ordinary effects are spent. Fireworks fly on to :data:`FIREWORK_LIFE`.
"""

from __future__ import annotations

import math
from collections.abc import Collection
from dataclasses import dataclass

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPen, QPolygonF, QRadialGradient

SPARKS = 12
"""How many sparks fly from a note you hit."""

FIREWORKS = 16
"""How many sparks a firework throws."""

FIREWORK_LIFE = 1.9
"""How long fireworks fly, in units of an ordinary burst's life."""

GOLDEN = 0.618034
"""Turns the hue from one note to the next, so neighbours never share a colour."""

_TRAIL = 5


def lifetime(effects: Collection[str]) -> float:
    """How long a burst lasts with these effects, in units of an ordinary burst."""
    return FIREWORK_LIFE if "fireworks" in effects else 1.0


PALETTES: dict[str, tuple[str, ...]] = {
    "warm": ("#ff4d4d", "#ff8a3d", "#ffc233", "#ff6fa5"),
    "cool": ("#4cc3ff", "#5b8cff", "#8f6bff", "#3fe0c5"),
    "pastel": ("#ffb3c1", "#ffd6a5", "#fdffb6", "#caffbf", "#9bf6ff", "#bdb2ff"),
    "gold": ("#ffd700", "#ffbf00", "#fff3a3", "#ffe066"),
}
"""The ready-made palettes of the particles; ``rainbow`` (no palette) and ``custom`` are the
other two choices of Options."""

_palette: tuple[QColor, ...] = ()


def use_palette(colours: Collection[str]) -> None:
    """Colour the particles from these colours in turn; none brings back the rainbow."""
    global _palette
    _palette = tuple(QColor(colour) for colour in colours if QColor.isValidColorName(colour))


def hue(seed: int, index: int, count: int) -> QColor:
    """A bright colour for particle ``index`` of ``count`` around the note ``seed``."""
    if _palette:
        return QColor(_palette[(seed + index) % len(_palette)])
    turn = (seed * GOLDEN + index / max(count, 1)) % 1.0
    return QColor.fromHsvF(turn, 0.85, 1.0)


def faded(colour: QColor, alpha: float) -> QColor:
    """``colour`` at an opacity from 0 to 1."""
    found = QColor(colour)
    found.setAlphaF(max(0.0, min(1.0, alpha)))
    return found


@dataclass(frozen=True, slots=True)
class Burst:
    """One note being burst.

    Attributes:
        centre: The note's centre, in pixels.
        radius: Its radius, in pixels.
        progress: How far the burst has gone (see the module's words).
        verdict: The colour of how the note went.
        seed: What turns the hues from one note to the next.
    """

    centre: QPointF
    radius: float
    progress: float
    verdict: QColor
    seed: int


def paint(painter: QPainter, effects: Collection[str], burst: Burst) -> None:
    """Paint every chosen effect of one burst."""
    centre, radius, progress = burst.centre, burst.radius, burst.progress
    verdict, seed = burst.verdict, burst.seed
    pen = max(1.5, radius * 0.2)
    if progress < 1.0:
        if "glow" in effects:
            _glow(painter, centre, radius, progress, verdict)
        if "halo" in effects:
            _halo(painter, centre, radius, progress, verdict, pen)
        if "sparks" in effects:
            _sparks(painter, centre, radius, progress, pen, seed)
        if "stars" in effects:
            _stars(painter, centre, radius, progress, seed)
        if "hearts" in effects:
            _hearts(painter, centre, radius, progress, seed)
    if "fireworks" in effects:
        _fireworks(painter, centre, radius, progress / FIREWORK_LIFE, pen, seed)


def _halo(
    painter: QPainter, centre: QPointF, r: float, p: float, colour: QColor, pen: float
) -> None:
    """An expanding ring that fades as it grows, with a white inner edge."""
    ring = r * (1.2 + p * 3.0)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(faded(colour, 0.8 * (1.0 - p)), pen * (1.8 - p)))
    painter.drawEllipse(centre, ring, ring)
    painter.setPen(QPen(faded(QColor("white"), 0.6 * (1.0 - p)), pen * 0.45))
    painter.drawEllipse(centre, ring, ring)


def _glow(painter: QPainter, centre: QPointF, r: float, p: float, colour: QColor) -> None:
    """A soft light around the note that swells and fades, white at its heart."""
    size = r * (2.0 + 1.2 * math.sin(math.pi * p))
    gradient = QRadialGradient(centre, size)
    gradient.setColorAt(0.0, faded(QColor("white"), 0.55 * (1.0 - p)))
    gradient.setColorAt(0.25, faded(colour, 0.55 * (1.0 - p)))
    gradient.setColorAt(1.0, faded(colour, 0.0))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(gradient))
    painter.drawEllipse(centre, size, size)


def _streak(painter: QPainter, start: QPointF, end: QPointF, colour: QColor, pen: float) -> None:
    """A line of light: a coloured stroke with a white-hot core."""
    painter.setPen(QPen(colour, pen * 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(start, end)
    core = faded(QColor("white"), colour.alphaF())
    painter.setPen(QPen(core, pen * 0.55, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(start, end)


def _sparks(painter: QPainter, centre: QPointF, r: float, p: float, pen: float, seed: int) -> None:
    """Sparks of every colour flying out from the note, slowing and fading as they go."""
    flight = 1.0 - (1.0 - p) ** 2  # fast at first, then slowing
    for i in range(SPARKS):
        angle = i * math.tau / SPARKS + (0.35 if i % 2 else 0.0)
        reach = r * (1.0 + flight * (3.2 if i % 2 else 4.2))
        tail = max(reach - r * (1.4 * (1.0 - p) + 0.3), r)
        direction = QPointF(math.cos(angle), math.sin(angle))
        colour = faded(hue(seed, i, SPARKS), 0.95 * (1.0 - p))
        _streak(painter, centre + direction * tail, centre + direction * reach, colour, pen)


def _shiny(centre: QPointF, size: float, colour: QColor) -> QBrush:
    """A fill that is white where light strikes it, top left, and coloured elsewhere."""
    gradient = QRadialGradient(centre + QPointF(-size * 0.3, -size * 0.3), size * 1.2)
    gradient.setColorAt(0.0, faded(QColor("white"), colour.alphaF()))
    gradient.setColorAt(0.45, colour)
    gradient.setColorAt(1.0, colour.darker(130))
    return QBrush(gradient)


def _stars(painter: QPainter, centre: QPointF, r: float, p: float, seed: int) -> None:
    """Shiny five-point stars of many colours that wheel out around the note and twinkle."""
    painter.setPen(Qt.PenStyle.NoPen)
    twinkle = 0.85 + 0.15 * math.sin(p * math.tau * 3)
    for i in range(5):
        angle = i * math.tau / 5 + p * math.pi * 0.6 - math.pi / 2
        at = centre + QPointF(math.cos(angle), math.sin(angle)) * r * (1.6 + p * 2.6)
        size = r * twinkle * (1.0 - p * 0.35)
        colour = faded(hue(seed, i, 5), 0.95 * (1.0 - p))
        painter.setBrush(_shiny(at, size, colour))
        painter.drawPolygon(_star(at, size))
        _glint(painter, at, size * 0.9, 1.0 - p)


def _glint(painter: QPainter, at: QPointF, size: float, alpha: float) -> None:
    """A four-pointed sparkle of white light."""
    painter.setPen(QPen(faded(QColor("white"), alpha), max(size * 0.08, 1.0)))
    painter.drawLine(at - QPointF(size, 0), at + QPointF(size, 0))
    painter.drawLine(at - QPointF(0, size), at + QPointF(0, size))
    painter.setPen(Qt.PenStyle.NoPen)


def _hearts(painter: QPainter, centre: QPointF, r: float, p: float, seed: int) -> None:
    """Shiny hearts of many colours that float up from the note, swaying, and fade."""
    painter.setPen(Qt.PenStyle.NoPen)
    for i in range(3):
        sway = math.sin(p * math.tau + i) * r * 0.35
        at = centre + QPointF((i - 1) * r * 1.5 + sway, -r * (0.8 + p * (3.6 + 0.6 * (i % 2))))
        size = r * 1.15 * (1.0 - p * 0.3)
        painter.setBrush(_shiny(at, size, faded(hue(seed, i, 3), 0.9 * (1.0 - p))))
        _heart(painter, at, size)


def _fireworks(
    painter: QPainter, centre: QPointF, r: float, p: float, pen: float, seed: int
) -> None:
    """Sparks shot upwards that spread, arc over and fall along parabolas, trailing light.

    Each spark leaves at its own angle within 70 degrees of straight up and its own speed;
    gravity bends it over at about two fifths of the flight and pulls it down past the note.
    """
    if p <= 0.0 or p >= 1.0:
        return
    if p < 0.12:  # the flash of the launch
        flash = QRadialGradient(centre, r * 2.2)
        flash.setColorAt(0.0, faded(QColor("white"), 1.0 - p / 0.12))
        flash.setColorAt(1.0, faded(QColor("white"), 0.0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(flash))
        painter.drawEllipse(centre, r * 2.2, r * 2.2)
    for i in range(FIREWORKS):
        lean = math.radians(-70 + 140 * i / (FIREWORKS - 1))
        speed = r * (26.0 + 8.0 * ((i * 7 + seed) % 5) / 4)
        colour = hue(seed, i, FIREWORKS)
        trail = [_flight(centre, lean, speed, max(p - k * 0.025, 0.0)) for k in range(_TRAIL)]
        for k in range(_TRAIL - 1, 0, -1):
            alpha = (1.0 - p * p) * (1.0 - k / _TRAIL)
            _streak(painter, trail[k], trail[k - 1], faded(colour, alpha), pen * (1 - k / 8))
        _glint(painter, trail[0], pen * 1.6, 1.0 - p)


def _flight(centre: QPointF, lean: float, speed: float, t: float) -> QPointF:
    """Where a firework spark is at time ``t`` of its flight (0 to 1): up, over and down."""
    rise = speed * math.cos(lean)
    gravity = rise / 0.42 + speed * 0.5  # at the top a little before halfway, then falling
    return centre + QPointF(speed * 0.45 * math.sin(lean) * t, -rise * t + gravity * t * t / 2)


def _star(centre: QPointF, radius: float) -> QPolygonF:
    """A five-point star around ``centre``."""
    points = []
    for i in range(10):
        angle = i * math.pi / 5 - math.pi / 2
        reach = radius if i % 2 == 0 else radius * 0.4
        points.append(centre + QPointF(math.cos(angle), math.sin(angle)) * reach)
    return QPolygonF(points)


def _heart(painter: QPainter, centre: QPointF, s: float) -> None:
    """A heart made of two circles and a triangle."""
    painter.drawEllipse(centre + QPointF(-s * 0.3, -s * 0.2), s * 0.35, s * 0.35)
    painter.drawEllipse(centre + QPointF(s * 0.3, -s * 0.2), s * 0.35, s * 0.35)
    painter.drawPolygon(
        QPolygonF(
            [
                centre + QPointF(-s * 0.65, -s * 0.1),
                centre + QPointF(s * 0.65, -s * 0.1),
                centre + QPointF(0, s * 0.6),
            ]
        )
    )
