"""Playing a score: the transport, the synthesiser and the metronome on one clock.

The interface calls :meth:`Player.tick` about sixty times a second. Everything else answers at
once: where playback is, whether it plays. Nothing here touches a sound card or a window: the
clock and the synthesiser come in through their ports.
"""

from __future__ import annotations

from collections.abc import Collection
from fractions import Fraction

from euterpes.core.metronome import Click, Pendulum, Pulse, Swing, clicks
from euterpes.core.model import Score
from euterpes.core.playback import PlayedNote, performance
from euterpes.core.ports import Clock, Synth
from euterpes.core.scheduler import Scheduler, cues
from euterpes.core.timing import Timeline
from euterpes.core.transport import Transport, TransportState

LOOKAHEAD = 0.12
"""How far ahead of the play head notes are handed to the synthesiser, in seconds."""

LIVE_CHANNEL = 127
"""The synthesiser channel of notes played live, apart from the channels of the score."""


class Player:
    """Plays one score at a time, with an optional metronome and count-in."""

    def __init__(self, clock: Clock, synth: Synth, lookahead: float = LOOKAHEAD) -> None:
        self._clock = clock
        self._synth = synth
        self._lookahead = lookahead
        self._transport = Transport(clock)
        self._scheduler = Scheduler(self._transport, synth, (), lookahead)
        self._score: Score | None = None
        self._timeline: Timeline | None = None
        self._notes: tuple[PlayedNote, ...] = ()
        self._clicks: tuple[Click, ...] = ()
        self._pendulum = Pendulum(())
        self._muted: frozenset[int] = frozenset()
        self._metronome = False
        self._count_in = 0
        self._pulse: Pulse | None = None
        self._pulse_origin = 0.0
        self._pulse_sent = 0.0

    # The score ------------------------------------------------------------------------------

    def load(self, score: Score) -> None:
        """Play this score from now on. Playback goes on from the same moment if it was playing."""
        self._score = score
        self._timeline = Timeline(score)
        self._notes = performance(score, self._timeline)
        self._transport.duration = self._timeline.duration
        self._count_clicks()
        self._scheduler.set_cues(self._cues())

    @property
    def timeline(self) -> Timeline | None:
        """The timeline of the loaded score, or None before one is loaded."""
        return self._timeline

    @property
    def notes(self) -> tuple[PlayedNote, ...]:
        """The notes of the loaded score as they sound."""
        return self._notes

    def _count_clicks(self) -> None:
        """Every click of the loaded score, count-in included, for the sound and the pendulum."""
        if self._score is None or self._timeline is None:
            self._clicks = ()
        else:
            self._clicks = clicks(self._score, self._timeline, self._count_in)
        self._pendulum = Pendulum(self._clicks)

    def _cues(self) -> tuple:  # type: ignore[type-arg]
        if self._score is None or self._timeline is None:
            return ()
        heard = self._clicks if self._metronome else ()
        if not self._metronome and self._count_in:
            heard = tuple(click for click in self._clicks if click.time < 0)
        notes = [note for note in self._notes if note.staff not in self._muted]
        return cues(notes, heard)

    # Playing ------------------------------------------------------------------------------------

    @property
    def state(self) -> TransportState:
        """Playing, paused or stopped."""
        return self._transport.state

    @property
    def playing(self) -> bool:
        """Whether it is playing now."""
        return self.state is TransportState.PLAYING

    def play(self) -> None:
        """Start or resume. From a stop, a count-in comes first if one is set."""
        self.stop_pulse()
        if self.state is TransportState.STOPPED and self._transport.position() <= 0:
            self._transport.seek(-self._count_in_seconds())
        self._transport.play()

    def pause(self) -> None:
        """Pause where it is."""
        self._transport.pause()

    def toggle(self) -> None:
        """Play if paused or stopped, pause if playing."""
        if self.playing:
            self.pause()
        else:
            self.play()

    def stop(self) -> None:
        """Stop and go back to the start."""
        self._transport.stop()

    def seek(self, position: Fraction) -> None:
        """Move to a written position, the first time it is played."""
        if self._timeline is None:
            return
        times = self._timeline.occurrences(position)
        if times:
            self._transport.seek(times[0])

    def set_rate(self, rate: float) -> None:
        """Play faster or slower: 1.0 is the written tempo."""
        self._transport.set_rate(rate)

    @property
    def rate(self) -> float:
        """The speed of playing: 1.0 is the written tempo."""
        return self._transport.rate

    def set_metronome(self, enabled: bool) -> None:
        """Click along with the score, or stop clicking."""
        if enabled != self._metronome:
            self._metronome = enabled
            self._scheduler.set_cues(self._cues())

    def set_count_in(self, bars: int) -> None:
        """How many bars of clicks come before the music when playing starts from the top."""
        if bars != self._count_in:
            self._count_in = max(bars, 0)
            self._count_clicks()
            self._scheduler.set_cues(self._cues())

    def set_muted_staves(self, staves: Collection[int]) -> None:
        """Leave these staves out of what is heard, so that someone can play them."""
        muted = frozenset(staves)
        if muted != self._muted:
            self._muted = muted
            self._scheduler.set_cues(self._cues())

    def hold_at(self, seconds: float | None) -> None:
        """Hold playing at a performance time until the hold is moved on or cleared."""
        self._transport.hold_at(seconds)

    def position_at(self, clock_time: float) -> float:
        """Where playback was at a recent time on the clock, in performance seconds."""
        return self._transport.position_at(clock_time)

    def now(self) -> float:
        """The time on the clock playback follows: the time to stamp live notes with."""
        return self._clock.now()

    def sound(self, pitch: int, velocity: int) -> None:
        """Sound a note played live, at once. Velocity 0 releases it."""
        now = self._clock.now()
        if velocity > 0:
            self._synth.note_on(pitch, velocity, LIVE_CHANNEL, now)
        else:
            self._synth.note_off(pitch, LIVE_CHANNEL, now)

    def swing(self) -> Swing | None:
        """Where a metronome pendulum is now: with the stand-alone metronome or with the music.

        None when neither runs, or when the score has fewer than two beats.
        """
        if self._pulse is not None:
            return self._pulse.swing_at(self._clock.now() - self._pulse_origin)
        if self.state is TransportState.STOPPED:
            return None
        return self._pendulum.at(self.position())

    def position(self) -> float:
        """Where playback is, in performance seconds. Negative during a count-in."""
        return self._transport.position()

    def written_position(self) -> Fraction:
        """Where playback is, as a written position."""
        if self._timeline is None:
            return Fraction(0)
        return self._timeline.locate(self.position()).position

    def tick(self) -> None:
        """Hand the synthesiser what is due soon. Call this often, from one thread."""
        self._scheduler.tick()
        self._tick_pulse()

    def _count_in_seconds(self) -> float:
        if not self._count_in:
            return 0.0
        return -min((click.time for click in self._clicks if click.time < 0), default=0.0)

    # The stand-alone metronome ------------------------------------------------------------------

    def start_pulse(self, per_minute: float, beats_per_bar: int) -> None:
        """Start the stand-alone metronome; playback stops first."""
        self.pause()
        self._pulse = Pulse(per_minute, beats_per_bar)
        self._pulse_origin = self._clock.now() + 0.05
        self._pulse_sent = 0.0

    def stop_pulse(self) -> None:
        """Stop the stand-alone metronome."""
        self._pulse = None

    @property
    def pulse_running(self) -> bool:
        """Whether the stand-alone metronome is running."""
        return self._pulse is not None

    def _tick_pulse(self) -> None:
        if self._pulse is None:
            return
        horizon = self._clock.now() + self._lookahead - self._pulse_origin
        for click in self._pulse.clicks_between(self._pulse_sent, horizon):
            self._synth.click(click.accent, self._pulse_origin + click.time)
        self._pulse_sent = max(self._pulse_sent, horizon)
