"""The stage of a video: the real main window, a clock that moves by frames, and a camera.

Nothing here is a mock-up. The window is the program's own, its player runs on a clock that
only moves when a frame is drawn, and the tuner reads a synthetic microphone through the real
listener and pitch tracker. What the program would have sent to the sound card is written
down instead, and replayed through its own synthesiser to make the sound of the clip.

Imported only by :mod:`tools.videos`, when a clip is made: it needs PySide6 and sets up
temporary settings, exactly as ``tools/screenshots.py`` does.
"""

from __future__ import annotations

import atexit
import math
import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from tools import screenshots as shots
from tools import video_actions
from tools.videos import CARD_SECONDS, FPS, INTRO_AT, PAUSE, RATE, SIZE, Script, start_encoder

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt  # isort: skip
from PySide6.QtGui import QColor, QFont, QImage, QKeyEvent, QMouseEvent, QPainter, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QAbstractButton, QApplication, QWidget

from euterpes import APP_NAME, settings
from euterpes.dsp.pitch import YinTracker
from euterpes.dsp.synth import AdditiveSynth
from euterpes.dsp.tone import ReferenceTone
from euterpes.paths import resource_path
from euterpes.services.listening import Listener
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui import theme
from euterpes.ui.score_view import load_music_font

atexit.register(shutil.rmtree, shots.TMP, True)

BLOCK = RATE // FPS
"""Samples of sound for one frame of picture."""
FADE_FRAMES = 12
"""How long the title card takes to give way to the program."""
LYRE = Path(__file__).with_name("lyre.svg")


class Clock:
    """A clock that moves only when asked, so playback follows the frames exactly."""

    def __init__(self, now: float = 100.0) -> None:
        self.time = now

    def now(self) -> float:
        """The time, in seconds."""
        return self.time

    def advance(self, seconds: float) -> None:
        """Let time pass."""
        self.time += seconds


class EventSynth:
    """Takes the notes the program would sound and writes them down, with the time asked."""

    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self.calls: list[tuple[float, str, tuple[Any, ...]]] = []

    def _add(self, kind: str, *args: Any) -> None:
        self.calls.append((self._clock.now(), kind, args))

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        """Written down."""
        self._add("note_on", pitch, velocity, channel, at)

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        """Written down."""
        self._add("note_off", pitch, channel, at)

    def click(self, accent: bool, at: float) -> None:
        """Written down."""
        self._add("click", accent, at)

    def silence(self) -> None:
        """Written down."""
        self._add("silence")

    def use_sounds(self, sounds: Any) -> None:
        """Nothing: the notes written down are rendered in the program's own sound."""


class SweepInput:
    """A microphone that hears one steady note, whose pitch the clip moves."""

    sample_rate = RATE

    def __init__(self) -> None:
        self._callback: Callable[[np.ndarray, float], None] | None = None
        self._phase = 0.0
        self._time = 0.0
        self.frequency: float | None = None
        """What is being played to it, in hertz, or None for silence."""

    def names(self) -> list[str]:
        """No microphone to choose between."""
        return []

    def choose(self, name: str) -> None:
        """There is only this one."""

    def start(self, on_block: Callable[[np.ndarray, float], None]) -> None:
        """Begin delivering sound."""
        self._callback = on_block

    def stop(self) -> None:
        """Stop delivering sound."""
        self._callback = None

    def pump(self) -> np.ndarray:
        """Deliver one frame of sound to the listener, and return it for the soundtrack."""
        if self.frequency is None:
            samples = np.zeros(BLOCK, dtype=np.float32)
        else:
            step = 2 * math.pi * self.frequency / RATE
            phases = self._phase + step * np.arange(BLOCK)
            self._phase = float((phases[-1] + step) % (2 * math.pi))
            samples = sum(  # a bowed string: a few partials
                amp * np.sin(phases * n) for n, amp in ((1, 0.5), (2, 0.25), (3, 0.12))
            ).astype(np.float32)
        if self._callback is not None:
            self._callback(samples, self._time)
        self._time += BLOCK / RATE
        return samples if self._callback is not None else np.zeros(BLOCK, dtype=np.float32)


@dataclass(slots=True)
class Rendered:
    """What a clip made: its length, the starts of its steps, its sound, and its poster."""

    seconds: float
    step_starts: list[float]
    music: np.ndarray
    extra: np.ndarray
    poster: QImage


@dataclass(slots=True)
class Stage:
    """Everything an action may use to show something: the window and the means to act."""

    app: QApplication
    window: Any
    clock: Clock
    synth: EventSynth
    mic: SweepInput
    tone: ReferenceTone
    sink: Any
    lead: int
    mouse: QPointF | None = None
    ripple: int | None = None
    frames: int = 0
    budget: int = 0
    chunks: list[np.ndarray] = field(default_factory=list)
    started: float = 0.0
    last: Any = None

    # Time ---------------------------------------------------------------------------------

    def remaining(self) -> float:
        """Seconds left of the step's narration, for actions that spread themselves over it."""
        return max(self.budget - self.frames, 0) / FPS

    def wait(self, seconds: float, each: Callable[[float], None] | None = None) -> None:
        """Let time pass, drawing frames. ``each`` gets how far along it is, from 0 to 1."""
        count = max(round(seconds * FPS), 1)
        for index in range(count):
            if each is not None:
                each((index + 1) / count)
            self.frame()

    def frame(self) -> None:
        """Move the clock on by one frame, run the program for it, and film it."""
        self.clock.advance(1 / FPS)
        heard = self.mic.pump()
        self.window._tick()
        self.app.processEvents()
        self.chunks.append(heard + self.tone.render(BLOCK))
        self.film()
        self.frames += 1

    def film(self) -> None:
        """Draw the window and the pointer, and hand the picture to the encoder."""
        image = self.picture()
        if self.mouse is not None:
            self._pointer(image)
        if self.ripple is not None:
            self.ripple = self.ripple + 1 if self.ripple < 14 else None
        write_frame(self.sink, image)
        self.last = image

    def picture(self) -> QImage:
        """The window as it is now, at the size of the video."""
        image = self.window.grab().toImage().convertToFormat(QImage.Format.Format_RGB888)
        if image.size().width() != SIZE[0] or image.size().height() != SIZE[1]:
            image = image.scaled(
                SIZE[0], SIZE[1], Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )  # fmt: skip
        return image

    # The pointer --------------------------------------------------------------------------

    def _pointer(self, image: QImage) -> None:
        assert self.mouse is not None
        accent = theme.current().q("accent")
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.ripple is not None:
            fade = 1 - self.ripple / 14
            ring = QColor(accent)
            ring.setAlphaF(0.75 * fade)
            painter.setPen(QPen(ring, 3))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            radius = 14 + 26 * (1 - fade)
            painter.drawEllipse(self.mouse, radius, radius)
        fill = QColor(accent)
        fill.setAlpha(120)
        painter.setPen(QPen(QColor(255, 255, 255, 230), 2))
        painter.setBrush(fill)
        painter.drawEllipse(self.mouse, 13, 13)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 240))
        painter.drawEllipse(self.mouse, 3, 3)
        painter.end()

    def point(self, widget: QWidget, across: float = 0.5, down: float = 0.5) -> QPointF:
        """A place in a widget, as a share of its width and height, in window coordinates."""
        local = QPoint(round(widget.width() * across), round(widget.height() * down))
        return QPointF(widget.mapTo(self.window, local))

    def move_to(self, target: QPointF, seconds: float = 0.6) -> None:
        """Slide the pointer to a place, easing in and out."""
        if self.mouse is None:
            self.mouse = QPointF(SIZE[0] * 0.6, SIZE[1] * 0.85)
        start = self.mouse

        def step(progress: float) -> None:
            eased = progress * progress * (3 - 2 * progress)
            self.mouse = start + (target - start) * eased

        self.wait(seconds, step)

    def pulse(self) -> None:
        """Show a ring where the pointer acts."""
        self.ripple = 0

    def click(self, widget: QWidget, across: float = 0.5, down: float = 0.5) -> None:
        """Move to a button, press it, and let the program answer."""
        self.move_to(self.point(widget, across, down))
        self.pulse()
        assert isinstance(widget, QAbstractButton)
        widget.click()
        self.wait(0.35)

    # Mouse and keys on a widget -------------------------------------------------------------

    def send_mouse(
        self,
        widget: QWidget,
        kind: QEvent.Type,
        local: QPointF,
        buttons: Qt.MouseButton,
        modifiers: Qt.KeyboardModifier = Qt.KeyboardModifier.NoModifier,
    ) -> None:
        """Deliver a mouse event to a widget, as the window system would."""
        button = (
            Qt.MouseButton.LeftButton if kind != QEvent.Type.MouseMove else Qt.MouseButton.NoButton
        )
        event = QMouseEvent(kind, local, widget.mapToGlobal(local), button, buttons, modifiers)
        self.app.sendEvent(widget, event)

    def window_point(self, widget: QWidget, local: QPointF) -> QPointF:
        """A point of a widget in window coordinates."""
        return QPointF(widget.mapTo(self.window, local.toPoint()))

    def press(
        self, widget: QWidget, local: QPointF, modifiers=Qt.KeyboardModifier.NoModifier
    ) -> None:  # type: ignore[no-untyped-def]
        """Move to a point of a widget and press the left button there."""
        self.move_to(self.window_point(widget, local))
        self.pulse()
        self.send_mouse(
            widget, QEvent.Type.MouseButtonPress, local, Qt.MouseButton.LeftButton, modifiers
        )
        self.wait(0.15)

    def drag(
        self, widget: QWidget, to: QPointF, seconds: float, modifiers=Qt.KeyboardModifier.NoModifier
    ) -> None:  # type: ignore[no-untyped-def]
        """With the button held, move to a point of the widget, a frame at a time."""
        assert self.mouse is not None
        start = self.mouse
        target = self.window_point(widget, to)

        def step(progress: float) -> None:
            eased = progress * progress * (3 - 2 * progress)
            self.mouse = start + (target - start) * eased
            local = QPointF(widget.mapFrom(self.window, self.mouse.toPoint()))
            self.send_mouse(
                widget, QEvent.Type.MouseMove, local, Qt.MouseButton.LeftButton, modifiers
            )

        self.wait(seconds, step)

    def release(self, widget: QWidget, modifiers=Qt.KeyboardModifier.NoModifier) -> None:  # type: ignore[no-untyped-def]
        """Let go of the left button where the pointer is."""
        assert self.mouse is not None
        local = QPointF(widget.mapFrom(self.window, self.mouse.toPoint()))
        self.send_mouse(
            widget, QEvent.Type.MouseButtonRelease, local, Qt.MouseButton.NoButton, modifiers
        )
        self.wait(0.3)

    def key(
        self, widget: QWidget, key: Qt.Key, modifiers=Qt.KeyboardModifier.NoModifier, text: str = ""
    ) -> None:  # type: ignore[no-untyped-def]
        """Press and release a key on a widget."""
        for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            self.app.sendEvent(widget, QKeyEvent(kind, key, modifiers, text))
        self.wait(0.25)


def write_frame(sink: Any, image: QImage) -> None:
    """Send one picture to ffmpeg as raw RGB."""
    width, height = image.width(), image.height()
    data = bytes(image.constBits())
    stride = image.bytesPerLine()
    if stride != width * 3:
        rows = [data[row * stride : row * stride + width * 3] for row in range(height)]
        data = b"".join(rows)
    sink.stdin.write(data[: width * height * 3])


# The title card -----------------------------------------------------------------------------


def card_image(title: str) -> QImage:
    """The title card: the lyre, the title, and the name of the program."""
    colours = theme.current()
    image = QImage(SIZE[0], SIZE[1], QImage.Format.Format_RGB888)
    image.fill(colours.q("window"))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer = QSvgRenderer(str(LYRE))
    renderer.render(painter, QRectF(SIZE[0] / 2 - 80, 170, 160, 160))
    painter.setPen(colours.q("text"))
    painter.setFont(theme.ui_font(34, QFont.Weight.DemiBold))
    painter.drawText(
        QRectF(80, 360, SIZE[0] - 160, 80),
        Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
        title,
    )
    painter.setPen(colours.q("accent"))
    painter.setFont(theme.ui_font(18, QFont.Weight.Medium))
    painter.drawText(QRectF(80, 450, SIZE[0] - 160, 40), Qt.AlignmentFlag.AlignCenter, APP_NAME)
    painter.end()
    return image


def play_card(stage: Stage, script: Script, frames: int) -> None:
    """Show the title card, then let the program come through."""
    card = card_image(script.title)
    first = stage.picture()
    for index in range(frames):
        image = first.copy()
        painter = QPainter(image)
        left = frames - index
        painter.setOpacity(min(left / FADE_FRAMES, 1.0))
        painter.drawImage(0, 0, card)
        painter.end()
        write_frame(stage.sink, image)


# Setting the stage ----------------------------------------------------------------------------


def prepare_settings(script: Script) -> None:
    """The same settings for every clip, whatever an earlier clip left behind."""
    settings.put(settings.THEME, script.theme)
    settings.put(settings.TEXT_PANEL, True)
    settings.put(settings.PRACTICE_SETUP, True)  # its switches are clicked by the clips
    settings.put(settings.PRACTICE_MODE, "wait")
    settings.put(settings.PRACTICE_INPUT, "keyboard")
    settings.put(settings.PRACTICE_HEAR_PART, False)
    settings.put(settings.PRACTICE_ECHO, True)
    settings.put(settings.PRACTICE_OCTAVE_FREE, False)
    for key in (settings.PRACTICE_SHADOW, settings.PRACTICE_PULSE, settings.PRACTICE_BARS):
        settings.put(key, False)
    settings.put(settings.COUNT_IN_BARS, 0)
    settings.put(settings.SOUND_MUTED, False)
    settings.put(settings.TUTORIAL_STATE, "declined")
    settings.put(settings.UPDATE_CHECK, False)
    settings.put(settings.LIBRARY_AUDIO, 99)  # no audio to render for the pictures
    if not settings.get(settings.LIBRARY_PATH):
        settings.put(settings.LIBRARY_PATH, str(shots.demo_library()))
    shots.demo_sessions()


def start_text(script: Script) -> str:
    """The LilyPond text a clip begins with."""
    from euterpes.ui.main_window import welcome_text

    if script.text is not None:
        return script.text
    if script.piece is not None:
        return Path(resource_path("library_seed", script.piece, f"{script.piece}.ly")).read_text(
            encoding="utf-8"
        )
    return welcome_text()


def build(script: Script, sink: Any, lead: int) -> Stage:
    """The window of a clip, shown, with its player and microphone on the stage's clock."""
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.window_parts import Outside

    app = QApplication.instance() or QApplication(["videos"])
    assert isinstance(app, QApplication)
    prepare_settings(script)
    theme.apply_theme(app, script.theme)
    clock, synth, mic, tone = Clock(), None, SweepInput(), ReferenceTone()
    synth = EventSynth(clock)
    listener = Listener(mic, YinTracker(mic.sample_rate), clock)
    window = MainWindow(
        Session(start_text(script)),
        Player(clock, synth),
        load_music_font(),
        Outside(listener=listener, tone=tone),
    )
    window._ticker.stop()  # frames are the only ticks
    window.resize(*SIZE)
    window.show()
    shots.settle(app, 500)
    window._view.set_zoom(float(video_actions.ZOOM))
    window.tutorial.hide()
    shots.settle(app, 200)
    return Stage(app, window, clock, synth, mic, tone, sink, lead, started=clock.now())


# Replaying the music ---------------------------------------------------------------------------


def render_music(stage: Stage, frames: int) -> np.ndarray:
    """The sound of everything the program played, through its own synthesiser."""
    synth = AdditiveSynth(RATE)
    out = np.zeros(frames * BLOCK, dtype=np.float32)
    calls = stage.synth.calls
    shift = stage.lead / FPS - stage.started - 1 / FPS
    upcoming = 0
    for index in range(frames):
        until = (index + 1) / FPS
        while upcoming < len(calls) and calls[upcoming][0] + shift < until:
            _at, kind, args = calls[upcoming]
            upcoming += 1
            if kind == "silence":
                synth.silence()
            else:
                *rest, when = args
                getattr(synth, kind)(*rest, when + shift)
        out[index * BLOCK : (index + 1) * BLOCK] = synth.render(BLOCK)
    return out


# A whole clip ----------------------------------------------------------------------------------


def run_step(stage: Stage, step: Any, seconds: float) -> None:
    """Do one step's action while its words are spoken, then pause."""
    stage.budget = stage.frames + round((seconds + PAUSE) * FPS)
    video_actions.ACTIONS[step.action](stage, **step.args)
    left = stage.budget - stage.frames
    if left > 0:
        stage.wait(left / FPS)


def render(script: Script, lengths: list[float], silent: Path) -> Rendered:
    """Film a clip into a silent MP4 and work out its sound.

    Args:
        script: What to show and say.
        lengths: How long each spoken piece is: the intro first, then each step.
        silent: Where to write the picture.
    """
    card_frames = math.ceil(max(CARD_SECONDS, INTRO_AT + lengths[0] + 0.6) * FPS)
    encoder = start_encoder(silent)
    stage = build(script, encoder, card_frames)
    stage.window._view.set_cursor(None)
    play_card(stage, script, card_frames)
    stage.started = stage.clock.now()
    starts: list[float] = []
    poster = stage.picture()
    for index, (step, seconds) in enumerate(zip(script.steps, lengths[1:], strict=True)):
        starts.append((card_frames + stage.frames) / FPS)
        run_step(stage, step, seconds)
        if index == script.poster_step:
            poster = stage.last.copy()
    assert encoder.stdin is not None
    encoder.stdin.close()
    encoder.wait()
    total = card_frames + stage.frames
    music = render_music(stage, total)
    extra = np.concatenate([np.zeros(card_frames * BLOCK, dtype=np.float32), *stage.chunks])
    stage.window._session.set_text(stage.window._session._saved)
    stage.window.close()
    shots.settle(stage.app, 100)
    return Rendered(total / FPS, starts, music, extra[: total * BLOCK], poster)
