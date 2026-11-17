"""The main window: the LilyPond text beside the score, playback controls below.

Typing pauses for a moment and the text is read again; the score, the playback and the problems
list follow. Clicking a note selects its text, and moving the text cursor highlights its note.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QScrollArea,
    QSplitter,
    QWidget,
)

from euterpes import APP_NAME, __version__, settings
from euterpes.core.lilypond import Document
from euterpes.core.midifile import write_midi
from euterpes.core.transport import TransportState
from euterpes.i18n import _
from euterpes.paths import default_scores_dir, resource_path
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.metronome_dialog import MetronomeDialog
from euterpes.ui.score_view import ScoreView
from euterpes.ui.transport_bar import TransportBar

REREAD_DELAY_MS = 300
"""How long after the last keystroke the text is read again."""

TICK_MS = 16
"""How often playback is fed and the cursor moved: about sixty times a second."""

SCORE_FILTER = "LilyPond (*.ly *.ily);;All files (*)"


def welcome_text() -> str:
    """The score shown the first time: a minuet to play with."""
    return resource_path("scores", "welcome.ly").read_text(encoding="utf-8")


class MainWindow(QMainWindow):
    """The one window of the program."""

    def __init__(self, session: Session, player: Player, music_font: str) -> None:
        super().__init__()
        self._session = session
        self._player = player
        self._document: Document = session.document
        self._editor = LilyPondEditor()
        self._view = ScoreView(music_font)
        self._scroll = QScrollArea()
        self._bar = TransportBar()
        self._problems = QListWidget()
        self._reread = QTimer(self)
        self._ticker = QTimer(self)
        self._metronome: MetronomeDialog | None = None
        self._build()
        self._menus()
        self._connect()
        self._restore_options()
        self._editor.setPlainText(session.text)
        self._reread_now()
        self._ticker.start(TICK_MS)

    # Building ---------------------------------------------------------------------------------

    def _build(self) -> None:
        self._scroll.setWidget(self._view)
        self._scroll.setWidgetResizable(True)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._editor)
        splitter.addWidget(self._scroll)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 5)
        splitter.setSizes([380, 900])
        central = QWidget()
        from PySide6.QtWidgets import QVBoxLayout

        column = QVBoxLayout(central)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(splitter, 1)
        column.addWidget(self._bar)
        self.setCentralWidget(central)
        dock = QDockWidget(_("Problems"), self)
        dock.setObjectName("problems")
        dock.setWidget(self._problems)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, dock)
        self._problems_dock = dock
        self.resize(1320, 820)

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
        self._action(files, _("Export &MIDI…"), self.export_midi)
        files.addSeparator()
        self._action(files, _("&Quit"), self.close, QKeySequence.StandardKey.Quit)
        playback = bar.addMenu(_("&Playback"))
        self._action(playback, _("&Play or pause"), self._player_toggle, "Ctrl+Space")
        self._action(playback, _("&Stop"), self._player_stop, "Ctrl+.")
        view = bar.addMenu(_("&View"))
        self._action(view, _("Zoom &in"), lambda: self._zoom(1.15), QKeySequence.StandardKey.ZoomIn)
        self._action(
            view, _("Zoom &out"), lambda: self._zoom(1 / 1.15), QKeySequence.StandardKey.ZoomOut
        )
        tools = bar.addMenu(_("&Tools"))
        self._action(tools, _("&Metronome…"), self.show_metronome, "Ctrl+M")
        about = bar.addMenu(_("&Help"))
        self._action(about, _("&About {name}").format(name=APP_NAME), self.show_about)

    def _connect(self) -> None:
        self._reread.setSingleShot(True)
        self._reread.setInterval(REREAD_DELAY_MS)
        self._reread.timeout.connect(self._reread_now)
        self._editor.textChanged.connect(self._reread.start)
        self._editor.cursorPositionChanged.connect(self._follow_text_cursor)
        self._ticker.timeout.connect(self._tick)
        self._view.note_clicked.connect(self._note_clicked)
        self._problems.itemActivated.connect(self._problem_chosen)
        self._bar.play_pause.connect(self._player_toggle)
        self._bar.stop.connect(self._player_stop)
        self._bar.tempo_changed.connect(lambda percent: self._player.set_rate(percent / 100))
        self._bar.metronome_toggled.connect(self._set_metronome)
        self._bar.count_in_changed.connect(self._set_count_in)
        self._bar.constant_speed_toggled.connect(self._set_constant_speed)

    def _restore_options(self) -> None:
        metronome = settings.get(settings.METRONOME_ON)
        count_in = settings.get(settings.COUNT_IN_BARS)
        constant = settings.get(settings.CONSTANT_SPEED)
        self._bar.set_options(metronome, count_in, constant)
        self._player.set_metronome(metronome)
        self._player.set_count_in(count_in)
        self._view.set_constant_speed(constant)
        self._view.set_zoom(settings.get(settings.SCORE_ZOOM))

    # Reading the text ---------------------------------------------------------------------------

    def _reread_now(self) -> None:
        self._reread.stop()
        self._document = self._session.set_text(self._editor.toPlainText())
        self._player.load(self._document.score)
        timeline = self._player.timeline
        assert timeline is not None
        self._view.set_score(self._document.score, timeline.written_seconds)
        self._editor.mark(self._document.diagnostics)
        self._show_problems()
        self._update_title()

    def _show_problems(self) -> None:
        self._problems.clear()
        for diagnostic in self._document.diagnostics:
            line, column = self._document.line_column(diagnostic.span.start)
            text = f"{diagnostic.severity.value}  {line}:{column + 1}  {diagnostic.text()}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, (diagnostic.span.start, diagnostic.span.end))
            self._problems.addItem(item)
        self._problems_dock.setWindowTitle(
            _("Problems ({count})").format(count=self._problems.count())
        )

    def _problem_chosen(self, item: QListWidgetItem) -> None:
        start, end = item.data(Qt.ItemDataRole.UserRole)
        self._editor.select_span(start, end)
        self._editor.setFocus()

    def _update_title(self) -> None:
        mark = "*" if self._session.dirty else ""
        self.setWindowTitle(f"{mark}{self._session.name} – {APP_NAME}")

    # Text and score together ----------------------------------------------------------------------

    def _note_clicked(self, event_id: int) -> None:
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

    # Files ----------------------------------------------------------------------------------------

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

    def new_file(self) -> None:
        """Start an empty score."""
        if self._confirm_discard():
            self._player.stop()
            self._session.new('\\version "2.26.0"\n\n\\relative c\' {\n  c4 d e f | g1\n}\n')
            self._editor.setPlainText(self._session.text)
            self._reread_now()

    def open_dialog(self) -> None:
        """Choose a score file and open it."""
        if not self._confirm_discard():
            return
        folder = settings.get(settings.LAST_FOLDER) or str(default_scores_dir())
        name, _filter = QFileDialog.getOpenFileName(self, _("Open a score"), folder, SCORE_FILTER)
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
        self._player.stop()
        self._editor.setPlainText(self._session.text)
        self._reread_now()

    def save(self) -> bool:
        """Save to the score's file, asking for a name the first time. Returns whether it saved."""
        if self._session.path is None:
            return self.save_as()
        return self._write(self._session.path)

    def save_as(self) -> bool:
        """Save under a new name. Returns whether it saved."""
        folder = settings.get(settings.LAST_FOLDER) or str(default_scores_dir())
        name, _filter = QFileDialog.getSaveFileName(self, _("Save the score"), folder, SCORE_FILTER)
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
        self._update_title()
        return True

    def export_midi(self) -> None:
        """Write the playback as a MIDI file."""
        folder = settings.get(settings.LAST_FOLDER) or str(default_scores_dir())
        suggestion = str(Path(folder) / Path(self._session.name).with_suffix(".mid").name)
        name, _filter = QFileDialog.getSaveFileName(
            self, _("Export MIDI"), suggestion, "MIDI (*.mid)"
        )
        if not name:
            return
        try:
            with Path(name).open("wb") as target:
                write_midi(self._player.notes, target)
        except OSError as error:
            QMessageBox.warning(
                self, APP_NAME, _("Could not write {name}: {error}").format(name=name, error=error)
            )

    # Dialogs and closing ------------------------------------------------------------------------

    def show_metronome(self) -> None:
        """Open the stand-alone metronome."""
        if self._metronome is None:
            self._metronome = MetronomeDialog(self._player, self)
        self._metronome.show()
        self._metronome.raise_()

    def show_about(self) -> None:
        """Say what the program is."""
        QMessageBox.about(
            self,
            _("About {name}").format(name=APP_NAME),
            _(
                "{name} {version}\nWrite, hear and practise music.\nPublic domain (Unlicense)."
            ).format(name=APP_NAME, version=__version__),
        )

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt's name
        """Offer to save, then stop playback."""
        if not self._confirm_discard():
            event.ignore()
            return
        self._ticker.stop()
        self._player.stop()
        self._player.stop_pulse()
        event.accept()
