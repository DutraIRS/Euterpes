"""The tuner's dial: a wheel of notes round a needle, with its round buttons.

The outer ring is the volvelle: the note in the visor at the top is the one chosen, and the
notes a semitone either side sit at 45 degrees. It is turned with the mouse, the arrow keys
(left and right a semitone, up and down an octave) or the step buttons; a wheel locked on a goal
note does not turn. Inside it the needle shows how many cents the sound is from that note, with
a green zone of 5 cents either side. The Listen button sits in the hub.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPolygonF,
    QResizeEvent,
)
from PySide6.QtWidgets import QPushButton, QSizePolicy, QWidget

from euterpes.core.tuning import IN_TUNE_CENTS, TunerReading, spellings
from euterpes.i18n import _
from euterpes.ui import icons, names, theme

SPOKE_DEGREES = 90.0
"""The angle between two neighbouring notes of the wheel."""

RING_DEGREES = 100.0
"""How far the wheel reaches either side of the top."""

RING_INNER = 0.66
"""The inner edge of the wheel, as a share of the dial's radius."""

SWEEP_DEGREES = SPOKE_DEGREES / 2
"""How far the needle leans at 50 cents: halfway to the neighbouring semitone."""

GAUGE_RADIUS = 0.60
"""The radius of the cents arc, as a share of the dial's radius."""

HUB_RADIUS = 0.20
"""The radius of the Listen button, as a share of the dial's radius."""

KEYS = {
    Qt.Key.Key_Left: -1,
    Qt.Key.Key_Right: 1,
    Qt.Key.Key_Down: -12,
    Qt.Key.Key_Up: 12,
    Qt.Key.Key_PageDown: -12,
    Qt.Key.Key_PageUp: 12,
}
"""The keys that turn the wheel, and by how many semitones."""


def spelled(midi: int) -> list[str]:
    """A note's names with their octaves, as chosen in Options, the plain name first."""
    ordered = sorted(spellings(midi), key=lambda item: len(item[0]) > 1)
    return [names.display(f"{name}{octave}") for name, octave in ordered]


def label(midi: int) -> str:
    """A note's name and octave in one element, its other spelling after a slash: C4/B♯3."""
    return "/".join(spelled(midi))


class ListenButton(QPushButton):
    """The round button in the dial's hub that starts and stops listening."""

    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(text)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint a ringed disc with a microphone over the button's words."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        current = theme.current()
        side = min(self.width(), self.height())
        disc = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)
        ring = max(3.0, side / 28)
        on = self.isChecked()
        fill = current.q("accent" if on else "surface_alt")
        if self.underMouse() and not on:
            fill = current.q("hover" if current.q("hover").alpha() == 255 else "surface_alt")
        painter.setBrush(fill)
        edge = current.q("text" if self.hasFocus() else "accent")
        painter.setPen(QPen(edge, ring))
        painter.drawEllipse(disc.adjusted(ring, ring, -ring, -ring))
        ink = current.q("on_accent" if on else "accent")
        glyph = max(int(side * 0.25), 14)
        spot = QRect(
            int(disc.center().x() - glyph / 2), int(disc.top() + side * 0.14), glyph, glyph
        )
        icons.icon("mic", ink.name(), size=glyph).paint(painter, spot)
        font = QFont()
        font.setPixelSize(max(11, int(side * 0.11)))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(ink)
        label = self.text()
        spaces = [i for i, ch in enumerate(label) if ch == " "]
        if spaces:
            split = min(spaces, key=lambda i: abs(i - len(label) / 2))
            label = f"{label[:split]}\n{label[split + 1 :]}"
        words = QRectF(disc.left() + ring, disc.top() + side * 0.43, side - 2 * ring, side * 0.44)
        flags = int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        painter.drawText(words, flags, label)
        painter.end()


class StepButton(QPushButton):
    """A round button with one chevron for a semitone, or two for an octave."""

    def __init__(self, semitones: int, tip: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.semitones = semitones
        self.setToolTip(tip)
        self.setAccessibleName(tip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAutoRepeat(True)
        side = 56 if abs(semitones) > 1 else 46
        # The stylesheet sizes push buttons for words; this one is a plain disc.
        self.setStyleSheet(
            f"QPushButton {{ min-width: {side}px; max-width: {side}px;"
            f" min-height: {side}px; max-height: {side}px; padding: 0; border: none; }}"
        )

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the disc and its chevrons, pointing down the scale or up it."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        current = theme.current()
        painter.setBrush(current.q("window" if self.isDown() else "surface_alt"))
        edge = "accent" if self.underMouse() or self.hasFocus() else "border_strong"
        painter.setPen(QPen(current.q(edge), 1.5))
        painter.drawEllipse(QRectF(self.rect()).adjusted(1, 1, -1, -1))
        ink = current.q("text" if self.isEnabled() else "text_muted")
        painter.setPen(
            QPen(
                ink, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin
            )
        )
        way = 1.0 if self.semitones > 0 else -1.0
        centre = QPointF(self.width() / 2, self.height() / 2)
        reach = self.width() * 0.11
        for offset in (-reach * 0.8, reach * 0.8) if abs(self.semitones) > 1 else (0.0,):
            x = centre.x() + offset
            painter.drawPolyline(
                QPolygonF(
                    [
                        QPointF(x - way * reach / 2, centre.y() - reach),
                        QPointF(x + way * reach / 2, centre.y()),
                        QPointF(x - way * reach / 2, centre.y() + reach),
                    ]
                )
            )
        painter.end()


class TunerDial(QWidget):
    """The wheel of notes, the needle inside it and the Listen button in its hub."""

    chosen = Signal(int)
    """The wheel turned to a MIDI number, by the mouse, a key or a button."""

    def __init__(self, listen: ListenButton | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.midi = 69
        """The note in the visor: A4 until chosen."""
        self.locked = False
        """Whether the wheel is set on its goal note and no longer turns."""
        self.reading: TunerReading | None = None
        self.needle = 0.0
        """The cents the needle shows, eased towards the reading."""
        self.listen = listen
        self._grab: float | None = None
        self._turned = 0.0
        self._moved = False
        if listen is not None:
            listen.setParent(self)
        self.setMinimumSize(420, 270)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(_("Note wheel"))
        self.setToolTip(_("Turn the wheel with the mouse, the arrow keys or the buttons"))

    # Geometry -------------------------------------------------------------------------------

    def radius(self) -> float:
        """The outer radius of the wheel, in pixels: the largest that fits."""
        across = (self.width() / 2 - 4) / math.sin(math.radians(RING_DEGREES))
        down = (self.height() - 12) / (1.0 + HUB_RADIUS)
        return max(min(across, down), 10.0)

    def centre(self) -> QPointF:
        """The point the wheel and the needle turn about."""
        radius = self.radius()
        tall = radius * (1.0 + HUB_RADIUS)
        return QPointF(self.width() / 2, (self.height() - tall) / 2 + radius)

    def _at(self, share: float, degrees: float) -> QPointF:
        """The point at a share of the radius, ``degrees`` clockwise from straight up."""
        centre, reach = self.centre(), self.radius() * share
        angle = math.radians(degrees)
        return QPointF(centre.x() + reach * math.sin(angle), centre.y() - reach * math.cos(angle))

    def _box(self, share: float) -> QRectF:
        centre, reach = self.centre(), self.radius() * share
        return QRectF(centre.x() - reach, centre.y() - reach, 2 * reach, 2 * reach)

    def _sector(self, inner: float, outer: float, start: float, end: float) -> QPainterPath:
        path = QPainterPath()
        path.arcMoveTo(self._box(outer), 90 - start)
        path.arcTo(self._box(outer), 90 - start, start - end)
        path.arcTo(self._box(inner), 90 - end, end - start)
        path.closeSubpath()
        return path

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt's name
        """Keep the Listen button in the hub."""
        super().resizeEvent(event)
        if self.listen is not None:
            side = int(self.radius() * HUB_RADIUS * 2)
            centre = self.centre()
            self.listen.setGeometry(
                int(centre.x() - side / 2), int(centre.y() - side / 2), side, side
            )

    # Turning --------------------------------------------------------------------------------

    def show_note(self, midi: int) -> None:
        """Turn the wheel to a note, without saying so: the chooser already knows."""
        if midi != self.midi:
            self.midi = midi
            self.update()

    def step(self, semitones: int) -> None:
        """Turn the wheel by some semitones, unless it is locked."""
        if self.locked:
            return
        midi = min(max(self.midi + semitones, 0), 127)
        if midi != self.midi:
            self.midi = midi
            self.update()
            self.chosen.emit(midi)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt's name
        """Arrow keys and page keys turn the wheel; other keys are left alone."""
        steps = KEYS.get(Qt.Key(event.key()))
        if steps is None:
            super().keyPressEvent(event)
            return
        self.step(steps)

    def _angle_of(self, point: QPointF) -> float:
        centre = self.centre()
        return math.degrees(math.atan2(point.x() - centre.x(), centre.y() - point.y()))

    def _on_ring(self, point: QPointF) -> bool:
        centre = self.centre()
        away = math.hypot(point.x() - centre.x(), point.y() - centre.y()) / self.radius()
        return RING_INNER <= away <= 1.04 and abs(self._angle_of(point)) <= RING_DEGREES

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Take hold of the wheel."""
        if event.button() is not Qt.MouseButton.LeftButton or self.locked:
            return
        if self._on_ring(event.position()):
            self.setFocus()
            self._grab = self._angle_of(event.position())
            self._turned, self._moved = 0.0, False
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Turn the wheel with the mouse; a note passes into the visor every 60 degrees."""
        if self._grab is None:
            return
        angle = self._angle_of(event.position())
        self._turned += angle - self._grab
        self._grab = angle
        self._moved = self._moved or abs(self._turned) > 3.0
        steps = round(self._turned / SPOKE_DEGREES)
        if steps:
            self._turned -= steps * SPOKE_DEGREES
            self.step(-steps)  # turning clockwise brings the lower note to the top
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Let go: the wheel settles on its note; a click beside the visor turns to that note."""
        if self._grab is None:
            return
        self._grab, self._turned = None, 0.0
        self.unsetCursor()
        if not self._moved:
            self.step(round(self._angle_of(event.position()) / SPOKE_DEGREES))
        self.update()

    # Painting -------------------------------------------------------------------------------

    def _colour(self) -> QColor:
        """The colour of the needle and the visor: green in tune, accent off it, muted idle."""
        current = theme.current()
        if self.reading is None:
            return current.q("text_muted")
        return current.q("success" if abs(self.needle) <= IN_TUNE_CENTS else "accent")

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the wheel and its notes, the cents arc and the needle."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        self._wheel(painter)
        self._notes(painter)
        self._cents_arc(painter)
        self._needle(painter)
        painter.end()

    def _wheel(self, painter: QPainter) -> None:
        current = theme.current()
        ring = self._sector(RING_INNER, 1.0, -RING_DEGREES, RING_DEGREES)
        painter.setPen(QPen(current.q("border_strong"), 1.2))
        painter.setBrush(current.q("window"))
        painter.drawPath(ring)
        half = SPOKE_DEGREES / 2
        visor = self._sector(RING_INNER, 1.0, -half, half)
        tint = self._colour()
        tint.setAlpha(46)
        painter.setBrush(tint)
        painter.setPen(QPen(self._colour(), 2.2 if self.locked else 1.2))
        painter.drawPath(visor)
        for tick in range(-10, 11):
            degrees = tick * SPOKE_DEGREES / 6 + self._turned
            if abs(degrees) >= RING_DEGREES - 1:
                continue
            major = tick % 6 == 0
            painter.setPen(QPen(current.q("text_muted"), 2.0 if major else 1.0))
            painter.drawLine(self._at(0.93 if major else 0.955, degrees), self._at(0.985, degrees))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._colour())
        tip = self._at(RING_INNER + 0.002, 0.0)
        size = self.radius() * 0.018
        painter.drawPolygon(
            QPolygonF([tip, tip + QPointF(-size, -size * 1.4), tip + QPointF(size, -size * 1.4)])
        )

    def _write(
        self, painter: QPainter, spot: QPointF, text: str, share: float, bold: bool = False
    ) -> None:
        """Write words centred on a point, ``share`` of the radius high."""
        font = QFont()
        # Segoe UI draws the flat sign a whole letter wide; its Symbol face sets it close.
        font.setFamilies(["Segoe UI Symbol", font.family()])
        font.setPixelSize(max(10, int(self.radius() * share)))
        font.setBold(bold)
        painter.setFont(font)
        wide, high = self.radius() * 0.8, self.radius() * share * 1.5
        box = QRectF(spot.x() - wide / 2, spot.y() - high / 2, wide, high)
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)

    def _notes(self, painter: QPainter) -> None:
        current = theme.current()
        painter.save()
        painter.setClipPath(self._sector(RING_INNER, 1.0, -RING_DEGREES, RING_DEGREES))
        for offset in range(-2, 3):
            midi = self.midi + offset
            degrees = offset * SPOKE_DEGREES + self._turned
            if not 0 <= midi <= 127 or abs(degrees) > RING_DEGREES:
                continue
            if offset == 0:
                continue
            painter.setPen(current.q("text_secondary"))
            parts = spelled(midi)
            high = self.radius() * 0.082
            top = self._at(0.82, degrees) - QPointF(0.0, high * (len(parts) - 1) / 2)
            for line, text in enumerate(parts):
                self._write(painter, top + QPointF(0.0, high * line), text, 0.062)
        painter.restore()
        painter.setPen(current.q("text"))
        chosen = " / ".join(spelled(self.midi))
        self._write(painter, self._at(0.84, 0.0), chosen, 0.082, bold=True)
        if self.reading is not None:
            painter.setPen(self._colour())
            detail = f"{self.needle:+.0f} ¢  ·  {self.reading.frequency:.1f} Hz"
            self._write(painter, self._at(0.752, 0.0), detail, 0.046)

    def _cents_arc(self, painter: QPainter) -> None:
        current = theme.current()
        zone = IN_TUNE_CENTS / 50 * SWEEP_DEGREES
        wide, low = 0.045, GAUGE_RADIUS - 0.045
        for start, end, role, alpha in (
            (-SWEEP_DEGREES, -zone, "warning", 70),
            (zone, SWEEP_DEGREES, "warning", 70),
            (-zone, zone, "success", 255),
        ):
            colour = current.q(role)
            colour.setAlpha(alpha)
            painter.setPen(QPen(current.q(role), 1.0))
            painter.setBrush(colour)
            painter.drawPath(self._sector(low, low + wide, start, end))
        painter.setPen(current.q("text_secondary"))
        for cents in (-50, -30, -10, 10, 30, 50):
            degrees = cents / 50 * SWEEP_DEGREES
            self._write(painter, self._at(low - 0.06, degrees), f"{cents:+d}", 0.042)
        self._write(painter, self._at(GAUGE_RADIUS + 0.05, 0.0), "0", 0.042)

    def _needle(self, painter: QPainter) -> None:
        degrees = max(min(self.needle, 50.0), -50.0) / 50.0 * SWEEP_DEGREES
        root = HUB_RADIUS + 0.015
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._colour())
        painter.drawPolygon(
            QPolygonF(
                [
                    self._at(root, degrees - 3.0),
                    self._at(GAUGE_RADIUS + 0.005, degrees),
                    self._at(root, degrees + 3.0),
                ]
            )
        )
