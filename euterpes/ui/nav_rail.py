"""The navigation rail on the left, as in ZettelApp: the pages, then Donate and Options."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QToolButton, QVBoxLayout, QWidget

from euterpes import APP_NAME
from euterpes.i18n import N_, _
from euterpes.ui import icons, theme

WRITE, PRACTICE, TUNER, METRONOME, COMPOSITION, LIBRARY = range(6)
PAGES = (
    (N_("Write"), "write", N_("Write and edit the score")),
    (N_("Practice"), "piano", N_("Play your part while the program plays the rest")),
    (N_("Tuner"), "fork", N_("Tune your instrument with the microphone")),
    (N_("Metronome"), "metronome", N_("A metronome with a swinging pendulum")),
    (N_("Composition"), "composition", N_("Add instrument staves, check their range")),
    (N_("Library"), "library", N_("Browse the pieces kept in your library")),
)
"""The pages in order: name, icon and tooltip (translated on display)."""

BUTTON_WIDTH = 66
"""The narrowest a rail button gets; a longer label (wider font, translation) widens them all."""
BUTTON_HEIGHT = 58
LABEL_ROOM = 10
"""The button's padding and border around its label, in pixels."""


class NavRail(QWidget):
    """Buttons for the pages, with Donate and Options at the bottom."""

    page_chosen = Signal(int)
    donate_clicked = Signal()
    options_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("NavRail")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._group = QButtonGroup(self)
        self._buttons: list[tuple[QToolButton, str]] = []
        column = QVBoxLayout(self)
        column.setContentsMargins(6, 10, 6, 10)
        column.setSpacing(4)
        for index, (name, glyph, tip) in enumerate(PAGES):
            button = self._button(glyph, _(name))
            button.setCheckable(True)
            button.setToolTip(f"{_(tip)} (Ctrl+{index + 1})")
            self._group.addButton(button, index)
            column.addWidget(button)
        column.addStretch(1)
        self._donate = self._button("heart", _("Donate"))
        self._donate.setToolTip(
            _("{name} is free. Donate on Ko-fi to support it").format(name=APP_NAME)
        )
        self._donate.setProperty("tone", "heart")
        self._donate.clicked.connect(self.donate_clicked)
        column.addWidget(self._donate)
        options = self._button("settings", _("Options"))
        options.setToolTip(_("Options (Ctrl+,)"))
        options.clicked.connect(self.options_clicked)
        column.addWidget(options)
        self._group.idClicked.connect(self.page_chosen)
        self._fit_labels()
        self.refresh_icons()

    def _button(self, glyph: str, text: str) -> QToolButton:
        button = QToolButton()
        button.setObjectName("NavButton")
        button.setIconSize(QSize(22, 22))
        button.setText(text)
        button.setAccessibleName(text)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._buttons.append((button, glyph))
        return button

    def _fit_labels(self) -> None:
        """Make every button wide enough for the longest label, so none is cut short."""
        widest = BUTTON_WIDTH
        for button, _glyph in self._buttons:
            button.ensurePolished()  # the stylesheet's smaller font, not the default one
            widest = max(widest, button.fontMetrics().horizontalAdvance(button.text()) + LABEL_ROOM)
        for button, _glyph in self._buttons:
            button.setFixedSize(widest, BUTTON_HEIGHT)
        margins = self.layout().contentsMargins()
        self.setFixedWidth(widest + margins.left() + margins.right())

    def button_for(self, index: int) -> QToolButton | None:
        """The button of a page, for the adventure to point at."""
        button = self._group.button(index)
        return button if isinstance(button, QToolButton) else None

    def select(self, index: int) -> None:
        """Show a page's button as the chosen one."""
        button = self._group.button(index)
        if button is not None:
            button.setChecked(True)

    def refresh_icons(self) -> None:
        """Draw the icons in the colours of the current theme; the heart in its own pink."""
        for button, glyph in self._buttons:
            colour = theme.current().heart if glyph == "heart" else None
            button.setIcon(icons.icon(glyph, colour, size=22))
