"""The exercises of the Practice page: the rhythm game, sight-reading and dictation, each a tab.

Each is a page of the score area, shown under the ribbon while its tab is chosen, and its
choices and buttons stand in the tab's groups. A page shows one line saying what to do next, the
music, and how it went, nothing more. Each plays its own short score on a companion of the
practice player (same clock, same sound), so the open piece is left alone.

The rhythm game and sight-reading are played along (:class:`PlayAlongPage`): after a bar of
clicks the practice service judges each note as it is played, and the notes on the staff turn
the colours of their verdicts. The rhythm game takes any pitch, so only the timing counts;
sight-reading wants the written pitch too. Dictation plays a melody and gives a staff of its own
to write the answer on, with the writing tools of the Write page, and marks it six ways.

What is made and how it is marked is in :mod:`euterpes.core.exercises`; this is only the face.
Each exercise remembers its choices between runs of the program.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Protocol

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtGui import QHideEvent, QKeyEvent, QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.core.exercises import (
    LEVELS,
    POINTS_OF,
    Marking,
    Melody,
    Meter,
    mark,
    melody,
    rhythm,
)
from euterpes.core.exercises.dictation import RANGES, SIGHT_TEMPOS
from euterpes.core.exercises.rhythm import TEMPOS, Value, level_of
from euterpes.core.lilypond import Document, parse
from euterpes.core.model import Clef, Score
from euterpes.core.practice import Verdict
from euterpes.core.selection import ScoreState
from euterpes.core.symbols import Symbol
from euterpes.core.timing import Timeline
from euterpes.core.transport import TransportState
from euterpes.i18n import N_, _
from euterpes.services.player import Player
from euterpes.services.practice import Practice, PracticeMode, PracticeOptions
from euterpes.services.staff_names import CLEF_NAMES
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.palette import Palette
from euterpes.ui.practice_panel import counts_text
from euterpes.ui.score_view import ScoreView
from euterpes.ui.staff_editor import EditorHost, StaffEditor
from euterpes.ui.transpose_dialog import key_name

TICK_MS = 16
"""How often an exercise moves its music on, in milliseconds."""

IDLE_TICK_MS = 250
"""How often a game shown looks again while nothing plays: it wakes at once when it plays."""

TAP_PITCH = 71
"""The note a tap on the computer's keys or the Tap button plays: B4, the rhythm's own."""

TAP_VELOCITY = 100

RHYTHM_LEVELS = {
    1: N_("Level 1: quarter notes and half notes"),
    2: N_("Level 2: rests, dotted half notes and whole notes"),
    3: N_("Level 3: eighth notes"),
    4: N_("Level 4: dotted notes, eighth rests and 6/8"),
    5: N_("Level 5: sixteenth notes, syncopation and 5/4"),
    6: N_("Level 6: ties over the bar line, 9/8 and 12/8"),
}

MELODY_LEVELS = {
    1: N_("Level 1: steps, in C, G and F major"),
    2: N_("Level 2: thirds and rests, in D and B-flat major too"),
    3: N_("Level 3: leaps to a fifth and eighth notes"),
    4: N_("Level 4: dotted notes, 6/8 and three sharps or flats"),
    5: N_("Level 5: minor keys, ties, articulation and dynamics"),
    6: N_("Level 6: wide leaps, sixteenth notes and four sharps or flats"),
}
"""The levels of the melodies sight-reading and dictation make."""

DIMENSION_NAMES = {
    "intervals": (
        N_("Intervals"),
        N_("The steps from each note to the next, wherever the melody starts"),
    ),
    "pitch": (N_("Pitch"), N_("The notes themselves, in the right octave")),
    "rhythm": (N_("Rhythm"), N_("Where each note begins and how long it lasts")),
    "articulation": (N_("Articulation"), N_("Staccato, accents and the other marks")),
    "dynamics": (N_("Dynamics"), N_("The dynamic on each note: the same word at the same moment")),
    "rests": (N_("Rests and ties"), N_("The rests, where and how long, and the ties")),
}

ANSWER_TOOLS = {
    "Note": ("value 0", "value 1", "value 2", "value 3", "value 4", "dot"),
    "Rests": ("rest", "rest 1", "rest 2", "rest 3"),
    "Accidentals": ("sharp", "flat", "natural"),
    "Articulations": ("legato", "mark staccato", "mark accent", "mark tenuto"),
    "Dynamics": (
        "dynamic pp",
        "dynamic p",
        "dynamic mp",
        "dynamic mf",
        "dynamic f",
        "dynamic ff",
    ),
}
"""The writing tools the answer staff offers, by the caption of their palette group."""

TIE = Symbol("mark tie", "‿", N_("Tie to the next note"))
"""The answer staff's own tool: the main palette has none, as a tie is written in the text."""

Section = tuple[str, "QWidget | Sequence[QWidget]"]
"""A group of a tab: its caption, and one widget or the buttons to set in rows."""


class Piece(Protocol):
    """A rhythm or a melody: what a play-along page plays and shows."""

    meter: Meter
    tempo: int
    bars: tuple[tuple[Value, ...], ...]

    def text(self) -> str:
        """The piece as a LilyPond score."""
        ...


def _label(text: str, role: str) -> QLabel:
    label = QLabel(text)
    label.setProperty("role", role)
    label.setWordWrap(True)
    return label


def _row(*widgets: QWidget) -> QWidget:
    """Widgets side by side, as the content of a ribbon group."""
    box = QWidget()
    row = QHBoxLayout(box)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(6)
    for widget in widgets:
        row.addWidget(widget)
    return box


def _column(*widgets: QWidget) -> QWidget:
    """Widgets one above the other, as the content of a ribbon group."""
    box = QWidget()
    column = QVBoxLayout(box)
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(4)
    for widget in widgets:
        column.addWidget(widget)
    return box


def _level_section(level: QComboBox, bars: QSpinBox, clef: QComboBox | None = None) -> Section:
    """The Level group every game shares: the level, and under it the bars and the clef.

    The row is packed to the start, so no gap opens between a caption and its box.
    """
    label = QLabel(_("Bars"))
    label.setBuddy(bars)
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(6)
    row.addWidget(label)
    row.addWidget(bars)
    if clef is not None:
        row.addSpacing(6)
        row.addWidget(clef, 1)
    else:
        row.addStretch(1)
    under = QWidget()
    under.setLayout(row)
    return (_("Level"), _column(level, under))


def _level_box(names: dict[int, str], key: str) -> QComboBox:
    box = QComboBox()
    for level in LEVELS:
        box.addItem(_(names[level]), level)
    box.setAccessibleName(_("Level"))
    box.setCurrentIndex(level_of(int(settings.get(key) or LEVELS[0])) - LEVELS[0])
    return box


def _clef_box(key: str) -> QComboBox:
    """The clefs a melody can be written in, named as the practice panel names a staff's clef."""
    box = QComboBox()
    for name in RANGES:
        box.addItem(_(CLEF_NAMES[Clef(name)]), name)
    box.setAccessibleName(_("Clef"))
    box.setCurrentIndex(max(box.findData(settings.get(key)), 0))
    return box


def _bars_box(key: str) -> QSpinBox:
    box = QSpinBox()
    box.setRange(1, 8)
    box.setValue(int(settings.get(key) or 4))
    box.setAccessibleName(_("Bars"))
    box.setToolTip(_("Bars"))
    return box


def _button(text: str, tip: str = "", tone: str = "") -> QPushButton:
    button = QPushButton(text)
    button.setToolTip(tip)
    if tone:
        button.setProperty("tone", tone)
    return button


class ExerciseStage(QScrollArea):
    """A score of an exercise."""

    def __init__(self, music_font: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)  # music reads from the left
        self.view = ScoreView(music_font)
        self.view.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setWidget(self.view)
        self.setWidgetResizable(True)
        self.setMinimumHeight(140)

    def show_score(self, score: Score) -> None:
        """Show a score with no marks and no cursor."""
        self.view.set_score(score, Timeline(score).written_seconds)
        self.view.set_marks({})
        self.view.set_cursor(None)


class ExercisePage(QWidget):
    """What every exercise shares: what to do next, the music, how it went, and a timer.

    The page sits in the score area while its ribbon tab is chosen; its choices and buttons go
    into the tab's groups through :meth:`ribbon_sections`. Hidden, it stops its music.
    """

    def __init__(self, player: Player, music_font: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.player = player
        self.stage = ExerciseStage(music_font)
        self.step = _label("", "subtitle")
        """The one line that says what to do next."""
        self.hero = QLabel("–")
        self.hero.setProperty("role", "hero")
        self.detail = QLabel()
        self.detail.setTextFormat(Qt.TextFormat.RichText)
        self.detail.setWordWrap(True)
        self._timer = QTimer(self)
        self._timer.setInterval(IDLE_TICK_MS)
        self._timer.timeout.connect(self._ticked)

    def _arrange(self, *rows: QWidget) -> None:
        """Lay the page out: what to do, the rows given (the music first), how it went."""
        column = QVBoxLayout(self)
        column.setContentsMargins(16, 10, 16, 12)
        column.setSpacing(8)
        column.addWidget(self.step)
        for row in rows:
            column.addWidget(row, 1 if isinstance(row, QScrollArea) else 0)
        result = QHBoxLayout()
        result.setSpacing(16)
        result.addWidget(self.hero)
        result.addWidget(self.detail, 1)
        column.addLayout(result)
        self.clear_result()
        zoom = float(settings.get(settings.EXERCISE_ZOOM))
        for stage in self.stages():
            stage.view.set_zoom(zoom)
            stage.view.zoom_requested.connect(self.zoom_by)

    def stages(self) -> list[ExerciseStage]:
        """The staves the page shows, zoomed together."""
        return [self.stage]

    def zoom_by(self, factor: float) -> None:
        """Make the page's staves larger or smaller together, and keep the size for every game."""
        for stage in self.stages():
            stage.view.set_zoom(stage.view.zoom * factor)
        settings.put(settings.EXERCISE_ZOOM, self.stage.view.zoom)

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 - Qt's name
        """Take the size another game was zoomed to, then move the music on while it shows."""
        zoom = float(settings.get(settings.EXERCISE_ZOOM))
        for stage in self.stages():
            if stage.view.zoom != zoom:
                stage.view.set_zoom(zoom)
        self._timer.start()
        super().showEvent(event)

    def say(self, text: str) -> None:
        """Tell what to do next."""
        self.step.setText(text)

    def show_result(self, headline: str, detail: str) -> None:
        """Show how it went: a headline and a line of detail, which may be rich text."""
        self.hero.setText(headline)
        self.detail.setText(detail)
        self.hero.show()
        self.detail.show()

    def clear_result(self) -> None:
        """Put away how the last attempt went."""
        self.hero.setText("–")
        self.detail.setText("")
        self.hero.hide()
        self.detail.hide()

    def ribbon_sections(self) -> list[Section]:
        """The tab's groups: each caption and what it holds."""
        raise NotImplementedError

    def hideEvent(self, event: QHideEvent) -> None:  # noqa: N802 - Qt's name
        """Stop the music when the page goes, whatever hid it."""
        self._timer.stop()
        self.deactivate()
        super().hideEvent(event)

    def deactivate(self) -> None:
        """End what the page was doing, as another tab or page takes its place."""
        self.player.stop()

    def busy(self) -> bool:
        """Whether something goes on that the page must follow closely: music playing."""
        return self.player.state is not TransportState.STOPPED

    def wake(self) -> None:
        """Something begins: follow it at full pace from now, not at the idle one."""
        self._timer.setInterval(TICK_MS)

    def _ticked(self) -> None:
        """A tick of the timer: the page's, then the pace for the next, slow while idle."""
        self.tick()
        self._timer.setInterval(TICK_MS if self.busy() else IDLE_TICK_MS)

    def tick(self) -> None:
        """Move the music on, and the cursor with it."""
        self.player.tick()
        playing = self.player.state is not TransportState.STOPPED
        self.stage.view.set_cursor(self.player.written_position() if playing else None)


class PlayAlongPage(ExercisePage):
    """Bars to play in time after a bar of clicks, each note judged as it is played.

    Notes come in through :meth:`note`, from any thread: a MIDI keyboard, the microphone or the
    on-screen piano through the practice controller. Space starts a run and Escape stops it.
    """

    ANY_PITCH = False
    """Whether any pitch counts, so only the timing is judged."""

    def __init__(
        self,
        player: Player,
        music_font: str,
        keys: tuple[str, str, str],
        parent: QWidget | None = None,
        seed: int | None = None,
    ) -> None:
        super().__init__(player, music_font, parent)
        self._keys = keys
        level_key, bars_key, tempo_key = keys
        self.practice = Practice(player)
        self.piece: Piece | None = None
        self._random = random.Random(seed)
        self._running = False
        self.input_choices: Callable[[PracticeOptions], PracticeOptions] = lambda options: replace(
            options, lengths=True
        )
        """A run's options with the input's choices: any octave, and whether lengths are judged
        (only where the input tells when a note is let go). Keys by default."""
        self.run_begun: Callable[[], None] = lambda: None
        """Called as a run begins: the window gives the on-screen piano the keys."""
        self.level = _level_box(self._level_names(), level_key)
        self.bars = _bars_box(bars_key)
        self.tempo = QSpinBox()
        self.tempo.setRange(30, 200)
        self.tempo.setValue(int(settings.get(tempo_key) or self._tempo_of(self.chosen_level)))
        self.tempo.setAccessibleName(_("Tempo"))
        self.tempo.setToolTip(_("Beats a minute"))
        self.beat = QCheckBox(_("Click the beat"))
        self.beat.setChecked(True)
        self.listen_button = _button(_("Listen"), _("Hear it, after a bar of count-in"))
        self.new_button = _button(self._new_text())
        self.start_button = _button(_("Start"), _("Start, or stop, a run (Space)"), "go")
        for button in (self.listen_button, self.new_button, self.start_button):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # Space starts, the keys play
        self._arrange(self.stage)
        self._connect()
        self.new_piece()

    # What each exercise makes ----------------------------------------------------------------

    def _level_names(self) -> dict[int, str]:
        raise NotImplementedError

    def _tempo_of(self, level: int) -> int:
        raise NotImplementedError

    def _new_text(self) -> str:
        raise NotImplementedError

    def _make(self, level: int, bars: int, seed: int) -> Piece:
        raise NotImplementedError

    @property
    def chosen_level(self) -> int:
        """The level chosen."""
        return int(self.level.currentData())

    def ribbon_sections(self) -> list[Section]:
        """The tab's groups: the level and bars, the tempo, the music, the run."""
        return [
            _level_section(self.level, self.bars, self._clef()),
            (_("Tempo"), _column(self.tempo, self.beat)),
            (_("Music"), _column(self.listen_button, self.new_button)),
            (_("Play"), _column(*self._play_buttons())),
        ]

    def _play_buttons(self) -> list[QWidget]:
        return [self.start_button]

    def _clef(self) -> QComboBox | None:
        """The clef box, for the games whose bars have a pitch."""
        return None

    def _connect(self) -> None:
        self.level.activated.connect(lambda _index: self._level_chosen())
        self.bars.valueChanged.connect(lambda _value: self.new_piece())
        self.tempo.valueChanged.connect(lambda _value: self._tempo_changed())
        self.listen_button.clicked.connect(self.listen)
        self.start_button.clicked.connect(self.start_or_stop)
        self.new_button.clicked.connect(self.new_piece)

    # The music --------------------------------------------------------------------------------

    def _level_chosen(self) -> None:
        self.tempo.blockSignals(True)
        self.tempo.setValue(self._tempo_of(self.chosen_level))
        self.tempo.blockSignals(False)
        self.new_piece()

    def _remember(self) -> None:
        """Keep the level, the bars and the tempo for the next time."""
        level_key, bars_key, tempo_key = self._keys
        settings.put(level_key, self.chosen_level)
        settings.put(bars_key, self.bars.value())
        settings.put(tempo_key, self.tempo.value())

    def new_piece(self) -> None:
        """Make other bars at the chosen level and show them."""
        self.stop()
        made = self._make(self.chosen_level, self.bars.value(), self._random.randrange(2**31))
        self._remember()  # only a choice that made bars is kept for the next start
        self._use(replace(made, tempo=self.tempo.value()))
        self.clear_result()
        self.say(self._ready_text())

    def _ready_text(self) -> str:
        return _("Press Start (or Space): a bar of clicks, then play.")

    def _tempo_changed(self) -> None:
        self._remember()
        if self.piece is not None:
            self.stop()
            self._use(replace(self.piece, tempo=self.tempo.value()))

    def _use(self, made: Piece) -> None:
        self.piece = made
        score = parse(made.text()).score
        self.player.stop()
        self.player.load(score)
        self.stage.show_score(score)

    # Playing ---------------------------------------------------------------------------------

    def _prepare(self) -> None:
        """A bar of count-in, and the clicks of the beat if they are wanted."""
        self.player.set_count_in(1)
        self.player.set_metronome(self.beat.isChecked())

    def listen(self) -> None:
        """Play the music, to hear how it goes."""
        self.stop()
        self.stage.view.set_marks({})
        self._prepare()
        self.player.set_muted_staves(())
        self.player.play()
        self.wake()

    def start(self) -> None:
        """Begin a run: the count-in, then every note is judged as it is played."""
        self.stop()
        self.stage.view.set_marks({})
        self.clear_result()
        self._prepare()
        delay = settings.get(settings.PRACTICE_DELAY_MS) / 1000
        options = PracticeOptions(
            frozenset({0}), PracticeMode.TEMPO, delay=delay, any_pitch=self.ANY_PITCH
        )
        self.practice.start(self.input_choices(options))
        self.wake()
        self.run_begun()
        self._running = True
        self.start_button.setText(_("Stop"))
        self.say(_("Play after the bar of clicks. Escape stops."))

    def stop(self) -> None:
        """End the run where it is, or the listening."""
        if self.practice.active:
            self.practice.stop()
        self.player.stop()
        self._end_run()

    def deactivate(self) -> None:
        """End a run and the music, as another tab or page takes the place of this one."""
        self.stop()

    def _end_run(self) -> None:
        self._running = False
        self.start_button.setText(_("Start"))

    def start_or_stop(self) -> None:
        """Begin a run, or end the one going on."""
        if self._running:
            self.stop()
        else:
            self.start()

    def listen_or_stop(self) -> None:
        """Play the bars, as Listen does, or stop the music or the run going on.

        This is the transport's Play, which plays music everywhere else.
        """
        if self._running or self.player.state is not TransportState.STOPPED:
            self.stop()
        else:
            self.listen()

    @property
    def running(self) -> bool:
        """Whether a run is going on."""
        return self._running

    def busy(self) -> bool:
        """Music playing, or a run going on: its notes are judged at every tick."""
        return self._running or super().busy()

    def note(self, pitch: int, velocity: int, at: float | None = None) -> None:
        """A note was played, or let go with velocity 0. Safe to call from any thread."""
        self.practice.note(pitch, velocity, at)

    def pedal(self, down: bool, at: float | None = None) -> None:
        """The sustain pedal went down or up: keys it holds count as held. Any thread."""
        self.practice.pedal(down, at)

    def tick(self) -> None:
        """Move the music on, judge what was played, and show how the run went."""
        super().tick()
        if self.practice.tick():
            self.stage.view.set_marks(self.practice.marks)
        if self._running and not self.practice.active:
            self._end_run()
            self._show_result()

    def _show_result(self) -> None:
        summary = self.practice.summary()
        if not summary.expected:
            return
        self.show_result(f"{round(summary.accuracy * 100)} %", counts_text(summary))
        self.say(
            _("Every note right, in time and held its length. Try new bars, or the next level.")
            if summary.perfect
            else _("The colours on the staff show each note. Start to try again.")
        )

    # Keys ------------------------------------------------------------------------------------

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 - Qt's name
        """Listen to the window's keys while the page shows."""
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)
        super().showEvent(event)

    def hideEvent(self, event: QHideEvent) -> None:  # noqa: N802 - Qt's name
        """Stop listening to the keys when the page goes."""
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)
        super().hideEvent(event)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt's name
        """Space starts; Escape stops a run or the bars heard; in a run the rest is :meth:`key`."""
        kinds = (QEvent.Type.KeyPress, QEvent.Type.KeyRelease)
        if event.type() not in kinds or not isinstance(event, QKeyEvent):
            return False
        mine = isinstance(watched, QWidget) and watched.window() is self.window()
        if not (self.isVisible() and mine) or isinstance(QApplication.focusWidget(), QSpinBox):
            return False
        pressed = event.type() == QEvent.Type.KeyPress
        listening = self.player.state is not TransportState.STOPPED
        if event.key() == Qt.Key.Key_Escape and (self._running or listening):
            if pressed:
                self.stop()
            return True
        if event.key() == Qt.Key.Key_Space and not self._running:
            if pressed and not event.isAutoRepeat():
                self.start()
            return True
        return self._running and self.key(event, pressed)

    def key(self, event: QKeyEvent, pressed: bool) -> bool:
        """A key of the computer during a run; True when it is taken."""
        return False


class RhythmGamePage(PlayAlongPage):
    """A few bars of rhythm to tap in time: any key of the computer, any note of an input."""

    ANY_PITCH = True

    def __init__(
        self,
        player: Player,
        music_font: str,
        parent: QWidget | None = None,
        seed: int | None = None,
    ) -> None:
        self.tap_button = _button(
            _("Tap"), _("Play the rhythm here, or on any key, holding each note its length")
        )
        self.tap_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        keys = (settings.RHYTHM_LEVEL, settings.RHYTHM_BARS, settings.RHYTHM_TEMPO)
        super().__init__(player, music_font, keys, parent, seed)
        self.tap_button.pressed.connect(lambda: self.note(TAP_PITCH, TAP_VELOCITY))
        self.tap_button.released.connect(lambda: self.note(TAP_PITCH, 0))

    @property
    def rhythm(self) -> Piece | None:
        """The rhythm shown."""
        return self.piece

    def _level_names(self) -> dict[int, str]:
        return RHYTHM_LEVELS

    def _tempo_of(self, level: int) -> int:
        return TEMPOS[level]

    def _new_text(self) -> str:
        return _("New rhythm")

    def _make(self, level: int, bars: int, seed: int) -> Piece:
        return rhythm(level, bars, seed=seed)

    def _play_buttons(self) -> list[QWidget]:
        return [self.start_button, self.tap_button]

    def _ready_text(self) -> str:
        return _(
            "Press Start (or Space): after a bar of clicks, play the rhythm on any key or any "
            "note, each held its length. The pitch never counts."
        )

    def key(self, event: QKeyEvent, pressed: bool) -> bool:
        """Every key of the computer is a tap."""
        if not event.isAutoRepeat():
            self.note(TAP_PITCH, TAP_VELOCITY if pressed else 0)
        return True


class SightReadingPage(PlayAlongPage):
    """A few bars never seen before, to play once at sight, in time and at the written pitch."""

    def __init__(
        self,
        player: Player,
        music_font: str,
        parent: QWidget | None = None,
        seed: int | None = None,
    ) -> None:
        self.clef = _clef_box(settings.SIGHT_CLEF)
        keys = (settings.SIGHT_LEVEL, settings.SIGHT_BARS, settings.SIGHT_TEMPO)
        super().__init__(player, music_font, keys, parent, seed)
        self.clef.activated.connect(lambda _index: self.new_piece())

    def _level_names(self) -> dict[int, str]:
        return MELODY_LEVELS

    def _tempo_of(self, level: int) -> int:
        return SIGHT_TEMPOS[level]

    def _new_text(self) -> str:
        return _("New bars")

    def _make(self, level: int, bars: int, seed: int) -> Piece:
        return melody(level, bars, seed=seed, clef=str(self.clef.currentData()))

    def _remember(self) -> None:
        """Keep the clef too, with the level, the bars and the tempo."""
        super()._remember()
        settings.put(settings.SIGHT_CLEF, str(self.clef.currentData()))

    def _clef(self) -> QComboBox | None:
        return self.clef

    def _ready_text(self) -> str:
        return _(
            "Read the bars, then press Start (or Space): after a bar of clicks, play them once, "
            "in time, on the chosen input."
        )


class DictationPage(ExercisePage):
    """A short melody to hear and write down on a staff of its own, marked six ways.

    The answer is written on the page's own staff with the writing tools of the Write page,
    which stand in the Dictation tab; the open piece is never touched. *Check* marks it and
    shows the melody under it, its notes marked right or wrong.
    """

    def __init__(
        self,
        player: Player,
        music_font: str,
        flash: Callable[[str], None] = lambda _text: None,
        parent: QWidget | None = None,
        seed: int | None = None,
    ) -> None:
        super().__init__(player, music_font, parent)
        self._random = random.Random(seed)
        self.melody: Melody | None = None
        self.score: Score | None = None
        self.marking: Marking | None = None
        self._hearing_answer = False
        self.level = _level_box(MELODY_LEVELS, settings.DICTATION_LEVEL)
        self.bars = _bars_box(settings.DICTATION_BARS)
        self.clef = _clef_box(settings.DICTATION_CLEF)
        self.first_note = QCheckBox(_("Give the first note"))
        self.first_note.setChecked(True)
        self.first_note.setToolTip(_("The answer staff begins with the melody's first note"))
        self.about = _label("", "caption")
        self.play_button = _button(_("Play"), _("Hear the melody, after a bar of count-in"))
        self.new_button = _button(_("New melody"))
        self.undo_button = _button(_("Undo"), _("Take back the last change to the answer"))
        self.clear_button = _button(_("Clear"), _("Start the answer again"))
        self.check_button = _button(_("Check"), _("Mark the answer against the melody"), "go")
        self.hear_button = _button(_("Play yours"), _("Hear your answer, once it is checked"))
        self.hear_button.setEnabled(False)
        self.answer_editor = LilyPondEditor()
        self.answer_editor.hide()
        self.answer = ExerciseStage(music_font)
        self.answer.view.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.palette = Palette(music_font, self)
        self.tie_button = self.palette.extra_button(TIE)
        self.writer = StaffEditor(
            self.answer.view,
            self.palette,
            self.answer_editor,
            EditorHost(self._answer_document, self._reread, flash),  # silent: hearing is cheating
        )
        self._document: Document = parse("")
        self._melody_title = _label(_("The melody"), "caption")
        self._arrange(self.about, self.answer, self._melody_title, self.stage)
        self._connect()
        self.new_melody()

    def ribbon_sections(self) -> list[Section]:
        """The Dictation tab's groups: the melody and its choices, the writing tools, the answer."""
        tools = {
            group.caption: [b for b in buttons if b.symbol.command in ANSWER_TOOLS[group.caption]]
            for group, buttons in self.palette.groups
            if group.caption in ANSWER_TOOLS
        }
        tools["Note"].append(self.tie_button)  # level 3 holds notes over the bar line
        sections: list[Section] = [
            _level_section(self.level, self.bars, self.clef),
            (_("Melody"), _column(_row(self.play_button, self.new_button), self.first_note)),
        ]
        sections += [(_(caption), buttons) for caption, buttons in tools.items()]
        sections.append(
            (
                _("Answer"),
                _column(
                    _row(self.check_button, self.hear_button),
                    _row(self.undo_button, self.clear_button),
                ),
            )
        )
        return sections

    def _connect(self) -> None:
        self.level.activated.connect(lambda _index: self.new_melody())
        self.bars.valueChanged.connect(lambda _value: self.new_melody())
        self.clef.activated.connect(lambda _index: self.new_melody())
        self.play_button.clicked.connect(self.play)
        self.new_button.clicked.connect(self.new_melody)
        self.undo_button.clicked.connect(self.undo)
        self.clear_button.clicked.connect(self.clear)
        self.check_button.clicked.connect(self.check)
        self.hear_button.clicked.connect(self.play_answer)
        self.first_note.toggled.connect(self._first_note_toggled)

    def _first_note_toggled(self) -> None:
        """Give or take the first note on a staff not yet written on; a begun answer stays."""
        if not self.answer_editor.document().isUndoAvailable():
            self.clear()

    # The answer staff ------------------------------------------------------------------------

    def _answer_document(self) -> Document:
        return self._document

    def _reread(self) -> None:
        """Read the answer's text again after an edit, and show it."""
        self._document = parse(self.answer_editor.toPlainText())
        score = self._document.score
        self.answer.view.set_score(score, Timeline(score).written_seconds)
        self.answer.view.set_marks({})

    def _sheet(self) -> None:
        """Put an empty answer staff out: the melody's clef, key and time, bars of rests."""
        if self.melody is None:
            return
        self.answer_editor.setPlainText(self.melody.answer_sheet(self.first_note.isChecked()))
        self._reread()
        self.writer.set_state(ScoreState.EDIT)  # the staff is there to be written on

    def undo(self) -> None:
        """Take back the last change to the answer."""
        self.answer_editor.undo()
        self._reread()

    def redo(self) -> None:
        """Make the change to the answer last taken back again."""
        self.answer_editor.redo()
        self._reread()

    def clear(self) -> None:
        """Start the answer again on an empty staff."""
        self._sheet()
        self._forget_marks()

    # The melody ------------------------------------------------------------------------------

    def new_melody(self) -> None:
        """Make another melody; it is heard, not seen, till the answer is checked."""
        self.player.stop()
        level = int(self.level.currentData())
        clef = str(self.clef.currentData())
        made = melody(level, self.bars.value(), seed=self._random.randrange(2**31), clef=clef)
        self._remember()  # only a choice that made a melody is kept for the next start
        self.melody = made
        self.score = parse(made.text()).score
        self.player.load(self.score)
        self.stage.show_score(self.score)
        self.about.setText(_("{key} · {time}").format(key=key_name(made.key), time=str(made.meter)))
        self._sheet()
        self._forget_marks()

    def _remember(self) -> None:
        """Keep the level, the bars and the clef for the next time, as the play-alongs do."""
        settings.put(settings.DICTATION_LEVEL, int(self.level.currentData()))
        settings.put(settings.DICTATION_BARS, self.bars.value())
        settings.put(settings.DICTATION_CLEF, str(self.clef.currentData()))

    def _forget_marks(self) -> None:
        self.marking = None
        self.hear_button.setEnabled(False)
        self.stage.hide()
        self._melody_title.hide()
        self.clear_result()
        self.say(
            _("Press Play to hear the melody, as often as you like; write it on the staff below.")
        )

    def play(self) -> None:
        """Play the melody from its start, after a bar of clicks."""
        if self.score is not None:
            self._hear(self.score)

    def play_answer(self) -> None:
        """Play the answer as written, after a bar of clicks, once it is checked."""
        if self.marking is not None:
            self._hear(self._document.score)

    def stages(self) -> list[ExerciseStage]:
        """The answer staff and, under it, the melody."""
        return [self.answer, self.stage]

    def tick(self) -> None:
        """Move the music on, the cursor on whichever staff is heard."""
        self.player.tick()
        playing = self.player.state is not TransportState.STOPPED
        position = self.player.written_position() if playing else None
        heard, other = (
            (self.answer, self.stage) if self._hearing_answer else (self.stage, self.answer)
        )
        heard.view.set_cursor(position)
        other.view.set_cursor(None)

    def _hear(self, score: Score) -> None:
        self._hearing_answer = score is not self.score
        self.player.stop()
        self.player.load(score)
        self.player.set_count_in(1)
        self.player.set_metronome(False)
        self.player.play()
        self.wake()

    def check(self) -> None:
        """Mark the answer, and show the melody as it was written under it."""
        if self.score is None:
            return
        marking = mark(self.score, self._document.score, self.first_note.isChecked())
        self.marking = marking
        self.stage.view.set_marks(
            {
                event_id: Verdict.CORRECT if event_id in marking.right else Verdict.WRONG
                for event_id in _note_ids(self.score)
            }
        )
        self.stage.show()
        self._melody_title.show()
        self.hear_button.setEnabled(True)
        self.show_result(f"{marking.total} / {marking.maximum}", _points_text(marking))
        if marking.total == marking.maximum:
            self.say(_("All of it right. Try a new melody, or the next level."))
        else:
            self.say(
                _(
                    "Under your answer, the melody as written: its notes in green you have at "
                    "the right pitch and moment, those in red not."
                )
            )


def _points_text(marking: Marking) -> str:
    """Each way the answer is marked, with its points, on one line."""
    parts = []
    for dimension, (name, tip) in DIMENSION_NAMES.items():
        points = f"{marking.points(dimension)} / {POINTS_OF[dimension]}"
        parts.append(f'<span title="{_(tip)}">{_(name)} <b>{points}</b></span>')
    return " · ".join(parts)


def _note_ids(score: Score) -> list[int]:
    """The ids of the notes of the first staff."""
    if not score.staves:
        return []
    return [event.id for voice in score.staves[0].voices for event in voice.events if event.notes]
