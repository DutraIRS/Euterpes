"""A piano keyboard on screen: it shows what is held and what to play, and it can be played.

Play it with the mouse, or with the computer keys while it has the focus: the middle row is
the white keys from C (A S D F G H J K L ; ') and the row above holds the black keys
(W E T Y U O P), as in many music programs. Z and X move the octave down and up.
"""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFocusEvent,
    QFont,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

from euterpes.core.tuning import note_name
from euterpes.i18n import _
from euterpes.ui import names, theme

LOWEST, HIGHEST = 36, 96
"""The keys shown: C2 to C7, five octaves."""

COMPUTER_KEYS = {
    Qt.Key.Key_A: 0, Qt.Key.Key_W: 1, Qt.Key.Key_S: 2, Qt.Key.Key_E: 3, Qt.Key.Key_D: 4,
    Qt.Key.Key_F: 5, Qt.Key.Key_T: 6, Qt.Key.Key_G: 7, Qt.Key.Key_Y: 8, Qt.Key.Key_H: 9,
    Qt.Key.Key_U: 10, Qt.Key.Key_J: 11, Qt.Key.Key_K: 12, Qt.Key.Key_O: 13, Qt.Key.Key_L: 14,
    Qt.Key.Key_P: 15, Qt.Key.Key_Semicolon: 16, Qt.Key.Key_Apostrophe: 17,
}  # fmt: skip
"""Semitones above the C of the computer octave, by key."""

_BLACK = {1, 3, 6, 8, 10}
VELOCITY = 96
WALL_AT = 65
"""The F the separator wall stands before: the E4/F4 seam of the 61 keys, hands either side."""


def is_black(pitch: int) -> bool:
    """Whether a MIDI number is a black key."""
    return pitch % 12 in _BLACK


class PianoKeyboard(QWidget):
    """Five octaves of piano keys."""

    note = Signal(int, int)
    """A key pressed (pitch, velocity) or released (pitch, 0)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._held: set[int] = set()
        self._shown: frozenset[int] = frozenset()
        self._hints: frozenset[int] = frozenset()
        self._mouse_key: int | None = None
        self._typed: dict[int, int] = {}
        self.octave = 60
        """The C that the A key plays."""
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumHeight(90)
        self.setMaximumHeight(150)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setToolTip(
            _("Play with the mouse, or with the keys from A to K. Z and X change the octave.")
        )

    # What it shows -----------------------------------------------------------------------------

    def set_shown(self, pitches: Iterable[int]) -> None:
        """Show keys held on another instrument, such as a MIDI keyboard."""
        shown = frozenset(pitches)
        if shown != self._shown:
            self._shown = shown
            self.update()

    def set_hints(self, pitches: Iterable[int]) -> None:
        """Light up the keys the music waits for."""
        hints = frozenset(pitches)
        if hints != self._hints:
            self._hints = hints
            self.update()

    def release_all(self) -> None:
        """Let go of every key held here."""
        for pitch in sorted(self._held):
            self.note.emit(pitch, 0)
        self._held.clear()
        self._typed.clear()
        self._mouse_key = None
        self.update()

    # Geometry --------------------------------------------------------------------------------

    def _white_keys(self) -> list[int]:
        return [pitch for pitch in range(LOWEST, HIGHEST + 1) if not is_black(pitch)]

    def key_rect(self, pitch: int) -> QRectF:
        """Where a key is drawn."""
        whites = self._white_keys()
        width = self.width() / len(whites)
        if not is_black(pitch):
            return QRectF(whites.index(pitch) * width, 0, width, self.height() - 1)
        left = whites.index(pitch - 1) * width
        return QRectF(left + width * 0.68, 0, width * 0.64, self.height() * 0.62)

    def key_at(self, x: float, y: float) -> int | None:
        """The key under a point: black keys first, as they lie on top."""
        for pitch in range(LOWEST, HIGHEST + 1):
            if is_black(pitch) and self.key_rect(pitch).contains(x, y):
                return pitch
        for pitch in self._white_keys():
            if self.key_rect(pitch).contains(x, y):
                return pitch
        return None

    def wall_x(self) -> float:
        """The x of the separator wall between the hands, before the F of the middle."""
        whites = self._white_keys()
        return whites.index(WALL_AT) * self.width() / len(whites)

    # Painting --------------------------------------------------------------------------------

    def _fill(self, pitch: int) -> QColor:
        current = theme.current()
        if pitch in self._held or pitch in self._shown:
            return current.q("accent")
        if pitch in self._hints:
            colour = current.q("success")
            colour.setAlpha(170)
            return colour
        return QColor("#1d1d22") if is_black(pitch) else QColor("#fbfbf8")

    @staticmethod
    def octave_label(pitch: int) -> str:
        """The name a C key carries, in the naming system Options chose: C2, or Do2."""
        name, octave = note_name(pitch)
        return names.display(f"{name}{octave}")

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the white keys, then the black keys over them."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        border = QPen(QColor("#6b6b70"), 1)
        label = QFont()
        label.setPixelSize(max(9, int(self.key_rect(LOWEST).width() * 0.42)))
        painter.setFont(label)
        for pitch in self._white_keys():
            rect = self.key_rect(pitch)
            painter.setPen(border)
            painter.setBrush(self._fill(pitch))
            painter.drawRoundedRect(rect.adjusted(0.5, -3, -0.5, 0), 3, 3)
            if pitch % 12 == 0:
                painter.setPen(QColor("#77777c"))
                painter.drawText(
                    rect.adjusted(0, 0, 0, -4),
                    Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
                    self.octave_label(pitch),
                )
        for pitch in range(LOWEST, HIGHEST + 1):
            if is_black(pitch):
                painter.setPen(border)
                painter.setBrush(self._fill(pitch))
                painter.drawRoundedRect(self.key_rect(pitch).adjusted(0, -3, 0, 0), 2, 2)
        wall = self.wall_x()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#3a3a40"))
        painter.drawRect(QRectF(wall - 2.5, 0, 5, self.height()))
        painter.setBrush(QColor("#6b6b70"))
        painter.drawRect(QRectF(wall - 1.5, 0, 1.5, self.height()))
        painter.drawRect(QRectF(wall, 0, 1.5, self.height()))
        painter.end()

    # Playing ---------------------------------------------------------------------------------

    def _press(self, pitch: int) -> None:
        if pitch not in self._held:
            self._held.add(pitch)
            self.note.emit(pitch, VELOCITY)
            self.update()

    def _release(self, pitch: int) -> None:
        if pitch in self._held:
            self._held.discard(pitch)
            self.note.emit(pitch, 0)
            self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Press the key under the mouse."""
        self.setFocus()
        pitch = self.key_at(event.position().x(), event.position().y())
        if pitch is not None:
            self._mouse_key = pitch
            self._press(pitch)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Slide from key to key while the button is down."""
        if self._mouse_key is None:
            return
        pitch = self.key_at(event.position().x(), event.position().y())
        if pitch is not None and pitch != self._mouse_key:
            self._release(self._mouse_key)
            self._mouse_key = pitch
            self._press(pitch)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Let go of the key under the mouse."""
        if self._mouse_key is not None:
            self._release(self._mouse_key)
            self._mouse_key = None

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt's name
        """Play a computer key, or move the octave with Z and X."""
        key = Qt.Key(event.key())
        if event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier or key not in (
            *COMPUTER_KEYS,
            Qt.Key.Key_Z,
            Qt.Key.Key_X,
        ):
            super().keyPressEvent(event)
            return
        if event.isAutoRepeat():
            return
        if key == Qt.Key.Key_Z:
            self.octave = max(self.octave - 12, LOWEST)
        elif key == Qt.Key.Key_X:
            self.octave = min(self.octave + 12, HIGHEST - 12)
        elif int(key) not in self._typed:
            pitch = min(self.octave + COMPUTER_KEYS[key], HIGHEST)
            self._typed[int(key)] = pitch
            self._press(pitch)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt's name
        """Let go of a computer key."""
        if event.isAutoRepeat():
            return
        pitch = self._typed.pop(event.key(), None)
        if pitch is None:
            super().keyReleaseEvent(event)
        else:
            self._release(pitch)

    def focusOutEvent(self, event: QFocusEvent) -> None:  # noqa: N802 - Qt's name
        """Keys held with the computer keyboard are let go when the focus leaves."""
        super().focusOutEvent(event)
        for pitch in list(self._typed.values()):
            self._release(pitch)
        self._typed.clear()
