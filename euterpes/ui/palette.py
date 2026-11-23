"""The palette: note values, rests, accidentals, marks, dynamics, clefs and metres for the staff.

Each symbol can be clicked, to apply it to the selected note (a note value also becomes the value
new notes get), or dragged onto a note or onto the staff. Symbols are drawn with the Bravura music
font, so they look as they will on the staff, in the theme's text colour.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QByteArray,
    QMimeData,
    QObject,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    QSize,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QDrag,
    QFont,
    QFontMetricsF,
    QGuiApplication,
    QIcon,
    QMouseEvent,
    QPainter,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QDialog,
    QInputDialog,
    QLayout,
    QLayoutItem,
    QMessageBox,
    QToolButton,
    QWidget,
)

from euterpes.i18n import N_, _
from euterpes.ui import icons, theme
from euterpes.ui.score_view import SYMBOL_MIME
from euterpes.ui.tempo_dialog import TempoDialog

if TYPE_CHECKING:
    from euterpes.ui.ribbon import RibbonPage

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


@dataclass(frozen=True, slots=True)
class SymbolGroup:
    """Symbols that belong together, as one captioned group of a ribbon tab.

    Attributes:
        caption: The group's name, shown under it, marked for translation.
        tab: The ribbon tab it goes on: "write", "marks" or "score".
        columns: How many of its buttons stand in each row.
        symbols: Its symbols, in order.
    """

    caption: str
    tab: str
    columns: int
    symbols: tuple[Symbol, ...]

    def __iter__(self) -> Iterator[Symbol]:
        return iter(self.symbols)


# Each glyph is the SMuFL code point of the glyph named in its comment.
GROUPS: tuple[SymbolGroup, ...] = (
    SymbolGroup(
        N_("Note"),
        "write",
        6,
        (
            Symbol("value 0", "", N_("Whole note (1)")),  # noteWhole
            Symbol("value 1", "", N_("Half note (2)")),  # noteHalfUp
            Symbol("value 2", "", N_("Quarter note (3)")),  # noteQuarterUp
            Symbol("value 3", "", N_("Eighth note (4)")),  # note8thUp
            Symbol("value 4", "", N_("Sixteenth note (5)")),  # note16thUp
            Symbol("value 5", "", N_("Thirty-second note (6)")),  # note32ndUp
            Symbol("dot", "", N_("Dot (.)")),  # augmentationDot
            Symbol("tie", "", N_("Tie to the next note")),  # textTie
        ),
    ),
    SymbolGroup(
        N_("Rests"),
        "write",
        4,
        (
            Symbol("rest", "", N_("Rest of the same length (Delete)")),  # restQuarter
            Symbol("rest 0", "", N_("Whole rest")),  # restWhole
            Symbol("rest 1", "", N_("Half rest")),  # restHalf
            Symbol("rest 2", "", N_("Quarter rest")),  # restQuarter
            Symbol("rest 3", "", N_("Eighth rest")),  # rest8th
            Symbol("rest 4", "", N_("Sixteenth rest")),  # rest16th
            Symbol("rest 5", "", N_("Thirty-second rest")),  # rest32nd
        ),
    ),
    SymbolGroup(
        N_("Accidentals"),
        "write",
        4,
        (
            Symbol("sharp", "", N_("Sharp (+)")),  # accidentalSharp
            Symbol("flat", "", N_("Flat (-)")),  # accidentalFlat
            Symbol("natural", "", N_("Natural (=); on a natural, a reminder")),
            Symbol("double sharp", "", N_("Double sharp")),  # accidentalDoubleSharp
            Symbol("double flat", "", N_("Double flat")),  # accidentalDoubleFlat
            Symbol("reminder", "!", N_("Print the accidental anyway (!)")),
            # accidentalParensLeft, accidentalNatural, accidentalParensRight
            Symbol("courtesy", "", N_("Courtesy accidental, in brackets (?)")),
        ),
    ),
    SymbolGroup(
        N_("Articulations"),
        "marks",
        3,
        (
            Symbol("mark staccato", "", N_("Staccato")),  # articStaccatoAbove
            Symbol("mark staccatissimo", "", N_("Staccatissimo")),  # articStaccatissimoAbove
            Symbol("mark accent", "", N_("Accent")),  # articAccentAbove
            Symbol("mark tenuto", "", N_("Tenuto")),  # articTenutoAbove
            Symbol("mark marcato", "", N_("Marcato")),  # articMarcatoAbove
            Symbol("mark fermata", "", N_("Fermata")),  # fermataAbove
        ),
    ),
    SymbolGroup(
        N_("Ornaments"),
        "marks",
        2,
        (
            Symbol("mark trill", "", N_("Trill")),  # ornamentTrill
            Symbol("mark mordent", "", N_("Mordent")),  # ornamentMordent
            Symbol("mark prallprall", "", N_("Prall prall trill")),  # ornamentTremblement
            Symbol("mark turn", "", N_("Turn")),  # ornamentTurn
        ),
    ),
    SymbolGroup(
        N_("Dynamics"),
        "marks",
        4,
        (
            Symbol("dynamic pp", "", N_("Pianissimo")),  # dynamicPP
            Symbol("dynamic p", "", N_("Piano")),  # dynamicPiano
            Symbol("dynamic mp", "", N_("Mezzo piano")),  # dynamicMP
            Symbol("dynamic mf", "", N_("Mezzo forte")),  # dynamicMF
            Symbol("dynamic f", "", N_("Forte")),  # dynamicForte
            Symbol("dynamic ff", "", N_("Fortissimo")),  # dynamicFF
            Symbol("hairpin cresc", "", N_("Crescendo")),  # dynamicCrescendoHairpin
            Symbol("hairpin dim", "", N_("Decrescendo")),  # dynamicDiminuendoHairpin
        ),
    ),
    SymbolGroup(
        N_("Signs"),
        "marks",
        2,
        (
            Symbol("mark breathe", "", N_("Respiration mark")),  # breathMarkComma
            Symbol("text", "T", N_("Text or emoji above the note")),
        ),
    ),
    SymbolGroup(
        N_("Expression"),
        "marks",
        3,
        (
            Symbol(r"text \italic { dolce }", "dolce", N_("Dolce: sweetly")),
            Symbol(r"text \italic { espressivo }", "espr.", N_("Espressivo: with expression")),
            Symbol(r"text \italic { cantabile }", "cant.", N_("Cantabile: singing")),
            Symbol(r"text \italic { con fuoco }", "fuoco", N_("Con fuoco: with fire")),
            Symbol(r"text \italic { maestoso }", "maest.", N_("Maestoso: majestic")),
            Symbol(r"text \italic { agitato }", "agit.", N_("Agitato: agitated")),
        ),
    ),
    SymbolGroup(
        N_("Tempo"),
        "score",
        2,
        (
            Symbol("tempo", "♩=", N_("Tempo mark: a word, a number or both…")),
            Symbol(r"text \italic { rit. }", "rit.", N_("Ritardando: slowing down")),
            Symbol(r"text \italic { accel. }", "accel.", N_("Accelerando: speeding up")),
            Symbol(r"text \italic { a tempo }", "a tempo", N_("A tempo: back to the tempo")),
        ),
    ),
    SymbolGroup(
        N_("Repeats"),
        "score",
        4,
        (
            # repeatLeft, repeatRight
            Symbol("repeat", "", N_("Repeat the selected bars")),
            Symbol(
                "endings",
                "1. 2.",
                N_("Repeat with two endings: the last selected bar, then the bar after"),
            ),
            Symbol("mark segno", "", N_("Segno")),  # segno
            Symbol("mark coda", "", N_("Coda")),  # coda
            Symbol(
                r"text \italic { D.C. al Fine }", "", N_("Da capo al fine: from the start to Fine")
            ),  # daCapo
            # dalSegno, coda
            Symbol(
                r"text \italic { D.S. al Coda }",
                "",
                N_("Dal segno al coda: from the segno, then to the coda"),
            ),
            Symbol(r"text \italic { Fine }", "Fine", N_("Fine: where the piece ends")),
            Symbol("rehearsal", "A", N_("Rehearsal mark: the next letter, in a box")),
        ),
    ),
    SymbolGroup(
        N_("Pedal"),
        "score",
        2,
        (
            Symbol("pedal down", "", N_("Press the sustain pedal (Ped.)")),  # keyboardPedalPed
            Symbol("pedal up", "", N_("Lift the sustain pedal")),  # keyboardPedalUp
            # keyboardPedalUp, keyboardPedalPed
            Symbol("pedal change", "", N_("Change the pedal: lift it and press it again")),
        ),
    ),
    SymbolGroup(
        N_("Clef"),
        "score",
        3,
        (
            Symbol("clef treble", "", N_("Treble clef")),  # gClef
            Symbol("clef bass", "", N_("Bass clef")),  # fClef
            Symbol("clef alto", "", N_("Alto clef")),  # cClef
        ),
    ),
    SymbolGroup(
        N_("Key"),
        "score",
        4,
        (
            Symbol("key c \\major", "C", N_("C major or A minor: no sharps or flats")),
            Symbol("key g \\major", "G", N_("G major or E minor: one sharp")),
            Symbol("key d \\major", "D", N_("D major or B minor: two sharps")),
            Symbol("key a \\major", "A", N_("A major or F♯ minor: three sharps")),
            Symbol("key f \\major", "F", N_("F major or D minor: one flat")),
            Symbol("key bes \\major", "B♭", N_("B♭ major or G minor: two flats")),
            Symbol("key es \\major", "E♭", N_("E♭ major or C minor: three flats")),
            Symbol("key other", "…", N_("Another key…")),
        ),
    ),
    SymbolGroup(
        N_("Time"),
        "score",
        4,
        (
            Symbol("time 2/4", "2/4", N_("Two crotchets a bar")),
            Symbol("time 3/4", "3/4", N_("Three crotchets a bar")),
            Symbol("time 4/4", "4/4", N_("Four crotchets a bar")),
            Symbol("time 6/8", "6/8", N_("Six quavers a bar")),
            Symbol("time 5/4", "5/4", N_("Five crotchets a bar")),
            Symbol("time 7/8", "7/8", N_("Seven quavers a bar")),
            Symbol("time other", "…", N_("Another metre…")),
        ),
    ),
)
"""The palette's symbols, in the captioned groups of the ribbon's tabs."""

KEYS = tuple(
    (name, f"key {tonic} \\{mode}")
    for mode, tonics in (
        (
            "major",
            (
                ("C", "c"),
                ("G", "g"),
                ("D", "d"),
                ("A", "a"),
                ("E", "e"),
                ("B", "b"),
                ("F♯", "fis"),
                ("C♯", "cis"),
                ("F", "f"),
                ("B♭", "bes"),
                ("E♭", "es"),
                ("A♭", "as"),
                ("D♭", "des"),
                ("G♭", "ges"),
                ("C♭", "ces"),
            ),
        ),
        (
            "minor",
            (
                ("A", "a"),
                ("E", "e"),
                ("B", "b"),
                ("F♯", "fis"),
                ("C♯", "cis"),
                ("G♯", "gis"),
                ("D♯", "dis"),
                ("A♯", "ais"),
                ("D", "d"),
                ("G", "g"),
                ("C", "c"),
                ("F", "f"),
                ("B♭", "bes"),
                ("E♭", "es"),
                ("A♭", "as"),
            ),
        ),
    )
    for name, tonic in ((f"{letter} {mode}", tonic) for letter, tonic in tonics)
)
"""Every key the Key group's Another key… offers: its name, then the command for the staff."""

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
        if symbol.glyph.isascii():  # words such as "Fine": the interface's letters, as a direction
            font = QFont(painter.font())
            font.setItalic(True)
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


class FlowLayout(QLayout):
    """A layout that lays its children in rows, wrapping at the width it is given.

    The palette's symbols in a plain row demand their whole width and drag the window's
    minimum size past small screens; wrapped, the strip takes the window's width and only
    grows taller. Based on Qt's own FlowLayout example.
    """

    def __init__(self, parent: QWidget | None = None, spacing: int = 0) -> None:
        super().__init__(parent)
        self._items: list[QLayoutItem] = []
        self.setContentsMargins(0, 0, 0, 0)
        self._spacing = spacing

    def addItem(self, item: QLayoutItem) -> None:  # noqa: D102, N802 - Qt's name
        self._items.append(item)

    def count(self) -> int:  # noqa: D102 - Qt's name
        return len(self._items)

    def itemAt(self, index: int) -> QLayoutItem | None:  # noqa: D102, N802 - Qt's name
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int) -> QLayoutItem | None:  # noqa: D102, N802 - Qt's name
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self) -> Qt.Orientation:  # noqa: D102, N802 - Qt's name
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: D102, N802 - Qt's name
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: D102, N802 - Qt's name
        return self._rows(QRect(0, 0, width, 0))

    def setGeometry(self, rect: QRect) -> None:  # noqa: D102, N802 - Qt's name
        super().setGeometry(rect)
        self._rows(rect)

    def sizeHint(self) -> QSize:  # noqa: D102, N802 - Qt's name
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: D102, N802 - Qt's name
        widths = [item.minimumSize().width() for item in self._items]
        heights = [item.minimumSize().height() for item in self._items]
        return QSize(max(widths, default=0), max(heights, default=0))

    def _rows(self, rect: QRect) -> int:
        """Place every child row by row inside ``rect``, and answer the height used."""
        margins = self.contentsMargins()
        left, top, bottom = margins.left(), margins.top(), margins.bottom()
        x, y = float(left), float(top)
        line = 0.0
        for item in self._items:
            size = item.minimumSize()
            next_x = x + size.width() + self._spacing
            if next_x - self._spacing > rect.right() and x > left:
                x, y, line = float(left), y + line + self._spacing, 0.0
                next_x = x + size.width() + self._spacing
            item.setGeometry(QRect(QPoint(int(x), int(y)), size))
            x = next_x
            line = max(line, size.height())
        return int(y + line + bottom)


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


class Palette(QObject):
    """The symbols to click or drag onto the score, set out in the groups of the ribbon."""

    chosen = Signal(str)
    """A symbol was clicked: its command."""

    mode_chosen = Signal(str)
    """A mouse mode was chosen: 'select' or 'write'."""

    def __init__(self, music_font: str, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._music_font = music_font
        self._buttons: list[_SymbolButton] = []
        self._values = QButtonGroup(self)
        self._values.setExclusive(False)
        self._modes = QButtonGroup(self)
        self._modes.setExclusive(True)
        self.mode_buttons: list[QToolButton] = []
        """The Write and Select buttons, in that order."""
        modes = (
            ("write", _("Write"), _("A click on the staff writes a note of the chosen value")),
            ("select", _("Select"), _("A click selects notes; nothing is written")),
        )
        for mode_id, label, tip in modes:
            button = QToolButton()
            button.setText(label)
            button.setToolTip(tip)
            button.setAccessibleName(label)
            button.setCheckable(True)
            button.setChecked(mode_id == "write")
            button.setProperty("glyph", mode_id)
            button.clicked.connect(lambda _checked=False, m=mode_id: self.mode_chosen.emit(m))
            self._modes.addButton(button)
            self.mode_buttons.append(button)
        self.groups: list[tuple[SymbolGroup, list[_SymbolButton]]] = [
            (group, [self._button(symbol) for symbol in group]) for group in GROUPS
        ]
        """Each group of symbols with its buttons."""
        self.refresh_icons()

    def fill(self, pages: Mapping[str, RibbonPage]) -> None:
        """Put the mouse modes and the groups of symbols into the ribbon's tabs, by tab name."""
        mouse = pages["write"].add_group(_("Mouse"))
        for button in self.mode_buttons:
            mouse.add_large(button)
        for group, buttons in self.groups:
            pages[group.tab].add_group(_(group.caption)).add_rows(buttons, columns=group.columns)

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
        if command == "key other":
            command = self._ask_key() or ""
        if command == "text":
            command = self._ask_text() or ""
        if command == "tempo":
            command = self._ask_tempo() or ""
        if command:
            self.chosen.emit(command)

    def _ask_time(self) -> str | None:
        """Ask for a metre such as 3/4 or 3+2/8, offered to the staff as ``time``."""
        text, accepted = QInputDialog.getText(
            self._dialog_parent(),
            _("Metre"),
            _("Two numbers, such as 3/4 or 3+2/8:"),
        )
        if not accepted:
            return None
        stripped = text.strip().replace(" ", "")
        if not re.fullmatch(r"\d+(\+\d+)*/\d+", stripped):
            QMessageBox.warning(
                self._dialog_parent(), _("Metre"), _("Write a metre such as 3/4 or 3+2/8.")
            )
            return None
        return f"time {stripped}"

    def _ask_key(self) -> str | None:
        """Ask for any major or minor key, offered to the staff as ``key``."""
        names = [name for name, _command in KEYS]  # note names read the same in most languages
        chosen, accepted = QInputDialog.getItem(
            self._dialog_parent(),
            _("Key"),
            _("The key from the selected note on:"),
            names,
            0,
            False,
        )
        if not accepted:
            return None
        return dict(zip(names, (command for _name, command in KEYS), strict=True))[chosen]

    def _ask_tempo(self) -> str | None:
        """Ask for a tempo word and number, offered to the staff as ``tempo``."""
        dialog = TempoDialog(self._dialog_parent())
        return dialog.command() if dialog.exec() == QDialog.DialogCode.Accepted else None

    def _ask_text(self) -> str | None:
        """Ask for text to place above the selected note, or emoji, or an empty string to clear."""
        text, accepted = QInputDialog.getText(
            self._dialog_parent(),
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

    def set_armed(self, command: str | None) -> None:
        """Show the symbol waiting for the note it goes on, pressed in; None for none."""
        for button in self._buttons:
            if button.symbol.command.startswith("value "):
                continue
            armed = button.symbol.command == command
            button.setCheckable(armed)
            button.setChecked(armed)

    def armed(self) -> str | None:
        """The symbol shown waiting for its note, or None."""
        return next(
            (
                button.symbol.command
                for button in self._buttons
                if button.isChecked() and not button.symbol.command.startswith("value ")
            ),
            None,
        )

    def refresh_icons(self) -> None:
        """Draw the symbols again, in the colours of the current theme."""
        screen = QGuiApplication.primaryScreen()
        ratio = screen.devicePixelRatio() if screen is not None else 1.0
        for button in self._buttons:
            pixmap = symbol_pixmap(self._music_font, button.symbol, ICON_PIXELS, ratio)
            button.setIcon(QIcon(pixmap))
        for button in self.mode_buttons:
            button.setIcon(icons.icon(str(button.property("glyph"))))

    def _dialog_parent(self) -> QWidget | None:
        """The window the palette's buttons are in, to own its dialogs."""
        return self._buttons[0].window() if self._buttons else None
