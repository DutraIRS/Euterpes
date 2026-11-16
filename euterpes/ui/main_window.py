"""The main window: the LilyPond text beside the score, playback controls below.

Typing pauses 300 ms and the text is parsed again; diagnostics appear in the status
bar. Ctrl+O opens a .ly file, Ctrl+S saves it. The window drives the transport
through callbacks supplied by the application (the composition root).
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QScrollArea,
    QSplitter,
    QStatusBar,
)

try:  # the sibling agent's reader; a fallback keeps the window alive without it
    from euterpes.core.lilypond.document import parse_document
except ImportError:  # pragma: no cover - depends on sibling progress
    parse_document = None  # type: ignore[assignment]

from euterpes.core.model import Score
from euterpes.ui.demo import DEMO_LY, demo_score
from euterpes.ui.metronome_dialog import MetronomeDialog
from euterpes.ui.score_view import ScoreView
from euterpes.ui.transport_bar import TransportBar

logger = logging.getLogger(__name__)

REPARSE_DELAY_MS = 300
"""How long after the last keystroke the text is parsed again."""


class MainWindow(QMainWindow):
    """The one window of the program: editor, score view and transport bar."""

    def __init__(
        self,
        transport_actions: Callable[[], object] | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Euterpes")
        self._path: str | None = None
        self._transport = transport_actions() if transport_actions else None
        self._editor = QPlainTextEdit()
        self._score_view = ScoreView()
        self._transport_bar = TransportBar()
        self._reparse_timer = QTimer(self)
        self._cursor_timer = QTimer(self)
        self._metronome_dialog: MetronomeDialog | None = None
        self._build()
        self._connect()
        self._load_text(DEMO_LY)

    # --- construction ----------------------------------------------------------

    def _build(self) -> None:
        """Build the layout: editor left, score right, transport bar below."""
        self._editor.setPlaceholderText("LilyPond text")
        scroll = QScrollArea()
        scroll.setWidget(self._score_view)
        scroll.setWidgetResizable(True)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._editor)
        splitter.addWidget(scroll)
        splitter.setSizes([360, 640])
        dock = QDockWidget("Diagnostics", self)
        dock.setWidget(QStatusBar())
        dock.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetClosable)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, dock)
        self.setStatusBar(dock.widget())
        self.setCentralWidget(splitter)
        self.addToolBarBreak = None  # keep attribute list obvious: no toolbar yet
        dock.hide()
        bottom = QDockWidget("Transport", self)
        bottom.setWidget(self._transport_bar)
        bottom.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, bottom)
        self._editor.setFocus()
        self.resize(1100, 700)

    def _connect(self) -> None:
        """Wire typing, reparse timer, transport bar and the keyboard shortcuts."""
        self._editor.textChanged.connect(self._typing)
        self._reparse_timer.setSingleShot(True)
        self._reparse_timer.setInterval(REPARSE_DELAY_MS)
        self._reparse_timer.timeout.connect(self.reparse)
        self._cursor_timer.setInterval(16)
        self._cursor_timer.timeout.connect(self._follow_cursor)
        bar = self._transport_bar
        actions = self._transport
        if actions is not None:
            bar.play_requested.connect(actions.play)
            bar.pause_requested.connect(actions.pause)
            bar.stop_requested.connect(actions.stop)
            bar.tempo_scale_changed.connect(actions.set_tempo_scale)
            bar.metronome_toggled.connect(actions.set_metronome)
            bar.constant_speed_toggled.connect(self._score_view.set_constant_speed)
            bar.play_requested.connect(lambda: self.set_playing(True))
            bar.pause_requested.connect(lambda: self.set_playing(False))
            bar.stop_requested.connect(lambda: self.set_playing(False))
        self._add_file_actions()

    def _add_file_actions(self) -> None:
        """Ctrl+O opens a .ly file, Ctrl+S saves it."""
        open_action = QAction("Open…", self)
        open_action.setShortcut(QKeySequence("Ctrl+O"))
        open_action.triggered.connect(self.open_file)
        save_action = QAction("Save", self)
        save_action.setShortcut(QKeySequence("Ctrl+S"))
        save_action.triggered.connect(self.save_file)
        self.menuBar().addMenu("File").addActions([open_action, save_action])
        self.addAction(open_action)
        self.addAction(save_action)

    # --- text and parsing ------------------------------------------------------

    def _typing(self) -> None:
        """Restart the reparse delay on every keystroke."""
        self._reparse_timer.start()

    def _load_text(self, text: str) -> None:
        """Put text in the editor without triggering a reparse loop."""
        self._editor.setPlainText(text)
        self.reparse()

    def reparse(self) -> None:
        """Parse the editor's text and show the score or the diagnostics."""
        text = self._editor.toPlainText()
        score, diagnostics = self._parse(text)
        self._score_view.set_score(score)
        self._sync_transport_score(score)
        self.statusBar().showMessage(diagnostics or self._score_title(score))

    def _parse(self, text: str) -> tuple[Score | None, str]:
        """Parse ``text``; the demo score stands in while no reader exists."""
        if parse_document is None:
            return demo_score(), "Reader not built yet — showing the built-in demo score."
        try:
            document = parse_document(text)
        except Exception:
            logger.exception("the LilyPond reader failed")
            return None, "The reader failed on this text."
        diagnostics = "; ".join(item for item in document.diagnostics[:4])
        score = document.score if document.score and document.score.staves else None
        return score, diagnostics

    def _score_title(self, score: Score | None) -> str:
        """What the status bar says when all is well."""
        if score is None or not score.bars:
            return "Empty score."
        return score.title or f"{len(score.bars)} bars"

    def _sync_transport_score(self, score: Score | None) -> None:
        """Hand a new score to the transport and the score view's timing."""
        if self._transport is not None and hasattr(self._transport, "set_score"):
            self._transport.set_score(score)

    # --- playback following ----------------------------------------------------

    def _follow_cursor(self) -> None:
        """Move the score cursor to where the transport is now."""
        if self._transport is None:
            return
        self._score_view.move_cursor(
            self._transport.performance_time(), self._transport.cursor_written()
        )

    def set_playing(self, playing: bool) -> None:
        """Start or stop the timers that follow playback."""
        self._score_view.set_playing(playing)
        if playing:
            self._cursor_timer.start()
        else:
            self._cursor_timer.stop()
            self._follow_cursor()
        state = self._transport.state_name() if self._transport else "STOPPED"
        self._transport_bar.set_state(state)

    # --- files -----------------------------------------------------------------

    def open_file(self) -> None:
        """Ask for a .ly file and load it into the editor."""
        path, _selected = QFileDialog.getOpenFileName(
            self, "Open a score", "", "LilyPond files (*.ly);;All files (*)"
        )
        if path:
            try:
                with open(path, encoding="utf-8") as handle:
                    self._load_text(handle.read())
            except OSError:
                QMessageBox.warning(self, "Open", f"Could not read {path}.")
                return
            self._path = path
            self.setWindowTitle(f"Euterpes — {path}")

    def save_file(self) -> None:
        """Save the editor's text, asking for a path the first time."""
        path = self._path
        if path is None:
            chosen, _selected = QFileDialog.getSaveFileName(
                self, "Save the score", "", "LilyPond files (*.ly)"
            )
            if not chosen:
                return
            path = chosen
        try:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(self._editor.toPlainText())
        except OSError:
            QMessageBox.warning(self, "Save", f"Could not write {path}.")
            return
        self._path = path
        self.setWindowTitle(f"Euterpes — {path}")
