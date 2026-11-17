"""The main window: pages to write, practise, tune and keep time, in the manner of ZettelApp.

The Write page holds the LilyPond text beside the score. Typing pauses for a moment and the
text is read again; the score and the playback follow, and what cannot be read is underlined in
the text. Clicking a note selects its text, moving the text cursor highlights its note, and
notes can be dragged and dropped on the staff. The Practise page shows the score with the
practice panel and a piano keyboard. A rail on the left switches pages, and the bar at the
bottom holds playback and the switches of the microphone and the sound.
"""

from __future__ import annotations

import logging
import tempfile
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QSize, Qt, QThreadPool, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QCloseEvent,
    QDesktopServices,
    QImage,
    QKeySequence,
    QPainter,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressDialog,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import APP_NAME, AUDIVERIS_URL, DOCS_URL, SPONSOR_URL, __version__, settings
from euterpes.core.importers.writing import write_score
from euterpes.core.library import slugify
from euterpes.core.lilypond import Document
from euterpes.core.midifile import write_midi
from euterpes.core.parts import extract_part
from euterpes.core.ports import MidiInput
from euterpes.core.transport import TransportState
from euterpes.dsp.volume import MasterVolume
from euterpes.i18n import N_, _
from euterpes.paths import default_scores_dir, ensure_dir, resource_path
from euterpes.services.importing import (
    FileKind,
    Imported,
    Importer,
    ImportFailedError,
    NoEngineError,
    kind_of,
)
from euterpes.services.library import Library
from euterpes.services.listening import Listener
from euterpes.services.player import Player
from euterpes.services.practice import Practice
from euterpes.services.session import Session
from euterpes.ui import icons, library_seed
from euterpes.ui.composition_page import CompositionPage
from euterpes.ui.editor import LilyPondEditor, problem_text
from euterpes.ui.exporting import export_pdf, export_png, export_svg
from euterpes.ui.keyboard import PianoKeyboard
from euterpes.ui.library_add import guess_piece, render_piece_files, unique_slug
from euterpes.ui.library_add_dialog import LibraryPieceDialog
from euterpes.ui.library_page import LibraryPage
from euterpes.ui.library_setup_dialog import LibrarySetupDialog
from euterpes.ui.metronome_page import MetronomePage
from euterpes.ui.nav_rail import COMPOSITION, LIBRARY, METRONOME, PRACTISE, TUNER, WRITE, NavRail
from euterpes.ui.practice_controller import PracticeController
from euterpes.ui.practice_panel import PracticePanel
from euterpes.ui.score_view import ScoreView
from euterpes.ui.settings_dialog import OptionsDialog
from euterpes.ui.theme import THEMES, apply_theme
from euterpes.ui.transport_bar import MicState, TransportBar
from euterpes.ui.tuner import TunerPage
from euterpes.ui.tutorial import Tutorial

REREAD_DELAY_MS = 300
"""How long after the last keystroke the text is read again."""

TICK_MS = 16
"""How often playback is fed and the cursor moved: about sixty times a second."""

SCORE_FILTER = "LilyPond (*.ly *.ily);;All files (*)"
IMPORT_FILTER = (
    "Music (*.musicxml *.xml *.mxl *.mid *.midi *.tex *.lytex *.pdf *.png *.jpg *.jpeg "
    "*.tif *.tiff *.svg);;All files (*)"
)
EXPORTS = {
    "pdf": (N_("Export as PDF"), "PDF (*.pdf)", ".pdf"),
    "png": (N_("Export as a PNG picture"), "PNG (*.png)", ".png"),
    "svg": (N_("Export as an SVG picture"), "SVG (*.svg)", ".svg"),
    "midi": (N_("Export as MIDI"), "MIDI (*.mid)", ".mid"),
    "ly": (N_("Save a copy as LilyPond"), "LilyPond (*.ly)", ".ly"),
}
"""Each export by key: its menu text, file filter and suffix."""

_STACK_OF_PAGE = {WRITE: 0, PRACTISE: 0, TUNER: 1, METRONOME: 2, LIBRARY: 3, COMPOSITION: 4}
log = logging.getLogger(__name__)


class _UpdateSignals(QObject):
    finished = Signal(object)


class _UpdateWorker(QRunnable):
    """Run the injected update check without blocking the interface."""

    def __init__(self, check: Callable[[], str | None]) -> None:
        super().__init__()
        self.check = check
        self.signals = _UpdateSignals()

    def run(self) -> None:
        try:
            version = self.check()
        except Exception:
            log.info("Update check skipped after an unexpected failure", exc_info=True)
            version = None
        self.signals.finished.emit(version)


class _ImportSignals(QObject):
    finished = Signal(object)


class _ImportWorker(QRunnable):
    """Reads a scanned page in the background: recognition takes a while."""

    def __init__(self, importer: Importer, path: Path) -> None:
        super().__init__()
        self.importer = importer
        self.path = path
        self.signals = _ImportSignals()

    def run(self) -> None:
        """Import, and hand over the result or the error."""
        try:
            result: object = self.importer.read(self.path)
        except Exception as error:  # every failure goes back to the interface thread
            result = error
        self.signals.finished.emit(result)


def welcome_text() -> str:
    """The score shown the first time: a minuet to play with."""
    return resource_path("scores", "welcome.ly").read_text(encoding="utf-8")


class MainWindow(QMainWindow):
    """The one window of the program."""

    def __init__(
        self,
        session: Session,
        player: Player,
        music_font: str,
        update_check: Callable[[], str | None] | None = None,
        *,
        listener: Listener | None = None,
        midi: MidiInput | None = None,
        volume: MasterVolume | None = None,
        importer: Importer | None = None,
    ) -> None:
        super().__init__()
        self._session = session
        self._player = player
        self._music_font = music_font
        self._update_check = update_check
        self._update_worker: _UpdateWorker | None = None
        self._update_notice: QWidget | None = None
        self._update_check_action: QAction | None = None
        self._listener = listener
        self._volume = volume
        self._importer = importer or Importer()
        self._import_worker: _ImportWorker | None = None
        self._import_destination = "open"
        """Where an import goes once it is read: "open" or "library"."""
        self._document: Document = session.document
        self._editor = LilyPondEditor()
        self._view = ScoreView(music_font)
        self._scroll = QScrollArea()
        self._bar = TransportBar()
        self._nav = NavRail()
        self._stack = QStackedWidget()
        self._panel = PracticePanel()
        self._keyboard = PianoKeyboard()
        self._tuner = TunerPage()
        self._metronome = MetronomePage(player)
        self._library_page = LibraryPage()
        self._composition = CompositionPage()
        self._practice = PracticeController(
            Practice(player), player, self._panel, self._keyboard, self._view, midi, listener
        )
        self._reread = QTimer(self)
        self._ticker = QTimer(self)
        self._export_menu = QMenu(_("Export"), self)
        self._tool_buttons: list[tuple[QToolButton, str]] = []
        self._page = WRITE
        self._show_pendulum = settings.get(settings.SHOW_PENDULUM)
        self._metronome_on = settings.get(settings.METRONOME_ON)
        self.note_click_count = 0
        """Notes clicked in the score, which the tutorial watches for."""
        self.save_count = 0
        """Scores saved, which the tutorial watches for."""
        self._build()
        self.tutorial = Tutorial(self)
        self._menus()
        self._connect()
        self._restore_options()
        self._editor.setPlainText(session.text)
        self._reread_now()
        self.show_page(WRITE)
        self._ticker.start(TICK_MS)
        self._load_existing_library()

    # The piece library --------------------------------------------------------------------

    def _load_existing_library(self) -> None:
        """Show the library's pieces at start-up, if one was already chosen."""
        existing = settings.get(settings.LIBRARY_PATH)
        if existing:
            self._library_page.set_library(Library(Path(existing)))

    def offer_library_setup(self) -> None:
        """Ask where the piece library lives, the first time, then seed it.

        Called by the application at start-up, after the window is shown, never from here:
        tests that build a window directly never trigger this blocking dialog.
        """
        if not settings.get(settings.LIBRARY_PATH):
            self.choose_library_location()

    def choose_library_location(self) -> None:
        """Ask where the piece library lives, whether or not one was already chosen."""
        dialog = LibrarySetupDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            chosen = dialog.chosen_path()
            ensure_dir(chosen)
            settings.put(settings.LIBRARY_PATH, str(chosen))
            library = Library(chosen)
            library_seed.seed_default_library(library)
            self._library_page.set_library(library)

    def _open_from_library(self, text: str, name: str) -> None:
        """Open a library piece's text as a new, unsaved score, without touching the library."""
        self._session.new("")
        self._session.set_text(text)
        self._show_text(text)
        self._bar.flash(_("Opened {name}: save it to keep your changes").format(name=name))
        self.show_page(WRITE)

    # Building ---------------------------------------------------------------------------------

    def _build(self) -> None:
        for kind, (title, _pattern, _suffix) in EXPORTS.items():
            action = self._export_menu.addAction(_(title) + "…")
            action.triggered.connect(lambda _checked=False, kind=kind: self.export(kind))
        score_page = QWidget()
        score_page.setObjectName("Page")
        column = QVBoxLayout(score_page)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self._toolbar())
        self._scroll.setWidget(self._view)
        self._scroll.setWidgetResizable(True)
        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        for widget in (self._editor, self._scroll, self._panel):
            self._splitter.addWidget(widget)
        self._splitter.setStretchFactor(0, 2)
        self._splitter.setStretchFactor(1, 5)
        self._splitter.setSizes([380, 900, 290])
        column.addWidget(self._splitter, 1)
        column.addWidget(self._keyboard)
        pages = (score_page, self._tuner, self._metronome, self._library_page, self._composition)
        for page in pages:
            self._stack.addWidget(page)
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
        self.resize(1360, 860)

    def _toolbar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("Toolbar")
        bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        row = QHBoxLayout(bar)
        row.setContentsMargins(8, 4, 8, 4)
        row.setSpacing(2)
        tools = [
            ("new", _("New"), self.new_file, _("Start a new score (Ctrl+N)")),
            ("open", _("Open"), self.open_dialog, _("Open a score (Ctrl+O)")),
            ("save", _("Save"), self.save, _("Save the score (Ctrl+S)")),
            None,
            ("import", _("Import"), self.import_dialog, _("Bring in MusicXML, MIDI or a scan")),
            ("export", _("Export"), None, _("Save as PDF, a picture, MIDI or LilyPond")),
            None,
            ("undo", "", self._editor.undo, _("Undo (Ctrl+Z)")),
            ("redo", "", self._editor.redo, _("Redo (Ctrl+Y)")),
            None,
            ("zoom_out", "", lambda: self._zoom(1 / 1.15), _("Smaller (Ctrl+-)")),
            ("zoom_in", "", lambda: self._zoom(1.15), _("Larger (Ctrl++)")),
        ]
        for tool in tools:
            if tool is None:
                line = QFrame()
                line.setFrameShape(QFrame.Shape.VLine)
                row.addWidget(line)
                continue
            row.addWidget(self._tool(*tool))
        row.addStretch(1)
        return bar

    def _tool(
        self, glyph: str, text: str, slot: Callable[[], object] | None, tip: str
    ) -> QToolButton:
        button = QToolButton()
        button.setIcon(icons.icon(glyph))
        button.setIconSize(QSize(18, 18))
        button.setToolTip(tip)
        button.setAccessibleName(text or tip)
        if text:
            button.setText(text)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        if slot is None:
            button.setMenu(self._export_menu)
            button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        else:
            button.clicked.connect(slot)
        self._tool_buttons.append((button, glyph))
        return button

    def _action(self, menu, text: str, slot, shortcut: str | QKeySequence | None = None) -> QAction:  # type: ignore[no-untyped-def]
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
            action.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
        action.triggered.connect(slot)
        menu.addAction(action)
        return action

    def _menus(self) -> None:
        bar = self.menuBar()
        files = bar.addMenu(_("&File"))
        self._action(files, _("&New"), self.new_file, QKeySequence.StandardKey.New)
        self._action(files, _("&Open…"), self.open_dialog, QKeySequence.StandardKey.Open)
        self._action(files, _("&Save"), self.save, QKeySequence.StandardKey.Save)
        self._action(files, _("Save &As…"), self.save_as, QKeySequence.StandardKey.SaveAs)
        files.addSeparator()
        self._action(files, _("&Import…"), self.import_dialog, "Ctrl+I")
        self._action(files, _("Add to &library…"), self.add_to_library_dialog, "Ctrl+Shift+I")
        files.addMenu(self._export_menu)
        files.addSeparator()
        self._action(files, _("&Quit"), self.close, QKeySequence.StandardKey.Quit)
        edit = bar.addMenu(_("&Edit"))
        self._action(edit, _("&Undo"), self._editor.undo)
        self._action(edit, _("&Redo"), self._editor.redo)
        view = bar.addMenu(_("&View"))
        for index, page in ((WRITE, _("&Write")), (PRACTISE, _("&Practise")), (TUNER, _("&Tuner"))):
            self._action(
                view, page, lambda _c=False, i=index: self.show_page(i), f"Ctrl+{index + 1}"
            )
        self._action(view, _("&Metronome"), lambda: self.show_page(METRONOME), "Ctrl+4")
        self._action(view, _("&Library"), lambda: self.show_page(LIBRARY), "Ctrl+5")
        self._action(view, _("&Composition"), lambda: self.show_page(COMPOSITION), "Ctrl+6")
        view.addSeparator()
        self._action(view, _("Zoom &in"), lambda: self._zoom(1.15), QKeySequence.StandardKey.ZoomIn)
        self._action(
            view, _("Zoom &out"), lambda: self._zoom(1 / 1.15), QKeySequence.StandardKey.ZoomOut
        )
        themes = view.addMenu(_("&Theme"))
        group = QActionGroup(self)
        for value, name in THEMES.items():
            action = QAction(_(name), self, checkable=True)
            action.setChecked(value == settings.get(settings.THEME))
            action.triggered.connect(lambda _c=False, v=value: self.set_theme(v))
            group.addAction(action)
            themes.addAction(action)
        playback = bar.addMenu(_("&Playback"))
        self._action(playback, _("&Play or pause"), self._player_toggle, "Ctrl+Space")
        self._action(playback, _("&Stop"), self._player_stop, "Ctrl+.")
        playback.addSeparator()
        self._action(
            playback, _("Mute or unmute the &sound"), self._bar_sound_toggle, "Ctrl+Shift+M"
        )
        self._action(playback, _("Mute or unmute the &microphone"), self._mic_clicked)
        about = bar.addMenu(_("&Help"))
        self.tutorial.add_menu_actions(about)
        about.addSeparator()
        self._action(about, _("&Documentation"), lambda: self._open_url(DOCS_URL), "F1")
        self._update_check_action = QAction(_("Check for updates at startup"), self)
        self._update_check_action.setCheckable(True)
        self._update_check_action.setChecked(settings.get(settings.UPDATE_CHECK))
        self._update_check_action.toggled.connect(self.set_update_checks)
        about.addAction(self._update_check_action)
        about.addSeparator()
        self._action(about, _("Donate on &Ko-fi…"), self.donate)
        self._action(about, _("&Options…"), self.show_options, "Ctrl+,")
        self._action(about, _("&About {name}").format(name=APP_NAME), self.show_about)

    def _connect(self) -> None:
        self._reread.setSingleShot(True)
        self._reread.setInterval(REREAD_DELAY_MS)
        self._reread.timeout.connect(self._reread_now)
        self._editor.textChanged.connect(self._reread.start)
        self._editor.cursorPositionChanged.connect(self._follow_text_cursor)
        self._ticker.timeout.connect(self._tick)
        self._view.note_clicked.connect(self._note_clicked)
        self._bar.problems_clicked.connect(self.next_problem)
        self._bar.play_pause.connect(self._player_toggle)
        self._bar.stop.connect(self._player_stop)
        self._bar.tempo_changed.connect(lambda percent: self._player.set_rate(percent / 100))
        self._bar.metronome_toggled.connect(self._set_metronome)
        self._bar.count_in_changed.connect(self._set_count_in)
        self._bar.constant_speed_toggled.connect(self._set_constant_speed)
        self._bar.mic_clicked.connect(self._mic_clicked)
        self._bar.sound_toggled.connect(self._set_sound_muted)
        self._nav.page_chosen.connect(self.show_page)
        self._nav.donate_clicked.connect(self.donate)
        self._nav.options_clicked.connect(self.show_options)
        self._tuner.listen_toggled.connect(self._tuner_listen)
        self._tuner.reference_changed.connect(self._set_reference)
        self._practice.problem.connect(lambda text: QMessageBox.information(self, APP_NAME, text))
        self._library_page.open_requested.connect(self._open_from_library)
        self._library_page.setup_requested.connect(self.choose_library_location)
        self._composition.insert_requested.connect(self._insert_snippet)
        self._composition.extract_requested.connect(self._extract_part)
        self._composition.event_clicked.connect(self._composition_event_clicked)

    def _restore_options(self) -> None:
        metronome = settings.get(settings.METRONOME_ON)
        count_in = settings.get(settings.COUNT_IN_BARS)
        constant = settings.get(settings.CONSTANT_SPEED)
        self._bar.set_options(metronome, count_in, constant)
        self._player.set_metronome(metronome)
        self._player.set_count_in(count_in)
        self._view.set_constant_speed(constant)
        self._view.set_zoom(settings.get(settings.SCORE_ZOOM))
        sound_muted = settings.get(settings.SOUND_MUTED)
        if self._volume is not None:
            self._volume.muted = sound_muted
        self._bar.show_sound(sound_muted)
        if self._listener is not None:
            self._listener.set_muted(settings.get(settings.MIC_MUTED))
            self._listener.set_reference(self._tuner.reference)

    def set_theme(self, name: str) -> None:
        """Change the theme of the whole program at once."""
        settings.put(settings.THEME, name)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, name)
        icons.clear_cache()
        self._nav.refresh_icons()
        self._bar.refresh_icons()
        for button, glyph in self._tool_buttons:
            button.setIcon(icons.icon(glyph))
        self._editor.refresh_colours()
        for widget in (self._view, self._keyboard, self._tuner, self._metronome):
            widget.update()

    # Updates ------------------------------------------------------------------------------------

    def set_update_checks(self, enabled: bool) -> None:
        """Save the startup update-check preference."""
        settings.put(settings.UPDATE_CHECK, enabled)
        if self._update_check_action is not None:
            self._update_check_action.setChecked(enabled)
        if enabled:
            self.check_for_updates()

    def check_for_updates(self) -> None:
        """Check in the background, if a check function was provided and is enabled."""
        if (
            self._update_check is None
            or not settings.get(settings.UPDATE_CHECK)
            or self._update_worker is not None
        ):
            return
        worker = _UpdateWorker(self._update_check)
        worker.signals.finished.connect(self._show_update_notice)
        self._update_worker = worker
        QThreadPool.globalInstance().start(worker)

    def _show_update_notice(self, version: object) -> None:
        self._update_worker = None
        if (
            not isinstance(version, str)
            or not settings.get(settings.UPDATE_CHECK)
            or version == settings.get(settings.UPDATE_NOTIFIED)
        ):
            return
        settings.put(settings.UPDATE_NOTIFIED, version)
        from euterpes.ui.update_notice import UpdateNotice

        self._update_notice = UpdateNotice(self, version)
        self._update_notice.show()

    # Pages ----------------------------------------------------------------------------------------

    @property
    def page(self) -> int:
        """The page shown: WRITE, PRACTISE, TUNER, METRONOME or LIBRARY."""
        return self._page

    def show_page(self, index: int) -> None:
        """Show a page; leaving one closes what it opened, such as the microphone."""
        if self._page == TUNER and index != TUNER:
            self._stop_tuner()
        if self._page == PRACTISE and index != PRACTISE:
            self._practice.deactivate()
        self._page = index
        self._nav.select(index)
        self._stack.setCurrentIndex(_STACK_OF_PAGE[index])
        practising = index == PRACTISE
        self._editor.setVisible(not practising)
        self._panel.setVisible(practising)
        self._keyboard.setVisible(practising)
        if practising:
            self._practice.activate()

    # Reading the text ---------------------------------------------------------------------------

    def _reread_now(self) -> None:
        self._reread.stop()
        self._document = self._session.set_text(self._editor.toPlainText())
        self._player.load(self._document.score)
        timeline = self._player.timeline
        assert timeline is not None
        self._view.set_score(self._document.score, timeline.written_seconds)
        self._practice.set_score(self._document.score)
        self._composition.set_score(self._document.score)
        self._editor.mark(self._document.diagnostics)
        self._bar.show_problems(len(self._editor.problems))
        self._update_title()

    def next_problem(self) -> None:
        """Select the next problem after the text cursor, from the top after the last one."""
        problems = self._editor.problems
        if not problems:
            return
        here = self._editor.textCursor().selectionEnd()
        found = next((item for item in problems if item.span.start >= here), problems[0])
        self.show_page(WRITE)
        self._editor.select_span(found.span.start, max(found.span.end, found.span.start + 1))
        self._editor.setFocus()
        self.flash(problem_text(found))

    def flash(self, text: str) -> None:
        """Show a short message in the bottom bar."""
        self._bar.flash(text)

    def _update_title(self) -> None:
        mark = "*" if self._session.dirty else ""
        self.setWindowTitle(f"{mark}{self._session.name} – {APP_NAME}")

    # Text and score together ----------------------------------------------------------------------

    def _note_clicked(self, event_id: int) -> None:
        self.note_click_count += 1
        event = next((item for item in self._document.score.events() if item.id == event_id), None)
        if event is None or event.span is None:
            return
        self._editor.select_span(event.span.start, event.span.end)
        self._view.select([event_id])
        if not self._player.playing:
            self._player.seek(event.onset)

    def _follow_text_cursor(self) -> None:
        event = self._document.event_at(self._editor.textCursor().position())
        self._view.select([event.id] if event else [])

    # Playback ---------------------------------------------------------------------------------

    def _player_toggle(self) -> None:
        if self._reread.isActive():
            self._reread_now()
        self._player.toggle()

    def _player_stop(self) -> None:
        self._player.stop()

    def _set_metronome(self, enabled: bool) -> None:
        self._player.set_metronome(enabled)
        self._metronome_on = enabled
        settings.put(settings.METRONOME_ON, enabled)

    def _set_count_in(self, bars: int) -> None:
        self._player.set_count_in(bars)
        settings.put(settings.COUNT_IN_BARS, bars)

    def _set_constant_speed(self, enabled: bool) -> None:
        self._view.set_constant_speed(enabled)
        settings.put(settings.CONSTANT_SPEED, enabled)

    def _zoom(self, factor: float) -> None:
        self._view.set_zoom(self._view.zoom * factor)
        settings.put(settings.SCORE_ZOOM, self._view.zoom)

    def _tick(self) -> None:
        self._player.tick()
        self._listen()
        self._practice.tick()
        if self._page == METRONOME:
            self._metronome.refresh()
        self._follow_playback()
        self._show_mic()

    def _follow_playback(self) -> None:
        position = self._player.written_position()
        self._view.set_cursor(position)
        playing = self._player.state is TransportState.PLAYING
        if playing:
            rect = self._view.cursor_rect()
            if rect is not None:
                self._scroll.ensureVisible(
                    int(rect.center().x()), int(rect.center().y()), 60, int(rect.height() / 2) + 20
                )
        bar = self._document.score.bar_at(position)
        seconds = max(self._player.position(), 0.0)
        where = _("Bar {bar} · {minutes}:{seconds:04.1f}").format(
            bar=bar.number if bar else "–", minutes=int(seconds // 60), seconds=seconds % 60
        )
        self._bar.show_state(playing, where)
        swinging = playing and self._show_pendulum and self._metronome_on
        self._bar.set_swing(self._player.swing() if swinging else None, swinging)

    # The microphone and the sound ---------------------------------------------------------------

    def _listen(self) -> None:
        """Analyse what the microphone heard: for the tuner, and for practice."""
        if self._listener is None or not self._listener.listening:
            return
        frames, heard = self._listener.tick()
        if self._page == TUNER and frames:
            self._tuner.show_frame(frames[-1])
        self._practice.heard(heard)

    def _show_mic(self) -> None:
        state = MicState.OFF
        if self._listener is not None and self._listener.muted:
            state = MicState.MUTED
        elif self._listener is not None and self._listener.listening:
            state = MicState.LISTENING
        if state is not self._bar.mic_state:
            self._bar.show_mic(state)

    def _mic_clicked(self) -> None:
        """Switch the global microphone mute."""
        if self._listener is None:
            self._bar.flash(_("There is no microphone to mute."))
            return
        muted = not self._listener.muted
        settings.put(settings.MIC_MUTED, muted)
        try:
            self._listener.set_muted(muted)
        except RuntimeError as error:
            QMessageBox.warning(
                self, APP_NAME, _("The microphone could not be opened: {error}").format(error=error)
            )
        if muted:
            self._tuner.show_frame(None)
        self._bar.flash(_("Microphone muted") if muted else _("Microphone allowed"))
        self._show_mic()

    def _set_sound_muted(self, muted: bool) -> None:
        if self._volume is not None:
            self._volume.muted = muted
        settings.put(settings.SOUND_MUTED, muted)
        self._bar.show_sound(muted)

    def _bar_sound_toggle(self) -> None:
        self._set_sound_muted(not settings.get(settings.SOUND_MUTED))

    @property
    def sound_muted(self) -> bool:
        """Whether all sound is muted."""
        return bool(settings.get(settings.SOUND_MUTED))

    def _tuner_listen(self, on: bool) -> None:
        if self._listener is None:
            self._tuner.set_listening(False)
            QMessageBox.information(self, APP_NAME, _("There is no microphone to listen with."))
            return
        if not on:
            self._listener.stop()
            return
        try:
            self._listener.start()
        except RuntimeError as error:
            self._tuner.set_listening(False)
            QMessageBox.warning(
                self, APP_NAME, _("The microphone could not be opened: {error}").format(error=error)
            )
            return
        if self._listener.muted:
            self._bar.flash(_("The microphone is muted: click its icon below to listen."))

    def _stop_tuner(self) -> None:
        if self._listener is not None and self._listener.wanted:
            self._listener.stop()
        self._tuner.set_listening(False)
        self._tuner.show_frame(None)

    def _set_reference(self, hertz: float) -> None:
        if self._listener is not None:
            self._listener.set_reference(hertz)

    # Files ----------------------------------------------------------------------------------------

    def _folder(self) -> str:
        return settings.get(settings.LAST_FOLDER) or str(default_scores_dir())

    def _confirm_discard(self) -> bool:
        """Ask to save unsaved changes. Returns whether it is safe to go on."""
        if not self._session.dirty:
            return True
        answer = QMessageBox.question(
            self,
            APP_NAME,
            _("Save the changes to {name}?").format(name=self._session.name),
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.save()
        return answer == QMessageBox.StandardButton.Discard

    def _show_text(self, text: str) -> None:
        self._player.stop()
        self._editor.setPlainText(text)
        self._reread_now()
        self.show_page(WRITE)

    def new_file(self) -> None:
        """Start an empty score."""
        if self._confirm_discard():
            self._session.new('\\version "2.26.0"\n\n\\relative c\' {\n  c4 d e f | g1\n}\n')
            self._show_text(self._session.text)

    def open_dialog(self) -> None:
        """Choose a score file and open it."""
        if not self._confirm_discard():
            return
        name, _filter = QFileDialog.getOpenFileName(
            self, _("Open a score"), self._folder(), SCORE_FILTER
        )
        if name:
            self.open_path(Path(name))

    def open_path(self, path: Path) -> None:
        """Open a score file, or say why it cannot be opened."""
        try:
            self._session.open(path)
        except (OSError, UnicodeDecodeError) as error:
            QMessageBox.warning(
                self,
                APP_NAME,
                _("Could not open {name}: {error}").format(name=path.name, error=error),
            )
            return
        settings.put(settings.LAST_FOLDER, str(path.parent))
        self._show_text(self._session.text)

    def save(self) -> bool:
        """Save to the score's file, asking for a name the first time. Returns whether it saved."""
        if self._session.path is None:
            return self.save_as()
        return self._write(self._session.path)

    def save_as(self) -> bool:
        """Save under a new name. Returns whether it saved."""
        name, _filter = QFileDialog.getSaveFileName(
            self, _("Save the score"), self._folder(), SCORE_FILTER
        )
        if not name:
            return False
        path = Path(name) if Path(name).suffix else Path(name).with_suffix(".ly")
        settings.put(settings.LAST_FOLDER, str(path.parent))
        return self._write(path)

    def _write(self, path: Path) -> bool:
        self._session.set_text(self._editor.toPlainText())
        try:
            self._session.save(path)
        except OSError as error:
            QMessageBox.warning(
                self,
                APP_NAME,
                _("Could not save {name}: {error}").format(name=path.name, error=error),
            )
            return False
        self.save_count += 1
        self._update_title()
        return True

    # Export -------------------------------------------------------------------------------------

    def export(self, kind: str) -> None:
        """Ask where, then write the score as PDF, PNG, SVG, MIDI or a copy of the text."""
        title, pattern, suffix = EXPORTS[kind]
        if self._reread.isActive():
            self._reread_now()
        stem = Path(self._session.name).stem if self._session.path else "score"
        suggestion = str(Path(self._folder()) / (stem + suffix))
        name, _filter = QFileDialog.getSaveFileName(self, _(title), suggestion, pattern)
        if not name:
            return
        path = Path(name) if Path(name).suffix else Path(name).with_suffix(suffix)
        try:
            self.write_export(kind, path)
        except OSError as error:
            QMessageBox.warning(
                self,
                APP_NAME,
                _("Could not write {name}: {error}").format(name=path.name, error=error),
            )
            return
        settings.put(settings.LAST_FOLDER, str(path.parent))
        self._bar.flash(_("Saved {name}").format(name=path.name))

    def write_export(self, kind: str, path: Path) -> None:
        """Write one export to a path, without asking anything.

        Raises:
            OSError: If the file cannot be written.
        """
        score = self._document.score
        if kind == "pdf":
            export_pdf(path, score, self._music_font)
        elif kind == "png":
            export_png(path, score, self._music_font)
        elif kind == "svg":
            export_svg(path, score, self._music_font)
        elif kind == "midi":
            with path.open("wb") as target:
                write_midi(self._player.notes, target)
        else:
            path.write_text(self._editor.toPlainText(), encoding="utf-8", newline="")

    # Import -------------------------------------------------------------------------------------

    def import_dialog(self) -> None:
        """Choose a file of music to bring in as a new score."""
        if not self._confirm_discard():
            return
        name, _filter = QFileDialog.getOpenFileName(
            self, _("Import music"), self._folder(), IMPORT_FILTER
        )
        if name:
            self.import_path(Path(name))

    def import_path(self, path: Path) -> None:
        """Import a file: scans in the background, everything else at once."""
        self._import_destination = "open"
        self._start_import(path)

    def add_to_library_dialog(self) -> None:
        """Choose a file of music to add to the library, under its own title and composer.

        The score open in the editor is never touched: this only ever writes to the library.
        """
        name, _filter = QFileDialog.getOpenFileName(
            self, _("Add to library"), self._folder(), IMPORT_FILTER
        )
        if name:
            self.add_to_library_path(Path(name))

    def add_to_library_path(self, path: Path) -> None:
        """Import a file and, once read, offer to add it to the library."""
        self._import_destination = "library"
        self._start_import(path)

    def _start_import(self, path: Path) -> None:
        settings.put(settings.LAST_FOLDER, str(path.parent))
        if path.suffix.lower() == ".svg":
            self._import_picture(path)
        elif kind_of(path) is FileKind.SCAN:
            self._import_scan(path, None)
        else:
            self._imported(self._read(path))

    def _read(self, path: Path) -> object:
        try:
            return self._importer.read(path)
        except (ImportFailedError, OSError) as error:
            return error

    def _import_picture(self, path: Path) -> None:
        """An SVG page is drawn as a picture first, which recognition engines can read."""
        renderer = QSvgRenderer(str(path))
        if not renderer.isValid():
            self._imported(ImportFailedError(f"{path.name} is not a picture that can be read"))
            return
        size = renderer.defaultSize()
        scale = max(2480 / max(size.width(), 1), 1.0)
        image = QImage(
            int(size.width() * scale), int(size.height() * scale), QImage.Format.Format_RGB32
        )
        image.fill(Qt.GlobalColor.white)
        painter = QPainter(image)
        renderer.render(painter)
        painter.end()
        folder = tempfile.TemporaryDirectory(prefix="euterpes-svg-")
        page = Path(folder.name) / (path.stem + ".png")
        image.save(str(page), "PNG")
        self._import_scan(page, folder)

    def _import_scan(self, path: Path, folder: tempfile.TemporaryDirectory[str] | None) -> None:
        engine = self._importer.engine
        if engine is None or not engine.available():
            if folder is not None:
                folder.cleanup()
            self._imported(NoEngineError("no recognition engine is installed"))
            return
        busy = QProgressDialog(
            _("Reading the music on {name}…").format(name=path.name), "", 0, 0, self
        )
        busy.setCancelButton(None)
        busy.setWindowModality(Qt.WindowModality.WindowModal)
        busy.show()
        worker = _ImportWorker(self._importer, path)

        def done(result: object) -> None:
            busy.close()
            if folder is not None:
                folder.cleanup()
            self._import_worker = None
            self._imported(result)

        worker.signals.finished.connect(done)
        self._import_worker = worker
        QThreadPool.globalInstance().start(worker)

    def _imported(self, result: object) -> None:
        """Open what an import found, or say what went wrong."""
        if isinstance(result, NoEngineError):
            self._no_engine()
            return
        if not isinstance(result, Imported):
            QMessageBox.warning(
                self, APP_NAME, _("Could not import the music: {error}").format(error=result)
            )
            return
        text = result.texts[0]
        if len(result.texts) > 1:
            labels = [_("Piece {number}").format(number=n + 1) for n in range(len(result.texts))]
            choice, chosen = QInputDialog.getItem(
                self,
                APP_NAME,
                _("This file holds {count} pieces of music. Which one?").format(count=len(labels)),
                labels,
                0,
                False,
            )
            if not chosen:
                return
            text = result.texts[labels.index(choice)]
        if self._import_destination == "library":
            self._offer_add_to_library(text, result.name)
            return
        self._session.new("")
        self._session.set_text(text)
        self._show_text(text)
        self._bar.flash(_("Imported {name}: save it to keep it").format(name=result.name))

    def _offer_add_to_library(self, text: str, suggested_name: str) -> None:
        """Ask for a piece's details, then write it to the library. The open score is untouched."""
        existing = settings.get(settings.LIBRARY_PATH)
        if not existing:
            self.choose_library_location()
            existing = settings.get(settings.LIBRARY_PATH)
            if not existing:
                return
        library = Library(Path(existing))
        dialog = LibraryPieceDialog(guess_piece(text, suggested_name), self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        piece = dialog.piece().with_formats(frozenset())
        slug = unique_slug(library, piece.slug)
        if slug != piece.slug:
            piece = piece.with_slug(slug)
        try:
            with tempfile.TemporaryDirectory(prefix="euterpes-library-") as scratch:
                files = render_piece_files(piece, text, self._music_font, Path(scratch))
                library.add_piece(piece, files, under=dialog.folder())
        except OSError as error:
            QMessageBox.warning(
                self, APP_NAME, _("Could not add {name} to the library: {error}").format(
                    name=piece.title, error=error
                )
            )
            return
        self._library_page.set_library(library)
        self._bar.flash(_("Added {name} to the library").format(name=piece.title))

    # Composition ----------------------------------------------------------------------------

    def _insert_snippet(self, snippet: str) -> None:
        """Insert a new staff's text at the cursor, or at the end if there is none."""
        self.show_page(WRITE)
        cursor = self._editor.textCursor()
        cursor.insertText(snippet)
        self._editor.setTextCursor(cursor)

    def _extract_part(self, staff_number: int) -> None:
        """Save one staff as a score of its own, as plain LilyPond text."""
        try:
            part = extract_part(self._document.score, staff_number)
        except ValueError:
            return
        stem = part.staves[0].name or part.title or "part"
        suggestion = str(Path(self._folder()) / (slugify(stem) + ".ly"))
        name, _filter = QFileDialog.getSaveFileName(
            self, _("Extract this part"), suggestion, SCORE_FILTER
        )
        if not name:
            return
        path = Path(name) if Path(name).suffix else Path(name).with_suffix(".ly")
        try:
            path.write_text(write_score(part), encoding="utf-8", newline="")
        except OSError as error:
            QMessageBox.warning(
                self, APP_NAME, _("Could not write {name}: {error}").format(
                    name=path.name, error=error
                )
            )
            return
        self._bar.flash(_("Saved {name}").format(name=path.name))

    def _composition_event_clicked(self, event_id: int) -> None:
        """An out-of-range note was chosen: show it on the Write page."""
        self.show_page(WRITE)
        self._note_clicked(event_id)

    def _no_engine(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle(APP_NAME)
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(_("Reading printed music needs Audiveris"))
        box.setInformativeText(
            _("Audiveris is a free program that reads scanned music on this computer.")
            + " "
            + _("Install it, then import the page again.")
        )
        get = box.addButton(_("Get Audiveris"), QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        if box.clickedButton() is get:
            self._open_url(AUDIVERIS_URL)

    # Dialogs and closing ------------------------------------------------------------------------

    def _open_url(self, url: str) -> None:
        QDesktopServices.openUrl(QUrl(url))

    def donate(self) -> None:
        """Open the Ko-fi page in the browser."""
        self._open_url(SPONSOR_URL)

    def show_options(self) -> None:
        """Open the options."""
        dialog = OptionsDialog(self)
        dialog.theme_changed.connect(self.set_theme)
        dialog.font_size_changed.connect(self._editor.set_font_size)
        dialog.exec()
        self._show_pendulum = settings.get(settings.SHOW_PENDULUM)
        if self._update_check_action is not None:
            self._update_check_action.setChecked(settings.get(settings.UPDATE_CHECK))

    def show_about(self) -> None:
        """Say what the program is, with a way to support it."""
        box = QMessageBox(self)
        box.setWindowTitle(_("About {name}").format(name=APP_NAME))
        box.setIconPixmap(QApplication.windowIcon().pixmap(64, 64))
        box.setText(f"<b>{APP_NAME} {__version__}</b>")
        box.setInformativeText(
            _("Write, hear and practise music.")
            + "\n"
            + _("Free and public domain (Unlicense). Your music stays on this computer.")
        )
        donate = box.addButton(_("Donate on Ko-fi"), QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        if box.clickedButton() is donate:
            self.donate()

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt's name
        """Offer to save, then stop playback and close every device."""
        if not self._confirm_discard():
            event.ignore()
            return
        self._ticker.stop()
        self._practice.deactivate()
        if self._listener is not None:
            self._listener.stop()
        self._player.stop()
        self._player.stop_pulse()
        event.accept()
