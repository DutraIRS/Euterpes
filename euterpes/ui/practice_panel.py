"""The practice panel: choose your part, how the music behaves and what you play on.

It only gathers choices and shows results; the window runs the practice service with them.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.core.model import Score
from euterpes.core.practice import LENGTHS, Judgement, Suggestion, Summary, Verdict
from euterpes.i18n import _, n_
from euterpes.services import staff_names
from euterpes.services.practice import PracticeMode, PracticeOptions
from euterpes.ui import icons, theme, verdicts
from euterpes.ui.loop_box import LoopBox
from euterpes.ui.suggestions import SuggestionsCard

KEYBOARD = "keyboard"
MICROPHONE = "microphone"
MIDI_PREFIX = "midi:"

SUGGESTED_HEIGHT = 96
"""The least height, in pixels, of what to practice next: its heading and a suggestion."""

_PORT_NUMBER = re.compile(r" \d+(:\d+)?$")
"""The number the system puts after a MIDI port's name, "Piano 1" or "Piano:Piano MIDI 1 20:0"."""


def offer_inputs(box: QComboBox, midi_ports: Iterable[str], chosen: str) -> None:
    """List what notes can be played on, with the input chosen before as the current one.

    A MIDI keyboard is known without its port's number, which changes as devices come and go;
    the on-screen keys stand in for one that is not connected.
    """
    box.clear()
    box.addItem(_("On-screen and computer keys"), KEYBOARD)
    for name in midi_ports:
        box.addItem(_("MIDI: {name}").format(name=name), MIDI_PREFIX + name)
    box.addItem(_("Microphone (one voice)"), MICROPHONE)
    inputs = [str(box.itemData(index)) for index in range(box.count())]
    if chosen not in inputs:
        inputs = [_PORT_NUMBER.sub("", each) for each in inputs]
        chosen = _PORT_NUMBER.sub("", chosen)
    box.setCurrentIndex(inputs.index(chosen) if chosen in inputs else 0)


def staff_labels(score: Score) -> list[str]:
    """A name for each staff, in the interface's language (see :mod:`staff_names`)."""
    return staff_names.staff_labels(score, _)


def detail_text(summary: Summary) -> str:
    """How many notes of a run were found, and what share of them on time."""
    return n_(
        "{found} of {expected} note · on time {on_time} %",
        "{found} of {expected} notes · on time {on_time} %",
        summary.expected,
    ).format(found=summary.found, expected=summary.expected, on_time=round(summary.on_time * 100))


def counts_text(summary: Summary) -> str:
    """The verdicts of a run counted, each after a dot of its colour, as rich text."""
    current = theme.current()
    # Counted texts of their own: the words agree with the number, unlike the replay's
    # word for one note.
    counts = (
        (
            Verdict.CORRECT,
            summary.correct,
            n_("{count} right", "{count} right", summary.correct),
        ),
        (Verdict.EARLY, summary.early, n_("{count} early", "{count} early", summary.early)),
        (Verdict.LATE, summary.late, n_("{count} late", "{count} late", summary.late)),
        (Verdict.WRONG, summary.wrong, n_("{count} wrong", "{count} wrong", summary.wrong)),
        (
            Verdict.MISSED,
            summary.missed,
            n_("{count} missed", "{count} missed", summary.missed),
        ),
        (Verdict.SHORT, summary.short, n_("{count} too short", "{count} too short", summary.short)),
        (
            Verdict.LONG,
            summary.long,
            n_("{count} held too long", "{count} held too long", summary.long),
        ),
    )
    parts = [
        (verdicts.verdict_colour(current, verdict).name(), words, count)
        for verdict, count, words in counts
        if count or verdict not in LENGTHS  # how long notes were held, only when it went wrong
    ]
    return " &nbsp; ".join(
        f'<span style="color:{colour}">●</span> {words.format(count=count)}'
        for colour, words, count in parts
    )


def _caption(text: str) -> QLabel:
    label = QLabel(text)
    label.setProperty("role", "caption")
    label.setWordWrap(True)
    return label


def _section(text: str) -> QLabel:
    label = QLabel(text)
    label.setProperty("role", "section")
    return label


class PracticePanel(QWidget):
    """Choices for a practice run, and its results."""

    start_clicked = Signal()
    stop_clicked = Signal()
    restart_clicked = Signal()
    """Begin the run again from the top, or from the loop's start."""
    input_chosen = Signal(str)
    """The input picked: :data:`KEYBOARD`, :data:`MICROPHONE` or a MIDI port with its prefix."""
    input_named = Signal(str)
    """What notes are played on changed: its name, as the list of inputs has it."""
    display_changed = Signal()
    """A switch for what the score shows (shadow, pulse, bars) was turned."""
    refresh_clicked = Signal()
    calibrate_clicked = Signal()
    """The input delay should be measured by tapping along with clicks."""
    loop_requested = Signal(int, int, int)
    """Loop bars: the printed number of the first and the last bar, and the staff number."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumWidth(250)
        self.setMaximumWidth(340)
        self._parts = QGridLayout()
        self._sections: dict[str, tuple[QLabel, QWidget]] = {}
        """The choice sections by key, with their headings: :meth:`detach` gives them away."""
        self._boxes: list[QCheckBox] = []
        self._wait = QRadioButton(_("Wait for me"))
        self._tempo = QRadioButton(_("Keep tempo"))
        self._input = QComboBox()
        self._refresh = QToolButton()
        self._calibrate = QPushButton(_("Calibrate"))
        self._hear = QCheckBox(_("Hear my part too"))
        self._echo = QCheckBox(_("Sound the notes I play"))
        self._echo_on = bool(settings.get(settings.PRACTICE_ECHO))
        self._octave = QCheckBox(_("Any octave counts"))
        self._shadow = QCheckBox(_("Show what I played, as a shadow"))
        self._pulse = QCheckBox(_("Make the note at the cursor throb"))
        self._bars = QCheckBox(_("Show note lengths as bars"))
        self._start = QPushButton(_("Start practicing"))
        self._restart = QPushButton(_("Restart"))
        self._score = QLabel()
        self._detail = QLabel()
        self._counts = QLabel()
        self._last = QLabel()
        self.loop = LoopBox()
        """Which bars repeat, and whether each pass speeds up."""
        self.suggestions = SuggestionsCard()
        """'What to practice next'; its ``loop_requested`` and ``forget_requested`` signals."""
        self._build()
        self.restore()
        self._connect()

    def _build(self) -> None:
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QWidget()
        body.setMinimumWidth(250 - 2)
        column.addWidget(scroll)
        inner = QVBoxLayout(body)
        inner.setContentsMargins(12, 12, 12, 12)
        inner.setSpacing(8)
        title = QLabel(_("Practice"))
        title.setProperty("role", "heading")
        inner.addWidget(title)
        self._section_of(inner, "run", _("Play"), self._run_widget())
        self._section_of(inner, "part", _("Part"), self._part_widget())
        self._section_of(inner, "music", _("Tempo"), self._music_widget())
        self._section_of(inner, "input", _("Input"), self._input_widget())
        self._section_of(inner, "score", _("On the score"), self._score_widget())
        inner.addWidget(self._results())  # first, so that a short window shows it
        inner.addWidget(_section(_("Loop")))
        inner.addWidget(self.loop)
        self._recording(inner)
        inner.addStretch(1)
        scroll.setWidget(body)
        column.addLayout(self._suggested())

    def _suggested(self) -> QVBoxLayout:
        """What to practice next, at the foot: it scrolls by itself and is never pushed out."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        scroll.setMinimumHeight(SUGGESTED_HEIGHT)
        scroll.setWidget(self.suggestions)
        foot = QVBoxLayout()
        foot.setContentsMargins(12, 0, 12, 12)
        foot.addWidget(scroll)
        return foot

    def _run_widget(self) -> QWidget:
        """Start and Stop, and Restart under it, greyed out between runs."""
        run = QWidget()
        column = QVBoxLayout(run)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(5)
        self._start.setProperty("tone", "go")
        self._restart.setToolTip(_("Begin the run again from the start (Ctrl+R)"))
        self._restart.setEnabled(False)
        for button in (self._start, self._restart):
            column.addWidget(button)
        return run

    def _recording(self, inner: QVBoxLayout) -> None:
        """Whether runs are recorded, and the way to the recordings beside the heading."""
        line = QHBoxLayout()
        self.record = QCheckBox(_("Record this run"))
        self.record.setToolTip(
            _(
                "Keep the run on this computer, to watch it again: what was played and, with "
                "the microphone, its sound"
            )
        )
        self.record.setChecked(settings.get(settings.PRACTICE_RECORD))
        self.record.toggled.connect(lambda on: settings.put(settings.PRACTICE_RECORD, on))
        self.recordings = QPushButton(_("Recordings…"))
        self.recordings.setToolTip(_("Watch, hear and export recorded runs"))
        line.addWidget(_section(_("Recording")), 1)
        line.addWidget(self.recordings)
        inner.addLayout(line)
        inner.addWidget(self.record)

    def _section_of(self, inner: QVBoxLayout, key: str, title: str, widget: QWidget) -> None:
        """Put a titled section of choices in the panel, where :meth:`detach` can take it from."""
        heading = _section(title)
        inner.addWidget(heading)
        inner.addWidget(widget)
        self._sections[key] = (heading, widget)

    def detach(self, key: str) -> QWidget:
        """Take a section of choices out of the panel, to be shown elsewhere (the ribbon).

        Args:
            key: ``run``, ``part``, ``music``, ``input`` or ``score``.
        """
        heading, widget = self._sections[key]
        heading.hide()
        widget.setParent(None)
        return widget

    def _part_widget(self) -> QWidget:
        """The staves to play, in columns of three."""
        part = QWidget()
        self._parts.setContentsMargins(0, 0, 0, 0)
        self._parts.setHorizontalSpacing(12)
        self._parts.setVerticalSpacing(5)
        part.setLayout(self._parts)
        return part

    def _music_widget(self) -> QWidget:
        """Wait for me, or keep the tempo."""
        music = QWidget()
        column = QVBoxLayout(music)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(5)
        modes = QButtonGroup(self)
        for button in (self._wait, self._tempo):
            modes.addButton(button)
            column.addWidget(button)
        tip = _("Wait for me stops at each note until you play it.")
        self._wait.setToolTip(tip)
        self._tempo.setToolTip(_("Keep tempo goes on at the written tempo, whatever you play."))
        return music

    def _input_widget(self) -> QWidget:
        """What you play on, and whether your own part and notes sound."""
        box = QWidget()
        grid = QGridLayout(box)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(18)  # two switches side by side, not run together
        grid.setVerticalSpacing(5)
        row = QHBoxLayout()
        row.addWidget(self._input, 1)
        self._refresh.setIcon(icons.icon("refresh"))
        self._refresh.setToolTip(_("Look for MIDI keyboards again"))
        self._refresh.setAccessibleName(_("Look for MIDI keyboards again"))
        row.addWidget(self._refresh)
        self._calibrate.setToolTip(_("Measure the input delay, so judgement is not fooled by it"))
        row.addWidget(self._calibrate)
        grid.addLayout(row, 0, 0, 1, 2)
        grid.addWidget(self._hear, 1, 0)
        grid.addWidget(self._echo, 1, 1)
        grid.addWidget(self._octave, 2, 0, 1, 2)
        self._octave.setToolTip(_("Useful with the microphone, or for a voice an octave away"))
        return box

    def _score_widget(self) -> QWidget:
        """What the score shows of your playing."""
        box = QWidget()
        column = QVBoxLayout(box)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(5)
        for check in (self._shadow, self._pulse, self._bars):
            column.addWidget(check)
        self._shadow.setToolTip(
            _("Your notes are drawn faintly at the pitch and moment you played")
        )
        self._bars.setToolTip(_("Each note gets a bar as long as it lasts, as in a piano roll"))
        return box

    def _results(self) -> QFrame:
        card = QFrame()
        card.setObjectName("Card")
        grid = QGridLayout(card)
        grid.setContentsMargins(12, 10, 12, 10)
        self._score.setProperty("role", "hero")
        self._score.setAlignment(Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(_section(_("How it went")), 0, 0)
        grid.addWidget(self._score, 1, 0)
        for row, label in enumerate((self._detail, self._counts, self._last), start=2):
            label.setWordWrap(True)
            label.setTextFormat(Qt.TextFormat.RichText)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(label, row, 0)
        return card

    def restore(self) -> None:
        """Show the choices as the settings hold them, as when Options changed them."""
        tempo = settings.get(settings.PRACTICE_MODE) == PracticeMode.TEMPO.value
        (self._tempo if tempo else self._wait).setChecked(True)
        self._hear.setChecked(settings.get(settings.PRACTICE_HEAR_PART))
        self._echo.setChecked(settings.get(settings.PRACTICE_ECHO))
        self._octave.setChecked(settings.get(settings.PRACTICE_OCTAVE_FREE))
        self._shadow.setChecked(settings.get(settings.PRACTICE_SHADOW))
        self._pulse.setChecked(settings.get(settings.PRACTICE_PULSE))
        self._bars.setChecked(settings.get(settings.PRACTICE_BARS))
        self.record.setChecked(settings.get(settings.PRACTICE_RECORD))
        self.set_midi_ports([])

    def _connect(self) -> None:
        self._start.clicked.connect(self._start_or_stop)
        self._restart.clicked.connect(self.restart_clicked)
        self._refresh.clicked.connect(self.refresh_clicked)
        self._calibrate.clicked.connect(self.calibrate_clicked)
        self.suggestions.loop_requested.connect(self.loop_requested)
        self._input.activated.connect(lambda _index: self._choose_input())
        self._input.currentTextChanged.connect(self.input_named)
        self._tempo.toggled.connect(
            lambda on: settings.put(
                settings.PRACTICE_MODE, (PracticeMode.TEMPO if on else PracticeMode.WAIT).value
            )
        )
        self._hear.toggled.connect(lambda on: settings.put(settings.PRACTICE_HEAR_PART, on))
        self._echo.toggled.connect(self._echo_toggled)
        self._octave.toggled.connect(lambda on: settings.put(settings.PRACTICE_OCTAVE_FREE, on))
        for box, key in (
            (self._shadow, settings.PRACTICE_SHADOW),
            (self._pulse, settings.PRACTICE_PULSE),
            (self._bars, settings.PRACTICE_BARS),
        ):
            box.toggled.connect(lambda on, key=key: self._display_switched(key, on))

    def _display_switched(self, key: str, on: bool) -> None:
        settings.put(key, on)
        self.display_changed.emit()

    def display(self) -> tuple[bool, bool, bool]:
        """Which parts of the practice view are switched on: shadow, pulse, bars."""
        return self._shadow.isChecked(), self._pulse.isChecked(), self._bars.isChecked()

    def _start_or_stop(self) -> None:
        if self._start.property("running"):
            self.stop_clicked.emit()
        else:
            self.start_clicked.emit()

    def _choose_input(self) -> None:
        settings.put(settings.PRACTICE_INPUT, self.input())
        self.input_chosen.emit(self.input())

    # Choices -----------------------------------------------------------------------------

    def set_score(self, score: Score) -> None:
        """Offer the staves of a score as parts to play, keeping the choice when it still fits."""
        labels = staff_labels(score)
        before = [box.text() for box in self._boxes]
        if labels == before:
            return
        chosen = self.chosen_staves() if len(before) == len(labels) else frozenset({0})
        for box in self._boxes:
            box.deleteLater()
        self._boxes = []
        for number, label in enumerate(labels):
            box = QCheckBox(label)
            box.setChecked(number in chosen)
            self._parts.addWidget(box, number % 3, number // 3)
            self._boxes.append(box)

    def chosen_staves(self) -> frozenset[int]:
        """The staves ticked as your part."""
        return frozenset(number for number, box in enumerate(self._boxes) if box.isChecked())

    def choose_staves(self, staves: Iterable[int]) -> None:
        """Tick exactly these staves as your part."""
        wanted = set(staves)
        for number, box in enumerate(self._boxes):
            box.setChecked(number in wanted)

    def set_midi_ports(self, names: list[str]) -> None:
        """Offer the on-screen keyboard, these MIDI keyboards and the microphone as inputs."""
        offer_inputs(self._input, names, settings.get(settings.PRACTICE_INPUT))

    def input(self) -> str:
        """The chosen input."""
        return str(self._input.currentData() or KEYBOARD)

    @property
    def input_name(self) -> str:
        """The chosen input's name, as the list has it."""
        return self._input.currentText()

    @property
    def echo(self) -> bool:
        """Whether the notes you play should sound.

        Safe to read from any thread: the MIDI keyboard's asks it, and a widget is read on the
        interface thread only.
        """
        return self._echo_on

    def _echo_toggled(self, on: bool) -> None:
        self._echo_on = on
        settings.put(settings.PRACTICE_ECHO, on)

    @property
    def octave_free(self) -> bool:
        """Whether the right note counts in any octave."""
        return self._octave.isChecked()

    def options(self, delay: float) -> PracticeOptions:
        """The choices as options for a run, with the input delay in seconds."""
        mode = PracticeMode.TEMPO if self._tempo.isChecked() else PracticeMode.WAIT
        return PracticeOptions(
            self.chosen_staves(),
            mode,
            hear_part=self._hear.isChecked(),
            octave_free=self.octave_free,
            delay=delay,
        )

    # Results -----------------------------------------------------------------------------

    @property
    def start_button(self) -> QWidget:
        """The Start and Stop button, to be pointed at."""
        return self._start

    def set_running(self, running: bool) -> None:
        """Show the button as Start or Stop."""
        self._start.setProperty("running", running)
        self._start.setText(_("Stop") if running else _("Start practicing"))
        self._restart.setEnabled(running)

    def show_summary(self, summary: Summary) -> None:
        """Show the figures of the current or last run, or how to begin one, which takes a line."""
        for label in (self._score, self._counts, self._last):
            label.setVisible(bool(summary.expected))
        if not summary.expected:
            self._detail.setText(_("Choose your part and press Start practicing."))
            return
        self._score.setText(f"{round(summary.accuracy * 100)} %")
        self._detail.setText(detail_text(summary))
        self._counts.setText(counts_text(summary))

    def show_suggestions(self, suggestions: Sequence[Suggestion], score: Score) -> None:
        """Show what to practice next, naming staves as the part choices do."""
        self.suggestions.set_suggestions(suggestions, staff_labels(score))

    def show_last(self, judgement: Judgement) -> None:
        """Say how the last note went."""
        text = {
            Verdict.CORRECT: _("Right"),
            Verdict.EARLY: _("Early by {ms} ms"),
            Verdict.LATE: _("Late by {ms} ms"),
            Verdict.WRONG: _("Not that note"),
            Verdict.MISSED: _("Missed a note"),
            Verdict.SHORT: _("Let go too soon"),
            Verdict.LONG: _("Held too long"),
        }[judgement.verdict]
        self._last.setText(text.format(ms=round(abs(judgement.offset) * 1000)))
