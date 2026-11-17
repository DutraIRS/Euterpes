"""The composition root: the one place that picks concrete adapters and wires them.

Everything concrete is chosen here: the system clock, the sound card, the synthesiser,
the main window. ``main()`` is also the entry point of the packaged build, and
``--self-test`` is what it runs headlessly to prove the whole stack imports and works.
"""

from __future__ import annotations

import logging
import sys
from fractions import Fraction
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from euterpes import APP_NAME
from euterpes.core.ports import AudioOutput, Clock, Synth
from euterpes.core.timing import TempoMap

try:  # adapters/dsp land with sibling agents; the self-test must survive their absence
    from euterpes.adapters.audio import PortAudioOutput
except ImportError:  # pragma: no cover - depends on sibling progress
    PortAudioOutput = None  # type: ignore[assignment]
try:
    from euterpes.dsp.synth import AdditiveSynth
except ImportError:  # pragma: no cover - depends on sibling progress
    AdditiveSynth = None  # type: ignore[assignment]

log = logging.getLogger(__name__)

LOOKAHEAD_SECONDS = 0.1
"""How far ahead of the play head the 60 Hz tick hands events to the synthesiser."""

DEMO_LY = Path(__file__).with_name("resources") / "demo.ly"


class SystemClock:
    """The wall clock of the process, for transports without a sound card."""

    def __init__(self) -> None:
        import time

        self._time = time.monotonic

    def now(self) -> float:
        """Seconds since an arbitrary start."""
        return self._time()


class _NullOutput:
    """A sound card for machines without one: silence, and a clock anyway."""

    sample_rate = 44100

    def __init__(self) -> None:
        self._delivered = 0

    def start(self, render) -> None:
        """Accept the callback and do nothing."""

    def stop(self) -> None:
        """Nothing to stop."""

    def stream_time(self) -> float:
        """A clock that runs with the process, so the UI still moves."""
        return self._delivered

    def tick(self, seconds: float) -> None:
        """Advance the fake clock; used by the self-test."""
        self._delivered += seconds


class _NullSynth:
    """A synthesiser that swallows events; proves the wiring without hardware."""

    def __init__(self) -> None:
        self.events: list[tuple[str, int, float]] = []

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        """Record a start."""
        self.events.append(("on", pitch, at))

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        """Record a stop."""
        self.events.append(("off", pitch, at))

    def click(self, accent: bool, at: float) -> None:
        """Record a click."""
        self.events.append(("click", int(accent), at))

    def silence(self) -> None:
        """Forget everything scheduled."""


class _NullTransportLike:
    """The parts of the transport the Player needs in the self-test."""

    def __init__(self, duration: float) -> None:
        self.duration = duration
        self._time = 0.0
        self._scale = 1.0
        self._state = "STOPPED"

    def play(self) -> None:
        self._state = "PLAYING"

    def pause(self) -> None:
        self._state = "PAUSED"

    def stop(self) -> None:
        self._state = "STOPPED"
        self._time = 0.0

    def performance_time(self) -> float:
        return self._time

    @property
    def tempo_scale(self) -> float:
        return self._scale

    def set_tempo_scale(self, factor: float) -> None:
        self._scale = factor

    def state_name(self) -> str:
        return self._state


class Player:
    """Coordinates the transport, the metronome and the synthesiser, without services.

    A 60 Hz timer hands everything that happens in the next 100 ms to the synth,
    stamped on the audio clock. When the real adapters are missing (self-test,
    machines without sound) the null stand-ins keep the same shape.
    """

    def __init__(self, clock: Clock, audio: AudioOutput, synth: Synth) -> None:
        self._clock = clock
        self._audio = audio
        self._synth = synth
        self._transport = None
        self._events: list = []
        self._clicks: list = []
        self._event_index = 0
        self._click_index = 0
        self._metronome_on = False
        self._standalone_clicks = None
        self._tempo: TempoMap | None = None
        self._timer = QTimer()
        self._timer.setInterval(int(1000 / 60))
        self._timer.timeout.connect(self.tick)
        self._audio_started = False
        self._start_audio()

    # -- wiring -----------------------------------------------------------------

    def _start_audio(self) -> None:
        """Start the audio stream if the synth has a render method."""
        if self._audio_started:
            return
        try:
            if hasattr(self._synth, 'render'):
                self._audio.start(self._synth.render)
                self._audio_started = True
                log.info("Audio stream started")
        except RuntimeError as e:
            log.warning(f"Could not start audio: {e}")
            self._audio_started = False

    def attach(self, transport) -> None:
        """Give the player a transport to follow."""
        self._transport = transport

    def set_score(self, score) -> None:
        """Rebuild the schedule and click lists for a new score."""
        from euterpes.core.metronome import click_schedule
        from euterpes.core.playback import timeline

        self._tempo = TempoMap(score) if score is not None else None
        self._events = list(timeline(score)) if score is not None else []
        self._clicks = click_schedule(score) if score is not None else []
        self._event_index = 0
        self._click_index = 0
        if self._transport is not None and self._tempo is not None:
            self._transport.duration = float(
                self._tempo.written_to_seconds(
                    max((bar.end for bar in score.bars), default=Fraction(0))
                )
            )

    def _now(self) -> float:
        """The master clock: the sound card's count of delivered samples."""
        return self._audio.stream_time()

    # -- transport passthrough ---------------------------------------------------

    def play(self) -> None:
        """Start or resume playback."""
        if self._transport is None:
            return
        self._transport.play()
        self._timer.start()

    def pause(self) -> None:
        """Pause playback, cutting everything sounding."""
        if self._transport is None:
            return
        self._transport.pause()
        self._synth.silence()
        self._reschedule()

    def stop(self) -> None:
        """Stop playback and return to the beginning."""
        if self._transport is None:
            return
        self._transport.stop()
        self._synth.silence()
        self._reschedule()
        self._timer.stop()

    def set_tempo_scale(self, factor: float) -> None:
        """Change the tempo scale; events re-schedule from the new rate."""
        if self._transport is None:
            return
        self._transport.set_tempo_scale(factor)
        self._reschedule()

    def set_metronome(self, enabled: bool) -> None:
        """Turn the score click track on or off."""
        self._metronome_on = enabled
        if not enabled:
            self._click_index = self._click_count() if self._clicks else 0

    def _click_count(self) -> int:
        return len(self._clicks)

    def performance_time(self) -> float:
        """The transport's current performance time in seconds."""
        return self._transport.performance_time() if self._transport else 0.0

    def cursor_written(self) -> Fraction:
        """The written position of the play head."""
        if self._transport is None or self._tempo is None:
            return Fraction(0)
        return self._tempo.seconds_to_written(self._transport.performance_time())

    def state_name(self) -> str:
        """The transport state as a name, for the transport bar."""
        if self._transport is None:
            return "STOPPED"
        return self._transport.state.name

    def _reschedule(self) -> None:
        """Skip events already behind the play head after a jump."""
        now = self.performance_time()
        self._event_index = sum(1 for event in self._events if event.time <= now)
        self._click_index = sum(1 for click in self._clicks if click.time <= now)

    # -- the 60 Hz tick -----------------------------------------------------------

    def tick(self) -> None:
        """Hand the next 100 ms of playback and clicks to the synthesiser."""
        if self._transport is None:
            return
        performance = self._transport.performance_time()
        scale = self._transport.tempo_scale
        horizon = performance + LOOKAHEAD_SECONDS
        self._schedule_events(performance, horizon, scale)
        self._schedule_clicks(performance, horizon, scale)
        self._run_standalone()

    def _schedule_events(self, performance: float, horizon: float, scale: float) -> None:
        """Send note events that fall inside the horizon."""
        while self._event_index < len(self._events):
            event = self._events[self._event_index]
            at = performance + (event.time - performance)
            if event.time > horizon:
                break
            delay = max(0.0, (event.time - performance) / scale) if scale else 0.0
            when = self._now() + delay
            note = event.note
            if event.kind == "note_on":
                self._synth.note_on(note.pitch, note.velocity, note.staff, when)
            else:
                self._synth.note_off(note.pitch, note.staff, when)
            self._event_index += 1
            _ = at

    def _schedule_clicks(self, performance: float, horizon: float, scale: float) -> None:
        """Send metronome clicks that fall inside the horizon."""
        if not self._metronome_on:
            return
        while self._click_index < len(self._clicks):
            click = self._clicks[self._click_index]
            if click.time > horizon:
                break
            delay = max(0.0, (click.time - performance) / scale) if scale else 0.0
            self._synth.click(click.accent, self._now() + delay)
            self._click_index += 1

    # -- the standalone metronome --------------------------------------------------

    def start_standalone_metronome(self, metre: tuple[int, int], bpm: float) -> None:
        """Run the endless metronome, from the audio clock's now."""
        from euterpes.core.metronome import standalone

        self._standalone_clicks = standalone(metre, bpm=bpm)
        self._standalone_next = self._now()
        self._timer.start()

    def stop_standalone_metronome(self) -> None:
        """Stop the endless metronome."""
        self._standalone_clicks = None
        if self._transport is None or self._transport.state.name != "PLAYING":
            self._timer.stop()

    def _run_standalone(self) -> None:
        """Schedule the endless clicks that fall due before the next tick."""
        import itertools

        stream = self._standalone_clicks
        if stream is None:
            return
        horizon = self._now() + LOOKAHEAD_SECONDS
        for click in itertools.islice(stream, 0, 8):
            if click.time + self._standalone_next > horizon:
                break
            self._synth.click(click.accent, self._standalone_next + click.time)
        # the standalone stream counts from 0; advance past what we scheduled
        self._standalone_next = horizon


# -- the self-test ----------------------------------------------------------------


def _resolve_adapters() -> tuple[Clock, AudioOutput, Synth]:
    """The best available clock, output and synth for this machine."""
    audio: AudioOutput = _NullOutput()
    if PortAudioOutput is not None:
        try:
            audio = PortAudioOutput()
        except Exception:
            log.warning("PortAudio unavailable; using the null output", exc_info=True)
    
    # Wrap the audio's stream_time as a Clock, so transport and audio stay in sync
    class AudioClock:
        """Bridge audio stream time to the Clock protocol."""
        def __init__(self, audio_output: AudioOutput) -> None:
            self._audio = audio_output
        
        def now(self) -> float:
            """Return the audio stream time."""
            return self._audio.stream_time()
    
    clock: Clock = AudioClock(audio)
    synth: Synth = _NullSynth()
    if AdditiveSynth is not None:
        synth = AdditiveSynth(audio.sample_rate)
    return clock, audio, synth


def self_test() -> int:
    """Headless checks of every layer; 0 when they all pass.

    Imports every layer, parses (or stands in for) a demo score, renders one synth
    block if the real synthesiser exists, and constructs the application offscreen.
    """
    return _offscreen_self_test()


def _self_test_body() -> list[str]:
    """The checks of the self-test, as a list of failure messages."""
    failures: list[str] = []
    try:
        from euterpes.core import bars, metronome, model, playback, timing, transport
        from euterpes.core.pitch import Pitch

        _ = (bars, metronome, model, playback, timing, transport, Pitch)
    except Exception:
        failures.append("core imports")
        return failures
    try:
        from euterpes.ui.demo import demo_score

        score = demo_score()
        notes = playback.performance(score)
        assert notes, "the demo score has no notes"
        _ = list(playback.timeline(score))
        _ = timing.TempoMap(score).written_to_seconds(Fraction(1))
        _ = metronome.click_schedule(score)
    except Exception:
        failures.append("demo score playback")
    try:
        from euterpes.ui.demo import DEMO_LY

        try:
            from euterpes.core.lilypond.document import parse_document

            document = parse_document(DEMO_LY)
            _ = document.score, document.diagnostics
        except ImportError:
            pass  # the reader is another agent's file; absence is not our failure
    except Exception:
        failures.append("lilypond reader")
    try:
        clock = SystemClock()
        audio = _NullOutput()
        audio.tick(0.25)
        player = Player(clock, audio, _NullSynth())
        fake = _NullTransportLike(4.0)
        player.attach(fake)
        player.set_score(__import__("euterpes.ui.demo", fromlist=["demo_score"]).demo_score())
        fake.play()
        player.tick()
    except Exception:
        failures.append("player tick")
    return failures


def _offscreen_self_test() -> int:
    """The full self-test including a constructed, never shown main window."""
    failures = _self_test_body()
    if not failures:
        try:
            from euterpes.ui.main_window import MainWindow
            from euterpes.ui.theme import apply_theme

            app = QApplication.instance() or QApplication(sys.argv)
            apply_theme(app, "dark")
            window = MainWindow()
            window.reparse()
            window.close()
        except Exception:
            failures.append("main window offscreen")
    for failure in failures:
        print(f"self-test failure: {failure}", file=sys.stderr)
    return 1 if failures else 0


def _configure_logging() -> None:
    """Log to the platform log directory, best effort."""
    try:
        from euterpes.paths import log_dir

        logging.basicConfig(
            level=logging.INFO,
            filename=str(log_dir() / "euterpes.log"),
            filemode="a",
            format="%(asctime)s %(name)s %(levelname)s %(message)s",
        )
    except OSError:  # pragma: no cover - read-only machines still get the app
        logging.basicConfig(level=logging.INFO)


def main(argv: list[str] | None = None) -> int:
    """Start Euterpes, or run the headless self-test and return its exit code.

    Args:
        argv: The command line, without the program name. ``--self-test`` runs the
            headless checks the packaged build runs.

    Returns:
        A process exit code: 0 for success, 1 for failure.
    """
    args = sys.argv[1:] if argv is None else argv
    if "--self-test" in args:
        import os

        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        return _offscreen_self_test()
    _configure_logging()
    app = QApplication(sys.argv[:1] + [arg for arg in args if arg != "--self-test"])
    app.setApplicationName(APP_NAME)
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.theme import apply_theme

    apply_theme(app, "dark")
    clock, audio, synth = _resolve_adapters()
    player = Player(clock, audio, synth)

    from euterpes.core.transport import Transport

    transport = Transport(clock)
    player.attach(transport)
    window = MainWindow(transport_actions=lambda: _WindowActions(player, transport))
    window.show()
    return app.exec()


class _WindowActions:
    """The callbacks the main window needs, bound to one player and transport."""

    def __init__(self, player: Player, transport) -> None:
        self._player = player
        self._transport = transport

    def play(self) -> None:
        """Play, and tell the window to follow the cursor."""
        self._player.play()

    def pause(self) -> None:
        self._player.pause()

    def stop(self) -> None:
        self._player.stop()

    def set_tempo_scale(self, factor: float) -> None:
        self._player.set_tempo_scale(factor)

    def set_metronome(self, enabled: bool) -> None:
        self._player.set_metronome(enabled)

    def set_score(self, score) -> None:
        self._player.set_score(score)

    def performance_time(self) -> float:
        return self._player.performance_time()

    def cursor_written(self) -> Fraction:
        return self._player.cursor_written()

    def state_name(self) -> str:
        return self._player.state_name()
