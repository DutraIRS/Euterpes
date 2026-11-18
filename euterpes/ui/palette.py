"""The palette: note values, rests, accidentals, marks, dynamics, clefs and metres for the staff.

Each symbol can be clicked, to apply it to the selected note (a note value also becomes the value
new notes get), or dragged onto a note or onto the staff. Symbols are drawn with the Bravura music
font, so they look as they will on the staff, in the theme's text colour.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from PySide6.QtCore import QByteArray, QMimeData, QPoint, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QDrag, QFont, QFontMetricsF, QIcon, QMouseEvent, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QMessageBox,
    QToolButton,
    QWidget,
)

from euterpes.i18n import N_, _
from euterpes.ui import theme
from euterpes.ui.score_view import SYMBOL_MIME

ICON_PIXELS = 26
"""The size of a symbol's button icon, in pixels at 100 % scaling."""


@dataclass(frozen=True, slots=True)
class Symbol:
    """One item of the palette.

    Attributes:
        command: What it does, as the staff editor's commands spell it: "value 2", "sharp".
        glyph: The Bravura character, or for a metre its two numbers as "3/4".
        tip: Its name and key, marked for translation.
    """

    command: str
    glyph: str
    tip: str


GROUPS: tuple[tuple[Symbol, ...], ...] = (
    (
        Symbol("value 0", "", N_("Whole note (1)")),
        Symbol("value 1", "", N_("Half note (2)")),
        Symbol("value 2", "", N_("Quarter note (3)")),
        Symbol("value 3", "", N_("Eighth note (4)")),
        Symbol("value 4", "", N_("Sixteenth note (5)")),
        Symbol("value 5", "", N_("Thirty-second note (6)")),
    ),
    (
        Symbol("rest", "", N_("Rest (Delete)")),
        Symbol("dot", "", N_("Dot (.)")),
        Symbol("tie", "", N_("Tie to the next note")),
    ),
    (
        Symbol("sharp", "", N_("Sharp (+)")),
        Symbol("flat", "", N_("Flat (-)")),
        Symbol("natural", "", N_("Natural (=)")),
    ),
    (
        Symbol("mark staccato", "", N_("Staccato")),
        Symbol("mark staccatissimo", "", N_("Staccatissimo")),
        Symbol("mark accent", "", N_("Accent")),
        Symbol("mark tenuto", "", N_("Tenuto")),
        Symbol("mark marcato", "", N_("Marcato")),
        Symbol("mark fermata", "", N_("Fermata")),
        Symbol("mark trill", "", N_("Trill")),
        Symbol("mark mordent", "", N_("Mordent")),
        Symbol("mark prallprall", "", N_("Prall prall trill")),
        Symbol("mark turn", "", N_("Turn")),
        Symbol("mark breathe", "", N_("Respiration mark")),
        Symbol("mark segno", "", N_("Segno")),
        Symbol("text", "T", N_("Text or emoji above the note")),
    ),
    (
        Symbol("dynamic pp", "", N_("Pianissimo")),
        Symbol("dynamic p", "", N_("Piano")),
        Symbol("dynamic mp", "", N_("Mezzo piano")),
        Symbol("dynamic mf", "", N_("Mezzo forte")),
        Symbol("dynamic f", "", N_("Forte")),
        Symbol("dynamic ff", "", N_("Fortissimo")),
        Symbol("hairpin cresc", "", N_("Crescendo")),
        Symbol("hairpin dim", "", N_("Decrescendo")),
    ),
    (
        Symbol("clef treble", "", N_("Treble clef")),
        Symbol("clef bass", "", N_("Bass clef")),
        Symbol("clef alto", "", N_("Alto clef")),
    ),
    (
        Symbol("time 2/4", "2/4", N_("Two crotchets a bar")),
        Symbol("time 3/4", "3/4", N_("Three crotchets a bar")),
        Symbol("time 4/4", "4/4", N_("Four crotchets a bar")),
        Symbol("time 6/8", "6/8", N_("Six quavers a bar")),
        Symbol("time 5/4", "5/4", N_("Five crotchets a bar")),
        Symbol("time 7/8", "7/8", N_("Seven quavers a bar")),
        Symbol("time other", "…", N_("Another metre…")),
    ),
)
"""The palette's symbols, in groups shown side by side."""

_TIME_DIGITS = {str(digit): chr(0xE080 + digit) for digit in range(10)}


def symbol_pixmap(music_font: str, symbol: Symbol, pixels: int, ratio: float) -> QPixmap:
    """A symbol drawn centred in a square, in the theme's text colour."""
    size = round(pixels * ratio)
    pixmap = QPixmap(size, size)
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(theme.current().q("text"))
    font = QFont(music_font)
    if "/" in symbol.glyph:
        top, bottom = (_TIME_DIGITS[d] for d in symbol.glyph.split("/"))
        font.setPixelSize(round(pixels * 0.62))
        painter.setFont(font)
        _centred(painter, top, QRectF(0, 0, pixels, pixels / 2))
        _centred(painter, bottom, QRectF(0, pixels / 2, pixels, pixels / 2))
    else:
        font.setPixelSize(round(pixels * 0.72))
        painter.setFont(font)
        _centred(painter, symbol.glyph, QRectF(0, 0, pixels, pixels))
    painter.end()
    return pixmap


def _centred(painter: QPainter, text: str, area: QRectF) -> None:
    """Draw a glyph with its own ink, not its line height, in the middle of an area."""
    ink = QFontMetricsF(painter.font()).tightBoundingRect(text)
    if ink.isEmpty():
        return
    scale = min(1.0, area.width() * 0.9 / ink.width(), area.height() * 0.9 / ink.height())
    painter.save()
    painter.translate(area.center())
    painter.scale(scale, scale)
    painter.drawText(QPointF(-ink.center().x(), -ink.center().y()), text)
    painter.restore()


class _SymbolButton(QToolButton):
    """A palette button that can also be dragged onto the score."""

    def __init__(self, symbol: Symbol, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.symbol = symbol
        self._pressed_at: QPoint | None = None
        self.setToolTip(_(symbol.tip))
        self.setAccessibleName(_(symbol.tip))
        self.setAutoRaise(True)
        self.setIconSize(QSize(ICON_PIXELS, ICON_PIXELS))

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Remember where a press began, in case it becomes a drag."""
        self._pressed_at = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Drag the symbol once the mouse has moved far enough."""
        start = self._pressed_at
        if start is None or not event.buttons() & Qt.MouseButton.LeftButton:
            return
        if (
            event.position().toPoint() - start
        ).manhattanLength() < QApplication.startDragDistance():
            return
        self._pressed_at = None
        self.setDown(False)
        data = QMimeData()
        data.setData(SYMBOL_MIME, QByteArray(self.symbol.command.encode("utf-8")))
        drag = QDrag(self)
        drag.setMimeData(data)
        pixmap = self.icon().pixmap(ICON_PIXELS, ICON_PIXELS)
        drag.setPixmap(pixmap)
        drag.setHotSpot(QPoint(pixmap.width() // 2, pixmap.height() // 2))
        drag.exec(Qt.DropAction.CopyAction)


class Palette(QWidget):
    """A strip of symbols to click or drag onto the score."""

    chosen = Signal(str)
    """A symbol was clicked: its command."""

    mode_chosen = Signal(str)
    """A mouse mode was chosen: 'select' or 'write'."""

    def __init__(self, music_font: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Palette")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._music_font = music_font
        self._buttons: list[_SymbolButton] = []
        self._values = QButtonGroup(self)
        self._values.setExclusive(False)
        row = QHBoxLayout(self)
        row.setContentsMargins(8, 2, 8, 2)
        row.setSpacing(0)
        self._modes = QButtonGroup(self)
        self._modes.setExclusive(True)
        for mode_id, label in (("write", _("Write")), ("select", _("Select"))):
            mode_button = QToolButton()
            mode_button.setText(label)
            mode_button.setCheckable(True)
            mode_button.setChecked(mode_id == "write")
            mode_button.setAutoRaise(True)
            mode_button.clicked.connect(lambda _checked=False, m=mode_id: self.mode_chosen.emit(m))
            self._modes.addButton(mode_button)
            row.addWidget(mode_button)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.VLine)
        row.addSpacing(4)
        row.addWidget(line)
        row.addSpacing(4)
        for index, group in enumerate(GROUPS):
            if index:
                line = QFrame()
                line.setFrameShape(QFrame.Shape.VLine)
                row.addSpacing(4)
                row.addWidget(line)
                row.addSpacing(4)
            for symbol in group:
                row.addWidget(self._button(symbol))
        row.addStretch(1)
        self.refresh_icons()

    def _button(self, symbol: Symbol) -> _SymbolButton:
        button = _SymbolButton(symbol)
        if symbol.command.startswith("value "):
            button.setCheckable(True)
            self._values.addButton(button, int(symbol.command.split()[1]))
        button.clicked.connect(
            lambda _checked=False, command=symbol.command: self._clicked(command)
        )
        self._buttons.append(button)
        return button

    def _clicked(self, command: str) -> None:
        if command.startswith("value "):
            self.set_value(int(command.split()[1]))
        if command == "time other":
            command = self._ask_time() or ""
        if command == "text":
            command = self._ask_text() or ""
        if command:
            self.chosen.emit(command)

    def _ask_time(self) -> str | None:
        """Ask for a metre such as 3/4 or 3+2/8, offered to the staff as ``time``."""
        text, accepted = QInputDialog.getText(
            self,
            _("Metre"),
            _("Two numbers, such as 3/4 or 3+2/8:"),
        )
        if not accepted:
            return None
        stripped = text.strip().replace(" ", "")
        if not re.fullmatch(r"\d+(\+\d+)*/\d+", stripped):
            QMessageBox.warning(self, _("Metre"), _("Write a metre such as 3/4 or 3+2/8."))
            return None
        return f"time {stripped}"

    def _ask_text(self) -> str | None:
        """Ask for text to place above the selected note, or emoji, or an empty string to clear."""
        text, accepted = QInputDialog.getText(
            self,
            _("Text above the note"),
            _("Write text, an emoji, or leave it empty to clear:"),
        )
        if not accepted:
            return None
        return f"text {text.strip()}"

    @property
    def value(self) -> int | None:
        """The note value new notes get, as a power of two (2 is a crotchet), or None."""
        checked = self._values.checkedId()
        return None if checked < 0 else checked

    def set_value(self, value: int | None) -> None:
        """Show which note value new notes get."""
        for button in self._values.buttons():
            button.setChecked(self._values.id(button) == value)

    def refresh_icons(self) -> None:
        """Draw the symbols again, in the colours of the current theme."""
        ratio = self.devicePixelRatioF() or 1.0
        for button in self._buttons:
            pixmap = symbol_pixmap(self._music_font, button.symbol, ICON_PIXELS, ratio)
            button.setIcon(QIcon(pixmap))
