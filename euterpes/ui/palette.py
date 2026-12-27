"""The palette: note values, rests, accidentals, marks, dynamics, clefs and metres for the staff.

Each symbol can be clicked, to apply it to the selected note (a note value also becomes the value
new notes get), or dragged onto a note or onto the staff. Symbols are drawn with the Bravura music
font, so they look as they will on the staff, in the theme's text colour.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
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
    QColor,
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

from euterpes.core.symbols import GROUPS, KEYS, Symbol, SymbolGroup
from euterpes.i18n import _
from euterpes.ui import icons, theme
from euterpes.ui import names as note_names
from euterpes.ui.ribbon import icon_content_size, set_spaced_icon
from euterpes.ui.score_view import SYMBOL_MIME
from euterpes.ui.symbol_picker import SYMBOL_SETS, SymbolPicker, TextMarkDialog
from euterpes.ui.tempo_dialog import TempoDialog

if TYPE_CHECKING:
    from euterpes.ui.ribbon import RibbonPage

ICON_PIXELS = 26
"""The size of a symbol's button icon, in pixels at 100 % scaling."""

BAR_TOOLS = ("bar one", "bar all")
"""The mouse tools that take hold of a bar, of one staff or of every staff."""

BAR_AND_MOVE = ("move", *BAR_TOOLS)
"""The mouse tools that arm from the Mouse group: Move, and Bars on one staff or every staff."""

SMALL_TOOL, SMALL_MOUSE, SMALL_BAR = (36, 30), (20, 20), (30, 22)
"""A mouse tool without its words, and its icon: a mouse's, and a bar's wider drawing."""

_TIME_DIGITS = {str(digit): chr(0xE080 + digit) for digit in range(10)}

_KEY_LETTER = re.compile(r"(?<![A-Za-z])[A-G][♭♯]?(?![A-Za-z])")
"""A note standing alone in a key's tip, with its sign: the C of "C major or A minor", the B♭
of "B♭ major" (German letters name it B, so the sign goes with the letter)."""


def _is_key(symbol: Symbol) -> bool:
    return symbol.command.startswith("key ") and symbol.command != "key other"


def symbol_glyph(symbol: Symbol) -> str:
    """What a symbol shows: a key's tonic in the naming system Options chose, else its glyph."""
    return note_names.display(symbol.glyph) if _is_key(symbol) else symbol.glyph


def symbol_tip(symbol: Symbol) -> str:
    """A symbol's name for its tooltip, a key's notes in the chosen naming system."""
    tip = _(symbol.tip)
    if not _is_key(symbol):
        return tip
    return _KEY_LETTER.sub(lambda letter: note_names.display(letter.group()), tip)


def symbol_pixmap(
    music_font: str,
    symbol: Symbol,
    pixels: int,
    ratio: float,
    colour: QColor | None = None,
    font_scale: float = 0.72,
) -> QPixmap:
    """A symbol drawn centred in a square, in the theme's text colour or ``colour``."""
    size = round(pixels * ratio)
    pixmap = QPixmap(size, size)
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(colour if colour is not None else theme.current().q("text"))
    font = QFont(music_font)
    glyph = symbol_glyph(symbol)
    if "/" in glyph:
        top, bottom = (_TIME_DIGITS[d] for d in glyph.split("/"))
        font.setPixelSize(round(pixels * 0.62))
        painter.setFont(font)
        _centred(painter, top, QRectF(0, 0, pixels, pixels / 2))
        _centred(painter, bottom, QRectF(0, pixels / 2, pixels, pixels / 2))
    else:
        if glyph.isascii() or not all(
            QFontMetricsF(font).inFontUcs4(ord(char)) for char in glyph if not char.isspace()
        ):
            # Words such as "Fine", and what the music font has not, as emoji: the interface's.
            italic = glyph.isascii()
            font = QFont(painter.font())
            font.setItalic(italic)
        font.setPixelSize(round(pixels * font_scale))
        painter.setFont(font)
        _centred(painter, glyph, QRectF(0, 0, pixels, pixels))
    painter.end()
    return pixmap


def _words_pixmap(markup: str, ratio: float, colour: QColor) -> QPixmap:
    """The words an armed text tool writes, small, to ride beside the pointer."""
    words = " ".join(re.sub(r"\\[a-z-]+|[{}]", " ", markup).split())[:14] or "T"
    font = QFont(QGuiApplication.font())
    font.setPixelSize(round(ICON_PIXELS * 0.66))
    width = max(round(QFontMetricsF(font).horizontalAdvance(words)) + 6, ICON_PIXELS)
    pixmap = QPixmap(round(width * ratio), round(ICON_PIXELS * ratio))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setPen(colour)
    painter.setFont(font)
    painter.drawText(QRectF(0, 0, width, ICON_PIXELS), Qt.AlignmentFlag.AlignCenter, words)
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
        self.music_font = ""
        """The music font, set by the palette; the drag pixmap is drawn with it."""
        self._pressed_at: QPoint | None = None
        self.retip()
        self.setAutoRaise(True)
        self.setIconSize(QSize(ICON_PIXELS, ICON_PIXELS))

    def retip(self) -> None:
        """Name the symbol again, as the notes are now named."""
        tip = symbol_tip(self.symbol)
        self.setToolTip(tip)
        self.setAccessibleName(tip)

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
        # The ghost lands on the paper, so it is drawn in the score's ink, not the
        # interface's: a white miniature vanished against the light score's white page.
        pixmap = symbol_pixmap(
            self.music_font,
            self.symbol,
            ICON_PIXELS,
            self.devicePixelRatioF(),
            colour=theme.score_theme().q("text"),
        )
        drag.setPixmap(pixmap)
        drag.setHotSpot(QPoint(pixmap.width() // 2, pixmap.height() // 2))
        drag.exec(Qt.DropAction.CopyAction)


class Palette(QObject):
    """The symbols to click or drag onto the score, set out in the groups of the ribbon."""

    chosen = Signal(str)
    """A symbol was clicked: its command."""

    tool_chosen = Signal(str)
    """A mouse tool was chosen: 'view', 'edit', 'move', 'bar one' or 'bar all' (ADR 9 §3)."""

    def __init__(self, music_font: str, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._music_font = music_font
        self._buttons: list[_SymbolButton] = []
        self._values = QButtonGroup(self)
        self._values.setExclusive(False)  # Qt's default is exclusive
        # Not exclusive on purpose: Qt's exclusive group refuses to let its pressed button out,
        # and disarming a value must. The staff editor presses one value in, or none.
        self.tool_buttons: dict[str, QToolButton] = {}
        """The five mouse tools, by id: view, edit, move and the two Bar tools."""
        self.small_tools: dict[str, QToolButton] = {}
        """The same five without their words, for the tabs that do not hold the first ones."""
        for buttons in (self.tool_buttons, self.small_tools):
            self._make_tools(buttons)
        self.groups: list[tuple[SymbolGroup, list[_SymbolButton]]] = [
            (group, [self._button(symbol) for symbol in group if symbol.command != "scribble"])
            for group in GROUPS
        ]
        """Each group of symbols with its buttons."""
        self._emoji_picker: SymbolPicker | None = None
        self.refresh_icons()

    def _make_tools(self, buttons: dict[str, QToolButton]) -> None:
        """Make the five mouse tools: exactly one is pressed, the one in force (ADR 9 §3)."""
        tools = QButtonGroup(self)
        tools.setExclusive(True)
        glyphs = {"view": "eye", "edit": "pencil", "move": "hand"}
        for tool_id, glyph_label, tip in (
            ("view", _("View"), _("Read: a click sets where Play starts, nothing changes (E)")),
            ("edit", _("Edit"), _("Edit: a click selects, armed tools change the score (E)")),
            (
                "move",
                _("Move"),
                _("Move: grab a note and drag it; a grabbed note of the selection carries it all"),
            ),
            (
                "bar one",
                _("This staff"),
                _("Bars of one staff: click one, drag it to move it, click ⊕ to add one"),
            ),
            (
                "bar all",
                _("All staves"),
                _("Bars of every staff: click one, drag it to move it, click ⊕ to add one"),
            ),
        ):
            button = QToolButton()
            button.setText(glyph_label)
            button.setToolTip(tip)
            button.setAccessibleName(glyph_label)
            button.setCheckable(True)
            button.setIconSize(QSize(ICON_PIXELS, ICON_PIXELS))
            button.setProperty("glyph", glyphs.get(tool_id, tool_id))
            button.clicked.connect(lambda _checked=False, t=tool_id: self.tool_chosen.emit(t))
            tools.addButton(button)
            buttons[tool_id] = button

    def fill(self, pages: Mapping[str, RibbonPage], pinned: RibbonPage) -> None:
        """Put the mouse tools and the groups of symbols into the ribbon's tabs, by tab name.

        ``pinned`` takes the mouse tools without their words, for the tabs after the first.
        """
        for tool_id, button in self.small_tools.items():
            button.setIconSize(QSize(*(SMALL_BAR if tool_id in BAR_TOOLS else SMALL_MOUSE)))
            button.setFixedSize(QSize(*SMALL_TOOL))
        pinned.add_group(_("Mouse")).add_rows(list(self.small_tools.values()), rows=2)
        mouse = pages["write"].add_group(_("Mouse"))
        mouse.add_stack([self.tool_buttons[tool_id] for tool_id in ("view", "edit", "move")])
        for tool_id in BAR_TOOLS:
            self.tool_buttons[tool_id].setIconSize(QSize(36, ICON_PIXELS))  # a wider drawing
        self.bar_group = pages["write"].add_group(_("Bars"))
        """The Bars group; the window fills it, adding what can be done to a chosen bar."""
        annotations = next(
            (group, buttons)
            for group, buttons in self.groups
            if any(symbol.command == "scribble" for symbol in group)
        )
        for group, buttons in self.groups:
            if group is not annotations[0]:
                pages[group.tab].add_group(_(group.caption)).add_rows(buttons)
        self.annotation_group = pages["write"].add_group(_(annotations[0].caption))
        self.annotation_buttons = annotations[1]

    def extra_button(self, symbol: Symbol) -> _SymbolButton:
        """A button for a symbol in none of the ribbon's groups, armed as the others are."""
        return self._button(symbol)

    def _button(self, symbol: Symbol) -> _SymbolButton:
        button = _SymbolButton(symbol)
        button.music_font = self._music_font
        if symbol.command.startswith("value "):
            button.setCheckable(True)
            self._values.addButton(button, int(symbol.command.split()[1]))
        button.clicked.connect(
            lambda _checked=False, command=symbol.command: self._clicked(command)
        )
        self._buttons.append(button)
        return button

    def _clicked(self, command: str) -> None:
        if command == "emoji":
            self._offer_emoji()
            return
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
        shown = [note_names.display(name) for name, _command in KEYS]
        chosen, accepted = QInputDialog.getItem(
            self._dialog_parent(),
            _("Key"),
            _("The key from the clicked note on:"),
            shown,
            0,
            False,
        )
        if not accepted:
            return None
        return dict(zip(shown, (command for _name, command in KEYS), strict=True))[chosen]

    def _ask_tempo(self) -> str | None:
        """Ask for a tempo word and number, offered to the staff as ``tempo``."""
        dialog = TempoDialog(self._dialog_parent())
        chosen = dialog.exec()
        dialog.deleteLater()
        return dialog.command() if chosen == QDialog.DialogCode.Accepted else None

    def _ask_text(self) -> str | None:
        """Ask for text to place above the selected note, or emoji, or an empty string to clear."""
        dialog = TextMarkDialog(self._dialog_parent())
        chosen = dialog.exec()
        dialog.deleteLater()
        if chosen != QDialog.DialogCode.Accepted:
            return None
        return f"text {dialog.text()}"

    def _offer_emoji(self) -> None:
        """Open the emoji grid under its button; a click writes the emoji above the note."""
        if self._emoji_picker is None:
            picker = SymbolPicker(self._dialog_parent())
            emoji = next(i for i, (name, _chars) in enumerate(SYMBOL_SETS) if name == "Emoji")
            picker.tabs.setCurrentIndex(emoji)
            picker.chosen.connect(self._emoji_chosen)
            self._emoji_picker = picker
        button = next(b for b in self._buttons if b.symbol.command == "emoji")
        self._emoji_picker.move(button.mapToGlobal(button.rect().bottomLeft()))
        self._emoji_picker.show()

    def _emoji_chosen(self, char: str) -> None:
        """An emoji was picked in the grid: write it above the note, as the text mark would."""
        self._emoji_picker.close()
        self.chosen.emit(f"text {char}")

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
            # A button that stops being checkable is not repainted by itself, and would go on
            # looking pressed in: ask for the repaint.
            button.update()

    def show_tools(self, reading: bool, armed: str | None) -> None:
        """Show the one mouse tool in force (ADR 9 §3).

        View in Read, an armed Move or Bar tool, and Edit otherwise.
        """
        in_force = "view" if reading else (armed if armed in BAR_AND_MOVE else "edit")
        for tool_id, button in self._every_tool():
            button.setChecked(tool_id == in_force)

    def _every_tool(self) -> Iterator[tuple[str, QToolButton]]:
        """Each button of a mouse tool with the tool's id: the ones with words, then the small."""
        yield from self.tool_buttons.items()
        yield from self.small_tools.items()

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

    def miniature(self, ratio: float, command: str | None = None) -> QPixmap | None:
        """The armed tool's icon to carry at the pointer, sharp for the screen's scale.

        Drawn in the score's ink, as the drag ghost is: it lands on the paper (ADR 9 §3).
        View and Edit are modes: they arm nothing and carry nothing. ``command`` is the armed
        command, so words and emoji, which no button of their own shows, ride along too.
        """
        ink = QColor(theme.score_theme().q("text"))
        if command is not None and command.startswith("text "):
            return _words_pixmap(command.removeprefix("text "), ratio, ink)
        armed = self.armed()
        if armed is None:
            value = self._values.checkedId()
            if value is not None and value >= 0:
                armed = f"value {value}"
        if armed is None:
            armed = next((t for t in BAR_AND_MOVE if self.tool_buttons[t].isChecked()), None)
        if armed is None:
            return None
        if armed in BAR_AND_MOVE:
            name = "hand" if armed == "move" else armed
            return icons.icon(name, ink.name(), ICON_PIXELS).pixmap(
                QSize(ICON_PIXELS, ICON_PIXELS), ratio
            )
        button = next((b for b in self._buttons if b.symbol.command == armed), None)
        if button is None:
            return None
        return symbol_pixmap(self._music_font, button.symbol, ICON_PIXELS, ratio, colour=ink)

    def refresh_icons(self) -> None:
        """Draw the symbols again, in the colours of the current theme."""
        screen = QGuiApplication.primaryScreen()
        ratio = screen.devicePixelRatio() if screen is not None else 1.0
        for button in self._buttons:
            button.retip()
            labelled = button.symbol.command in ("text", "emoji") and (
                button.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonTextBesideIcon
            )
            pixels = icon_content_size(button).width() if labelled else ICON_PIXELS
            pixmap = symbol_pixmap(
                self._music_font, button.symbol, pixels, ratio, font_scale=1.0 if labelled else 0.72
            )
            set_spaced_icon(button, QIcon(pixmap))
        for tool_id, button in self._every_tool():
            width = 36 if tool_id in BAR_TOOLS else None
            set_spaced_icon(
                button, icons.icon(str(button.property("glyph")), size=ICON_PIXELS, width=width)
            )

    def _dialog_parent(self) -> QWidget | None:
        """The window the palette's buttons are in, to own its dialogs."""
        return self._buttons[0].window() if self._buttons else None
