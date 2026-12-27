"""What the main window is made of, and the one place that constructs it.

The window takes what comes from outside the program's interface (devices, engines, what is
kept between runs) as :class:`Outside`, and its widgets and services as :class:`Parts`, which
:func:`build_parts` makes. Another builder can hand it other parts.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Protocol

from PySide6.QtWidgets import QMainWindow, QScrollArea, QStackedWidget

from euterpes.adapters.updates import Update
from euterpes.core.lilypond import Document
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.ports import (
    Engraver,
    HandwritingReader,
    MidiInput,
    Mp3Encoder,
    PdfPages,
    Synth,
    VideoEncoder,
)
from euterpes.dsp.tone import ReferenceTone
from euterpes.dsp.volume import MasterVolume
from euterpes.paths import default_takes_dir
from euterpes.services.importing import Importer
from euterpes.services.listening import Listener
from euterpes.services.player import Player
from euterpes.services.practice import Practice
from euterpes.services.progress import Progress
from euterpes.services.recorder import Recorder
from euterpes.services.session import Session
from euterpes.services.takes import TakeRecorder, TakeStore
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.imports import Imports
from euterpes.ui.instruments_dialog import InstrumentsDialog
from euterpes.ui.keyboard import PianoKeyboard
from euterpes.ui.library_controller import LibraryController
from euterpes.ui.library_page import LibraryPage
from euterpes.ui.loop_controller import LoopController
from euterpes.ui.lyric_entry import ChordEntry, LyricEntry
from euterpes.ui.metronome_page import MetronomePage
from euterpes.ui.nav_rail import NavRail
from euterpes.ui.palette import Palette
from euterpes.ui.practice_controller import PracticeController, PracticeExtras
from euterpes.ui.practice_panel import PracticePanel
from euterpes.ui.recording_controller import RecordingController
from euterpes.ui.replay import TrackPlayer
from euterpes.ui.score_view import ScoreView
from euterpes.ui.staff_editor import EditorHost, StaffEditor
from euterpes.ui.transport_bar import TransportBar
from euterpes.ui.tuner import TunerPage


@dataclass(frozen=True, slots=True, kw_only=True)
class Outside:
    """What the window uses from outside the interface, each optional.

    Attributes:
        update_check: Gives the newer release, or None; no checks without it.
        listener: The microphone.
        midi: The MIDI keyboards.
        volume: The master volume of the sound card's stream.
        importer: Reads other programs' files, scans and recordings.
        tone: The tuner's reference tone.
        mp3: Writes MP3 files.
        progress: What is remembered of practice.
        engraver: LilyPond, for engraved exports.
        output_latency: Gives how late the sound card plays, in seconds.
        pdf_pages: Draws the pages of a PDF, for the library.
        handwriting: Reads freehand writing, to turn it into text.
        takes_dir: Where recorded practice runs are kept; the usual place when None.
        track: Plays the rendered sound of a recorded run.
        video: Writes videos of recorded runs.
        woodblock: The rhythm game's own synthesiser, mixed into the sound card's stream.
    """

    update_check: Callable[[], Update | None] | None = None
    listener: Listener | None = None
    midi: MidiInput | None = None
    volume: MasterVolume | None = None
    importer: Importer | None = None
    tone: ReferenceTone | None = None
    mp3: Mp3Encoder | None = None
    progress: Progress | None = None
    engraver: Engraver | None = None
    output_latency: Callable[[], float] | None = None
    pdf_pages: PdfPages | None = None
    handwriting: HandwritingReader | None = None
    takes_dir: Path | None = None
    track: TrackPlayer | None = None
    video: VideoEncoder | None = None
    woodblock: Synth | None = None


class Flash(Protocol):
    """Shows a short message for some thousandths of a second."""

    def __call__(self, text: str, milliseconds: int = 5000) -> None:
        """Show ``text``."""


@dataclass(frozen=True, slots=True)
class Host:
    """What the parts ask of the window that holds the score.

    Attributes:
        session: The open score and its file.
        document: Gives the score's text as it was last read.
        reread: Reads the text again, after an edit.
        flash: Shows a short message.
        read: Reads the text again without showing it, between the edits of one step.
    """

    session: Session
    document: Callable[[], Document]
    reread: Callable[[], None]
    flash: Flash
    read: Callable[[], None]


@dataclass(frozen=True, slots=True)
class Parts:
    """The widgets and services of the window."""

    editor: LilyPondEditor
    view: ScoreView
    scroll: QScrollArea
    bar: TransportBar
    nav: NavRail
    stack: QStackedWidget
    panel: PracticePanel
    keyboard: PianoKeyboard
    palette: Palette
    staff_editor: StaffEditor
    lyrics: LyricEntry
    chords: ChordEntry
    tuner: TunerPage
    metronome: MetronomePage
    library_page: LibraryPage
    library: LibraryController
    imports: Imports
    recording: RecordingController
    instruments: InstrumentsDialog
    practice: PracticeController
    loop: LoopController
    takes: TakeStore


Builder = Callable[[QMainWindow, Player, str, Outside, Host], Parts]
"""Makes a window's parts: given the window, the player, the music font, what is outside and
the host."""


def build_parts(
    window: QMainWindow, player: Player, music_font: str, outside: Outside, host: Host
) -> Parts:
    """Construct the widgets and services of a window and join those that work together."""
    takes = TakeStore(outside.takes_dir or default_takes_dir())
    editor = LilyPondEditor()
    view = ScoreView(music_font)
    scroll = QScrollArea()
    bar = TransportBar()
    nav = NavRail()
    stack = QStackedWidget()
    panel = PracticePanel()
    keyboard = PianoKeyboard()
    palette = Palette(music_font)
    staff_editor = StaffEditor(
        view,
        palette,
        editor,
        EditorHost(host.document, host.reread, host.flash, player.sound, host.read),
    )

    def sing(edit: TextEdit, deed: str) -> None:
        """Make an edit of the words as one Undo step, and read the text again.

        The score is laid out once the typing pauses (the text's own short wait), not after
        every word: on a long score that took most of a second, and the keys piled up.
        """
        editor.apply_edit(edit, deed)
        host.read()

    lyrics = LyricEntry(view, host.document, sing, host.flash, host.reread)
    staff_editor.lyrics_requested.connect(lyrics.start)
    chords = ChordEntry(view, host.document, sing, host.flash, host.reread)
    staff_editor.chord_requested.connect(chords.start)
    view.chord_double_clicked.connect(staff_editor.edit_chord)
    tuner = TunerPage(outside.tone)
    metronome = MetronomePage(player)
    library_page = LibraryPage(outside.pdf_pages)
    library = LibraryController(window, library_page, music_font)
    imports = Imports(window, outside.importer or Importer(), bar.imports)
    recording = RecordingController(
        window, player, Recorder(player), outside.midi, outside.listener
    )
    instruments = InstrumentsDialog(window)

    def piece() -> tuple[str, str]:
        """The open piece's title, or its file's name, and its text."""
        title = dict(host.document().score.header).get("title") or host.session.name
        return title, editor.toPlainText()

    def selected_onsets() -> list[Fraction]:
        """Where the notes selected on the staff are written, for the Loop button."""
        chosen = set(staff_editor.chosen)
        return [event.onset for event in host.document().score.events() if event.id in chosen]

    practice = Practice(player)
    extras = PracticeExtras(
        outside.midi,
        outside.listener,
        outside.progress,
        TakeRecorder(player, practice, takes, outside.listener),
        piece,
        outside.woodblock,
    )
    controller = PracticeController(practice, player, panel, keyboard, view, extras)
    # One MIDI port is open at a time: practice lends it to the Record window.
    recording.midi_taken.connect(controller.lend_midi)
    recording.midi_freed.connect(controller.take_back_midi)
    loop = LoopController(panel.loop, player, view, bar, selected_onsets)
    return Parts(
        editor=editor,
        view=view,
        scroll=scroll,
        bar=bar,
        nav=nav,
        stack=stack,
        panel=panel,
        keyboard=keyboard,
        palette=palette,
        staff_editor=staff_editor,
        lyrics=lyrics,
        chords=chords,
        tuner=tuner,
        metronome=metronome,
        library_page=library_page,
        library=library,
        imports=imports,
        recording=recording,
        instruments=instruments,
        practice=controller,
        loop=loop,
        takes=takes,
    )
