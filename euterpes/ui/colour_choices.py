"""The two colour buttons of Options: one over the theme's colour, one for a note's."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QSize, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import QColorDialog, QHBoxLayout, QPushButton, QWidget

from euterpes import settings
from euterpes.i18n import _
from euterpes.ui import theme as themes


class ColourChoice(QWidget):
    """A swatch that opens a colour picker, and a button back to the theme's own colour."""

    changed = Signal(str, str)
    """A colour was chosen (its name, and ``#rrggbb``), or put back to the theme's (empty)."""

    def __init__(self, name: str, title: str, value: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.name = name
        self.title = title
        self.value = ""
        self.swatch = QPushButton()
        self.swatch.setAccessibleName(title)
        self.swatch.clicked.connect(self._pick)
        self.reset = QPushButton(_("Use the theme's colour"))
        self.reset.setFlat(True)
        self.reset.clicked.connect(lambda: self.choose(""))
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.swatch)
        row.addWidget(self.reset)
        row.addStretch(1)
        self._show(value)

    def shown(self) -> str:
        """The colour the swatch shows: the chosen one, or the theme's own."""
        return self.value or str(getattr(themes.current(), self.name))

    def choose(self, value: str) -> None:
        """Take a colour (or "" for the theme's), show it and say so."""
        if value != self.value:
            self._show(value)
            self.changed.emit(self.name, value)

    def refresh(self) -> None:
        """Draw the swatch again: the theme's own colour may be another now."""
        self._show(self.value)

    def _show(self, value: str) -> None:
        self.value = value
        swatch = QPixmap(28, 16)
        swatch.fill(QColor(self.shown()))
        self.swatch.setIcon(QIcon(swatch))
        self.swatch.setIconSize(QSize(28, 16))
        self.swatch.setText(value.upper() if value else _("The theme's"))
        self.reset.setVisible(bool(value))

    def _pick(self) -> None:
        colour = QColorDialog.getColor(QColor(self.shown()), self, self.title)
        if colour.isValid():
            self.choose(colour.name())


class NoteSwatch(QPushButton):
    """A swatch that opens a colour picker and keeps the colour of one note colour key."""

    chosen = Signal()
    """A colour was picked and kept."""

    def __init__(
        self,
        key: str,
        title: str,
        parent: QWidget | None = None,
        prefix: str = "",
        lookup: Callable[[str], str] | None = None,
    ) -> None:
        super().__init__(parent)
        self.key = key
        self.title = title
        self.prefix = prefix or settings.NOTES_COLOUR
        self.lookup = lookup or settings.note_colour
        self.setAccessibleName(title)
        self.setFixedWidth(64)
        self.clicked.connect(self._pick)
        self.show_colour()

    def show_colour(self) -> None:
        """Draw the swatch in the colour now kept."""
        swatch = QPixmap(40, 16)
        swatch.fill(QColor(self.lookup(self.key)))
        self.setIcon(QIcon(swatch))
        self.setIconSize(QSize(40, 16))

    def _pick(self) -> None:
        colour = QColorDialog.getColor(QColor(self.lookup(self.key)), self, self.title)
        if colour.isValid():
            settings.put(self.prefix + self.key, colour.name())
            self.show_colour()
            self.chosen.emit()
