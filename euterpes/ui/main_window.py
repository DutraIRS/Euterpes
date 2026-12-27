"""The main window: pages to write, practice, tune and keep time, in the manner of ZettelApp.

The Write page holds the LilyPond text beside the score. Typing pauses for a moment and the
text is read again; the score and the playback follow, and what cannot be read is underlined in
the text. Clicking a note selects its text, moving the text cursor highlights its note, and
notes can be dragged and dropped on the staff. The Practice page shows the score with the
practice panel and a piano keyboard. A rail on the left switches pages, and the bar at the
bottom holds playback and the switches of the microphone and the sound.

The window joins its parts (:mod:`euterpes.ui.window_parts`) to one another. What it does with
files, staves, sound, the score's display and its dialogs is each a controller's.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Iterable
from fractions import Fraction
from pathlib import Path

from PySide6.QtCore import QByteArray, QEvent, QMimeData, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import (
    QCloseEvent,
    QDesktopServices,
    QDragEnterEvent,
    QDragMoveEvent,
    QDropEvent,
    QResizeEvent,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QMainWindow,
    QMessageBox,
    QScrollArea,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import APP_NAME, SPONSOR_URL, settings
from euterpes.core.lilypond import Document
from euterpes.core.model import Bar, EventKind
from euterpes.core.selection import ScoreState
from euterpes.core.transport import TransportState
from euterpes.i18n import _
from euterpes.paths import resource_path
from euterpes.services.player import Player
from euterpes.services.session import Marks, Session
from euterpes.ui import icons, staff_tools, theme, title_bar
from euterpes.ui.annotation_history import AnnotationHistory
from euterpes.ui.background import wait_for_background
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.exercises import (
    DictationPage,
    ExercisePage,
    PlayAlongPage,
    RhythmGamePage,
    SightReadingPage,
)
from euterpes.ui.file_controller import Files, FileScreen, Writers
from euterpes.ui.find_bar import FindBar
from euterpes.ui.handwriting import Handwriting
from euterpes.ui.instrument_controller import StaffActions, StaffScreen
from euterpes.ui.latex_setup import ensure_compiler
from euterpes.ui.nav_rail import LIBRARY, METRONOME, PRACTICE, TUNER, WRITE
from euterpes.ui.replay import ReplayWindow
from euterpes.ui.ribbon import icon_content_size, set_spaced_icon
from euterpes.ui.score_display import ScoreDisplay
from euterpes.ui.score_menu import Doings, ScoreMenu
from euterpes.ui.side_pane import Panel, PianoFold, SidePane
from euterpes.ui.single_instance import valid_token
from euterpes.ui.sound_controller import Sound
from euterpes.ui.text_ribbon import SASH_WIDTH
from euterpes.ui.theme import apply_theme
from euterpes.ui.tutorial import Tutorial
from euterpes.ui.update_controller import Updates
from euterpes.ui.window_dialogs import Dialogs
from euterpes.ui.window_menus import Playing, build_menus
from euterpes.ui.window_parts import Builder, Host, Outside, Parts, build_parts
from euterpes.ui.window_ribbon import (
    DICTATION_TAB,
    EDIT_TABS,
    PINNED_TABS,
    PRACTICE_TAB,
    PRACTICE_TABS,
    RHYTHM_TAB,
    SIGHT_TAB,
    WindowRibbon,
)

REREAD_DELAY_MS = 300
"""How long after the last keystroke the text is read again."""

TICK_MS = 16
"""How often playback is fed and the cursor moved: about sixty times a second."""

IDLE_TICK_MS = 50
"""The same while nothing plays or listens, to spare the processor. Playing that starts is fed
within this long, well inside the player's lookahead."""

LAUNCH_WAIT_MS = 300
"""How often it is looked whether the dialog a second launch's file waits for has closed."""

LIBRARY_DELAY_MS = 100
"""How long after the window is made the library is read: late enough for the window to be
painted first, as a large library takes a while to list."""

_STACK_OF_PAGE = {WRITE: 0, PRACTICE: 0, TUNER: 1, METRONOME: 2, LIBRARY: 3}

TEXT, PRACTICING = "text", "practice"
"""The panels of the pane left of the score."""

LEAST_FOR_PIANO = 640
"""The height of a window, in pixels, from which the Practice page opens with its piano out."""

COMFORTABLE = QSize(1360, 860)
"""The window's size where the screen has room for it."""


def fitted_size(available: QSize) -> QSize | None:
    """The window's first size on a screen with this free area; None to open maximised.

    A screen with room for the comfortable size gets it; a smaller one is filled.
    """
    if COMFORTABLE.width() <= available.width() and COMFORTABLE.height() <= available.height():
        return COMFORTABLE
    return None


def dropped_file(data: QMimeData) -> Path | None:
    """The file on this computer a drag carries (the first, if several), or None."""
    if not data.hasUrls():
        return None
    return next((Path(url.toLocalFile()) for url in data.urls() if url.isLocalFile()), None)


class PageScroller(QScrollArea):
    """A page of the main stack, scrollable when the window is smaller than it needs.

    A page's own minimum height used to flow into the stack's, and the stack's into the
    window's: the tuner asked for 726px and no window could be smaller. Inside the
    scroller the page keeps its layout but loses its vote on the window's size.
    """

    def __init__(self, page: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setWidget(page)


WELCOME = ("library_seed", "seikilos-epitaph", "seikilos-epitaph.ly")
"""The opening score: the Epitaph of Seikilos, as the library seeds it under Antiquity."""


def welcome_text() -> str:
    """The score shown the first time: the Epitaph of Seikilos, to listen to and play with."""
    return resource_path(*WELCOME).read_text(encoding="utf-8")


class MainWindow(QMainWindow):
    """The one window of the program.

    Attributes:
        files: Opens, saves, imports and exports the score.
        staves: Changes the staves and their instruments.
        sound: The microphone and the sound.
        display: How the score is shown.
        dialogs: The windows it opens.
        updates: Looks for newer versions.
        ribbon: The ribbon and its buttons.
        tutorial: The adventure that teaches the program.
        title_bar: The window's own top row, on Windows; elsewhere the desktop draws one.
    """

    def __init__(
        self,
        session: Session,
        player: Player,
        music_font: str,
        outside: Outside | None = None,
        build: Builder = build_parts,
    ) -> None:
        super().__init__()
        outside = outside or Outside()
        self._session = session
        self._player = player
        self._output_latency = outside.output_latency or (lambda: 0.0)
        self._document = session.document
        self._cursor_waiting = False
        self._annotation_score = session.serial
        """The score the scribbles Undo holds belong to."""
        self._unread = False
        """Whether the text changed since it was last read."""
        self._reread = QTimer(self)
        self._ticker = QTimer(self)
        self._run_began = False
        """Whether a practice run is going, whose end stops the metronome."""
        self._page = WRITE
        self._show_pendulum = settings.get(settings.SHOW_PENDULUM)
        self._ghost_previewed = False
        """Whether the menu that sizes the metronome behind the score is open."""
        self._ghost_wanted = (False, 0)
        """Whether the metronome shows behind the score while it ticks, and how big."""
        self._ghost_shown: tuple[bool, str, int] = (False, "", 0)
        self.restarting = False
        """Whether the window is closing so that the program starts again (a new language)."""
        self.note_click_count = 0
        """Notes clicked in the score, which the tutorial watches for."""
        self.staff_edit_count = 0
        """Edits made on the staff, which the tutorial watches for."""
        self.title_bar: title_bar.TitleBar | None = None
        self._frame: title_bar.WindowFrame | None = None
        self.setAcceptDrops(True)  # files dragged in from outside open or import
        host = Host(session, self._current, self._reread_now, self.flash, self._read_now)
        parts = build(self, player, music_font, outside, host)
        self._take(parts)
        self.apply_picture_delay()
        self._make_controllers(host, outside, parts, music_font)
        self._editor.setPlainText(session.text)
        self._reread_now()
        self.show_page(WRITE)
        self._view.setFocus()  # so that Space plays at once
        self._ticker.start(TICK_MS)
        self._library_load = QTimer(self, singleShot=True, interval=LIBRARY_DELAY_MS)
        self._library_load.timeout.connect(parts.library.load)
        self._library_load.start()

    def _take(self, parts: Parts) -> None:
        """Keep the parts the window itself works with."""
        self._parts = parts
        self._editor = parts.editor
        self._view = parts.view
        self._scroll = parts.scroll
        self._bar = parts.bar
        self._nav = parts.nav
        self._stack = parts.stack
        self._panel = parts.panel
        self._keyboard = parts.keyboard
        self._palette = parts.palette
        self._staff_editor = parts.staff_editor
        self._lyrics = parts.lyrics
        self._chords = parts.chords
        self._tuner = parts.tuner
        self._metronome = parts.metronome
        self._library_page = parts.library_page
        self._instruments = parts.instruments
        self._practice = parts.practice
        self._takes = parts.takes

    def _make_controllers(
        self, host: Host, outside: Outside, parts: Parts, music_font: str
    ) -> None:
        """Make the controllers, the ribbon, the pages and the menus, and join them."""
        screen = FileScreen(
            self._reread.isActive, self.show_page, lambda: self.show_text_panel(True)
        )
        writers = Writers(music_font, outside.mp3, outside.engraver)
        self.files = Files(self, self._player, writers, host, parts, screen)
        self._export_menu = self.files.export_menu
        self._exports = self.files.exports
        self._lilypond = self.files.lilypond
        self.updates = Updates(self, outside.update_check)
        self._text_toggle = QToolButton()
        self._text_toggle.setCheckable(True)
        self._text_toggle.hide()  # the ribbon on the splitter shows the state now
        self._text_toggle.toggled.connect(self.show_text_panel)
        self._exercise_pages(music_font)
        self.ribbon = WindowRibbon(self, parts)
        self._toolbar = self.ribbon.ribbon
        self.display = ScoreDisplay(self, parts, self.ribbon)
        self.display.zoom_elsewhere = self._zoom_exercise
        self._build()
        self.sound = Sound(self, self._player, outside, parts, lambda: self._page)
        staff_screen = StaffScreen(lambda: self._page, self.show_page, self._note_clicked)
        self.staves = StaffActions(self, host, parts, self.files, staff_screen)
        self.dialogs = Dialogs(self, host, outside, parts, music_font, self._output_latency)
        self.tutorial = Tutorial(self)
        playing = Playing(
            self._player_toggle,
            self._player_stop,
            self._restart_practice,
            self._player,
            lambda: self._document.score,
        )
        build_menus(self, parts, playing)
        doings = Doings(
            self._start_from,
            parts.loop.loop_from,
            parts.loop.loop_to,
            self.dialogs.transpose,
            lambda: None if self._page == PRACTICE else lambda: self.show_page(PRACTICE),
        )
        ScoreMenu(self._view, self._staff_editor, self._current, doings)
        self._connect()
        self._view.annotations_changed.connect(self._annotations_changed)
        self._editor.before_undo = self._undo_annotation
        self._editor.before_redo = self._redo_annotation
        text = self._editor.document()
        self._annotation_history = AnnotationHistory(text)
        text.undoCommandAdded.connect(self._show_history)
        text.undoAvailable.connect(lambda _on: self._show_history())
        text.redoAvailable.connect(lambda _on: self._show_history())
        self._tell_history(self._editor)
        self._view.annotation_text_requested.connect(self._annotation_text_requested)
        self.handwriting = Handwriting(
            self, self._view, self._session, outside.handwriting, self.flash
        )
        self._restore_options()

    def _exercise_pages(self, music_font: str) -> None:
        """The exercises' pages, before the ribbon fills their tabs.

        Each plays on a companion of the practice player: the rhythm on its woodblock,
        sight-reading and the dictation on the sound the open piece plays in.
        """
        practice = self._practice
        self.rhythm_page = RhythmGamePage(practice.companion(woodblock=True), music_font)
        self.sight_page = SightReadingPage(practice.companion(), music_font)
        self.dictation_page = DictationPage(practice.companion(), music_font, self.flash)
        for game in (self.rhythm_page, self.sight_page):
            game.input_choices = self._practice.for_a_game
        # Sight-reading is played on the on-screen piano, which takes the computer's keys only
        # with the focus: a run gives it, wherever the focus was left (a tab, the Bars box).
        self.sight_page.run_begun = self._keyboard.setFocus
        answer = self.dictation_page.answer_editor
        answer.undoAvailable.connect(lambda _on: self._show_history())
        answer.redoAvailable.connect(lambda _on: self._show_history())
        self._tell_history(answer)
        self._exercise_of_tab: dict[int, ExercisePage] = {
            RHYTHM_TAB: self.rhythm_page,
            SIGHT_TAB: self.sight_page,
            DICTATION_TAB: self.dictation_page,
        }
        self._diverted: Callable[[int, int, float | None], None] | None = None
        self._exercise_tab = PRACTICE_TAB  # the Practice page opens again on the tab left

    def _ribbon_tab_changed(self, index: int) -> None:
        """Show the exercise whose tab is chosen in the score's place; stop the others.

        While the Rhythm or the Sight-reading tab is chosen, the notes played on a MIDI
        keyboard or the on-screen piano, or heard from the microphone, go to the exercise, not
        to a practice run.
        """
        if index in PRACTICE_TABS:
            self._exercise_tab = index
        chosen = self._exercise_of_tab.get(index)
        for page in self._exercise_of_tab.values():
            if page is not chosen:
                page.deactivate()
        self._exercises.setCurrentIndex(self._exercise_places.get(index, 0))  # 0: the score
        self._show_history()
        game = chosen if isinstance(chosen, PlayAlongPage) else None
        sink = game.note if game is not None else None
        if sink != self._diverted:
            self._diverted = sink
            self._practice.divert(sink, game.pedal if game is not None else None)

    def _exercise_shown(self) -> ExercisePage | None:
        """The exercise page now in the score's place, None when the score itself is shown."""
        if self._page != PRACTICE:
            return None
        return self._exercise_of_tab.get(self._toolbar.tabs.currentIndex())

    def _zoom_exercise(self, factor: float) -> bool:
        """Zoom the game shown in the score's place; False when the score itself shows."""
        exercise = self._exercise_shown()
        if exercise is None:
            return False
        exercise.zoom_by(factor)
        return True

    def undo(self) -> None:
        """Undo the last change: to the dictation's answer while it shows, else to the score."""
        if self._exercise_shown() is self.dictation_page:
            self.dictation_page.undo()
        elif not self._practice.running:
            self._editor.undo()

    def redo(self) -> None:
        """Redo the change last undone: to the dictation's answer while it shows, else the score."""
        if self._exercise_shown() is self.dictation_page:
            self.dictation_page.redo()
        elif not self._practice.running:
            self._editor.redo()

    # Building ---------------------------------------------------------------------------------

    def _build(self) -> None:
        """Lay out the pages, the rail at their left and the bar under them."""
        score_page = QWidget()
        score_page.setObjectName("Page")
        column = QVBoxLayout(score_page)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self._toolbar)
        # Music reads from the left, also where the interface reads the other way: in a
        # mirrored area the score would open with its left side, clefs and all, out of sight.
        self._scroll.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self._scroll.setWidget(self._view)
        self._scroll.setWidgetResizable(True)
        # Under the ribbon, the score (with its side pane) shares its place with the two
        # exercises: the stack shows the one the ribbon's tab asks for.
        self._score_side = QWidget()
        side_column = QVBoxLayout(self._score_side)
        side_column.setContentsMargins(0, 0, 0, 0)
        self._side = self._side_pane(side_column, self._text_page())
        self._exercises = QStackedWidget()
        self._exercises.addWidget(self._score_side)
        self._exercise_places = {
            tab: self._exercises.addWidget(PageScroller(page))
            for tab, page in self._exercise_of_tab.items()
        }
        column.addWidget(self._exercises)
        # The piano under the score on the Practice page folds down behind a strip, as the text
        # folds behind the sash; the strip stays to bring it back.
        self._piano = PianoFold(self._keyboard, (_("Hide the piano"), _("Show the piano")))
        column.addWidget(self._piano)
        self._piano.add_tab(score_page)
        # The score page keeps its place bare: the score view measures the viewport it
        # already sits in, and must not gain another container. The other pages ride in
        # scroll areas: one that needs more room than the window scrolls, instead of
        # dragging the whole window's minimum size past the screen.
        self._stack.addWidget(score_page)
        for page in (self._tuner, self._metronome, self._library_page):
            self._stack.addWidget(PageScroller(page))
        right = QWidget()
        right_column = QVBoxLayout(right)
        right_column.setContentsMargins(0, 0, 0, 0)
        right_column.setSpacing(0)
        right_column.addWidget(self._stack, 1)
        right_column.addWidget(self._bar)
        central = QWidget()
        row = QHBoxLayout(central)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self._nav)
        row.addWidget(right, 1)
        self.setCentralWidget(central)
        self.resize(self._initial_size())

    def _text_page(self) -> QWidget:
        """The text of the score, with the switch for breaking its lines under it."""
        self._wrap_check = QCheckBox(_("Auto-break lines to fit the panel"))
        self._wrap_check.setChecked(settings.get(settings.EDITOR_WRAP))
        self._wrap_check.toggled.connect(self._editor.set_wrap)
        self._wrap_check.toggled.connect(lambda on: settings.put(settings.EDITOR_WRAP, on))
        column = QVBoxLayout()
        column.setContentsMargins(0, 0, SASH_WIDTH + 2, 0)
        column.addWidget(self._editor)
        self._find = FindBar(self._editor)
        column.addWidget(self._find)
        wrap_row = QHBoxLayout()
        # The check box's own height leaves more room above it than below: these even it out.
        wrap_row.setContentsMargins(10, 2, 10, 10)
        wrap_row.addWidget(self._wrap_check, 0, Qt.AlignmentFlag.AlignVCenter)
        column.addLayout(wrap_row)
        self._text_panel = QWidget()
        self._text_panel.setLayout(column)
        return self._text_panel

    def _initial_size(self) -> QSize:
        """A comfortable size that always fits the screen the window opens on."""
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return COMFORTABLE
        available = screen.availableGeometry().size()
        return fitted_size(available) or QSize(
            max(available.width() - 16, 800), max(available.height() - 16, 600)
        )

    def _side_pane(self, column: QVBoxLayout, text: QWidget) -> SidePane:
        """The pane left of the score, behind one sash and one folding tab.

        It holds the text on the Write page and the practice panel on the Practice page.
        """
        holder = QWidget()
        margins = QVBoxLayout(holder)
        margins.setContentsMargins(0, 0, SASH_WIDTH + 2, 0)
        margins.addWidget(self._panel)
        side = SidePane(self._scroll, column)
        side.add_panel(
            TEXT,
            Panel(
                text,
                settings.TEXT_PANEL,
                settings.TEXT_PANEL_WIDTH,
                (
                    _("Hide the text"),
                    _("Show the text"),
                    _("Hide the text of the score (Ctrl+T), or drag to resize it"),
                    _("Show the text of the score (Ctrl+T)"),
                ),
                minimum=140,
            ),
        )
        side.add_panel(
            PRACTICING,
            Panel(
                holder,
                settings.PRACTICE_PANEL,
                settings.PRACTICE_PANEL_WIDTH,
                (
                    _("Hide the practice panel"),
                    _("Show the practice panel"),
                    _("Hide the practice panel, or drag to resize it"),
                    None,
                ),
            ),
        )
        side.folded.connect(self._pane_folded)
        return side

    def use_title_bar(self, bar: title_bar.TitleBar) -> None:
        """Put the window's own title bar, which holds the menus, at its top."""
        self.title_bar = bar
        self._frame = title_bar.WindowFrame(self, bar)
        self.setMenuWidget(bar)

    # Joining the parts --------------------------------------------------------------------------

    def _connect(self) -> None:
        self.files.listen()
        self.staves.listen()
        self.sound.listen_to_controls()
        self.display.listen()
        self._connect_score()
        self._connect_playing()
        self._connect_pages()

    def _connect_score(self) -> None:
        """The text, the score and the staff editor."""
        self._reread.setSingleShot(True)
        self._reread.setInterval(REREAD_DELAY_MS)
        self._reread.timeout.connect(self._reread_now)
        self._editor.textChanged.connect(self._text_changed)
        self._editor.cursorPositionChanged.connect(self._follow_text_cursor)
        self._view.note_clicked.connect(self._note_clicked)
        for view in (self._view, self.dictation_page.answer.view):
            view.play_pressed.connect(self._player_toggle)
        self._view.titles_requested.connect(self.dialogs.titles)
        self._view.catch_up = self._catch_up
        self._staff_editor.seek = self._seek_unless_playing
        self._staff_editor.edited.connect(self._staff_edited)
        self._staff_editor.armed_changed.connect(self._on_armed_changed)
        self._staff_editor.state_changed.connect(self._show_tool_state)
        self._show_tool_state()  # a piece opens in Read: View pressed, nothing armed

    def _connect_playing(self) -> None:
        """The bar, the metronome and practice."""
        self._ticker.timeout.connect(self._tick)
        self._bar.problems_clicked.connect(self.dialogs.next_problem)
        self._bar.play_pause.connect(self._player_toggle)
        self._bar.stop.connect(self._player_stop)
        self._bar.strip.sought.connect(self._play_from)
        self._bar.tempo_changed.connect(lambda percent: self._player.set_rate(percent / 100))
        self._bar.metronome_toggled.connect(self._metronome.set_on)
        self._bar.metronome_page_requested.connect(lambda: self.show_page(METRONOME))
        self._bar.count_in_chosen.connect(self._choose_count_in)
        self._bar.ghost_chosen.connect(self._choose_ghost)
        self._bar.ghost_previewed.connect(self._preview_ghost)
        self._metronome.switched.connect(self._bar.show_metronome)
        self._metronome.count_in_changed.connect(self._set_count_in)
        self._practice.problem.connect(lambda text: QMessageBox.information(self, APP_NAME, text))
        self._practice.running_changed.connect(self._practice_running)
        self._practice.recorded.connect(
            lambda: self.flash(_("The run was recorded: Recordings… on the Practice panel"))
        )
        self._panel.recordings.clicked.connect(self.dialogs.recordings)

    def _connect_pages(self) -> None:
        """The ribbon and the rail of pages."""
        self._toolbar.collapsed_changed.connect(
            lambda collapsed: settings.put(settings.RIBBON_COLLAPSED, collapsed)
        )
        self._side.settled.connect(self.display.refit)
        self._nav.page_chosen.connect(self.show_page)
        self._nav.donate_clicked.connect(self.donate)
        self._nav.options_clicked.connect(self.dialogs.options)
        self._toolbar.tab_changed.connect(self._ribbon_tab_changed)

    def _restore_options(self) -> None:
        count_in = settings.get(settings.COUNT_IN_BARS)
        self._bar.show_metronome(False)  # the metronome is off at every start
        self._bar.show_count_in(count_in)
        self._metronome.show_count_in(count_in)
        self._player.set_count_in(count_in)
        self._restore_ghost()
        self.display.restore()
        self._toolbar.set_collapsed(settings.get(settings.RIBBON_COLLAPSED))
        theme.apply_score_theme(settings.get(settings.SCORE_THEME))
        self._side.narrow()
        self._text_toggle.setChecked(settings.get(settings.TEXT_PANEL))
        self._side.show(TEXT)
        self.sound.restore()

    # Preferences and looks ----------------------------------------------------------------------

    def apply_preferences(self) -> None:
        """Show what Options changed: the panel, the bar, the view, the mutes and the tuner."""
        self._panel.restore()
        self._panel.loop.restore()
        self._practice.refresh_display()
        self._tuner.show_reference(settings.get(settings.TUNER_REFERENCE))
        self.display.apply_preferences()
        self._choose_count_in(settings.get(settings.COUNT_IN_BARS))
        self.sound.apply_preferences()
        self._show_pendulum = settings.get(settings.SHOW_PENDULUM)
        self._restore_ghost()
        self.updates.show_preference()

    def set_theme(self, name: str) -> None:
        """Change the theme of the whole program at once."""
        settings.put(settings.THEME, name)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, name)
        icons.clear_cache()
        self._nav.refresh_icons()
        self._bar.refresh_icons()
        for button, glyph in self.ribbon.buttons:
            if glyph == "latex":
                set_spaced_icon(
                    button, icons.icon(glyph, size=18, width=icon_content_size(button).width())
                )
            else:
                set_spaced_icon(button, icons.icon(glyph))
        self._editor.refresh_colours()
        self._find.refresh_icons()
        self._palette.refresh_icons()
        self.tutorial.card.restyle()  # its own stylesheet holds the old theme's colours
        for widget in (self._view, self._keyboard, self._tuner, self._metronome):
            widget.update()

    def set_score_theme(self, name: str) -> None:
        """Change the look of the score on its own, without the rest of the program."""
        settings.put(settings.SCORE_THEME, name)
        theme.apply_score_theme(name)
        self._view.update()

    def set_page_mode(self, enabled: bool) -> None:
        """Show the score one page at a time, or not."""
        self.display.set_page_mode(enabled)

    def set_follow_mode(self, enabled: bool) -> None:
        """Hold the cursor still on one line and move the bars, or not."""
        self.display.set_follow_mode(enabled)

    def fit_sheet(self) -> None:
        """Zoom so the width of a sheet of the chosen paper fits the view."""
        self.display.fit_sheet()

    def apply_picture_delay(self) -> None:
        """Hold the cursor and every pendulum back by the chosen delay, or the sound card's own."""
        ms = settings.get(settings.PICTURE_DELAY_MS)
        self._player.set_picture_delay(self._output_latency() if ms < 0 else ms / 1000)

    # Pages ----------------------------------------------------------------------------------------

    @property
    def page(self) -> int:
        """The page shown: WRITE, PRACTICE, TUNER, METRONOME or LIBRARY."""
        return self._page

    def show_page(self, index: int) -> None:
        """Show a page; leaving one closes what it opened, such as the microphone.

        Leaving the Write page also puts down the tool in hand, a staff or an annotation tool.
        """
        if self._page == WRITE and index != WRITE:
            self._staff_editor.command("disarm")
            self._view.set_annotation_mode(None)
        if self._page == TUNER and index != TUNER:
            self.sound.stop_tuner()
        if self._page == PRACTICE and index != PRACTICE:
            self._practice.deactivate()
        self._page = index
        self._nav.select(index)
        self._stack.setCurrentIndex(_STACK_OF_PAGE[index])
        practicing = index == PRACTICE
        self.ribbon.text_group.setVisible(not practicing)
        self._piano.setVisible(practicing)
        if practicing:
            # Opening the page finds the piano out, except where it would leave no room to read.
            self.show_piano(self.height() >= LEAST_FOR_PIANO)
        self._side.show(PRACTICING if practicing else TEXT)
        self._show_ribbon_tabs(practicing)
        if practicing:
            self._practice.activate()

    def _show_ribbon_tabs(self, practicing: bool) -> None:
        """The Practice page's tabs while practicing, the editing ones elsewhere."""
        self._toolbar.pin_on(() if practicing else PINNED_TABS)
        self._toolbar.offer_yielding(not practicing)
        if practicing:
            self._change_tabs(EDIT_TABS, PRACTICE_TABS, self._exercise_tab)
        elif not self._toolbar.tabs.isTabVisible(0):
            self._change_tabs(PRACTICE_TABS, EDIT_TABS, 0)
        self._ribbon_tab_changed(self._toolbar.tabs.currentIndex())

    def _change_tabs(self, old: Iterable[int], new: Iterable[int], chosen: int) -> None:
        """Put some of the ribbon's tabs in the place of others, with one of the new chosen."""
        for tab in new:
            self._toolbar.set_tab_shown(tab, True)
        # Before the old ones go: Qt chooses the neighbour of a chosen tab that is hidden, and
        # the last game would be taken for the tab left.
        self._toolbar.tabs.setCurrentIndex(chosen)
        for tab in old:
            self._toolbar.set_tab_shown(tab, False)

    def show_piano(self, shown: bool) -> None:
        """Show the piano on the Practice page or fold it down behind its strip, at one size."""
        self._piano.set_open(shown)

    def show_text_panel(self, visible: bool | None = None) -> None:
        """Slide the text of the score away to the left, or bring it back; None switches."""
        if visible is None:
            visible = not self._text_toggle.isChecked()
        if self._text_toggle.isChecked() != visible:
            self._text_toggle.setChecked(visible)  # comes back here through its signal
            return
        self._side.set_open(TEXT, visible)

    def find_in_text(self, replacing: bool) -> None:
        """Open the bar that finds words in the text, or replaces them, with the text shown."""
        self.show_page(WRITE)
        self.show_text_panel(True)
        self._find.open(replacing)

    def _pane_folded(self, name: str, shown: bool) -> None:
        """Keep the Text button as the pane is."""
        if name == TEXT:
            self._text_toggle.setChecked(shown)

    # Reading the text ---------------------------------------------------------------------------

    def _text_changed(self) -> None:
        """Read the text once the typing pauses."""
        self._unread = True
        self._reread.start()

    def _current(self) -> Document:
        """The score as its text now says, read first if it was just typed or undone.

        An edit worked out from an older text would land on other letters of this one.
        """
        if self._unread:
            self._read_now()
        return self._document

    def _catch_up(self) -> None:
        """Read and show at once a text still waiting for the typing to pause."""
        if self._reread.isActive():
            self._reread_now()

    def _read_now(self) -> None:
        """Read the text but show nothing: for the edits of one step, shown when it is over."""
        before = self._document
        self._document = self._session.set_text(self._editor.toPlainText())
        self._unread = False
        if self._document is not before:
            for chosen in (self._staff_editor, self._lyrics, self._chords):
                chosen.follow(before)

    def _reread_now(self) -> None:
        self._reread.stop()
        self._read_now()
        self._player.load(self._document.score)
        timeline = self._player.timeline
        assert timeline is not None
        self._view.set_score(self._document.score, timeline.written_seconds)
        if self._editor.hasFocus() or self._find.active:
            self._follow_text_cursor()
        elif not (self._lyrics.active or self._chords.active):  # they highlight their own note
            self._staff_editor.show_selection()
        if self._session.serial != self._annotation_score:  # another score has its own scribbles
            self._annotation_score = self._session.serial
            self._annotation_history.clear()
        self._view.set_annotations(self._session.annotations)
        self._practice.set_score(self._document.score)
        self._parts.loop.set_score(self._document.score)
        if self._instruments.isVisible():  # it reads the score again when it is opened
            self._instruments.set_score(self._document.score)
        self._editor.mark(self._document.diagnostics)
        self._bar.show_problems(len(self._editor.problems))
        self.files.update_title()

    def next_problem(self) -> None:
        """Select the next problem after the text cursor, from the top after the last one."""
        self.dialogs.next_problem()

    def flash(self, text: str, milliseconds: int = 5000) -> None:
        """Show a short message in the bottom bar."""
        self._bar.flash(text, milliseconds)

    def _annotations_changed(self, annotations: list) -> None:
        """Keep the session's persistent annotation list in step with the score view.

        Each change is a step Undo can take back, in its turn among the text's own.
        """
        self._annotation_history.changed(self._session.marks())
        self._session.annotations = annotations
        self.files.update_title()
        self._show_history()

    def _restore_annotations(self, marks: Marks) -> None:
        self._session.restore_marks(marks)
        self._view.set_annotations(self._session.annotations)
        self.files.update_title()
        self._show_history()

    def _tell_history(self, editor: LilyPondEditor) -> None:
        """Say what Undo and Redo did to a text: with the score far away nothing else shows it."""
        editor.named.connect(self._show_history)
        editor.undid.connect(self._tell_undone)
        editor.redid.connect(self._tell_redone)

    def _tell_undone(self, deed: str) -> None:
        self._show_history()
        self.flash(_("Undone: {deed}").format(deed=deed))

    def _tell_redone(self, deed: str) -> None:
        self._show_history()
        self.flash(_("Redone: {deed}").format(deed=deed))

    def _show_history(self) -> None:
        """Grey Undo and Redo out as what they would take back has nothing to, and name it.

        That is the dictation's answer while it shows, else the scribbles and the text. The
        buttons and the menu follow the text's signals, so the answer's state is told through
        them.
        """
        if self._exercise_shown() is self.dictation_page:
            answer = self.dictation_page.answer_editor
            undo, redo = answer.last_deed, answer.next_deed
        else:
            scribble = _("Annotations")
            history = self._annotation_history
            undo = scribble if history.can_undo else self._editor.last_deed
            redo = scribble if history.can_redo else self._editor.next_deed
        self._editor.undoAvailable.emit(bool(undo))
        self._editor.redoAvailable.emit(bool(redo))
        self.ribbon.name_history(undo, redo)

    def _undo_annotation(self) -> bool:
        """Take back the last scribble if it came after what is left of the text's edits."""
        if not self._annotation_history.can_undo:
            return False
        self._restore_annotations(self._annotation_history.undo(self._session.marks()))
        self._tell_undone(_("Annotations"))
        return True

    def _redo_annotation(self) -> bool:
        """Do a scribble again, if it came before what Undo took back of the text's edits."""
        if not self._annotation_history.can_redo:
            return False
        self._restore_annotations(self._annotation_history.redo(self._session.marks()))
        self._tell_redone(_("Annotations"))
        return True

    def _annotation_text_requested(self, request: object) -> None:
        """Ask for the words of a text annotation at the requested score position."""
        point, pane, kind, *editing = request
        initial = editing[1] if editing else ""
        title = _("LaTeX annotation") if kind == "latex" else _("Text annotation")
        if kind == "latex" and not ensure_compiler(self):
            return
        while True:
            text, accepted = QInputDialog.getMultiLineText(self, title, _("Text:"), initial)
            image = ""
            if not accepted or not text.strip() or kind != "latex":
                break
            from euterpes.ui.annotation_latex import render_latex

            try:
                image = render_latex(text)
                break
            except ValueError as error:
                QMessageBox.warning(self, title, str(error))
                initial = text
        if accepted and text.strip():
            if editing:
                self._view.edit_text_annotation(editing[0], text, image)
            else:
                self._view.add_text_annotation(point, text, pane, kind, image)
        elif accepted and editing:
            self._view.edit_text_annotation(editing[0], "")

    def arm_annotation(self, mode: str) -> None:
        """Arm an annotation tool, replacing the currently armed staff tool."""
        if self._staff_editor.locked:
            self.flash(_("Stop practicing to change the score"))
            return
        self._staff_editor.command("disarm")
        arming = self._view._annotation_mode != mode
        self._view.set_annotation_mode(mode if arming else None)
        if arming and self.score_state is ScoreState.READ:
            self._staff_editor.toggle_edit_state()  # scribbling is editing: leave View for Edit
            self._view.set_annotation_mode(mode)  # going to Edit disarmed the tools; arm it again

    # Text and score together ----------------------------------------------------------------------

    def _staff_edited(self) -> None:
        self.staff_edit_count += 1
        self.files.update_title()

    def _seek_unless_playing(self, position: Fraction) -> None:
        """Stopped or paused, a click moves where Play starts; playing, it does not jump."""
        if not self._player.playing:
            self._player.seek(position)

    def _play_from(self, position: Fraction) -> None:
        """Go to a place of the piece, on from there if it is playing, and show it."""
        self._player.seek(position)
        self._follow_playback()
        rect = self._view.cursor_rect()
        if rect is not None:
            self._view.reveal(rect)

    def _start_from(self, position: Fraction) -> None:
        """Play from a place of the piece."""
        self._play_from(position)
        if not self._player.playing:
            self._player.play()

    @property
    def score_state(self) -> ScoreState:
        """Whether the score is read-only (Read) or editable (Edit): ED1, ADR 9 §1."""
        return self._staff_editor.state

    def toggle_edit_state(self) -> None:
        """Switch between Read and Edit, with 'E' (ED1, ADR 9 §1)."""
        self._staff_editor.toggle_edit_state()

    def _note_clicked(self, event_id: int) -> None:
        self.note_click_count += 1
        chosen = self._staff_editor.chosen
        if event_id in chosen and len(chosen) > 1:
            return  # a press on a note of the selection may drag them all: keep the selection
        event = next((item for item in self._document.score.events() if item.id == event_id), None)
        if event is None or event.span is None:
            return
        self._editor.select_span(event.span.start, event.span.end)
        self._staff_editor.text_cursor_at(event_id)
        if self.score_state is ScoreState.READ:
            # Read: a click sets where Play starts. Edit: the cursor never moves (ADR 9 §1).
            self._seek_unless_playing(event.onset)

    def go_to_bar(self) -> None:
        """Ask for a bar by its number, from the one now at the cursor, and go there."""
        self.dialogs.go_to_bar(self._player.shown_written_position())

    def show_bar(self, bar: Bar) -> None:
        """Send the text cursor, the score and Play's start to a bar."""
        if self._page not in (WRITE, PRACTICE) or self._exercise_shown() is not None:
            self.show_page(WRITE)
        self._seek_unless_playing(bar.start)
        sounding = [
            event
            for event in self._document.score.events()
            if event.span is not None and event.end > bar.start and event.kind is not EventKind.SKIP
        ]
        if sounding:
            first = min(sounding, key=lambda event: event.onset)
            assert first.span is not None
            self._editor.select_span(first.span.start, first.span.end)
            self._staff_editor.text_cursor_at(first.id)

    def _follow_text_cursor(self) -> None:
        """Highlight the note under the text cursor, or the one the find bar found."""
        if self._unread:
            return  # its place is known once the text is read
        cursor, searching = self._editor.textCursor(), self._find.active
        place = cursor.selectionStart() if searching else cursor.position()
        event = self._document.event_at(self._editor.offset(place))
        found = event.id if event else None
        if self._editor.hasFocus() or searching:
            self._staff_editor.text_cursor_at(found)
        else:  # an edit on the staff moved it, and chooses what stays selected by itself
            self._view.select([] if found is None else [found])

    # The tools --------------------------------------------------------------------------------

    def type_lyrics(self) -> None:
        """Open the box for words under the selected note, or arm it for the next clicked note."""
        self._staff_editor.command("lyrics")

    def type_chord(self) -> None:
        """Open the box for a chord name above the selected note, or arm it for the next click."""
        self._staff_editor.command("chord")

    def tool_button(self, glyph: str) -> QToolButton | None:
        """The toolbar button with this icon, for the adventure to point at."""
        return next((button for button, name in self.ribbon.buttons if name == glyph), None)

    def _on_armed_changed(self, armed: str | None) -> None:
        """Show the armed tool pressed in, and the state of the mouse tools (ADR 9 §3)."""
        if armed is not None:
            self._view.set_annotation_mode(None)
        self._show_tool_state()
        for command in ("lyrics", "chord"):
            button = self.tool_button(command)
            if button is not None:
                button.setCheckable(armed == command)
                button.setChecked(armed == command)
                button.update()  # one that stopped being checkable is not repainted by itself

    def _show_tool_state(self, _state: object = None) -> None:
        """Show the one mouse tool in force pressed in the Mouse group (ADR 9 §3)."""
        self._palette.show_tools(self.score_state is ScoreState.READ, self._staff_editor.armed)

    # Playback ---------------------------------------------------------------------------------

    def _player_toggle(self) -> None:
        """Play or pause; on the Practice page, start a practice run or the exercise shown."""
        if self._reread.isActive():
            self._reread_now()
        exercise = self._exercise_shown()
        if isinstance(exercise, PlayAlongPage):
            exercise.listen_or_stop()
            return
        if isinstance(exercise, DictationPage):
            if exercise.player.state is TransportState.STOPPED:
                exercise.play()
            else:
                exercise.deactivate()  # Play again stops, as everywhere else
            return
        if self._page == PRACTICE and not self._practice.running:
            self._practice.start()
            return
        self._player.toggle()

    def _player_stop(self) -> None:
        """Stop everything: the score, a practice run, the game shown and the metronome."""
        exercise = self._exercise_shown()
        if exercise is not None:
            exercise.deactivate()
        if self._practice.running:
            self._practice.stop()
        self._player.stop()
        self._metronome.stop()

    def stop_playing(self) -> None:
        """Stop the score."""
        self._player.stop()

    def _restart_practice(self) -> None:
        """Begin the practice run again from the start, on the Practice page."""
        if self._page == PRACTICE:
            self._practice.restart()

    def _practice_running(self, running: bool) -> None:
        """A practice run started or ended: no editing during it, and its end stops the clicks.

        The text is read only too, and Undo waits: a change would read the score again under
        the run, whose marks would land on other notes.
        """
        self._staff_editor.locked = running
        self._editor.setReadOnly(running)
        if running:
            self._view.set_annotation_mode(None)
            self._run_began = True
        elif self._run_began:
            self._run_began = False
            self._metronome.stop()  # the run's clicks end with it; a page change alone is no stop

    @property
    def metronome_on(self) -> bool:
        """Whether the one metronome is switched on."""
        return self._metronome.on

    @property
    def sound_muted(self) -> bool:
        """Whether all sound is muted."""
        return self.sound.muted

    def _set_count_in(self, bars: int) -> None:
        self._player.set_count_in(bars)
        settings.put(settings.COUNT_IN_BARS, bars)
        self._bar.show_count_in(bars)

    def _choose_count_in(self, bars: int) -> None:
        """The count-in chosen from the bar: the page shows it too."""
        self._metronome.show_count_in(bars)
        self._set_count_in(bars)

    def _restore_ghost(self) -> None:
        """The metronome behind the score as it was chosen last."""
        shown = settings.get(settings.METRONOME_GHOST)
        self._ghost_wanted = shown, settings.get(settings.METRONOME_GHOST_SIZE)
        self._bar.show_ghost(*self._ghost_wanted)

    def _choose_ghost(self, shown: bool, percent: int) -> None:
        """The metronome behind the score, chosen from the bar."""
        self._ghost_wanted = shown, percent
        settings.put(settings.METRONOME_GHOST, shown)
        settings.put(settings.METRONOME_GHOST_SIZE, percent)

    def _preview_ghost(self, open_now: bool) -> None:
        self._ghost_previewed = open_now

    def _swing_ghost(self, ticking: bool) -> None:
        """The metronome behind the score: while it ticks, and while its size is chosen."""
        wanted, percent = self._ghost_wanted
        shown = (wanted and (ticking or self._ghost_previewed), self._metronome.view, percent)
        if shown != self._ghost_shown:
            self._ghost_shown = shown
            self._view.show_ghost(*shown)
        if shown[0]:
            self._view.move_ghost(
                self._player.swing() if ticking else None,
                self._metronome.per_minute,
                self._metronome.beats_per_bar,
                self._metronome.pendulum.side,
            )

    def _tick(self) -> None:
        self._player.tick()
        self.sound.listen()
        self._practice.tick()
        self._metronome.follow(self._player.playing)
        if self._page == METRONOME:
            self._metronome.refresh()
        self._follow_playback()
        self._show_situation()
        self._show_waiting(bool(getattr(self._player, "waiting_for_sound", False)))
        self.sound.show_state()
        self.display.update_page_label()
        busy = (
            self._player.playing
            or self._player.pulse_running
            or self.sound.listening
            or self._practice.live
        )
        interval = TICK_MS if busy else IDLE_TICK_MS
        if self._ticker.interval() != interval:
            self._ticker.setInterval(interval)

    def _show_situation(self) -> None:
        """Say in the bar what a click on the staff in sight does now, for as long as it does."""
        exercise = self._exercise_shown()
        writer = self._staff_editor if exercise is None else None
        if exercise is self.dictation_page:
            writer = self.dictation_page.writer
        if writer is None or self._page not in (WRITE, PRACTICE):
            self._bar.show_situation("")
            return
        mode = self._view.annotation_mode if exercise is None else None
        words = staff_tools.annotating(mode) if mode else writer.situation
        self._bar.show_situation(words, in_hand=bool(mode or writer.armed))

    def _show_waiting(self, waiting: bool) -> None:
        """The wait cursor (the circle charging) while the sound is prepared before it plays."""
        if waiting == self._cursor_waiting:
            return
        self._cursor_waiting = waiting
        if waiting:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        else:
            QApplication.restoreOverrideCursor()

    def _follow_playback(self) -> None:
        # What is seen waits for what is heard: the sound card plays the clock's time late.
        position = self._player.shown_written_position()
        self._view.set_cursor(position)
        playing = self._player.state is TransportState.PLAYING
        if playing:
            rect = self._view.cursor_rect()
            if rect is not None and not self._view.follow_held(rect):
                self._view.reveal(rect)  # not while the person looks elsewhere (G21)
        heard, score, loop = self._player, self._document.score, self._view.loop
        exercise = self._exercise_shown()
        if exercise is not None and exercise.player.score is not None:
            # A game plays on its own player: the bar shows that music's place and state.
            heard, score, loop = exercise.player, exercise.player.score, None
            playing = heard.state is TransportState.PLAYING
            position = heard.shown_written_position()
        self._bar.strip.setEnabled(exercise is None and not self._practice.running)
        self._bar.strip.show_piece(score.bars, position, loop)
        bar = score.bar_at(position)
        seconds = max(heard.shown_position(), 0.0)
        where = _("Bar {bar} · {minutes}:{seconds:04.1f}").format(
            bar=bar.number if bar else "–", minutes=int(seconds // 60), seconds=seconds % 60
        )
        self._bar.show_state(playing, where)
        ticking = self._player.pulse_running or (playing and self._metronome.on)
        swinging = ticking and self._show_pendulum
        self._bar.set_swing(
            self._player.swing() if swinging else None,
            swinging,
            side=self._metronome.pendulum.side,
        )
        self._swing_ghost(ticking)

    # Files and windows --------------------------------------------------------------------------

    def new_file(self) -> None:
        """Start a new score."""
        self.files.new_file()

    def open_path(self, path: Path) -> None:
        """Open a score file, or say why it cannot be opened."""
        self.files.open_path(path)

    def reopen_last_piece(self) -> bool:
        """Open the piece that was open when the program last closed, if the option asks."""
        return self.files.reopen_last_piece()

    def import_path(self, path: Path) -> None:
        """Import a file as a new score."""
        self.files.import_path(path)

    def export(self, kind: str) -> None:
        """Ask where, then write the score as PDF, PNG, SVG, MIDI or a copy of the text."""
        self.files.export(kind)

    def write_export(self, kind: str, path: Path) -> None:
        """Write one export to a path, without asking anything.

        Raises:
            OSError: If the file cannot be written.
        """
        self._exports.write(kind, path)

    @property
    def save_count(self) -> int:
        """Scores saved, which the tutorial watches for."""
        return self.files.save_count

    def restart(self) -> None:
        """Close the window so that the program starts again, unless unsaved work is kept."""
        self.restarting = True
        self.close()
        self.restarting = self.isHidden()  # a refused close leaves the window up

    @property
    def open_file(self) -> Path | None:
        """The file of the score being written, if it has one."""
        return self._session.path

    def offer_library_setup(self) -> None:
        """Ask where the piece library lives, the first time.

        Called by the application at start-up, after the window is shown, never from here:
        tests that build a window directly never trigger this blocking dialog.
        """
        self._parts.library.offer_setup()

    def instruments_dialog(self) -> None:
        """Show the Instruments window beside the score."""
        self.staves.show_dialog()

    def show_options(self) -> None:
        """Open the options."""
        self.dialogs.options()

    def recordings_window(self) -> ReplayWindow:
        """The window of recorded practice runs."""
        return self.dialogs.recordings_window()

    def check_for_updates(self) -> None:
        """Look for a newer version in the background, if the option asks."""
        self.updates.check()

    def set_update_checks(self, enabled: bool) -> None:
        """Save the startup update-check preference."""
        self.updates.set_enabled(enabled)

    def open_url(self, url: str) -> None:
        """Open a web page in the browser."""
        QDesktopServices.openUrl(QUrl(url))

    def donate(self) -> None:
        """Open the Ko-fi page in the browser."""
        self.open_url(SPONSOR_URL)

    def handle_launch(self, message: dict[str, object]) -> None:
        """Another launch of Euterpes asked for this window: come forward, open its file."""
        token = message.get("activation_token")
        if sys.platform.startswith("linux") and valid_token(token):
            os.environ["XDG_ACTIVATION_TOKEN"] = str(token)  # Qt shows it to Wayland once
        if self.isMinimized():
            self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()
        path = message.get("open")
        if isinstance(path, str) and path:
            self._open_launched(Path(path))

    def _open_launched(self, path: Path) -> None:
        """Open a launch's file, once no dialog is open that works on the score shown.

        Save As, say, would write the file just opened under the name chosen for the other.
        """
        if QApplication.activeModalWidget() is not None:
            QTimer.singleShot(LAUNCH_WAIT_MS, self, lambda: self._open_launched(path))
        elif self.files.confirm_discard():
            self.files.open_path(path)

    # The window itself --------------------------------------------------------------------------

    def show_fitted(self) -> None:
        """Show the window where it was last, or fitted to its screen: maximised on a small one.

        Until the score is zoomed by hand, the zoom is chosen so a sheet fits the view.
        """
        place = settings.get(settings.WINDOW_PLACE)
        screen = self.screen() or QApplication.primaryScreen()
        if place and self.restoreGeometry(QByteArray.fromBase64(place.encode("ascii"))):
            self.show()
        elif screen is not None and fitted_size(screen.availableGeometry().size()) is None:
            self.showMaximized()
        else:
            if screen is not None:
                frame = self.frameGeometry()
                frame.moveCenter(screen.availableGeometry().center())
                self.move(frame.topLeft())
            self.show()
        self.display.follow_the_window()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt's name
        """Keep a sheet fitted to the view while the zoom has not been chosen by hand."""
        super().resizeEvent(event)
        display = getattr(self, "display", None)  # a resize may come while still being built
        if display is not None:
            display.refit()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 - Qt's name
        """On first showing, give the native window back its frame's behaviour (Windows)."""
        super().showEvent(event)
        if self._frame is not None:
            self._frame.restyle()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802 - Qt's name
        """Accept a file dragged in from outside, from Explorer or a file manager."""
        if dropped_file(event.mimeData()) is not None:
            event.acceptProposedAction()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:  # noqa: N802 - Qt's name
        """Keep accepting a dragged file wherever over the window it goes."""
        if dropped_file(event.mimeData()) is not None:
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802 - Qt's name
        """Open or import a dropped file, once the drag is over and the file manager let go."""
        path = dropped_file(event.mimeData())
        if path is None:
            return
        event.acceptProposedAction()
        QTimer.singleShot(0, lambda: self.files.take_dropped(path))

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802 - Qt's name
        """Keep the title bar's Maximise or Restore button in step with the window."""
        super().changeEvent(event)
        if self.title_bar is not None and event.type() == QEvent.Type.WindowStateChange:
            self.title_bar.sync()

    def nativeEvent(self, kind: bytes | str, message: object) -> tuple[bool, int]:  # noqa: N802
        """Let the title bar answer Windows' questions about the frame."""
        if self._frame is not None:
            answer = self._frame.handle(message)
            if answer is not None:
                return True, answer
        return super().nativeEvent(kind, message)  # type: ignore[arg-type]

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt's name
        """Offer to save, then stop playback and close every device.

        An audio export is finished first, with the window open: quitting under it would lose
        the file.
        """
        if self.files.exports.defer(self.restart if self.restarting else self.close):
            self._bar.flash(_("Euterpes will close once the audio file is written."))
            event.ignore()
            return
        if not (self.files.confirm_discard() and self._parts.imports.confirm_close()):
            event.ignore()
            return
        self._ticker.stop()
        self._library_load.stop()
        self._show_waiting(False)
        self._practice.deactivate()
        self.sound.stop_listening()
        self._player.stop()
        self._metronome.stop()
        wait_for_background()  # never leave a library file half written
        settings.put(settings.WINDOW_PLACE, bytes(self.saveGeometry().toBase64()).decode("ascii"))
        event.accept()
