"""The bar under every page: playback controls, and the microphone and sound switches.

Only widgets and signals: the bar knows nothing about the player, the microphone or the sound
card it drives. The microphone button shows at a glance whether the program is listening. The
metronome button switches the one metronome on and off, the same as the Metronome page's
Start and Stop; its arrow opens that page and sets the count-in. While the metronome ticks, on
whatever page, the button's icon is a small swinging pendulum.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from enum import Enum

from PySide6.QtCore import QElapsedTimer, QEvent, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup, QIcon, QPixmap, QResizeEvent
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QMenu,
    QProgressBar,
    QSizePolicy,
    QSpinBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from euterpes.core.metronome import LONGEST_COUNT_IN, Swing
from euterpes.i18n import N_, _, n_
from euterpes.ui import icons, theme
from euterpes.ui.brief_label import BriefLabel
from euterpes.ui.import_progress import ImportStatus
from euterpes.ui.metronome_ghost import LARGEST, SMALLEST
from euterpes.ui.metronome_page import JumpSlider
from euterpes.ui.pendulum import PendulumView
from euterpes.ui.seek_strip import HEIGHT as SEEK_HEIGHT
from euterpes.ui.seek_strip import SeekStrip


class MicState(Enum):
    """What the microphone is doing, as the bar shows it."""

    OFF = "off"
    """Closed: nothing asks to listen."""
    LISTENING = "listening"
    """Open: the tuner or practice is listening."""
    MUTED = "muted"
    """Closed by the global mute, whatever asks to listen."""


def _tool(name: str, tip: str, checkable: bool = False) -> QToolButton:
    button = QToolButton()
    button.setIcon(icons.icon(name))
    button.setIconSize(QSize(18, 18))
    button.setToolTip(tip)
    button.setAccessibleName(tip)
    button.setCheckable(checkable)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def _show_words(button: QToolButton, shown: bool) -> None:
    """Show what a button is called beside its icon, if it has a name, or the icon alone."""
    styles = Qt.ToolButtonStyle
    named = shown and bool(button.text())
    button.setToolButtonStyle(
        styles.ToolButtonTextBesideIcon if named else styles.ToolButtonIconOnly
    )


TEMPO_BOX_EXTRA = 44
"""Pixels added to the width of "400 %" for the Tempo box: padding, text margin and arrows."""

TEMPO_RANGE = (25, 400)
"""The slowest and fastest playing, in per cent of the written tempo. Every cue is given its
exact clock time ahead of playing, so the fastest is limited by ears, not by the scheduler."""


LOOP_TIP = N_(
    "Repeat bars: those of the selected notes, or else the bars chosen with Alt and a"
    " drag over the score (or in the Practice panel). They are shaded on the score."
)

ROOM_FOR_BOTH = 1200
"""The width, in pixels, from which a message stands beside what a click does now."""

SENTENCE_WIDTH = 170
"""The width, in pixels, which the bar's words take before a button's own words may."""

WORD_WIDTH = 50
"""The width, in pixels, left to the bar's words in the narrowest window."""

SAME_MOMENT_MS = 500
"""A message this young came with the change of what a click does, so it is still news."""


class TransportBar(QWidget):
    """The row of controls at the bottom of the window."""

    play_pause = Signal()
    stop = Signal()
    tempo_changed = Signal(int)
    """The tempo in per cent of the written tempo."""
    metronome_toggled = Signal(bool)
    """The metronome button was switched: the one metronome on or off."""
    metronome_page_requested = Signal()
    """Open the Metronome page, from the arrow of the metronome button."""
    count_in_chosen = Signal(int)
    """Bars of count-in chosen from the arrow of the metronome button."""
    ghost_chosen = Signal(bool, int)
    """Whether the metronome shows behind the score, and how big, from the button's arrow."""
    ghost_previewed = Signal(bool)
    """The arrow's menu opened or closed: the ghost shows meanwhile, ticking or not."""
    constant_speed_toggled = Signal(bool)
    loop_toggled = Signal(bool)
    """Repeat the chosen bars (chosen in the practice panel or with Alt on the score)."""
    mic_clicked = Signal()
    """The microphone button was clicked: switch the global microphone mute."""
    sound_toggled = Signal(bool)
    """Whether all sound should be muted."""
    problems_clicked = Signal(bool)
    """The problems button was clicked: show the next thing that cannot be read, or, if True (with
    Shift held), the one before."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("TransportBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._play = _tool("play", _("Play or pause (Space on the score, Ctrl+Space anywhere)"))
        self._stop = _tool("stop", _("Stop and go back to the start (Ctrl+.)"))
        self._tempo = QSpinBox()
        self._metronome = _tool("metronome", "", checkable=True)
        self._count_ins: list[QAction] = []
        self._ghost = QCheckBox(_("Show it behind the score"))
        self._ghost_size = JumpSlider(Qt.Orientation.Horizontal)
        self._loop = _tool("loop", _(LOOP_TIP), checkable=True)
        self._constant = QCheckBox(_("Constant speed"))
        self._caption = QLabel(_("Tempo"))
        self._narrowest = 0
        """The width the bar needs once all it can do without is gone."""
        self._measured: tuple[int, ...] = ()
        """The sizes of the parts that width was found with."""
        self._place = ""
        """Where playback is, by its bar and time."""
        self._timed = True
        """Whether there is room to tell that time."""
        self._fitted = 0
        """The width the row took when it was last fitted: it is fitted again at any other."""
        self.strip = SeekStrip(self)
        """The whole piece along the bar's upper edge: a click or a drag goes to a bar."""
        self.pendulum = PendulumView(compact=True)
        """Never shown: drawn into the metronome button's icon while a metronome ticks."""
        self.swinging = False
        """Whether the metronome button's icon is the swinging pendulum."""
        self.imports = ImportStatus()
        """An import carried on in the background: hidden while there is none."""
        self._render_bar = QProgressBar()
        self._render_bar.setFixedWidth(140)
        self._render_bar.setTextVisible(False)
        self._render_bar.setAccessibleName(_("Rendering the sound"))
        self._render_bar.hide()
        self._where = QLabel()
        self._message = BriefLabel()
        self._message_timer = QTimer(self)
        self._message_age = QElapsedTimer()
        """Since when the message shown now is shown."""
        self._situation = BriefLabel()
        self._mic = _tool("mic", "")
        self._mic.setObjectName("StatusButton")
        self._sound = _tool("speaker", "", checkable=True)
        self._sound.setObjectName("StatusButton")
        self._problems = _tool(
            "warning", _("Show the next problem in the text; with Shift, the one before")
        )
        self._problems.setObjectName("StatusButton")
        self._mic_state = MicState.OFF
        self._sounding = False
        self._build()
        self._connect()
        self.show_mic(MicState.OFF)
        self.show_problems(0)
        self._problems.setIcon(icons.icon("warning", theme.current().warning))
        self.show_sound(False)
        self.show_metronome(False)

    def _build(self) -> None:
        self._tempo.setRange(*TEMPO_RANGE)
        self._tempo.setSingleStep(5)
        self._tempo.setValue(100)
        self._tempo.setSuffix(" %")
        self._tempo.setToolTip(
            _("Tempo, in per cent of the written tempo. Type a number and press Enter to apply it.")
        )
        # Typing changes nothing until Enter or a click away: no 1 % on the way to 120 %.
        self._tempo.setKeyboardTracking(False)
        self._tempo.editingFinished.connect(self._tempo_applied)
        self._fit_tempo()
        self._constant.setToolTip(_("Space the notes by time, so the cursor moves at one speed"))
        self._metronome.setText(_("Metronome"))
        _show_words(self._metronome, True)
        self._metronome.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        self._metronome.setMenu(self._metronome_menu())
        row = QHBoxLayout(self)
        row.setContentsMargins(12, SEEK_HEIGHT, 12, 5)  # room at both ends, and for the strip
        row.setSpacing(6)
        for widget in (self._play, self._stop, self._loop, self._caption, self._tempo):
            row.addWidget(widget)
        row.addSpacing(10)
        for widget in (self._metronome, self._constant):
            row.addWidget(widget)
        row.addStretch(1)
        self._message.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._message_timer.setSingleShot(True)
        self._message_timer.timeout.connect(self._message_over)
        for words in (self._situation, self._message):
            words.setProperty("role", "secondary")
            words.hide()
            row.addWidget(words, 100)  # these two take all the room there is
        row.addStrut(self._message.sizeHint().height())  # as tall without them
        row.addSpacing(10)
        self._where.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(self._where)
        row.addSpacing(10)
        row.addWidget(self.imports)
        row.addWidget(self._render_bar)
        row.addWidget(self._problems)
        row.addWidget(self._mic)
        row.addWidget(self._sound)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

    def show_render_share(self, share: float) -> None:
        """Show how much of the sound an export is rendering, from 0 to 1; 1.0 hides."""
        if share >= 1.0:
            self._render_bar.hide()
            return
        self._render_bar.setRange(0, 100)
        self._render_bar.setValue(round(max(0.0, min(share, 1.0)) * 100))
        self._render_bar.show()

    def _stages(self) -> tuple[Callable[[bool], None], ...]:
        """What the row can do without, first to go first: each shows (True) or hides itself."""
        return (
            self._constant.setVisible,  # also a choice in Options
            self._caption.setVisible,  # the box's tip says what it is
            lambda shown: _show_words(self._metronome, shown),
            lambda shown: _show_words(self._loop, shown),
            self._ask_room,
            self._show_time,
        )

    def _ask_room(self, enough: bool) -> None:
        """Keep enough room for a short sentence, or only for its first word."""
        for words in (self._situation, self._message):
            words.setMinimumWidth(SENTENCE_WIDTH if enough else WORD_WIDTH)

    def _show_time(self, shown: bool) -> None:
        """Tell where playback is by its bar and time, or by its bar alone."""
        self._timed = shown
        text = self._place if shown else self._bar_alone()
        self._where.setText(text)
        # Every digit has the room of a 0, so the row keeps still while the time runs.
        self._where.setMinimumWidth(self._width_of(re.sub(r"\d", "0", text)))

    def _width_of(self, place: str) -> int:
        return self._where.fontMetrics().horizontalAdvance(place)

    def _bar_alone(self) -> str:
        """Where playback is, without the time: every language parts the two with a dot."""
        return self._place.partition(" · ")[0]

    def _needed(self) -> int:
        """The width the row takes, with room for a message even while there is none."""
        layout = self.layout()
        needed = layout.minimumSize().width()
        if self._situation.isHidden() and self._message.isHidden():
            needed += self._message.minimumWidth() + layout.spacing()
        return needed

    def _fit_width(self, available: int) -> None:
        """Do without what can wait, in turn, until the row fits in ``available`` pixels.

        A window must be able to take half a small screen, so the bar's width is not what all its
        words need.
        """
        stages = self._stages()
        for stage in stages:
            stage(True)
        for stage in stages:
            if self._needed() <= available:
                break
            stage(False)
        self._fitted = self._needed()

    def event(self, event: QEvent) -> bool:
        """Fit the row again when something in it came, went or took another size."""
        if event.type() == QEvent.Type.LayoutRequest and self._needed() != self._fitted:
            self._fit_width(self.width())
            self.layout().activate()  # placed now: no frame shows the parts over each other
        return super().event(event)

    def _measure_narrowest(self) -> int:
        """The width with every stage gone, and room for the number of any bar."""
        for part in self.findChildren(QWidget):
            part.ensurePolished()  # the style sheet makes the buttons wider
        for stage in self._stages():
            stage(False)
        self._where.setMinimumWidth(self._width_of(re.sub(r"[\d–]+", "0000", self._bar_alone())))
        narrowest = self._needed()
        self._fit_width(self.width())
        return narrowest

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """As narrow as the bar can go, so that the window can be.

        Measured again when its parts take another size, as they do once they are styled, and
        when one comes that stays while it lasts, such as the sign of a problem.
        """
        sizes = [part.minimumSizeHint().width() for part in (self._play, self._tempo, self._mic)]
        passing = (self.imports, self._render_bar, self._problems)
        parts = (bool(self._place), *sizes, *(part.isHidden() for part in passing))
        if parts != self._measured:
            self._measured = parts
            self._narrowest = self._measure_narrowest()
        return QSize(self._narrowest, super().minimumSizeHint().height())

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt's name
        """Fit the row, and the strip over it, to the width it is given."""
        super().resizeEvent(event)
        self.strip.setGeometry(0, 0, event.size().width(), SEEK_HEIGHT)
        self._fit_width(event.size().width())
        self._share_room()

    def _tempo_applied(self) -> None:
        """Enter applies the typed tempo and lets go of the box, its number no longer selected."""
        self._tempo.lineEdit().deselect()
        self._tempo.clearFocus()

    def _connect(self) -> None:
        self._play.clicked.connect(self.play_pause)
        self._stop.clicked.connect(self.stop)
        self._tempo.valueChanged.connect(self.tempo_changed)
        self._metronome.toggled.connect(self._metronome_switched)
        self._constant.toggled.connect(self.constant_speed_toggled)
        self._loop.toggled.connect(self.loop_toggled)
        self._mic.clicked.connect(self.mic_clicked)
        self._problems.clicked.connect(
            lambda: self.problems_clicked.emit(
                bool(QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier)
            )
        )
        self._sound.toggled.connect(self._sound_switched)

    def _sound_switched(self, muted: bool) -> None:
        self.show_sound(muted)
        self.sound_toggled.emit(muted)

    # Showing state -----------------------------------------------------------------------

    def show_state(self, playing: bool, where: str) -> None:
        """Show Play (in green) or Pause for the state, and where playback is."""
        name = "pause" if playing else "play"
        if self._play.property("glyph") != name:
            self._play.setProperty("glyph", name)
            colour = theme.current().success if name == "play" else None
            self._play.setIcon(icons.icon(name, colour))
        self._place = where
        self._show_time(self._timed)

    def flash(self, text: str, milliseconds: int = 5000) -> None:
        """Show a short message for a few seconds, such as where a file was saved.

        It stands beside what a click does now, or in its place where there is no room for both.
        """
        self._message.say(text)
        self._message.show()
        self._message_timer.start(milliseconds)
        self._message_age.start()
        self._share_room()

    def _message_over(self) -> None:
        """The message has had its time."""
        self._message_timer.stop()
        self._message.hide()
        self._share_room()

    def _share_room(self) -> None:
        """Show what a click does now, unless a message needs its room."""
        room = self.width() >= ROOM_FOR_BOTH or not self.message
        self._situation.setVisible(room and bool(self.situation))

    def show_situation(self, text: str, in_hand: bool = False) -> None:
        """Say what a click on the staff does now, for as long as it does.

        A change ends an older message, which was about what came before it.

        Args:
            text: The words, or empty where there is no staff to click.
            in_hand: Whether a tool is in hand, shown in the accent colour.
        """
        if self._situation.property("armed") != in_hand:
            self._situation.setProperty("armed", in_hand)
            self._situation.style().unpolish(self._situation)
            self._situation.style().polish(self._situation)
        if text == self.situation:
            return
        self._situation.say(text)
        if self.message and self._message_age.elapsed() > SAME_MOMENT_MS:
            self._message_over()
        self._share_room()

    @property
    def situation(self) -> str:
        """What the bar says a click on the staff does now, or empty."""
        return self._situation.words

    @property
    def message(self) -> str:
        """The message shown now, or empty."""
        return "" if self._message.isHidden() else self._message.words

    def show_mic(self, state: MicState) -> None:
        """Show whether the microphone listens, is off or is muted."""
        self._mic_state = state
        current = theme.current()
        if state is MicState.MUTED:
            self._mic.setIcon(icons.icon("mic_off", current.danger))
            tip = _("Microphone muted: click to allow listening")
        elif state is MicState.LISTENING:
            self._mic.setIcon(icons.icon("mic", current.accent))
            tip = _("Listening: click to mute the microphone")
        else:
            self._mic.setIcon(icons.icon("mic"))  # the speaker's colour: both are ready
            tip = _("Microphone off: click to keep it muted")
        self._mic.setToolTip(tip)
        self._mic.setAccessibleName(tip)

    @property
    def mic_state(self) -> MicState:
        """What the microphone button shows."""
        return self._mic_state

    def show_loop(self, on: bool, bars: str = "") -> None:
        """Show the Loop button pressed or not, without emitting a signal.

        Args:
            on: Whether bars are to be repeated.
            bars: Which, in words, shown on the button: a loop is heard on every page, and its
                shading is seen only where the score shows those bars.
        """
        self._loop.blockSignals(True)
        self._loop.setChecked(on)
        self._loop.blockSignals(False)
        if bars == self._loop.text():
            return
        self._loop.setText(bars)
        told = _("Repeating: {bars}. Click to stop; Alt and a drag over the score chooses others.")
        self._loop.setToolTip(told.format(bars=bars) if bars else _(LOOP_TIP))
        self._loop.setAccessibleName(self._loop.toolTip())
        self._fit_width(self.width())
        self._share_room()

    @property
    def loop_button(self) -> QWidget:
        """The Loop button."""
        return self._loop

    def show_sound(self, muted: bool) -> None:
        """Show the speaker on or off, without emitting a signal."""
        self._sound.blockSignals(True)
        self._sound.setChecked(muted)
        self._sound.blockSignals(False)
        name = "speaker_off" if muted else "speaker"
        current = theme.current()
        colour = current.danger if muted else current.accent if self._sounding else None
        self._sound.setIcon(icons.icon(name, colour))
        if muted:
            tip = _("Sound muted: click to hear it again")
        elif self._sounding:
            tip = _("Playing sound: click to mute")
        else:
            tip = _("Sound on: click to mute")
        self._sound.setToolTip(tip)
        self._sound.setAccessibleName(tip)

    def show_sounding(self, active: bool) -> None:
        """Colour the speaker while the program makes sound: music, the metronome or the tuner."""
        if active != self._sounding:
            self._sounding = active
            self.show_sound(self._sound.isChecked())

    @property
    def sounding(self) -> bool:
        """Whether the speaker shows the program making sound."""
        return self._sounding

    def show_problems(self, count: int) -> None:
        """Show how many problems the text has; the button hides when there are none."""
        self._problems.setVisible(count > 0)
        self._problems.setText(str(count))
        self._problems.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

    @property
    def problems(self) -> int:
        """How many problems the button counts; 0 when it is hidden."""
        return int(self._problems.text() or 0) if self._problems.isVisibleTo(self) else 0

    @property
    def tempo(self) -> int:
        """The tempo, in per cent of the written tempo."""
        return self._tempo.value()

    @property
    def play_button(self) -> QWidget:
        """The Play button, for the adventure to point at."""
        return self._play

    @property
    def metronome_button(self) -> QWidget:
        """The button to the Metronome page, for the adventure to point at."""
        return self._metronome

    def _metronome_menu(self) -> QMenu:
        """The arrow of the metronome button: its page, and the bars of count-in."""
        menu = QMenu(self)
        page = menu.addAction(_("Open the Metronome page (Ctrl+4)"))
        page.triggered.connect(self.metronome_page_requested)
        bars = menu.addMenu(_("Count-in before playing"))
        group = QActionGroup(bars)
        for count in range(LONGEST_COUNT_IN + 1):
            words = n_("{bars} bar", "{bars} bars", count)
            text = _("Off") if not count else words.format(bars=count)
            action = bars.addAction(text)
            action.setCheckable(True)
            action.triggered.connect(
                lambda _on=False, count=count: self.count_in_chosen.emit(count)
            )
            group.addAction(action)
            self._count_ins.append(action)
        menu.addSeparator()
        menu.addAction(self._ghost_row(menu))
        menu.aboutToShow.connect(lambda: self.ghost_previewed.emit(True))
        menu.aboutToHide.connect(lambda: self.ghost_previewed.emit(False))
        return menu

    def _ghost_row(self, menu: QMenu) -> QWidgetAction:
        """The metronome behind the score: whether it shows, and its size.

        They stand in the menu itself, which stays open meanwhile: the score is in sight behind it.
        """
        self._ghost_size.setRange(SMALLEST, LARGEST)
        self._ghost_size.setMinimumWidth(110)
        self._ghost_size.setAccessibleName(_("Size of the metronome behind the score"))
        self._ghost_size.setToolTip(_("Size of the metronome behind the score"))
        self._ghost.toggled.connect(self._ghost_size.setEnabled)
        for changed in (self._ghost.toggled, self._ghost_size.valueChanged):
            changed.connect(
                lambda _value: self.ghost_chosen.emit(
                    self._ghost.isChecked(), self._ghost_size.value()
                )
            )
        held = QWidget(menu)
        column = QVBoxLayout(held)
        column.setContentsMargins(12, 4, 12, 6)
        column.addWidget(self._ghost)
        row = QHBoxLayout()
        row.addWidget(QLabel(_("Size")))
        row.addWidget(self._ghost_size, 1)
        column.addLayout(row)
        action = QWidgetAction(menu)
        action.setDefaultWidget(held)
        return action

    def show_ghost(self, shown: bool, percent: int) -> None:
        """Show the stored choices of the metronome behind the score, without a signal."""
        for widget in (self._ghost, self._ghost_size):
            widget.blockSignals(True)
        self._ghost.setChecked(shown)
        self._ghost_size.setValue(percent)
        self._ghost_size.setEnabled(shown)
        for widget in (self._ghost, self._ghost_size):
            widget.blockSignals(False)

    def _metronome_switched(self, on: bool) -> None:
        self.show_metronome(on)
        self.metronome_toggled.emit(on)

    def show_metronome(self, on: bool) -> None:
        """Show the metronome on (pressed, in the accent colour) or off, without a signal."""
        self._metronome.blockSignals(True)
        self._metronome.setChecked(on)
        self._metronome.blockSignals(False)
        if not self.swinging:  # one icon: the pendulum, upright while it does not swing
            self.pendulum.set_swing(None)
            self._metronome.setIcon(QIcon(self._pendulum_picture()))
        tip = (
            _("The metronome ticks: click to stop it (its page: the arrow, or Ctrl+4)")
            if on
            else _("Start the metronome (its page and the count-in: the arrow, or Ctrl+4)")
        )
        self._metronome.setToolTip(tip)
        self._metronome.setAccessibleName(tip)

    def show_count_in(self, bars: int) -> None:
        """Tick the count-in the arrow's menu offers, without a signal."""
        if 0 <= bars < len(self._count_ins):
            self._count_ins[bars].setChecked(True)

    @property
    def metronome_on(self) -> bool:
        """Whether the metronome button shows the metronome on."""
        return self._metronome.isChecked()

    @property
    def tempo_box(self) -> QWidget:
        """The tempo box, for the adventure to point at."""
        return self._tempo

    def set_swing(self, swing: Swing | None, visible: bool, side: float = 1.0) -> None:
        """Swing the pendulum of the metronome button's icon, or stand it upright."""
        if not visible and not self.swinging:
            return  # already upright
        self.swinging = visible
        self.pendulum.set_swing(swing if visible else None, side=side)
        self._metronome.setIcon(QIcon(self._pendulum_picture()))

    def _pendulum_picture(self) -> QPixmap:
        """The small pendulum where it is now, drawn at the button's icon size."""
        ratio = self.devicePixelRatioF()
        size = self._metronome.iconSize()
        self.pendulum.setFixedSize(size)
        picture = QPixmap(size * ratio)
        picture.setDevicePixelRatio(ratio)
        picture.fill(Qt.GlobalColor.transparent)
        self.pendulum.render(
            picture,
            renderFlags=QWidget.RenderFlag.DrawChildren,  # no background behind it
        )
        return picture

    def show_constant_speed(self, constant: bool) -> None:
        """Show the stored constant-speed switch without emitting a signal for it."""
        self._constant.blockSignals(True)
        self._constant.setChecked(constant)
        self._constant.blockSignals(False)

    def _fit_tempo(self) -> None:
        """Make the Tempo box just wide enough for its longest value, "400 %".

        The box's own padding, the text margin and the two arrows are added to the text.
        """
        text = self._tempo.fontMetrics().horizontalAdvance(f"{TEMPO_RANGE[1]} %")
        self._tempo.setFixedWidth(text + TEMPO_BOX_EXTRA)

    def refresh_icons(self) -> None:
        """Draw the icons again in the colours of a new theme."""
        self._play.setProperty("glyph", None)
        self._stop.setIcon(icons.icon("stop"))
        self._loop.setIcon(icons.icon("loop"))
        self.show_metronome(self._metronome.isChecked())
        self._problems.setIcon(icons.icon("warning", theme.current().warning))
        self.show_mic(self._mic_state)
        self.show_sound(self._sound.isChecked())
        self._fit_tempo()  # the font may have changed with the theme
