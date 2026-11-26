"""The note wheel of the tuner: the note to tune to, slid under a visor.

The note in the visor's middle is the one chosen. The notes a semitone either side show at
45 degrees, as on a volvelle, so the next note is always in sight. It is slid with the mouse,
the arrow keys (left and right a semitone, up and down an octave) or the step buttons beside it.
A locked wheel, one whose note is set as the goal, ignores all of these.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QFont, QKeyEvent, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from euterpes.core.tuning import spellings
from euterpes.i18n import _
from euterpes.ui import names, theme

SPOKE_DEGREES = 45.0
"""How far the neighbouring notes sit from the visor's middle, on the wheel."""

PIXELS_PER_STEP = 18.0
"""How far the mouse must slide, in pixels, to move the wheel a semitone."""

KEYS = {
    Qt.Key.Key_Left: -1,
    Qt.Key.Key_Right: 1,
    Qt.Key.Key_Down: -12,
    Qt.Key.Key_Up: 12,
    Qt.Key.Key_PageDown: -12,
    Qt.Key.Key_PageUp: 12,
}
"""The keys that slide the wheel, and by how many semitones."""


def label(midi: int) -> str:
    """A note's name and octave in one element, with its other spelling after a slash: C4/B♯3."""
    return "/".join(names.display(f"{name}{octave}") for name, octave in spellings(midi))


class Volvelle(QWidget):
    """A visor over a wheel of notes; the note under the middle is the one chosen."""

    chosen = Signal(int)
    """The wheel moved to a MIDI number, by a slide, a key or a button."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.midi = 69
        """The note in the visor's middle: A4 until chosen."""
        self.locked = False
        """Whether the wheel is set on its goal note and no longer slides."""
        self._dragged: float | None = None
        self._carried = 0.0
        self.setMinimumSize(300, 110)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setAccessibleName(_("Note wheel"))
        self.setToolTip(_("Slide the wheel, or use the arrow keys and the buttons beside it"))

    def show_note(self, midi: int) -> None:
        """Turn the wheel to a note, without saying so: the chooser already knows."""
        if midi != self.midi:
            self.midi = midi
            self.update()

    def step(self, semitones: int) -> None:
        """Slide the wheel by some semitones, unless it is locked."""
        if self.locked:
            return
        midi = min(max(self.midi + semitones, 0), 127)
        if midi != self.midi:
            self.midi = midi
            self.update()
            self.chosen.emit(midi)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt's name
        """Arrow keys and page keys slide the wheel; other keys are left alone."""
        steps = KEYS.get(Qt.Key(event.key()))
        if steps is None:
            super().keyPressEvent(event)
            return
        self.step(steps)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Take hold of the wheel where the mouse presses it."""
        if event.button() is Qt.MouseButton.LeftButton and not self.locked:
            self._dragged = event.position().x()
            self._carried = 0.0
            self.setFocus()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Sliding right raises the wheel, sliding left lowers it, a semitone per step."""
        if self._dragged is None or not event.buttons() & Qt.MouseButton.LeftButton:
            return
        here = event.position().x()
        self._carried += here - self._dragged
        self._dragged = here
        steps = int(self._carried / PIXELS_PER_STEP)
        if steps:
            self._carried -= steps * PIXELS_PER_STEP
            self.step(steps)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Let go of the wheel."""
        self._dragged = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def _spot(self, offset: int) -> QPointF:
        """Where a neighbour of the middle note sits on the wheel's arc, in pixels."""
        height = self.height()
        radius = min(height * 0.62, self.width() * 0.3)
        centre = QPointF(self.width() / 2, height * 0.98)
        angle = math.radians(offset * SPOKE_DEGREES)
        return QPointF(centre.x() + radius * math.sin(angle), centre.y() - radius * math.cos(angle))

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the visor, the middle note in it and the neighbours on the wheel."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        current = theme.current()
        height = self.height()
        visor = QRectF(self.width() / 2 - height * 0.5, 4, height, height * 0.4)
        painter.setPen(QPen(current.q("border_strong"), 1.5))
        painter.setBrush(current.q("surface_alt"))
        painter.drawRoundedRect(visor, 8, 8)
        for offset in (-1, 0, 1):
            spot = self._spot(offset)
            middle = offset == 0
            font = QFont()
            font.setPixelSize(max(11, int(height * (0.2 if middle else 0.14))))
            font.setBold(middle)
            painter.setFont(font)
            painter.setPen(current.q("text" if middle else "text_muted"))
            text = label(self.midi + offset)
            box = QRectF(
                spot.x() - height * 1.0, spot.y() - height * 0.1, height * 2.0, height * 0.2
            )
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)
        painter.end()
