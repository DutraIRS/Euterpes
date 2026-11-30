"""The main window: pages to write, practice, tune and keep time, in the manner of ZettelApp.

The Write page holds the LilyPond text beside the score. Typing pauses for a moment and the
text is read again; the score and the playback follow, and what cannot be read is underlined in
the text. Clicking a note selects its text, moving the text cursor highlights its note, and
notes can be dragged and dropped on the staff. The Practice page shows the score with the
practice panel and a piano keyboard. A rail on the left switches pages, and the bar at the
bottom holds playback and the switches of the microphone and the sound.
"""

from __future__ import annotations

import contextlib
import logging
import os
import sys
from collections.abc import Callable, Mapping
from fractions import Fraction
from pathlib import Path

from PySide6.QtCore import QByteArray, QEvent, QMimeData, QPoint, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QCloseEvent,
    QDesktopServices,
    QDrag,
    QKeySequence,
    QMouseEvent,
    QResizeEvent,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMenuBar,
    QMessageBox,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import APP_NAME, DOCS_URL, SPONSOR_URL, __version__, settings
from euterpes.adapters.lilypond import LilyPondAdapter
from euterpes.core.exporters import write_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.instruments import INSTRUMENTS, by_name
from euterpes.core.library import slugify
from euterpes.core.lilypond import Document
from euterpes.core.lilypond.blank import BLANK_SCORE
from euterpes.core.lilypond.editing import (
    TextEdit,
    assign_instrument,
    insert_staff,
    move_staff,
    part_text,
    remove_staff,
    rename_staff,
    staff_text,
)
from euterpes.core.lilypond.header_edits import TITLE_FIELDS, set_titles
from euterpes.core.midifile import write_midi
from euterpes.core.model import Score
from euterpes.core.parts import extract_part
from euterpes.core.pitch import Key
from euterpes.core.ports import (
    Engraver,
    MidiInput,
    Mp3Encoder,
    PdfPages,
    VideoEncoder,
)
from euterpes.core.selection import ScoreState
from euterpes.core.transport import TransportState
from euterpes.dsp.offline import render_score, write_wav
from euterpes.dsp.tone import ReferenceTone
from euterpes.dsp.volume import MasterVolume
from euterpes.i18n import N_, _
from euterpes.paths import default_scores_dir, default_takes_dir, resource_path
from euterpes.services.importing import (
    Importer,
)
from euterpes.services.listening import Listener
from euterpes.services.player import Player
from euterpes.services.practice import Practice
from euterpes.services.progress import Progress
from euterpes.services.recorder import Recorder
from euterpes.services.session import Session
from euterpes.services.takes import TakeRecorder, TakeStore
from euterpes.ui import (
    burst_effects,
    icons,
    names,
    papers,
    score_painter,
    soundfonts,
    theme,
    title_bar,
)
from euterpes.ui.background import run_in_background, wait_for_background
from euterpes.ui.editor import LilyPondEditor, problem_text
from euterpes.ui.export_checks import carry, confirm_losses
from euterpes.ui.exporting import export_jpg, export_pdf, export_png, export_svg
from euterpes.ui.imports import Imports
from euterpes.ui.instruments_dialog import InstrumentsDialog, staff_label
from euterpes.ui.keyboard import PianoKeyboard
from euterpes.ui.library_controller import LibraryController
from euterpes.ui.library_page import LibraryPage
from euterpes.ui.lilypond_controller import LilyPondController
from euterpes.ui.loop_controller import LoopController
from euterpes.ui.lyric_entry import ChordEntry, LyricEntry
from euterpes.ui.metronome_page import MetronomePage
from euterpes.ui.nav_rail import LIBRARY, METRONOME, PRACTICE, TUNER, WRITE, NavRail
from euterpes.ui.palette import Palette
from euterpes.ui.practice_controller import PracticeController
from euterpes.ui.practice_panel import PracticePanel
from euterpes.ui.problem_dialog import ProblemDialog
from euterpes.ui.recording_controller import RecordingController
from euterpes.ui.replay import ReplayWindow, TrackPlayer
from euterpes.ui.ribbon import Ribbon, RibbonPage
from euterpes.ui.score_view import SYMBOL_MIME, ScoreView
from euterpes.ui.settings_dialog import OptionsDialog
from euterpes.ui.single_instance import valid_token
from euterpes.ui.staff_editor import StaffEditor
from euterpes.ui.text_ribbon import SASH_WIDTH, CollapseButton, FoldStrip, PanelSash
from euterpes.ui.theme import SCORE_THEMES, THEMES, apply_theme
from euterpes.ui.titles_dialog import TitlesDialog
from euterpes.ui.transport_bar import MicState, TransportBar
from euterpes.ui.transpose_dialog import TransposeDialog
from euterpes.ui.tuner import TunerPage
from euterpes.ui.tutorial import Tutorial

REREAD_DELAY_MS = 300
"""How long after the last keystroke the text is read again."""

TICK_MS = 16
"""How often playback is fed and the cursor moved: about sixty times a second."""

SCORE_FILTER = "LilyPond (*.ly *.ily);;All files (*)"
EXPORTS = {
    "pdf": (N_("Export as PDF"), "PDF (*.pdf)", ".pdf"),
    "png": (N_("Export as a PNG picture"), "PNG (*.png)", ".png"),
    "jpg": (N_("Export as a JPEG picture"), "JPEG (*.jpg *.jpeg)", ".jpg"),
    "svg": (N_("Export as an SVG picture"), "SVG (*.svg)", ".svg"),
    "midi": (N_("Export as MIDI"), "MIDI (*.mid)", ".mid"),
    "wav": (N_("Export as WAV"), "WAV (*.wav)", ".wav"),
    "mp3": (N_("Export as MP3"), "MP3 (*.mp3)", ".mp3"),
    "musicxml": (N_("Export as MusicXML"), "MusicXML (*.musicxml)", ".musicxml"),
    "ly": (N_("Save a copy as LilyPond"), "LilyPond (*.ly)", ".ly"),
}
"""Each export by key: its menu text, file filter and suffix."""

AUDIO_EXPORTS = ("wav", "mp3")
"""The exports that render the performance, which takes seconds and runs in the background."""

SAMPLE_RATE = 44100
"""The rate audio is exported at."""


def _title_gaps() -> tuple[float, float]:
    """The room under the title and above the composer chosen in Options, in staff spaces."""
    return settings.get(settings.SCORE_TITLE_GAP), settings.get(settings.SCORE_SUBTITLE_GAP)


def render_audio(kind: str, score: Score, path: Path, encoder: Mp3Encoder | None) -> None:
    """Render a score's performance with the chosen sound and write it as WAV or MP3.

    The file is written only once the whole performance is ready.

    Raises:
        OSError: If the file cannot be written.
        RuntimeError: If MP3 is asked for and no encoder is available.
    """
    if kind == "mp3" and (encoder is None or not encoder.available()):
        raise RuntimeError(MP3_MISSING)
    samples = render_score(score, SAMPLE_RATE, soundfonts.render_factory())
    if kind == "wav":
        write_wav(path, samples, SAMPLE_RATE)
    else:
        assert encoder is not None
        path.write_bytes(encoder.encode(samples, SAMPLE_RATE))


MP3_MISSING = N_(
    "Exporting MP3 needs an encoder, and none is installed here. "
    "Export as WAV instead, or reinstall Euterpes."
)
_STACK_OF_PAGE = {WRITE: 0, PRACTICE: 0, TUNER: 1, METRONOME: 2, LIBRARY: 3}

PANEL_WIDTH = 290
"""The practice panel's width when it comes back with none, in pixels."""

PANEL_LEAST = 120
"""Narrower than this, the practice panel is taken to have been squeezed away."""
log = logging.getLogger(__name__)

PRACTICE_TAB = 4
"""The ribbon's Practice tab: its choices, shown on the Practice page only."""

EDIT_TABS = (0, 1, 2, 3)
"""The ribbon's Write, Marks, Score and Instruments tabs: put away while practicing."""

LEADING_TOOLS = ("new", "open", "save", "undo", "redo")
"""The quick tools that stand just after the ribbon's tabs."""


COMFORTABLE = QSize(1360, 860)
"""The window's size where the screen has room for it."""

SHEET_FILL = 0.92
"""The share of the view a fitted sheet's width takes, leaving a rim on each side."""


def fitted_size(available: QSize) -> QSize | None:
    """The window's first size on a screen with this free area; None to open maximised.

    A screen with room for the comfortable size gets it; a smaller one is filled.
    """
    if COMFORTABLE.width() <= available.width() and COMFORTABLE.height() <= available.height():
        return COMFORTABLE
    return None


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
    """The score shown the first time: the Song of Seikilos, to listen to and play with."""
    return resource_path(*WELCOME).read_text(encoding="utf-8")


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
        drag.setPixmap(pixmap)
        drag.setHotSpot(QPoint(pixmap.width() // 2, pixmap.height() // 2))
        drag.exec(Qt.DropAction.CopyAction)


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
        tone: ReferenceTone | None = None,
        mp3: Mp3Encoder | None = None,
        progress: Progress | None = None,
        engraver: Engraver | None = None,
        output_latency: Callable[[], float] | None = None,
        pdf_pages: PdfPages | None = None,
        takes_dir: Path | None = None,
        track: TrackPlayer | None = None,
        video: VideoEncoder | None = None,
    ) -> None:
        super().__init__()
        self._takes = TakeStore(takes_dir or default_takes_dir())
        self._track = track
        self._video = video
        self._output_latency = output_latency or (lambda: 0.0)
        self._mp3 = mp3
        self._rendering = False
        self._session = session
        self._player = player
        self._music_font = music_font
        self._update_check = update_check
        self._checking = False
        self._update_notice: QWidget | None = None
        self._update_check_action: QAction | None = None
        self._listener = listener
        self._volume = volume
        self._document: Document = session.document
        self._editor = LilyPondEditor()
        self._view = ScoreView(music_font)
        self._scroll = QScrollArea()
        self._bar = TransportBar()
        self._tone_sounding = False
        """Whether the tuner is sounding its reference tone."""
        self._run_began = False
        """Whether a practice run is going, whose end stops the metronome."""
        self._nav = NavRail()
        self._stack = QStackedWidget()
        self._panel = PracticePanel()
        self._keyboard = PianoKeyboard()
        self._palette = Palette(music_font)
        self._staff_editor = StaffEditor(
            self._view,
            self._palette,
            self._editor,
            lambda: self._document,
            self._reread_now,
            self.flash,
            player.sound,
        )
        self._staff_editor.seek = self._seek_unless_playing
        self._lyrics = LyricEntry(self._view, lambda: self._document, self._sing, self.flash)
        self._staff_editor.lyrics_requested.connect(self._lyrics.start)
        self._chords = ChordEntry(self._view, lambda: self._document, self._sing, self.flash)
        self._staff_editor.chord_requested.connect(self._chords.start)
        self._staff_editor.armed_changed.connect(self._on_armed_changed)
        self._tuner = TunerPage(tone)
        self._metronome = MetronomePage(player)
        self._library_page = LibraryPage(pdf_pages)
        self._library = LibraryController(self, self._library_page, music_font)
        self._imports = Imports(self, importer or Importer())
        self._recording = RecordingController(self, player, Recorder(player), midi, listener)
        self._instruments = InstrumentsDialog(self)
        practice = Practice(player)
        self._practice = PracticeController(
            practice,
            player,
            self._panel,
            self._keyboard,
            self._view,
            midi,
            listener,
            progress,
            TakeRecorder(player, practice, self._takes, listener),
            lambda: (self._piece_title(), self._editor.toPlainText()),
        )
        self._loop = LoopController(
            self._panel.loop, player, self._view, self._bar, self._selected_onsets
        )
        self._reread = QTimer(self)
        self._ticker = QTimer(self)
        self._export_menu = QMenu(_("Export"), self)
        self._lilypond = LilyPondController(
            self,
            engraver,
            self._editor,
            self.flash,
            self._export_suggestion,
            lambda path: settings.put(settings.LAST_FOLDER, str(path.parent)),
            lambda: self.show_text_panel(True),
        )
        self._tool_buttons: list[tuple[QToolButton, str]] = []
        self._text_toggle = QToolButton()
        self._text_toggle.setCheckable(True)
        self._text_toggle.hide()  # the ribbon on the splitter shows the state now
        self._text_toggle.toggled.connect(self.show_text_panel)
        self._page = WRITE
        self._show_pendulum = settings.get(settings.SHOW_PENDULUM)
        self.apply_picture_delay()
        self.note_click_count = 0
        """Notes clicked in the score, which the tutorial watches for."""
        self.save_count = 0
        self._problem_dialog: ProblemDialog | None = None
        self._picture_folder: Path | None = None
        """Where the pictures of a score opened from the library are, besides its own folder."""
        self._fitting = False
        """Whether the zoom follows the window so a sheet fits, until zoomed by hand."""
        """Scores saved, which the tutorial watches for."""
        self.staff_edit_count = 0
        """Edits made on the staff, which the tutorial watches for."""
        self._build()
        self.tutorial = Tutorial(self)
        self.title_bar: title_bar.TitleBar | None = None
        """The window's own top row, on Windows; elsewhere the desktop draws one."""
        self._frame: title_bar.WindowFrame | None = None
        self._menus()
        self._connect()
        self._restore_options()
        self._editor.setPlainText(session.text)
        self._reread_now()
        self.show_page(WRITE)
        self._ticker.start(TICK_MS)
        self._library.load()

    # The piece library --------------------------------------------------------------------

    def offer_library_setup(self) -> None:
        """Ask where the piece library lives, the first time.

        Called by the application at start-up, after the window is shown, never from here:
        tests that build a window directly never trigger this blocking dialog.
        """
        self._library.offer_setup()

    def _open_from_library(self, text: str, name: str, folder: str = "") -> None:
        """Open a library piece's text as a new, unsaved score, without touching the library.

        Unsaved changes to the open score are offered for saving first. Pictures the piece names
        are found in its folder of the library.
        """
        if not self._confirm_discard():
            return
        self._session.new(text, title=name)  # an unsaved copy, named after the piece
        self._picture_folder = Path(folder) if folder else None
        if folder:
            settings.put(settings.LAST_PIECE, f"library:{folder}\n{name}")
        self._show_text(text)
        self._bar.flash(_("Opened {name}: save it to keep your changes").format(name=name))
        self.show_page(WRITE)

    # Building ---------------------------------------------------------------------------------

    def _build(self) -> None:
        for kind, (title, _pattern, _suffix) in EXPORTS.items():
            action = self._export_menu.addAction(_(title) + "…")
            action.triggered.connect(lambda _checked=False, kind=kind: self.export(kind))
        self._lilypond.add_to(self._export_menu)
        score_page = QWidget()
        score_page.setObjectName("Page")
        column = QVBoxLayout(score_page)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        self._toolbar = self._ribbon_bar()
        column.addWidget(self._toolbar)
        self._scroll.setWidget(self._view)
        self._scroll.setWidgetResizable(True)
        self._wrap_check = QCheckBox(_("Auto-break lines to fit the panel"))
        self._wrap_check.setChecked(settings.get(settings.EDITOR_WRAP))
        self._wrap_check.toggled.connect(self._editor.set_wrap)
        self._wrap_check.toggled.connect(lambda on: settings.put(settings.EDITOR_WRAP, on))
        self._text_column = QVBoxLayout()
        self._text_column.setContentsMargins(0, 0, SASH_WIDTH + 2, 0)
        self._text_column.addWidget(self._editor)
        wrap_row = QHBoxLayout()
        # The check box's own height leaves more room above it than below: these even it out.
        wrap_row.setContentsMargins(10, 2, 10, 10)
        wrap_row.addWidget(self._wrap_check, 0, Qt.AlignmentFlag.AlignVCenter)
        self._text_column.addLayout(wrap_row)
        self._text_panel = QWidget()
        self._text_panel.setLayout(self._text_column)
        # The left pane holds the text on the Write page and the practice panel on the Practice
        # page, one at a time, behind one sash and one folding tab.
        self._panel_holder = QWidget()
        holder = QVBoxLayout(self._panel_holder)
        holder.setContentsMargins(0, 0, SASH_WIDTH + 2, 0)
        holder.addWidget(self._panel)
        self._left = QWidget()
        left = QVBoxLayout(self._left)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(0)
        left.addWidget(self._text_panel)
        left.addWidget(self._panel_holder)
        self._panel_open = bool(settings.get(settings.PRACTICE_PANEL))
        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        for widget in (self._left, self._scroll):
            self._splitter.addWidget(widget)
        self._splitter.setStretchFactor(0, 0)
        self._splitter.setStretchFactor(1, 1)
        self._splitter.setSizes([380, 900])
        self._splitter.setCollapsible(0, True)
        self._splitter.setCollapsible(1, False)
        self._splitter.splitterMoved.connect(self._splitter_moved)
        column.addWidget(self._splitter, 1)
        # The piano under the score on the Practice page folds down behind a strip, as the text
        # folds behind the sash; the strip stays to bring it back.
        self._piano_fold = QWidget()
        under = QVBoxLayout(self._piano_fold)
        under.setContentsMargins(0, 0, 0, 0)
        under.setSpacing(0)
        self._piano_strip = FoldStrip()
        under.addWidget(self._piano_strip)
        under.addWidget(self._keyboard)
        column.addWidget(self._piano_fold)
        # The sash and its pill are made after the splitter joins a layout: a widget whose
        # parent is not settled would be swallowed by the splitter as an extra pane.
        self._sash = PanelSash(self._splitter)
        self._sash.drag_finished.connect(self._sash_dragged)
        self._ribbon = CollapseButton(self._sash)
        self._ribbon.clicked.connect(self.toggle_left_panel)
        self._set_tab_words()
        # It stands on the score page, above the strip: the fold under it is too thin to hold it.
        self._piano_tab = CollapseButton(
            self._piano_strip,
            score_page,
            lying=True,
            end="end",
            words=(_("Hide the piano"), _("Show the piano")),
        )
        self._piano_tab.clicked.connect(self.toggle_piano)
        self._sync_piano()
        self._text_toggle.toggled.connect(
            lambda _on: self._ribbon.set_text_shown(self._left_open())
        )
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

    def _initial_size(self) -> QSize:
        """A comfortable size that always fits the screen the window opens on."""
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return COMFORTABLE
        available = screen.availableGeometry().size()
        return fitted_size(available) or QSize(
            max(available.width() - 16, 800), max(available.height() - 16, 600)
        )

    def _left_min_width(self) -> int:
        """The shared minimum width of the left pane: the wider of its two panels."""
        return max(
            self._text_panel.minimumSizeHint().width(),
            self._text_panel.minimumWidth(),
            self._panel_holder.minimumSizeHint().width(),
            self._panel_holder.minimumWidth(),
        )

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
        self._fitting = not settings.has(settings.SCORE_ZOOM)
        if self._fitting:
            QTimer.singleShot(0, self.fit_sheet)

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt's name
        """Keep a sheet fitted to the view while the zoom has not been chosen by hand."""
        super().resizeEvent(event)
        if self._fitting:
            QTimer.singleShot(0, self.fit_sheet)

    def fit_sheet(self) -> None:
        """Zoom so the width of a sheet of the chosen paper fits the view."""
        width, _height = self._paper_spaces()
        bar = self._scroll.verticalScrollBar()
        # The sheets are taller than the view, so leave room for the scroll bar they bring.
        room = self._scroll.viewport().width() - (0 if bar.isVisible() else bar.sizeHint().width())
        if width > 0 and room > 0:
            self._view.set_zoom(room * SHEET_FILL / width)  # within the view's own limits

    def _ribbon_bar(self) -> Ribbon:
        """The tools of the Write page in tabs of captioned groups, as a word processor has."""
        ribbon = Ribbon()
        pages = {
            key: ribbon.add_tab(name)
            for key, name in (
                ("write", _("Write")),
                ("marks", _("Marks")),
                ("score", _("Score")),
                ("instruments", _("Instruments")),
                ("practice", _("Practice")),
                ("view", _("View")),
            )
        }
        quick = [
            # New, Open and Save as icons, as a word processor's quick tools; the rest named.
            ("new", "", self.new_file, _("Start a new score (Ctrl+N)")),
            ("open", "", self.open_dialog, _("Open a score (Ctrl+O)")),
            ("save", "", self.save, _("Save the score (Ctrl+S)")),
            ("undo", "", self._editor.undo, _("Undo (Ctrl+Z)")),
            ("redo", "", self._editor.redo, _("Redo (Ctrl+Y)")),
            (
                "import",
                _("Import"),
                self.import_dialog,
                _("Bring in MusicXML, MIDI, a scan or a recording"),
            ),
            ("record", _("Record"), self.record_dialog, _("Play and get the notes written")),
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
                ribbon.add_leading(corner[tool[0]])
            else:
                ribbon.add_corner(corner[tool[0]])
        # Undo and Redo sit with the quick tools, so every tab has them, as in a word processor.
        self._follow_history(corner["undo"], corner["redo"])
        self._palette.fill(pages)
        self._edit_groups(pages)
        self._practice_groups(pages["practice"])
        ribbon.set_tab_shown(PRACTICE_TAB, False)  # it shows on the Practice page only
        self._view_groups(pages["view"])
        return ribbon

    def _practice_groups(self, page: RibbonPage) -> None:
        """The Practice tab: the choices of a run, taken out of the side panel."""
        for key, caption in (
            ("part", _("Part")),
            ("music", _("Tempo")),
            ("input", _("Input")),
            ("score", _("On the score")),
        ):
            page.add_group(caption).add_widget(self._panel.detach(key))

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
                lambda _checked=False, a=action: self._staff_editor.command(f"bar {a}")
            )

    def _edit_groups(self, pages: dict[str, RibbonPage]) -> None:
        """The Write tab's clipboard and words; the Score tab's titles and transposing."""
        actions = self._menu_tool(
            "composition",
            _("Bar actions"),
            _("Insert, duplicate, delete, empty or move the chosen bar"),
            self._fill_bar_menu,
        )
        bar_tools = [self._palette.tool_buttons[tool_id] for tool_id in ("bar one", "bar all")]
        self._palette.bar_group.add_stack([*bar_tools, actions])
        clipboard = pages["write"].add_group(_("Clipboard"))
        clipboard.add_large(
            self._tool(
                "paste",
                _("Paste"),
                lambda: self._staff_editor.command("paste"),
                _("Paste after the selected note (Ctrl+V)"),
            )
        )
        clipboard.add_rows(
            [
                self._tool(
                    "cut",
                    _("Cut"),
                    lambda: self._staff_editor.command("cut"),
                    _("Cut the selected notes (Ctrl+X)"),
                ),
                self._tool(
                    "copy",
                    _("Copy"),
                    lambda: self._staff_editor.command("copy"),
                    _("Copy the selected notes (Ctrl+C)"),
                ),
                self._tool(
                    "copy",
                    _("Duplicate"),
                    lambda: self._staff_editor.command("duplicate"),
                    _("Repeat the selected notes after them (Ctrl+D)"),
                ),
            ]
        )
        words = pages["write"].add_group(_("Words"))
        words.add_stack(
            [
                self._tool(
                    "lyrics",
                    _("Lyrics"),
                    lambda: self._staff_editor.tool("lyrics"),
                    _("Click, then click a note and type the words (Ctrl+L: the selected note)"),
                ),
                self._tool(
                    "chord",
                    _("Chord"),
                    lambda: self._staff_editor.tool("chord"),
                    _("Click, then click a note and type a chord name like Am7"),
                ),
            ]
        )
        titles = pages["score"].add_group(_("Titles"))
        titles.add_large(
            self._tool(
                "write",
                _("Titles"),
                self.titles_dialog,
                _("Change the title, the subtitle and the composer (or double-click them)"),
            )
        )
        self._instrument_group(pages["instruments"])
        transpose = pages["instruments"].add_group(_("Transpose"))
        transpose.add_large(
            self._tool(
                "transpose",
                _("Transpose"),
                self.transpose_dialog,
                _("Transpose the selection or the whole score (Ctrl+Shift+T)"),
            )
        )

    def _menu_tool(
        self, glyph: str, text: str, tip: str, fill: Callable[[QMenu], None]
    ) -> QToolButton:
        """A ribbon button that opens a menu, filled afresh each time it opens."""
        menu = QMenu(self)
        menu.aboutToShow.connect(lambda: fill(menu))
        button = self._tool(glyph, text, lambda: None, tip)
        button.setMenu(menu)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        return button

    def _instrument_group(self, page: RibbonPage) -> None:
        """The Instruments tab: add, name, order and remove staves, check ranges, save a part."""
        group = page.add_group(_("Instruments"))
        group.add_large(
            self._menu_tool(
                "composition",
                _("Add instrument"),
                _("Add a staff for an instrument, beside the others"),
                self._fill_instrument_menu,
            )
        )
        group.add_rows(
            [
                self._tool(
                    "select",
                    _("Instruments…"),
                    self.instruments_dialog,
                    _(
                        "Name, order and remove the staves, check that each fits its "
                        "instrument, save one as a part"
                    ),
                ),
                self._menu_tool(
                    "export",
                    _("Extract part"),
                    _("Save one staff as a score of its own"),
                    self._fill_part_menu,
                ),
            ]
        )

    def _view_groups(self, page: RibbonPage) -> None:
        """The View tab: zoom, how the score is shown, the pages, the text beside it."""
        zoom = page.add_group(_("Zoom"))
        zoom.add_stack(
            [
                self._tool(
                    "zoom_out", _("Smaller"), lambda: self._zoom(1 / 1.15), _("Smaller (Ctrl+-)")
                ),
                self._tool("zoom_in", _("Larger"), lambda: self._zoom(1.15), _("Larger (Ctrl++)")),
            ]
        )
        shown = page.add_group(_("Show the score"))
        modes = QButtonGroup(self)
        modes.setExclusive(True)
        self._show_buttons: dict[str, QToolButton] = {}
        for key, text, tip in (
            ("pages", _("Pages"), _("On sheets of paper, one after another")),
            ("scroll", _("Scroll"), _("As one long scroll")),
            ("follow", _("Follow"), _("On one line that slides past a cursor that stays put")),
        ):
            button = self._tool(key, text, lambda _checked=False, k=key: self._show_as(k), tip)
            button.setCheckable(True)
            modes.addButton(button)
            self._show_buttons[key] = button
        shown.add_stack(list(self._show_buttons.values()))
        self._page_group = page.add_group(_("Pages"))
        back = self._tool(
            "back", "", lambda: self._view.turn_page(-1), _("The page before (Ctrl+Left)")
        )
        forward = self._tool(
            "forward", "", lambda: self._view.turn_page(1), _("The next page (Ctrl+Right)")
        )
        self._page_label = QLabel()
        self._page_label.setProperty("role", "caption")
        for widget in (back, self._page_label, forward):
            self._page_group.add_widget(widget)
        self._page_tools = [back, forward]
        text = page.add_group(_("Text"))
        self._text_group = text  # put away on the Practice page, where the text cannot show
        text.add_large(
            self._tool(
                "panel",
                _("Text"),
                lambda: self.show_text_panel(None),
                _("Show or hide the text of the score (Ctrl+T)"),
            )
        )

    def type_lyrics(self) -> None:
        """Open the box for words under the selected note, or arm it for the next clicked note."""
        self._staff_editor.command("lyrics")

    def type_chord(self) -> None:
        """Open the box for a chord name above the selected note, or arm it for the next click."""
        self._staff_editor.command("chord")

    def _on_armed_changed(self, armed: str | None) -> None:
        """Show the armed tool pressed in, and the state of the mouse tools (ADR 9 §3)."""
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

    def _sing(self, edit: TextEdit) -> None:
        """Make an edit of the lyrics as one Undo step, and read the score again."""
        self._editor.apply_edit(edit)
        self._reread_now()

    def _show_as(self, key: str) -> None:
        """Show the score on pages, as one scroll, or on one line that follows the music."""
        if key == "pages":
            self.set_page_mode(True)
        elif key == "follow":
            self.set_follow_mode(True)
        else:
            self.set_page_mode(False)
            self.set_follow_mode(False)

    def tool_button(self, glyph: str) -> QToolButton | None:
        """The toolbar button with this icon, for the adventure to point at."""
        return next((button for button, name in self._tool_buttons if name == glyph), None)

    def _tool(
        self, glyph: str, text: str, slot: Callable[[], object] | None, tip: str
    ) -> QToolButton:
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
                lambda: self._export_menu.popup(button.mapToGlobal(button.rect().bottomLeft()))
            )
        else:
            button.clicked.connect(slot)
        self._tool_buttons.append((button, glyph))
        return button

    def _follow_history(self, undo: QToolButton | QAction, redo: QToolButton | QAction) -> None:
        """Grey Undo and Redo out while the editor has nothing to undo or redo."""
        undo.setEnabled(self._editor.document().isUndoAvailable())
        redo.setEnabled(self._editor.document().isRedoAvailable())
        self._editor.undoAvailable.connect(undo.setEnabled)
        self._editor.redoAvailable.connect(redo.setEnabled)

    def _action(self, menu, text: str, slot, shortcut: str | QKeySequence | None = None) -> QAction:  # type: ignore[no-untyped-def]
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
            action.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
        action.triggered.connect(slot)
        menu.addAction(action)
        return action

    def _menu_bar(self) -> QMenuBar:
        """The bar the menus go in: in the window's own title bar on Windows, else Qt's.

        Once the title bar holds the menus, ``menuBar()`` must not be called: Qt would put a new,
        empty menu bar in its place.
        """
        if not title_bar.wanted():
            return self.menuBar()
        bar = QMenuBar()
        self.title_bar = title_bar.TitleBar(self, bar)
        self._frame = title_bar.WindowFrame(self, self.title_bar)
        self.setMenuWidget(self.title_bar)
        return bar

    def _menus(self) -> None:
        bar = self._menu_bar()
        files = bar.addMenu(_("&File"))
        self._action(files, _("&New"), self.new_file, QKeySequence.StandardKey.New)
        self._action(files, _("&Open…"), self.open_dialog, QKeySequence.StandardKey.Open)
        self._action(files, _("&Save"), self.save, QKeySequence.StandardKey.Save)
        self._action(files, _("Save &As…"), self.save_as, QKeySequence.StandardKey.SaveAs)
        files.addSeparator()
        self._action(files, _("&Import…"), self.import_dialog, "Ctrl+I")
        self._action(files, _("Add to &library…"), self.add_to_library_dialog, "Ctrl+Shift+I")
        self._action(files, _("&Record from keyboard or microphone…"), self.record_dialog)
        files.addMenu(self._export_menu)
        files.addSeparator()
        self._action(files, _("&Quit"), self.close, QKeySequence.StandardKey.Quit)
        edit = bar.addMenu(_("&Edit"))
        self._follow_history(
            self._action(edit, _("&Undo"), self._editor.undo, QKeySequence.StandardKey.Undo),
            self._action(edit, _("&Redo"), self._editor.redo, QKeySequence.StandardKey.Redo),
        )
        edit.addSeparator()
        for text, command in (
            (_("Select &all notes"), "select all"),
            (_("&Copy notes"), "copy"),
            (_("Cu&t notes"), "cut"),
            (_("&Paste notes"), "paste"),
            (_("D&uplicate notes"), "duplicate"),
        ):
            self._action(edit, text, lambda _c=False, c=command: self._staff_editor.command(c))
        self._action(edit, _("&Transpose…"), self.transpose_dialog, "Ctrl+Shift+T")
        self._action(edit, _("&Lyrics"), self.type_lyrics, "Ctrl+L")
        view = bar.addMenu(_("&View"))
        for index, page in ((WRITE, _("&Write")), (PRACTICE, _("&Practice")), (TUNER, _("&Tuner"))):
            self._action(
                view, page, lambda _c=False, i=index: self.show_page(i), f"Ctrl+{index + 1}"
            )
        self._action(view, _("&Metronome"), lambda: self.show_page(METRONOME), "Ctrl+4")
        self._action(view, _("&Library"), lambda: self.show_page(LIBRARY), "Ctrl+5")
        view.addSeparator()
        self._action(view, _("Show the &text"), lambda: self.show_text_panel(None), "Ctrl+T")
        # Text after a tab is what the menu shows for the shortcut: "Ctrl+Plus", not "Ctrl++".
        self._action(
            view,
            _("Zoom &in") + "\t" + _("Ctrl+Plus"),
            lambda: self._zoom(1.15),
            QKeySequence.StandardKey.ZoomIn,
        )
        self._action(
            view,
            _("Zoom &out") + "\t" + _("Ctrl+Minus"),
            lambda: self._zoom(1 / 1.15),
            QKeySequence.StandardKey.ZoomOut,
        )
        view.addSeparator()
        self._action(
            view, _("Show one &page at a time"), self._page_mode_toggle, "Ctrl+Shift+P"
        ).setCheckable(True)
        self._action(
            view, _("&Follow the cursor on one line"), self._follow_mode_toggle, "Ctrl+Shift+F"
        ).setCheckable(True)
        self._action(view, _("The page be&fore"), lambda: self._view.turn_page(-1), "Ctrl+Left")
        self._action(view, _("The &next page"), lambda: self._view.turn_page(1), "Ctrl+Right")
        self._theme_menu(view, _("Theme of the &program"), THEMES, settings.THEME, self.set_theme)
        self._theme_menu(
            view, _("Theme of the &score"), SCORE_THEMES, settings.SCORE_THEME, self.set_score_theme
        )
        playback = bar.addMenu(_("&Playback"))
        self._action(playback, _("&Play or pause"), self._player_toggle, "Ctrl+Space")
        self._action(playback, _("&Stop"), self._player_stop, "Ctrl+.")
        self._action(playback, _("&Restart practice"), self._restart_practice, "Ctrl+R")
        playback.addSeparator()
        self._action(
            playback, _("Mute or unmute the &speaker"), self._bar_sound_toggle, "Ctrl+Shift+K"
        )
        self._action(
            playback, _("Mute or unmute the &microphone"), self._mic_clicked, "Ctrl+Shift+M"
        )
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
        self._view.zoom_requested.connect(self._zoom)
        self._view.page_changed.connect(self._update_page_label)
        self._view.titles_requested.connect(self.titles_dialog)
        self._toolbar.collapsed_changed.connect(
            lambda collapsed: settings.put(settings.RIBBON_COLLAPSED, collapsed)
        )
        self._scroll.verticalScrollBar().valueChanged.connect(self._update_page_label)
        self._staff_editor.edited.connect(self._staff_edited)
        self._bar.problems_clicked.connect(self.next_problem)
        self._bar.play_pause.connect(self._player_toggle)
        self._staff_editor.state_changed.connect(self._show_tool_state)
        self._show_tool_state()  # a piece opens in Read: View pressed, nothing armed
        self._bar.stop.connect(self._player_stop)
        self._bar.tempo_changed.connect(lambda percent: self._player.set_rate(percent / 100))
        self._bar.metronome_toggled.connect(self._metronome.set_on)
        self._bar.metronome_page_requested.connect(lambda: self.show_page(METRONOME))
        self._bar.count_in_chosen.connect(self._choose_count_in)
        self._metronome.switched.connect(self._bar.show_metronome)
        self._metronome.count_in_changed.connect(self._set_count_in)
        self._bar.constant_speed_toggled.connect(self._set_constant_speed)
        self._bar.mic_clicked.connect(self._mic_clicked)
        self._bar.sound_toggled.connect(self._set_sound_muted)
        self._nav.page_chosen.connect(self.show_page)
        self._nav.donate_clicked.connect(self.donate)
        self._nav.options_clicked.connect(self.show_options)
        self._tuner.listen_toggled.connect(self._tuner_listen)
        self._tuner.reference_changed.connect(self._set_reference)
        self._tuner.tone_toggled.connect(self._tone_toggled)
        self._practice.problem.connect(lambda text: QMessageBox.information(self, APP_NAME, text))
        self._practice.running_changed.connect(self._practice_running)
        self._practice.recorded.connect(
            lambda: self.flash(_("The run was recorded: Recordings… on the Practice panel"))
        )
        self._panel.recordings.clicked.connect(self.show_recordings)
        self._library.opened.connect(self._open_from_library)
        self._library.message.connect(self._bar.flash)
        self._imports.opened.connect(self._open_imported)
        self._recording.opened.connect(self._open_recorded)
        self._recording.problem.connect(lambda text: QMessageBox.information(self, APP_NAME, text))
        self._imports.for_library.connect(self._library.add)
        self._library_page.add_requested.connect(self.add_to_library_dialog)
        self._instruments.insert_requested.connect(self._insert_staff)
        self._instruments.remove_requested.connect(self._remove_staff)
        self._instruments.rename_requested.connect(self._rename_staff)
        self._instruments.move_requested.connect(self._move_staff)
        self._instruments.extract_requested.connect(self._extract_part)
        self._instruments.assign_requested.connect(self._assign_instrument)
        self._instruments.event_clicked.connect(self._instrument_note_clicked)

    def _restore_options(self) -> None:
        count_in = settings.get(settings.COUNT_IN_BARS)
        constant = settings.get(settings.CONSTANT_SPEED)
        self._bar.show_constant_speed(constant)
        self._bar.show_metronome(False)  # the metronome is off at every start
        self._bar.show_count_in(count_in)
        self._metronome.show_count_in(count_in)
        self._player.set_count_in(count_in)
        self._view.set_constant_speed(constant)
        self._view.set_zoom(settings.get(settings.SCORE_ZOOM))
        names.refresh()
        self._apply_effect_palette()
        self._apply_cursor_style()
        self._apply_reading_aids()
        self._view.set_page_size(*self._paper_spaces())
        self._spacing_changed()
        if settings.get(settings.SCORE_PAGE_MODE):
            self._view.set_page_mode(True)
        if settings.get(settings.SCORE_FOLLOW):
            self._view.set_follow_mode(True)
        self._show_page_tools(self._view.page_mode)
        self._toolbar.set_collapsed(settings.get(settings.RIBBON_COLLAPSED))
        theme.apply_score_theme(settings.get(settings.SCORE_THEME))
        floor = self._left_min_width()
        self._left.setMinimumWidth(floor)
        settings.put(settings.TEXT_PANEL_WIDTH, floor)
        settings.put(settings.PRACTICE_PANEL_WIDTH, floor)
        text_visible = settings.get(settings.TEXT_PANEL)
        self._text_toggle.setChecked(text_visible)
        self.show_text_panel(text_visible)

        # A toggle already in that state sends no signal: tell the tab, or its arrow points
        # the wrong way until the first click.
        self._ribbon.set_text_shown(text_visible)
        sound_muted = settings.get(settings.SOUND_MUTED)
        if self._volume is not None:
            self._volume.muted = sound_muted
        self._bar.show_sound(sound_muted)
        if self._listener is not None:
            self._listener.set_muted(settings.get(settings.MIC_MUTED))
            self._listener.set_reference(self._tuner.reference)

    def apply_preferences(self) -> None:
        """Show what Options changed: the panel, the bar, the view, the mutes and the tuner."""
        self._panel.restore()
        self._panel.loop.restore()
        self._practice.refresh_display()
        self._tuner.show_reference(settings.get(settings.TUNER_REFERENCE))
        if settings.get(settings.SCORE_PAGE_MODE) != self._view.page_mode:
            self.set_page_mode(settings.get(settings.SCORE_PAGE_MODE))
        if settings.get(settings.SCORE_FOLLOW) != self._view.follow_mode:
            self.set_follow_mode(settings.get(settings.SCORE_FOLLOW))
        constant = settings.get(settings.CONSTANT_SPEED)
        self._set_constant_speed(constant)
        self._bar.show_constant_speed(constant)
        self._choose_count_in(settings.get(settings.COUNT_IN_BARS))
        self._set_sound_muted(settings.get(settings.SOUND_MUTED))
        if self._listener is not None:
            with contextlib.suppress(RuntimeError):  # a microphone that cannot open stays shut
                self._listener.set_muted(settings.get(settings.MIC_MUTED))
            self._show_mic()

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
        group = QActionGroup(self)
        for value, name in themes.items():
            action = QAction(_(name), self, checkable=True)
            action.setChecked(value == settings.get(key))
            action.triggered.connect(lambda _c=False, v=value: choose(v))
            group.addAction(action)
            menu.addAction(action)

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
        self._palette.refresh_icons()
        self.tutorial.card.restyle()  # its own stylesheet holds the old theme's colours
        for widget in (self._view, self._keyboard, self._tuner, self._metronome):
            widget.update()

    def set_score_theme(self, name: str) -> None:
        """Change the look of the score on its own, without the rest of the program."""
        settings.put(settings.SCORE_THEME, name)
        theme.apply_score_theme(name)
        self._view.update()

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
        if self._update_check is None or not settings.get(settings.UPDATE_CHECK) or self._checking:
            return
        self._checking = True
        run_in_background(self._update_check, self._show_update_notice)

    def _show_update_notice(self, version: object) -> None:
        self._checking = False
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
        """The page shown: WRITE, PRACTICE, TUNER, METRONOME or LIBRARY."""
        return self._page

    def show_page(self, index: int) -> None:
        """Show a page; leaving one closes what it opened, such as the microphone."""
        if self._page == TUNER and index != TUNER:
            self._stop_tuner()
        if self._page == PRACTICE and index != PRACTICE:
            self._practice.deactivate()
        self._page = index
        self._nav.select(index)
        self._stack.setCurrentIndex(_STACK_OF_PAGE[index])
        practicing = index == PRACTICE
        self._text_group.setVisible(not practicing)
        self._piano_fold.setVisible(practicing)
        if practicing:
            self.show_piano(True)  # opening the Practice page always finds the piano out
        self._sync_left()
        if practicing:
            for tab in EDIT_TABS:
                self._toolbar.set_tab_shown(tab, False)
            self._toolbar.set_tab_shown(PRACTICE_TAB, True)
            self._toolbar.tabs.setCurrentIndex(PRACTICE_TAB)
        elif not self._toolbar.tabs.isTabVisible(0):
            self._toolbar.set_tab_shown(PRACTICE_TAB, False)
            for tab in EDIT_TABS:
                self._toolbar.set_tab_shown(tab, True)
            self._toolbar.tabs.setCurrentIndex(0)
        if practicing:
            self._practice.activate()

    def _left_open(self) -> bool:
        """Whether the left pane is open: the practice panel there, or the text of the score."""
        if self._page == PRACTICE:
            return self._panel_open
        return self._text_toggle.isChecked()

    def _sync_left(self) -> None:
        """Show the text or the practice panel in the left pane, at the width it was left at."""
        practicing = self._page == PRACTICE
        self._text_panel.setVisible(not practicing and self._text_toggle.isChecked())
        self._panel_holder.setVisible(practicing and self._panel_open)
        self._left.setVisible(self._left_open())
        self._set_tab_words()
        self._ribbon.set_text_shown(self._left_open())
        sizes = self._splitter.sizes()
        if not self._left_open() or len(sizes) < 2:
            return

        floor = self._left_min_width()
        self._left.setMinimumWidth(floor)
        key = settings.PRACTICE_PANEL_WIDTH if practicing else settings.TEXT_PANEL_WIDTH
        width = max(int(settings.get(key)), floor)
        if abs(sizes[0] - width) > 2:
            self._splitter.setSizes([width, max(sum(sizes) - width, 200)])

    def _set_tab_words(self) -> None:
        """Tell the folding tab what it folds now: the text of the score, or the practice panel."""
        if self._page == PRACTICE:
            self._ribbon.set_words(
                _("Hide the practice panel"),
                _("Show the practice panel"),
                _("Hide the practice panel, or drag to resize it"),
            )
        else:
            self._ribbon.set_words(
                _("Hide the text"),
                _("Show the text"),
                _("Hide the text of the score (Ctrl+T), or drag to resize it"),
                _("Show the text of the score (Ctrl+T)"),
            )

    def toggle_piano(self) -> None:
        """The tab over the piano was clicked: send the piano down, or bring it back."""
        self.show_piano(self._keyboard.isHidden())

    def show_piano(self, shown: bool) -> None:
        """Show the piano on the Practice page or fold it down behind its strip, at one size."""
        settings.put(settings.PRACTICE_PIANO, shown)
        self._keyboard.setVisible(shown)
        self._piano_tab.set_text_shown(shown)

    def _sync_piano(self) -> None:
        """Lay the piano out as it was left: shown, or folded down behind its strip."""
        self.show_piano(bool(settings.get(settings.PRACTICE_PIANO)))

    def toggle_left_panel(self) -> None:
        """The folding tab was clicked: fold or open the practice panel, or the text."""
        if self._page != PRACTICE:
            self.show_text_panel(None)
            return
        self._panel_open = not self._panel_open
        settings.put(settings.PRACTICE_PANEL, self._panel_open)
        self._sync_left()

    def show_text_panel(self, visible: bool | None = None) -> None:
        """Slide the text of the score away to the left, or bring it back; None switches."""
        if visible is None:
            visible = not self._text_toggle.isChecked()
        if self._text_toggle.isChecked() != visible:
            self._text_toggle.setChecked(visible)  # comes back here through its signal
            return
        settings.put(settings.TEXT_PANEL, visible)
        sizes = self._splitter.sizes()
        if not visible and self._page != PRACTICE and sizes and sizes[0] >= self._left_min_width():
            settings.put(settings.TEXT_PANEL_WIDTH, sizes[0])  # to come back at this width
        self._sync_left()

    def _sash_dragged(self, width: int) -> None:
        """The sash came to rest: keep the width, and fold the pane it dragged to the edge."""
        self._left_resized(width)

    def _splitter_moved(self, _position: int, _index: int) -> None:
        """Dragging the handle to the left edge folds the pane, as the tab does."""
        self._left_resized(self._splitter.sizes()[0])

    def _left_resized(self, width: int) -> None:
        """Remember the left pane's width, or fold it when it was dragged shut."""
        floor = self._left_min_width()
        if self._page == PRACTICE:
            if width == 0 and self._panel_open:
                self.toggle_left_panel()
            elif width >= floor:
                settings.put(settings.PRACTICE_PANEL_WIDTH, width)
        elif width == 0 and self._text_toggle.isChecked():
            self._text_toggle.setChecked(False)
        elif width >= floor:
            settings.put(settings.TEXT_PANEL_WIDTH, width)

    # Reading the text ---------------------------------------------------------------------------

    def _reread_now(self) -> None:
        self._reread.stop()
        self._document = self._session.set_text(self._editor.toPlainText())
        self._player.load(self._document.score)
        timeline = self._player.timeline
        assert timeline is not None
        self._view.set_score(self._document.score, timeline.written_seconds)
        self._practice.set_score(self._document.score)
        self._loop.set_score(self._document.score)
        self._instruments.set_score(self._document.score)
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
        cursor = self._editor.textCursor()
        cursor.setPosition(cursor.selectionStart())
        block = cursor.block()
        if self._problem_dialog is None:
            self._problem_dialog = ProblemDialog(self.next_problem, self)
        self._problem_dialog.explain(
            problems.index(found) + 1,
            len(problems),
            block.blockNumber() + 1,
            problem_text(found),
            block.text(),
        )

    def flash(self, text: str) -> None:
        """Show a short message in the bottom bar."""
        self._bar.flash(text)

    def _update_title(self) -> None:
        mark = "*" if self._session.dirty else ""
        self.setWindowTitle(f"{mark}{self._session.name} – {APP_NAME}")
        # Pictures a score names are looked for beside it, as LilyPond looks for them.
        path = self._session.path
        folders = [path.parent] if path is not None else []
        if self._picture_folder is not None:
            folders.append(self._picture_folder)  # a library piece opened as a copy
        score_painter.image_folders[:] = folders

    # Text and score together ----------------------------------------------------------------------

    def _staff_edited(self) -> None:
        self.staff_edit_count += 1
        self._update_title()

    def _seek_unless_playing(self, position: Fraction) -> None:
        """Stopped or paused, a click moves where Play starts; playing, it does not jump."""
        if not self._player.playing:
            self._player.seek(position)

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
        self._view.select([event_id])
        if self.score_state is ScoreState.READ:
            # Read: a click sets where Play starts. Edit: the cursor never moves (ADR 9 §1).
            self._seek_unless_playing(event.onset)

    def _follow_text_cursor(self) -> None:
        event = self._document.event_at(self._editor.offset(self._editor.textCursor().position()))
        self._view.select([event.id] if event else [])

    # Playback ---------------------------------------------------------------------------------

    def _player_toggle(self) -> None:
        """Play or pause; on the Practice page, Play starts a practice run."""
        if self._reread.isActive():
            self._reread_now()
        if self._page == PRACTICE and not self._practice.running:
            self._practice.start()
            return
        self._player.toggle()

    def _player_stop(self) -> None:
        """Stop everything: the score, a practice run and the metronome."""
        if self._practice.running:
            self._practice.stop()
        self._player.stop()
        self._metronome.stop()

    def _restart_practice(self) -> None:
        """Begin the practice run again from the start, on the Practice page."""
        if self._page == PRACTICE:
            self._practice.restart()

    def _note_names_changed(self) -> None:
        """Show the notes in the naming system Options chose: the tuner, the keys, the lists."""
        self._tuner.refresh_names()
        self._keyboard.update()  # the C of each octave, now Do under Solfège
        self._view.update()

    def _apply_effect_palette(self) -> None:
        """Colour the particles of the practice effects as Options says."""
        name = str(settings.get(settings.PRACTICE_EFFECT_PALETTE))
        if name == "custom":
            colours = [settings.effect_colour(key) for key in settings.EFFECT_COLOUR_DEFAULTS]
        else:
            colours = list(burst_effects.PALETTES.get(name, ()))  # rainbow has none
        burst_effects.use_palette(colours)

    def _apply_reading_aids(self) -> None:
        """Colour the notes as Options says: sharps and flats, and notes by their names."""
        self._view.set_reading_aids(
            settings.get(settings.NOTES_COLOUR_ACCIDENTALS),
            settings.get(settings.NOTES_COLOUR_NAMES),
        )

    def _apply_cursor_style(self) -> None:
        """Show the cursor as Options says, in playback and in practice alike."""
        self._view.set_cursor_style(
            settings.get(settings.PRACTICE_CURSOR_STYLE),
            settings.get(settings.PRACTICE_CURSOR_EMOJI),
            settings.get(settings.PRACTICE_CURSOR_SIZE),
        )

    def _practice_running(self, running: bool) -> None:
        """A practice run started or ended: no editing during it, and its end stops the clicks."""
        self._staff_editor.locked = running
        if running:
            self._run_began = True
        elif self._run_began:
            self._run_began = False
            self._metronome.stop()  # the run's clicks end with it; a page change alone is no stop

    @property
    def metronome_on(self) -> bool:
        """Whether the one metronome is switched on."""
        return self._metronome.on

    def _set_count_in(self, bars: int) -> None:
        self._player.set_count_in(bars)
        settings.put(settings.COUNT_IN_BARS, bars)
        self._bar.show_count_in(bars)

    def _choose_count_in(self, bars: int) -> None:
        """The count-in chosen from the bar: the page shows it too."""
        self._metronome.show_count_in(bars)
        self._set_count_in(bars)

    def _set_constant_speed(self, enabled: bool) -> None:
        self._view.set_constant_speed(enabled)
        settings.put(settings.CONSTANT_SPEED, enabled)

    def _page_mode_toggle(self) -> None:
        """Show the score one page at a time, or as one long scroll again."""
        self.set_page_mode(not self._view.page_mode)

    def _follow_mode_toggle(self) -> None:
        """Hold the cursor still on one line and move the bars, or scroll as usual."""
        self.set_follow_mode(not self._view.follow_mode)

    def set_page_mode(self, enabled: bool) -> None:
        """Switch page mode on or off, keep the two modes apart, and remember the choice."""
        if enabled:
            self.set_follow_mode(False)
        self._view.set_page_mode(enabled)
        self._show_page_tools(enabled)
        settings.put(settings.SCORE_PAGE_MODE, enabled)

    def set_follow_mode(self, enabled: bool) -> None:
        """Switch follow mode on or off, keep the two modes apart, and remember the choice."""
        if enabled:
            self.set_page_mode(False)
        self._view.set_follow_mode(enabled)
        self._show_page_tools(self._view.page_mode)
        settings.put(settings.SCORE_FOLLOW, enabled)

    def _show_page_tools(self, shown: bool) -> None:
        """The page arrows and their counter belong to page mode alone; mark the mode shown."""
        self._page_group.setVisible(shown)
        mode = "pages" if shown else "follow" if self._view.follow_mode else "scroll"
        self._show_buttons[mode].setChecked(True)
        self._update_page_label()

    def _update_page_label(self) -> None:
        if self._view.page_mode and self._view.page_count > 0:
            # Room for three digits on each side, so the neighbours never shift as pages turn.
            widest = _("Page {page} of {count}").format(page=888, count=888)
            width = self._page_label.fontMetrics().horizontalAdvance(widest)
            self._page_label.setMinimumWidth(width)
            self._page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._page_label.setText(
                _("Page {page} of {count}").format(
                    page=self._view.page + 1, count=self._view.page_count
                )
            )

    def _tick(self) -> None:
        self._player.tick()
        self._listen()
        self._practice.tick()
        self._metronome.follow(self._player.playing)
        if self._page == METRONOME:
            self._metronome.refresh()
        self._follow_playback()
        self._show_mic()
        self._bar.show_sounding(
            self._player.playing or self._player.pulse_running or self._tone_sounding
        )
        self._update_page_label()

    def _piece_title(self) -> str:
        """The open piece's title, or its file's name."""
        return dict(self._document.score.header).get("title") or self._session.name

    def recordings_window(self) -> ReplayWindow:
        """The window of recorded practice runs."""
        return ReplayWindow(
            self._takes, self._music_font, self._track, self._mp3, self._video, self
        )

    def show_recordings(self) -> None:
        """Watch, hear and export the recorded runs."""
        self._practice.stop()
        self._player.stop()
        window = self.recordings_window()
        window.exec()
        window.deleteLater()

    def apply_picture_delay(self) -> None:
        """Hold the cursor and every pendulum back by the chosen delay, or the sound card's own."""
        ms = settings.get(settings.PICTURE_DELAY_MS)
        self._player.set_picture_delay(self._output_latency() if ms < 0 else ms / 1000)

    def _follow_playback(self) -> None:
        # What is seen waits for what is heard: the sound card plays the clock's time late.
        position = self._player.shown_written_position()
        self._view.set_cursor(position)
        playing = self._player.state is TransportState.PLAYING
        if playing:
            rect = self._view.cursor_rect()
            if rect is not None and not self._view.follow_held(rect):
                self._view.reveal(rect)  # not while the person looks elsewhere (G21)
        bar = self._document.score.bar_at(position)
        seconds = max(self._player.shown_position(), 0.0)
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

    # The microphone and the sound ---------------------------------------------------------------

    def _listen(self) -> None:
        """Analyse what the microphone heard: for the tuner, and for practice."""
        if self._listener is None or not self._listener.listening:
            return
        frames, heard = self._listener.tick()
        if self._page == TUNER and frames:
            self._tuner.show_frame(frames[-1])
        self._practice.heard(heard, bool(frames) and frames[-1].frequency is None)
        self._recording.heard(heard)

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
        self._metronome.stop()  # the tuner listens to a quiet room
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
        self._tuner.stop_tone()

    def _tone_toggled(self, on: bool) -> None:
        self._tone_sounding = on
        if on:
            self._metronome.stop()  # the reference tone is heard alone
        if on and self.sound_muted:
            self._bar.flash(_("The sound is muted: click the speaker below to hear the tone."))

    def _set_reference(self, hertz: float) -> None:
        if self._listener is not None:
            self._listener.set_reference(hertz)

    # Files ----------------------------------------------------------------------------------------

    def _folder(self) -> str:
        return settings.get(settings.LAST_FOLDER) or str(default_scores_dir())

    def _confirm_discard(self) -> bool:
        """Ask to save unsaved changes. Returns whether it is safe to go on."""
        if self._reread.isActive():
            self._reread_now()  # typing not yet read counts as a change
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
        self._practice.stop()  # a run of the last piece ends; the reread clears its marks
        self._editor.setPlainText(text)
        self._reread_now()
        self.show_page(WRITE)

    def new_file(self) -> None:
        """Start an empty score."""
        if self._confirm_discard():
            self._picture_folder = None
            self._session.new(BLANK_SCORE)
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

    def _selected_onsets(self) -> list[Fraction]:
        """Where the notes selected on the staff are written, for the Loop button."""
        chosen = set(self._staff_editor.chosen)
        return [event.onset for event in self._document.score.events() if event.id in chosen]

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
        if isinstance(path, str) and path and self._confirm_discard():
            self.open_path(Path(path))

    def open_path(self, path: Path) -> None:
        """Open a score file, or say why it cannot be opened."""
        try:
            self._session.open(path)
            self._picture_folder = None
        except (OSError, UnicodeDecodeError) as error:
            QMessageBox.warning(
                self,
                APP_NAME,
                _("Could not open {name}: {error}").format(name=path.name, error=error),
            )
            return
        settings.put(settings.LAST_FOLDER, str(path.parent))
        settings.put(settings.LAST_PIECE, f"file:{path}")
        self._show_text(self._session.text)

    def reopen_last_piece(self) -> bool:
        """Open the piece that was open when the program last closed, if the option asks.

        Called by the application at start-up. A piece that has gone leaves the opening score.

        Returns:
            Whether the last piece was opened.
        """
        kind, _colon, rest = str(settings.get(settings.LAST_PIECE)).partition(":")
        if not settings.get(settings.OPEN_LAST_PIECE) or not rest:
            return False
        if kind == "file" and Path(rest).is_file():
            self.open_path(Path(rest))
            return True
        folder, _newline, name = rest.partition("\n")
        scores = sorted(Path(folder).glob("*.ly")) if kind == "library" else []
        if not scores:
            return False
        try:
            text = scores[0].read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return False
        self._open_from_library(text, name, folder)
        return True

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
            settings.put(settings.LAST_PIECE, f"file:{path}")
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
        if kind == "mp3" and not (self._mp3 and self._mp3.available()):
            QMessageBox.information(self, APP_NAME, _(MP3_MISSING))
            return
        if self._reread.isActive():
            self._reread_now()
        if not confirm_losses(self, self._document.score, kind):
            return
        stem = Path(self._session.name).stem if self._session.path else "score"
        suggestion = str(Path(self._folder()) / (stem + suffix))
        name, _filter = QFileDialog.getSaveFileName(self, _(title), suggestion, pattern)
        if not name:
            return
        path = Path(name) if Path(name).suffix else Path(name).with_suffix(suffix)
        if kind in AUDIO_EXPORTS:
            self._export_audio(kind, path)
            return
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

    def _export_suggestion(self, suffix: str) -> str:
        """Where an export of this kind is first offered: beside the score, or the last folder."""
        stem = Path(self._session.name).stem if self._session.path else "score"
        return str(Path(self._folder()) / (stem + suffix))

    def _export_audio(self, kind: str, path: Path) -> None:
        """Render the performance on a worker thread and write it to ``path`` when ready."""
        if self._rendering:
            self._bar.flash(_("Still rendering the last export: please wait."))
            return
        self._rendering = True
        score, encoder, source = self._document.score, self._mp3, self._editor.toPlainText()
        self._bar.flash(_("Rendering {name}: this can take a few seconds…").format(name=path.name))

        def done(result: object) -> None:
            self._rendering = False
            if isinstance(result, Exception):
                QMessageBox.warning(
                    self,
                    APP_NAME,
                    _("Could not write {name}: {error}").format(name=path.name, error=result),
                )
                return
            settings.put(settings.LAST_FOLDER, str(path.parent))
            self._bar.flash(_("Saved {name}").format(name=path.name))

        def write() -> None:
            render_audio(kind, score, path, encoder)
            carry(path, source)

        run_in_background(write, done)

    def write_export(self, kind: str, path: Path) -> None:
        """Write one export to a path, without asking anything.

        Raises:
            OSError: If the file cannot be written.
        """
        score = self._document.score
        if kind in AUDIO_EXPORTS:
            render_audio(kind, score, path, self._mp3)
        elif kind == "jpg":
            export_jpg(path, score, self._music_font)
        elif kind == "pdf":
            export_pdf(
                path,
                score,
                self._music_font,
                paper=self._export_paper(),
                margin_mm=settings.get(settings.SCORE_MARGIN),
                line_space=settings.get(settings.SCORE_LINE_SPACE),
                staff_space=settings.get(settings.SCORE_STAFF_SPACE),
                title_gaps=_title_gaps(),
            )
        elif kind == "png":
            export_png(path, score, self._music_font)
        elif kind == "svg":
            export_svg(path, score, self._music_font)
        elif kind == "midi":
            with path.open("wb") as target:
                write_midi(self._player.notes, target, score=score)
        elif kind == "musicxml":
            path.write_text(write_musicxml(score), encoding="utf-8", newline="")
        else:
            path.write_text(self._editor.toPlainText(), encoding="utf-8", newline="")
            return
        carry(path, self._editor.toPlainText())

    # Import -------------------------------------------------------------------------------------

    def import_dialog(self) -> None:
        """Choose a file of music to bring in as a new score."""
        if self._confirm_discard():
            self._imports.ask(self._folder())

    def import_path(self, path: Path) -> None:
        """Import a file as a new score: scans in the background, everything else at once."""
        self._imports.read(path)

    def add_to_library_dialog(self) -> None:
        """Choose a file of music to add to the library; the open score is never touched."""
        self._imports.ask(self._folder(), to_library=True)

    def add_to_library_path(self, path: Path) -> None:
        """Import a file and, once read, offer to add it to the library."""
        self._imports.read(path, to_library=True)

    def _open_imported(self, text: str, name: str) -> None:
        self._open_text(text, _("Imported {name}: save it to keep it").format(name=name))

    def record_dialog(self) -> None:
        """Open the window for playing a piece in and getting it written as a new score."""
        if self._confirm_discard():
            self._recording.show()

    def _open_recorded(self, text: str, note: str) -> None:
        """Make the played take the score, and say what the recorder asked us to say."""
        self._open_text(text, note)

    def _open_text(self, text: str, note: str) -> None:
        """Make ``text`` the whole score, in a fresh session, and say so on the bar."""
        self._picture_folder = None
        self._session.new("")
        self._session.set_text(text)
        self._show_text(text)
        self._bar.flash(note)

    # Composition ----------------------------------------------------------------------------

    def _insert_staff(self, name: str) -> None:
        """Add a staff for an instrument to the score's text, beside the staves it has."""
        instrument = by_name(name)
        score = self._document.score
        text = staff_text(
            instrument.name, instrument.clef, score, instrument.transposition, instrument.grand
        )
        self.show_page(WRITE)
        self._editor.apply_edit(insert_staff(self._editor.toPlainText(), text))
        self._reread_now()
        self._bar.flash(_("Added a staff for {name}").format(name=_(instrument.name)))

    def _remove_staff(self, staff_number: int) -> None:
        """Take a staff out of the score's text, keeping the last one."""
        edit = remove_staff(
            self._editor.toPlainText(), staff_number, len(self._document.score.staves)
        )
        if edit is None:
            self._bar.flash(_("The score keeps its last staff."))
            return
        self.show_page(WRITE)
        self._editor.apply_edit(edit)
        self._reread_now()
        self._bar.flash(_("Took the staff out."))

    def _rename_staff(self, staff_number: int, name: str) -> None:
        """Name a staff of the score, written over its first line."""
        edit = rename_staff(
            self._editor.toPlainText(), staff_number, len(self._document.score.staves), name
        )
        if edit is None:
            self._bar.flash(_("That staff could not be found in the text."))
            return
        self._editor.apply_edit(edit)
        self._reread_now()
        self._bar.flash(_("Named the staff {name}.").format(name=name))

    def _assign_instrument(self, staff_number: int, name: str) -> None:
        """Make a staff of the score played by an instrument: its name and transposition."""
        instrument = by_name(name)
        edit = assign_instrument(
            self._editor.toPlainText(),
            staff_number,
            len(self._document.score.staves),
            instrument.name,
            instrument.transposition,
        )
        if edit is None:
            self._bar.flash(_("That staff could not be found in the text."))
            return
        self._editor.apply_edit(edit)
        self._reread_now()
        self._bar.flash(_("The staff now plays the {name}.").format(name=_(instrument.name)))

    def _move_staff(self, staff_number: int, step: int) -> None:
        """Move a staff one place up or down in the score's text."""
        edit = move_staff(
            self._editor.toPlainText(), staff_number, step, len(self._document.score.staves)
        )
        if edit is None:
            self._bar.flash(_("That staff cannot move: it is written in several places."))
            return
        self._editor.apply_edit(edit)
        self._reread_now()
        self._instruments.follow_staff(staff_number + step)
        self._bar.flash(_("Moved the staff."))

    def _extract_part(self, staff_number: int) -> None:
        """Save one staff as a score of its own: the score's text with the other staves cut out.

        When the text's staves cannot be matched with the score's, the part is written afresh
        from the score instead, which keeps the notes but not every mark.
        """
        score = self._document.score
        try:
            part = extract_part(score, staff_number)
        except ValueError:
            return
        source = self._editor.toPlainText()
        cut = part_text(source, staff_number, len(score.staves))
        staff = part.staves[0]
        stem = staff.instrument or staff.name or part.title or "part"
        suggestion = str(Path(self._folder()) / (slugify(stem) + ".ly"))
        name, _filter = QFileDialog.getSaveFileName(
            self, _("Extract this part"), suggestion, SCORE_FILTER
        )
        if not name:
            return
        path = Path(name) if Path(name).suffix else Path(name).with_suffix(".ly")
        try:
            path.write_text(cut or write_score(part), encoding="utf-8", newline="")
        except OSError as error:
            QMessageBox.warning(
                self,
                APP_NAME,
                _("Could not write {name}: {error}").format(name=path.name, error=error),
            )
            return
        self._bar.flash(_("Saved {name}").format(name=path.name))

    def _instrument_note_clicked(self, event_id: int) -> None:
        """An out-of-range note was chosen in the Instruments window: select it on the score."""
        if self.page not in (WRITE, PRACTICE):
            self.show_page(WRITE)
        self._note_clicked(event_id)

    def instruments_dialog(self) -> None:
        """Show the Instruments window beside the score: add, check ranges, extract parts."""
        self._instruments.set_score(self._document.score)
        self._instruments.show()
        self._instruments.raise_()
        self._instruments.activateWindow()

    def _fill_instrument_menu(self, menu: QMenu) -> None:
        menu.clear()
        for instrument in INSTRUMENTS:
            action = menu.addAction(instrument.name)
            action.triggered.connect(lambda _c=False, n=instrument.name: self._insert_staff(n))

    def _fill_part_menu(self, menu: QMenu) -> None:
        menu.clear()
        staves = self._document.score.staves
        for staff in staves:
            action = menu.addAction(staff_label(staff) + "…")
            action.triggered.connect(lambda _c=False, n=staff.number: self._extract_part(n))
        if not staves:
            menu.addAction(_("This score has no staff yet")).setEnabled(False)

    # Dialogs and closing ------------------------------------------------------------------------

    def _open_url(self, url: str) -> None:
        QDesktopServices.openUrl(QUrl(url))

    def donate(self) -> None:
        """Open the Ko-fi page in the browser."""
        self._open_url(SPONSOR_URL)

    def titles_dialog(self) -> None:
        """Ask for the title, the subtitle and the composer, and write them as one Undo step."""
        score = self._document.score
        dialog = TitlesDialog({name: score.header_field(name) for name in TITLE_FIELDS}, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        edit = set_titles(self._editor.toPlainText(), dialog.values())
        if edit is not None:
            self._editor.apply_edit(edit)
            self._reread_now()

    def transpose_dialog(self) -> None:
        """Ask how to transpose, then transpose the selected notes or the whole score."""
        score = self._document.score
        current = score.staves[0].key_at(Fraction(0)) if score.staves else Key(0)
        dialog = TransposeDialog(current, bool(self._staff_editor.chosen), self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._staff_editor.transpose(dialog.interval(), dialog.whole_score())

    def _page_size_changed(self, _value: int) -> None:
        """A paper was chosen in the options: give its size to the view at once."""
        self._view.set_page_size(*self._paper_spaces())

    def _spacing_changed(self, _value: object = None) -> None:
        """The page margin or the room between lines or staves was chosen: lay out again."""
        self._view.set_layout_spacing(
            settings.get(settings.SCORE_MARGIN),
            settings.get(settings.SCORE_LINE_SPACE),
            settings.get(settings.SCORE_STAFF_SPACE),
            _title_gaps(),
        )

    def _paper_spaces(self) -> tuple[float, float]:
        """The chosen paper's size in staff spaces; zeros when the pages fit the window."""
        paper = papers.chosen_paper(
            settings.get(settings.SCORE_PAPER),
            settings.get(settings.SCORE_PAPER_LANDSCAPE),
            settings.get(settings.SCORE_PAPER_WIDTH),
            settings.get(settings.SCORE_PAPER_HEIGHT),
        )
        if paper is None or paper is papers.FIT:
            return 0.0, 0.0
        return paper.staff_spaces()

    def _export_paper(self) -> papers.Paper | None:
        """The paper a PDF export prints on: the chosen sheet, or None for A4."""
        return papers.chosen_paper(
            settings.get(settings.SCORE_PAPER),
            settings.get(settings.SCORE_PAPER_LANDSCAPE),
            settings.get(settings.SCORE_PAPER_WIDTH),
            settings.get(settings.SCORE_PAPER_HEIGHT),
            fallback="A4",
        )

    def _zoom(self, factor: float) -> None:
        self._fitting = False
        self._view.set_zoom(self._view.zoom * factor)
        settings.put(settings.SCORE_ZOOM, self._view.zoom)

    def show_options(self) -> None:
        """Open the options."""
        found = self._lilypond.engraver
        dialog = OptionsDialog(
            self,
            found if isinstance(found, LilyPondAdapter) else None,
            self._editor,
            device_latency=self._output_latency(),
        )
        dialog.picture_delay_changed.connect(self.apply_picture_delay)
        dialog.theme_changed.connect(self.set_theme)
        dialog.score_theme_changed.connect(self.set_score_theme)
        dialog.font_size_changed.connect(self._editor.set_font_size)
        dialog.paper.currentIndexChanged.connect(self._page_size_changed)
        dialog.paper_width.valueChanged.connect(self._page_size_changed)
        dialog.paper_height.valueChanged.connect(self._page_size_changed)
        dialog.landscape.toggled.connect(self._page_size_changed)
        dialog.spacing_changed.connect(self._spacing_changed)
        dialog.cursor_changed.connect(self._apply_cursor_style)
        dialog.note_colours_changed.connect(self._apply_reading_aids)
        dialog.note_names_changed.connect(self._note_names_changed)
        dialog.effects_changed.connect(self._practice.refresh_display)
        dialog.effects_changed.connect(self._apply_effect_palette)
        dialog.library_requested.connect(self._library.choose_location)
        dialog.exec()
        self.apply_preferences()
        self._lilypond.refresh()
        self._tuner.refresh_sounds()  # a soundfont added, switched or removed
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
            _("Write, hear and practice music.")
            + "\n"
            + _("Free and public domain (Unlicense). Your music stays on this computer.")
        )
        donate = box.addButton(_("Donate on Ko-fi"), QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        if box.clickedButton() is donate:
            self.donate()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 - Qt's name
        """On first showing, give the native window back its frame's behaviour (Windows)."""
        super().showEvent(event)
        if self._frame is not None:
            self._frame.restyle()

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
        """Offer to save, then stop playback and close every device."""
        if not self._confirm_discard():
            event.ignore()
            return
        self._ticker.stop()
        self._practice.deactivate()
        if self._listener is not None:
            self._listener.stop()
        self._player.stop()
        self._metronome.stop()
        wait_for_background()  # never leave a library file half written
        settings.put(settings.WINDOW_PLACE, bytes(self.saveGeometry().toBase64()).decode("ascii"))
        event.accept()
