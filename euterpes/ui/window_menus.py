"""The window's menus."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QAction, QActionGroup, QDesktopServices, QKeySequence
from PySide6.QtWidgets import QMenu, QMenuBar

from euterpes import APP_NAME, BUG_REPORT_URL, DOCS_URL, settings
from euterpes.core.model import Score
from euterpes.i18n import _
from euterpes.paths import ensure_dir, logs_dir
from euterpes.services.player import Player
from euterpes.ui import title_bar
from euterpes.ui.nav_rail import LIBRARY, METRONOME, PRACTICE, TUNER, WRITE
from euterpes.ui.practice_panel import staff_labels
from euterpes.ui.theme import SCORE_THEMES, THEMES
from euterpes.ui.window_parts import Parts
from euterpes.ui.window_ribbon import follow_history, follow_selection

if TYPE_CHECKING:
    from euterpes.ui.main_window import MainWindow


@dataclass(frozen=True, slots=True)
class Playing:
    """The playing commands of the window.

    Attributes:
        toggle: Play or pause.
        stop: Stop everything.
        restart: Begin the practice run again.
        player: What plays, for hearing one staff alone.
        score: The score as it is now.
    """

    toggle: Callable[[], None]
    stop: Callable[[], None]
    restart: Callable[[], None]
    player: Player
    score: Callable[[], Score]


def open_log_folder() -> None:
    """Show the folder of the log files, which a report of a problem can be read from."""
    try:
        folder = ensure_dir(logs_dir())
    except OSError:
        return  # nowhere to keep a log: there is nothing to show
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))


def build_menus(window: MainWindow, parts: Parts, playing: Playing) -> None:
    """Fill the window's menu bar: File, Edit, View, Playback and Help."""
    menus = _Menus(window, parts)
    bar = menus.bar()
    menus.files(bar.addMenu(_("&File")))
    menus.edit(bar.addMenu(_("&Edit")))
    menus.view(bar.addMenu(_("&View")))
    menus.playback(bar.addMenu(_("&Playback")), playing)
    menus.help(bar.addMenu(_("&Help")))


class _Menus:
    def __init__(self, window: MainWindow, parts: Parts) -> None:
        self._window = window
        self._parts = parts

    def bar(self) -> QMenuBar:
        """The bar the menus go in: in the window's own title bar on Windows, else Qt's.

        Once the title bar holds the menus, ``menuBar()`` must not be called: Qt would put a
        new, empty menu bar in its place.
        """
        window = self._window
        if not title_bar.wanted():
            return window.menuBar()
        bar = QMenuBar()
        window.use_title_bar(title_bar.TitleBar(window, bar))
        return bar

    def _action(
        self,
        menu: QMenu,
        text: str,
        slot: Callable[..., object],
        shortcut: str | QKeySequence | QKeySequence.StandardKey | None = None,
    ) -> QAction:
        action = QAction(text, self._window)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
            action.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
        action.triggered.connect(slot)
        menu.addAction(action)
        return action

    def files(self, menu: QMenu) -> None:
        files = self._window.files
        keys = QKeySequence.StandardKey
        self._action(menu, _("&New"), files.new_file, keys.New)
        self._action(menu, _("&Open…"), files.open_dialog, keys.Open)
        self._action(menu, _("&Save"), files.save, keys.Save)
        self._action(menu, _("Save &As…"), files.save_as, keys.SaveAs)
        menu.addSeparator()
        self._action(menu, _("&Import…"), files.import_dialog, "Ctrl+I")
        self._action(menu, _("Add to &library…"), files.add_to_library_dialog, "Ctrl+Shift+I")
        self._action(menu, _("&Record from keyboard or microphone…"), files.record_dialog)
        menu.addMenu(files.export_menu)
        menu.addSeparator()
        self._action(menu, _("&Quit"), self._window.close, keys.Quit)

    def edit(self, menu: QMenu) -> None:
        editor = self._parts.editor
        keys = QKeySequence.StandardKey
        follow_history(
            editor,
            self._action(menu, _("&Undo"), self._window.undo, keys.Undo),
            self._action(menu, _("&Redo"), self._window.redo, keys.Redo),
        )
        menu.addSeparator()
        staff = self._parts.staff_editor
        self._action(menu, _("Select &all notes"), lambda: staff.command("select all"))
        for text, command in (
            (_("&Copy notes"), "copy"),
            (_("Cu&t notes"), "cut"),
            (_("&Paste notes"), "paste"),
            (_("D&uplicate notes"), "duplicate"),
            (_("&Delete notes"), "rest"),
        ):
            action = self._action(menu, text, lambda _c=False, c=command: staff.command(c))
            follow_selection(staff, command, action)
        self._action(menu, _("&Transpose…"), self._window.dialogs.transpose, "Ctrl+Shift+T")
        self._action(menu, _("&Lyrics"), self._window.type_lyrics, "Ctrl+L")
        menu.addSeparator()
        find = self._window.find_in_text
        self._action(menu, _("&Find in the text…"), lambda: find(False), "Ctrl+F")
        self._action(menu, _("R&eplace in the text…"), lambda: find(True), "Ctrl+H")
        self._action(menu, _("&Go to bar…"), self._window.go_to_bar, "Ctrl+G")

    def view(self, menu: QMenu) -> None:
        window = self._window
        for index, page in ((WRITE, _("&Write")), (PRACTICE, _("&Practice")), (TUNER, _("&Tuner"))):
            self._action(
                menu, page, lambda _c=False, i=index: window.show_page(i), f"Ctrl+{index + 1}"
            )
        self._action(menu, _("&Metronome"), lambda: window.show_page(METRONOME), "Ctrl+4")
        self._action(menu, _("&Library"), lambda: window.show_page(LIBRARY), "Ctrl+5")
        menu.addSeparator()
        self._action(menu, _("Show the &text"), lambda: window.show_text_panel(None), "Ctrl+T")
        self._shown_score(menu)
        self._theme_menu(menu, _("Theme of the &program"), THEMES, settings.THEME, window.set_theme)
        self._theme_menu(
            menu,
            _("Theme of the &score"),
            SCORE_THEMES,
            settings.SCORE_THEME,
            window.set_score_theme,
        )

    def _shown_score(self, menu: QMenu) -> None:
        """The View menu's zoom and pages."""
        display = self._window.display
        parts = self._parts
        keys = QKeySequence.StandardKey
        # Text after a tab is what the menu shows for the shortcut: "Ctrl+Plus", not "Ctrl++".
        self._action(
            menu,
            _("Zoom &in") + "\t" + _("Ctrl+Plus"),
            lambda: display.zoom(1.15),
            keys.ZoomIn,
        )
        self._action(
            menu,
            _("Zoom &out") + "\t" + _("Ctrl+Minus"),
            lambda: display.zoom(1 / 1.15),
            keys.ZoomOut,
        )

        def fit() -> None:
            if not display.fit_lines():
                self._window.flash(_("The lines already fill the width"))

        self._action(menu, _("Fit the wi&dth"), fit, "Ctrl+0")
        menu.addSeparator()
        pages = self._action(
            menu, _("Show one &page at a time"), display.toggle_page_mode, "Ctrl+Shift+P"
        )
        self._ticked(menu, pages, lambda: parts.view.page_mode)
        follow = self._action(
            menu, _("&Follow the cursor on one line"), display.toggle_follow_mode, "Ctrl+Shift+F"
        )
        self._ticked(menu, follow, lambda: parts.view.follow_mode)
        self._action(menu, _("The page be&fore"), lambda: parts.view.turn_page(-1), "Ctrl+Left")
        self._action(menu, _("The &next page"), lambda: parts.view.turn_page(1), "Ctrl+Right")

    def _ticked(self, menu: QMenu, action: QAction, state: Callable[[], bool]) -> None:
        """Make an action checkable, ticked afresh each time its menu opens.

        What it tells of is also changed from the ribbon, from Options and at startup.
        """
        action.setCheckable(True)
        menu.aboutToShow.connect(lambda: action.setChecked(state()))

    def _theme_menu(
        self,
        view: QMenu,
        title: str,
        themes: Mapping[str, str],
        key: str,
        choose: Callable[[str], None],
    ) -> None:
        """One theme menu: every theme a checkable action, the current one checked."""
        menu = view.addMenu(title)
        group = QActionGroup(self._window)
        actions: dict[str, QAction] = {}
        for value, name in themes.items():
            action = QAction(_(name), self._window, checkable=True)
            action.setChecked(value == settings.get(key))
            action.triggered.connect(lambda _c=False, v=value: choose(v))
            group.addAction(action)
            menu.addAction(action)
            actions[value] = action

        def tick() -> None:  # Options changes the theme too
            if (current := actions.get(settings.get(key))) is not None:
                current.setChecked(True)

        menu.aboutToShow.connect(tick)

    def playback(self, menu: QMenu, playing: Playing) -> None:
        sound = self._window.sound
        self._action(menu, _("&Play or pause"), playing.toggle, "Ctrl+Space")
        self._action(menu, _("&Stop"), playing.stop, "Ctrl+.")
        self._action(menu, _("&Restart practice"), playing.restart, "Ctrl+R")
        self._solo_menu(menu.addMenu(_("S&olo")), playing)
        menu.addSeparator()
        self._action(menu, _("Mute or unmute the &speaker"), sound.toggle_muted, "Ctrl+Shift+K")
        self._action(menu, _("Mute or unmute the &microphone"), sound.mic_clicked, "Ctrl+Shift+M")

    def _solo_menu(self, menu: QMenu, playing: Playing) -> None:
        """All parts, or one staff heard alone: listed afresh each time the menu opens."""

        def fill() -> None:
            menu.clear()
            group = QActionGroup(menu)
            labels = staff_labels(playing.score())
            for staff, text in ((None, _("All parts")), *enumerate(labels)):
                action = QAction(text.replace("&", "&&"), group, checkable=True)
                action.setChecked(staff == playing.player.solo)
                action.triggered.connect(lambda _c=False, s=staff: playing.player.set_solo(s))
                menu.addAction(action)

        menu.aboutToShow.connect(fill)

    def help(self, menu: QMenu) -> None:
        window = self._window
        window.tutorial.add_menu_actions(menu)
        menu.addSeparator()
        self._action(menu, _("&Documentation"), lambda: window.open_url(DOCS_URL), "F1")
        self._action(menu, _("Report a &problem…"), lambda: window.open_url(BUG_REPORT_URL))
        self._action(menu, _("Open the &log folder"), open_log_folder)
        updates = window.updates
        updates.action = QAction(_("Check for updates at startup"), window)
        updates.action.setCheckable(True)
        updates.action.setChecked(settings.get(settings.UPDATE_CHECK))
        updates.action.toggled.connect(updates.set_enabled)
        menu.addAction(updates.action)
        menu.addSeparator()
        self._action(menu, _("Donate on &Ko-fi…"), window.donate)
        self._action(menu, _("&Options…"), window.dialogs.options, "Ctrl+,")
        self._action(menu, _("&About {name}").format(name=APP_NAME), window.dialogs.about)
