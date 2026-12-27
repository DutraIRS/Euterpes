"""The window's ribbon: its tabs, their groups, and what each button does."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from PySide6.QtCore import QByteArray, QMimeData, QPoint, QRect, QSize, Qt
from PySide6.QtGui import (
    QAction,
    QColor,
    QDrag,
    QIcon,
    QKeySequence,
    QMouseEvent,
    QPainter,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QColorDialog,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QMenu,
    QSpinBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.i18n import _
from euterpes.ui import icons
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.ribbon import (
    FINE_ICON,
    ICON_LABEL_GAP,
    Ribbon,
    RibbonGroup,
    RibbonPage,
    set_spaced_icon,
)
from euterpes.ui.score_view import SYMBOL_MIME
from euterpes.ui.theme import readable_on
from euterpes.ui.window_parts import Parts

if TYPE_CHECKING:
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.staff_editor import StaffEditor

PRACTICE_TAB = 5
"""The ribbon's Practice tab: its choices, shown on the Practice page only."""

RHYTHM_TAB = 6
"""The ribbon's Rhythm tab: the rhythm game, shown on the Practice page only."""

SIGHT_TAB = 7
"""The ribbon's Sight-reading tab, shown on the Practice page only."""

DICTATION_TAB = 8
"""The ribbon's Dictation tab: the dictation, shown on the Practice page only."""

PRACTICE_TABS = (PRACTICE_TAB, RHYTHM_TAB, SIGHT_TAB, DICTATION_TAB)
"""The tabs of the Practice page: its runs and its exercises."""

EDIT_TABS = (0, 1, 2, 3, 4)
"""The ribbon's editing tabs: put away while practicing."""

VIEW_TAB = 9
"""The ribbon's View tab, shown on every page."""

SMALL_TOOL_TABS = (*EDIT_TABS[1:], VIEW_TAB)
"""The tabs that begin with the mouse tools as icons; the first one has them with their words."""

INPUT_NAME_WIDTH = 190
"""The width, in pixels, a MIDI keyboard's name may take under Setup."""

LEADING_TOOLS = ("new", "open", "save", "undo", "redo")
"""The quick tools that stand just after the ribbon's tabs."""


class _DraggableToolButton(QToolButton):
    """A ribbon tool button that can be clicked or dragged onto a note on the score."""

    def __init__(self, glyph: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.glyph = glyph
        self._pressed_at: QPoint | None = None

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._pressed_at = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        start = self._pressed_at
        if (
            start is None
            or not event.buttons() & Qt.MouseButton.LeftButton
            or (event.position().toPoint() - start).manhattanLength()
            < QApplication.startDragDistance()
        ):
            super().mouseMoveEvent(event)
            return
        self._pressed_at = None
        self.setDown(False)
        data = QMimeData()
        data.setData(SYMBOL_MIME, QByteArray(self.glyph.encode("utf-8")))
        drag = QDrag(self)
        drag.setMimeData(data)
        pixmap = self.icon().pixmap(self.iconSize())
        if self.property("ribbonIconSpaced"):
            gap = round(ICON_LABEL_GAP * pixmap.devicePixelRatioF())
            x = gap if self.layoutDirection() == Qt.LayoutDirection.RightToLeft else 0
            pixmap = pixmap.copy(QRect(x, 0, pixmap.width() - gap, pixmap.height()))
        drag.setPixmap(pixmap)
        drag.setHotSpot(QPoint(pixmap.width() // 2, pixmap.height() // 2))
        drag.exec(Qt.DropAction.CopyAction)


def follow_history(
    editor: LilyPondEditor, undo: QToolButton | QAction, redo: QToolButton | QAction
) -> None:
    """Grey Undo and Redo out while the editor has nothing to undo or redo."""
    undo.setEnabled(editor.document().isUndoAvailable())
    redo.setEnabled(editor.document().isRedoAvailable())
    editor.undoAvailable.connect(undo.setEnabled)
    editor.redoAvailable.connect(redo.setEnabled)


def follow_selection(staff: StaffEditor, command: str, item: QToolButton | QAction) -> None:
    """Grey a command of the selection out while it has nothing to work on (ADR 9 §3)."""

    def show() -> None:
        item.setEnabled(staff.can(command))

    staff.selection_changed.connect(show)
    show()


class WindowRibbon:
    """Builds the ribbon and keeps the buttons the rest of the window needs.

    The buttons call the window's controllers, which need not exist until a button is pressed.

    Attributes:
        ribbon: The ribbon itself.
        buttons: Every tool button with the name of its icon.
        show_buttons: The View tab's three ways to show the score, by key.
        layout_buttons: The Pages group's two toggles, by their setting.
        page_group: The group of page arrows, shown in page mode only.
        page_label: Which page of how many.
        text_group: The View tab's Text group, put away on the Practice page.
    """

    def __init__(self, window: MainWindow, parts: Parts) -> None:
        self._window = window
        self._parts = parts
        self.buttons: list[tuple[QToolButton, str]] = []
        self.show_buttons: dict[str, QToolButton] = {}
        self.layout_buttons: dict[str, QToolButton] = {}
        self.page_label = QLabel()
        self.ribbon = Ribbon()
        pages = {
            key: self.ribbon.add_tab(name)
            for key, name in (
                ("write", _("Write")),
                ("notes", _("Notes")),
                ("marks", _("Marks")),
                ("score", _("Score")),
                ("instruments", _("Instruments")),
                ("practice", _("Practice")),
                ("rhythm", _("Rhythm")),
                ("sight", _("Sight-reading")),
                ("dictation", _("Dictation")),
                ("view", _("View")),
            )
        }
        self._quick_tools()
        parts.palette.fill(pages, self.ribbon.pinned)
        self.ribbon.pin_on(SMALL_TOOL_TABS)
        self._edit_groups(pages)
        self._instrument_group(pages["instruments"])
        self._practice_groups(pages["practice"])
        self._exercise_groups(pages)
        for tab in PRACTICE_TABS:
            self.ribbon.set_tab_shown(tab, False)  # they show on the Practice page only
        self._view_groups(pages["view"])
        self.ribbon.space_tool_labels()
        pen_width = self.pen_colour_button.width()
        self.pen_width.setFixedWidth(pen_width)
        self.pen_opacity.setFixedWidth(pen_width)
        self.read_button.setFixedWidth(pen_width)

    def _quick_tools(self) -> None:
        """New, Open, Save, Undo and Redo at the far left, before the tabs; Import and kin right."""
        window = self._window
        editor = self._parts.editor
        undo_key = QKeySequence(QKeySequence.StandardKey.Undo).toString()
        redo_key = QKeySequence(QKeySequence.StandardKey.Redo).toString()
        quick = [
            # New, Open and Save as icons, as a word processor's quick tools; the rest named.
            ("new", "", lambda: window.files.new_file(), _("Start a new score (Ctrl+N)")),
            ("open", "", lambda: window.files.open_dialog(), _("Open a score (Ctrl+O)")),
            ("save", "", lambda: window.files.save(), _("Save the score (Ctrl+S)")),
            ("undo", "", window.undo, _("Undo (Ctrl+Z)").replace("Ctrl+Z", undo_key)),
            ("redo", "", window.redo, _("Redo (Ctrl+Y)").replace("Ctrl+Y", redo_key)),
            (
                "import",
                _("Import"),
                lambda: window.files.import_dialog(),
                _("Bring in MusicXML, MIDI, a scan or a recording"),
            ),
            (
                "record",
                _("Record"),
                lambda: window.files.record_dialog(),
                _("Play and get the notes written"),
            ),
            (
                "export",
                _("Export"),
                None,
                _("Save as PDF, a picture, MIDI, MusicXML, audio or LilyPond"),
            ),
        ]
        corner: dict[str, QToolButton] = {}
        for tool in quick:
            corner[tool[0]] = self._tool(*tool)
            # The file and history tools follow the tabs; import, record and export keep the
            # far right, apart from them.
            if tool[0] in LEADING_TOOLS:
                self.ribbon.add_leading(corner[tool[0]])
            else:
                self.ribbon.add_corner(corner[tool[0]])
        # Undo and Redo sit with the quick tools, so every tab has them, as in a word processor.
        follow_history(editor, corner["undo"], corner["redo"])
        self._history = [(corner[name], corner[name].toolTip()) for name in ("undo", "redo")]
        self._selection_tools()

    def name_history(self, *deeds: str) -> None:
        """Say in the tips of Undo and Redo what each would take back or do again."""
        for (button, tip), deed in zip(self._history, deeds, strict=True):
            button.setToolTip(f"{tip}\n{deed}" if deed else tip)

    def _selection_tools(self) -> None:
        """What is done to the selection, after the quick tools whatever the tab (ADR 9 §3)."""
        tools = self._selection_commands(
            ("cut", "", "cut", _("Cut the selected notes (Ctrl+X)")),
            ("copy", "", "copy", _("Copy the selected notes (Ctrl+C)")),
            ("paste", "", "paste", _("Paste after the selected note (Ctrl+V)")),
            ("duplicate", "", "duplicate", _("Repeat the selected notes after them (Ctrl+D)")),
            ("delete", "", "rest", _("Delete the selected notes or bars (Del)")),
        )
        transpose = self._tool(
            "transpose",
            "",
            lambda: self._window.dialogs.transpose(),
            _("Transpose the selected notes (Ctrl+Shift+T)"),
        )
        follow_selection(self._parts.staff_editor, "transpose", transpose)
        for tool in (*tools, transpose):
            self.ribbon.add_yielding(tool)
        self.ribbon.offer_yielding(True)

    def _tool(
        self, glyph: str, text: str, slot: Callable[[], object] | None, tip: str
    ) -> QToolButton:
        """A tool button of the ribbon; without a ``slot`` it opens the Export menu."""
        button = _DraggableToolButton(glyph)
        button.setIcon(icons.icon(glyph))
        button.setIconSize(QSize(18, 18))
        button.setToolTip(tip)
        button.setAccessibleName(text or tip)
        if text:
            button.setText(text)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        if slot is None:
            # The export menu pops under the button on a click; giving the button the menu
            # would draw a chevron beside the text.
            button.clicked.connect(
                lambda: self._window.files.export_menu.popup(
                    button.mapToGlobal(button.rect().bottomLeft())
                )
            )
        else:
            button.clicked.connect(slot)
        self.buttons.append((button, glyph))
        return button

    def _menu_tool(
        self, glyph: str, text: str, tip: str, fill: Callable[[QMenu], None]
    ) -> QToolButton:
        """A ribbon button that opens a menu, filled afresh each time it opens."""
        menu = QMenu(self._window)
        menu.aboutToShow.connect(lambda: fill(menu))
        button = self._tool(glyph, text, lambda: None, tip)
        button.setMenu(menu)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        return button

    def _selection_commands(self, *tools: tuple[str, str, str, str]) -> list[QToolButton]:
        """Buttons for commands of the selection: icon, words, command and tooltip."""
        editor = self._parts.staff_editor
        buttons = []
        for glyph, text, command, tip in tools:
            button = self._tool(glyph, text, lambda _c=False, c=command: editor.command(c), tip)
            follow_selection(editor, command, button)
            buttons.append(button)
        return buttons

    def _edit_groups(self, pages: dict[str, RibbonPage]) -> None:
        """The Write tab's clipboard and words; the Score tab's titles; transposing."""
        window = self._window
        palette = self._parts.palette
        actions = self._menu_tool(
            "composition",
            _("Bar actions"),
            _("Insert, duplicate, delete, empty or move the chosen bar"),
            self._fill_bar_menu,
        )
        bar_tools = [palette.tool_buttons[tool_id] for tool_id in ("bar one", "bar all")]
        palette.bar_group.add_stack([*bar_tools, actions], icon=FINE_ICON)
        mouse_tools = [palette.tool_buttons[tool_id] for tool_id in ("view", "edit", "move")]
        tools = [*mouse_tools, *bar_tools, actions]
        size = QSize(
            max(button.sizeHint().width() for button in tools),
            max(button.sizeHint().height() for button in tools),
        )
        for button in tools:
            button.setFixedSize(size)
        clipboard = pages["write"].add_group(_("Clipboard"))
        (paste,) = self._selection_commands(
            ("paste", _("Paste"), "paste", _("Paste after the selected note (Ctrl+V)"))
        )
        clipboard.add_large(paste)
        clipboard.add_rows(
            self._selection_commands(
                ("cut", _("Cut"), "cut", _("Cut the selected notes (Ctrl+X)")),
                ("copy", _("Copy"), "copy", _("Copy the selected notes (Ctrl+C)")),
                (
                    "duplicate",
                    _("Duplicate"),
                    "duplicate",
                    _("Repeat the selected notes after them (Ctrl+D)"),
                ),
            )
        )
        editor = self._parts.staff_editor
        words = pages["write"].add_group(_("Words"))
        words.add_stack(
            [
                self._tool(
                    "lyrics",
                    _("Lyrics"),
                    lambda: editor.tool("lyrics"),
                    _("Click, then click a note and type the words (Ctrl+L: the selected note)"),
                ),
                self._tool(
                    "chord",
                    _("Chord"),
                    lambda: editor.tool("chord"),
                    _("Click, then click a note and type a chord name like Am7"),
                ),
            ],
            icon=FINE_ICON,
        )
        titles = pages["score"].add_group(_("Titles"))
        titles.add_large(
            self._tool(
                "write",
                _("Titles"),
                lambda: window.dialogs.titles(),
                _("Change the title, the subtitle and the composer (or double-click them)"),
            )
        )
        annotations = palette.annotation_group
        annotation_buttons = [
            (
                "text",
                self._tool(
                    "text_cursor",
                    _("Text block"),
                    lambda: window.arm_annotation("text"),
                    _("Place a text annotation above, below or between staves"),
                ),
            ),
            (
                "ink",
                self._tool(
                    "pencil",
                    _("Freehand"),
                    lambda: window.arm_annotation("ink"),
                    _("Draw a freehand annotation above, below or between staves"),
                ),
            ),
            (
                "latex",
                self._tool(
                    "latex",
                    _("LaTeX block"),
                    lambda: window.arm_annotation("latex"),
                    _("Place a LaTeX text block"),
                ),
            ),
            (
                "select",
                self._tool(
                    "hand",
                    _("Move annot."),
                    lambda: window.arm_annotation("select"),
                    _("Select, move or delete annotations"),
                ),
            ),
            (
                "read",
                self._tool(
                    "ink_text",
                    _("Ink to text"),
                    lambda: self._parts.view.read_written(),
                    _("Turn everything written with the pen since it was armed into text"),
                ),
            ),
        ]
        symbol_height = size.height()
        for button, label in zip(
            palette.annotation_buttons, (_("Text on note"), _("Emoji on note")), strict=True
        ):
            button.setText(label)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            button.setIconSize(annotation_buttons[0][1].iconSize())
            button.setFixedHeight(symbol_height)
        palette.refresh_icons()
        for _mode, button in annotation_buttons:
            button.setCheckable(True)
            button.setFixedHeight(symbol_height)

        buttons = [button for _mode, button in annotation_buttons] + palette.annotation_buttons
        read = next(button for mode, button in annotation_buttons if mode == "read")
        buttons = [button for button in buttons if button is not read]
        annotations.add_rows(buttons)
        width = max(button.sizeHint().width() for button in buttons)
        for button in buttons:
            button.setFixedWidth(width)
        read.setIcon(QIcon())
        read.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        read.setCheckable(False)  # it acts at once; it does not arm anything
        read.setToolTip(_("Turn everything written with the pen since it was armed into text"))
        read.setStyleSheet(
            "QToolButton { border: 1px solid palette(mid); border-radius: 4px;"
            " padding: 2px 10px; background: palette(button); }"
            "QToolButton:hover { border-color: palette(highlight); }"
            "QToolButton:pressed { background: palette(midlight); }"
        )
        latex = next(button for mode, button in annotation_buttons if mode == "latex")
        icon_width = min(27, 18 + width - latex.sizeHint().width())
        latex.setIconSize(QSize(icon_width, 18))
        latex.setIcon(icons.icon("latex", size=18, width=icon_width))
        for _mode, button in annotation_buttons:
            if _mode == "select":
                button.setAccessibleName(_("Select, move or delete annotations"))
        self.read_button = read
        controls = self._pen_controls(annotations, symbol_height, read)

        def show_annotation_mode(mode: str | None) -> None:
            for key, button in annotation_buttons:
                button.setChecked(mode == key)
            # The pen's settings stand only while the pen itself is armed.
            for control in controls:
                control.setVisible(mode == "ink")

        self._parts.view.annotation_mode_changed.connect(show_annotation_mode)
        show_annotation_mode(None)

    def _pen_controls(
        self, group: RibbonGroup, height: int, read: QToolButton
    ) -> tuple[QToolButton, QDoubleSpinBox, QToolButton, QSpinBox]:
        """Add the pen's colour, thickness and opacity controls, and *Ink to text*."""
        self.pen_colour = QColor("#202020")
        colour_button = QToolButton()
        self.pen_colour_button = colour_button
        colour_button.setText(_("Pen colour"))
        colour_button.setAccessibleName(_("Pen colour"))
        colour_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.pen_width = QDoubleSpinBox()
        self.pen_width.setDecimals(1)
        self.pen_width.setRange(0.1, 4.0)
        self.pen_width.setSingleStep(0.10)
        self.pen_width.setValue(0.2)
        self.pen_width.setPrefix(_("Width "))
        self.pen_width.setToolTip(_("Pen width in staff spaces"))
        self.pen_opacity = QSpinBox()
        self.pen_opacity.setRange(1, 100)
        self.pen_opacity.setSingleStep(10)
        self.pen_opacity.setValue(100)
        self.pen_opacity.setPrefix(_("Opacity "))
        self.pen_opacity.setSuffix("%")
        self.pen_opacity.setToolTip(_("Pen opacity"))
        controls = (colour_button, self.pen_width, read, self.pen_opacity)
        for control in controls:
            control.setFixedHeight(height)

        def update_pen() -> None:
            swatch = QPixmap(16, 16)
            swatch.fill(self.pen_colour)
            painter = QPainter(swatch)
            painter.setPen(QColor(readable_on(self.pen_colour.name())))
            painter.drawRect(0, 0, swatch.width() - 1, swatch.height() - 1)
            painter.end()
            set_spaced_icon(colour_button, QIcon(swatch))
            self._parts.view.set_annotation_pen(
                self.pen_colour.name(), self.pen_width.value(), self.pen_opacity.value() / 100
            )

        def choose_colour() -> None:
            chosen = QColorDialog.getColor(self.pen_colour, self._window, _("Pen colour"))
            if chosen.isValid():
                self.pen_colour = chosen
                update_pen()

        colour_button.clicked.connect(choose_colour)
        self.pen_width.valueChanged.connect(update_pen)
        self.pen_opacity.valueChanged.connect(update_pen)
        group.add_rows(controls, rows=2)  # two by two
        update_pen()
        width = max(control.sizeHint().width() for control in controls)
        for control in controls:
            control.setFixedWidth(width)
        return controls

    def _fill_bar_menu(self, menu: QMenu) -> None:
        """What can be done to the chosen bar, with the key for each."""
        menu.clear()
        for words, action in (
            (_("Insert an empty bar before it (Ins)"), "insert"),
            (_("Add an empty bar at the end"), "append"),
            (_("Duplicate it (Ctrl+D)"), "duplicate"),
            (_("Delete it (Del)"), "delete"),
            (_("Empty it: rests"), "clear"),
            (_("Move it earlier (Alt+Left)"), "left"),
            (_("Move it later (Alt+Right)"), "right"),
        ):
            menu.addAction(words).triggered.connect(
                lambda _checked=False, a=action: self._parts.staff_editor.command(f"bar {a}")
            )

    def _instrument_group(self, page: RibbonPage) -> None:
        """The Instruments tab: the instruments, their staves and parts, and transposing."""
        window = self._window
        group = page.add_group(_("Instruments"))
        group.add_large(
            self._menu_tool(
                "composition",
                _("Add instrument"),
                _("Add a staff for an instrument, beside the others"),
                lambda menu: window.staves.fill_add_menu(menu),
            )
        )
        group.add_rows(
            [
                self._menu_tool(
                    "composition",
                    _("Change instrument"),
                    _("Give a staff an instrument: its name, sound, clef and transposition"),
                    lambda menu: window.staves.fill_assign_menu(menu),
                ),
                self._tool(
                    "select",
                    _("Instruments…"),
                    lambda: window.staves.show_dialog(),
                    _(
                        "Name, order and remove the staves, check that each fits its "
                        "instrument, save one as a part"
                    ),
                ),
                self._menu_tool(
                    "export",
                    _("Extract part"),
                    _("Save one staff as a score of its own"),
                    lambda menu: window.staves.fill_part_menu(menu),
                ),
            ]
        )
        transpose = page.add_group(_("Transpose"))
        transpose.add_large(
            self._tool(
                "transpose",
                _("Transpose"),
                lambda: window.dialogs.transpose(),
                _("Transpose the selection or the whole score (Ctrl+Shift+T)"),
            )
        )

    def _practice_groups(self, page: RibbonPage) -> None:
        """The Practice tab: the choices of a run, taken out of the side panel.

        Start is first, where no list of staves, however long, pushes it out of the window. What
        is set once is behind Setup, which says what notes are played on while it is folded.
        """
        panel = self._parts.panel

        def group(key: str, caption: str) -> RibbonGroup:
            added = page.add_group(caption)
            added.add_widget(panel.detach(key))
            return added

        group("run", _("Play"))
        group("part", _("Part"))
        group("music", _("Tempo"))
        setup = page.add_group("")
        tip = _("What you play on, how late it is heard, and what the score shows of your playing")
        button = setup.add_large(self._tool("settings", _("Setup"), lambda: None, tip))
        button.setCheckable(True)
        folded = (group("input", _("Input")), group("score", _("On the score")))

        def show(opened: bool) -> None:
            settings.put(settings.PRACTICE_SETUP, opened)
            for each in folded:
                each.setVisible(opened)

        def name(played_on: str) -> None:
            words = setup.caption.fontMetrics()
            shown = words.elidedText(played_on, Qt.TextElideMode.ElideRight, INPUT_NAME_WIDTH)
            setup.caption.setText(shown)
            setup.caption.setToolTip(played_on)

        button.setChecked(bool(settings.get(settings.PRACTICE_SETUP)))
        show(button.isChecked())
        button.toggled.connect(show)
        name(panel.input_name)
        panel.input_named.connect(name)

    def _exercise_groups(self, pages: dict[str, RibbonPage]) -> None:
        """The exercises' tabs: each one's choices, buttons and tools, from its page."""
        window = self._window
        for key, exercise in (
            ("rhythm", window.rhythm_page),
            ("sight", window.sight_page),
            ("dictation", window.dictation_page),
        ):
            for caption, content in exercise.ribbon_sections():
                group = pages[key].add_group(caption)
                if isinstance(content, QWidget):
                    group.add_widget(content)
                else:
                    group.add_rows(list(content))

    def _view_groups(self, page: RibbonPage) -> None:
        """The View tab: zoom, how the score is shown, the pages, the text beside it."""
        window = self._window
        view = self._parts.view
        zoom = page.add_group(_("Zoom"))
        zoom.add_stack(
            [
                self._tool(
                    "zoom_out",
                    _("Smaller"),
                    lambda: window.display.zoom(1 / 1.15),
                    _("Smaller (Ctrl+Minus)"),
                ),
                self._tool(
                    "zoom_in",
                    _("Larger"),
                    lambda: window.display.zoom(1.15),
                    _("Larger (Ctrl+Plus)"),
                ),
            ],
            icon=FINE_ICON,
        )
        shown = page.add_group(_("Show the score"))
        modes = QButtonGroup(window)
        modes.setExclusive(True)
        for key, text, tip in (
            ("pages", _("Pages"), _("On sheets of paper, one after another")),
            ("scroll", _("Scroll"), _("As one long scroll")),
            ("follow", _("Follow"), _("On one line that slides past a cursor that stays put")),
        ):
            button = self._tool(
                key, text, lambda _checked=False, k=key: window.display.show_as(k), tip
            )
            button.setCheckable(True)
            modes.addButton(button)
            self.show_buttons[key] = button
        shown.add_stack(list(self.show_buttons.values()), icon=FINE_ICON)
        self.page_group = page.add_group(_("Pages"))
        back = self._tool("back", "", lambda: view.turn_page(-1), _("The page before (Ctrl+Left)"))
        forward = self._tool(
            "forward", "", lambda: view.turn_page(1), _("The next page (Ctrl+Right)")
        )
        self.page_label.setProperty("role", "caption")
        arrows = QHBoxLayout()
        arrows.setContentsMargins(0, 0, 0, 0)
        for widget in (back, self.page_label, forward):
            arrows.addWidget(widget)
        for key, text, tip, setting in (
            (
                "two_pages",
                _("Two pages"),
                _("Show two pages side by side, as a book's spread"),
                settings.SCORE_TWO_PAGES,
            ),
            (
                "landscape",
                _("Horizontal"),
                _("Turn the pages sideways, to landscape"),
                settings.SCORE_PAPER_LANDSCAPE,
            ),
        ):
            toggle = self._tool(
                key, text, lambda _c=False, s=setting: window.display.toggle_page_layout(s), tip
            )
            toggle.setCheckable(True)
            toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            self.layout_buttons[setting] = toggle
        options = QHBoxLayout()
        options.setContentsMargins(0, 0, 0, 0)
        for toggle in self.layout_buttons.values():
            options.addWidget(toggle)
        stack = QWidget()
        column = QVBoxLayout(stack)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(1)
        column.addLayout(arrows)
        column.addLayout(options)
        self.page_group.add_widget(stack)
        text = page.add_group(_("Text"))
        self.text_group = text  # put away on the Practice page, where the text cannot show
        text.add_large(
            self._tool(
                "panel",
                _("Text"),
                lambda: window.show_text_panel(None),
                _("Show or hide the text of the score (Ctrl+T)"),
            )
        )
