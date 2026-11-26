"""Playing a score: the transport, the synthesiser and the metronome on one clock.

The interface calls :meth:`Player.tick` about sixty times a second. Everything else answers at
once: where playback is, whether it plays. Nothing here touches a sound card or a window: the
clock and the synthesiser come in through their ports.
"""

from __future__ import annotations

from collections.abc import Callable, Collection
from fractions import Fraction

from euterpes.core.looping import LoopRegion, Ramp, loop_seconds, ramp_rate
from euterpes.core.metronome import Click, Pendulum, Pulse, Swing, clicks
from euterpes.core.model import Score
from euterpes.core.playback import PlayedNote, performance
from euterpes.core.ports import Clock, Synth
from euterpes.core.scheduler import Scheduler, cues
from euterpes.core.timing import Timeline
from euterpes.core.transport import MIN_LOOP_SECONDS, Transport, TransportState

LOOKAHEAD = 0.12
"""How far ahead of the play head notes are handed to the synthesiser, in seconds."""

LIVE_CHANNEL = 127
"""The synthesiser channel of notes played live, apart from the channels of the score."""


SoundListener = Callable[[str, float, int, int, int], None]
"""Told of every sound: kind (``on``, ``off``, ``click``, ``silence``), clock time, pitch,
velocity (1 for an accented click) and channel."""


class _Tapped:
    """A synthesiser that tells a listener what it is asked to sound, then sounds it."""

    def __init__(self, synth: Synth, clock: Clock) -> None:
        self.listener: SoundListener | None = None
        self.synth = synth
        self._clock = clock

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        if self.listener is not None:
            self.listener("on", at, pitch, velocity, channel)
        self.synth.note_on(pitch, velocity, channel, at)

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        if self.listener is not None:
            self.listener("off", at, pitch, 0, channel)
        self.synth.note_off(pitch, channel, at)

    def click(self, accent: bool, at: float) -> None:
        if self.listener is not None:
            self.listener("click", at, 0, int(accent), 0)
        self.synth.click(accent, at)

    def silence(self) -> None:
        if self.listener is not None:
            self.listener("silence", self._clock.now(), 0, 0, 0)
        self.synth.silence()


class Player:
    """Plays one score at a time, with an optional metronome and count-in."""

    def __init__(self, clock: Clock, synth: Synth, lookahead: float = LOOKAHEAD) -> None:
        self._clock = clock
        self._synth = _Tapped(synth, clock)
        self._lookahead = lookahead
        self._transport = Transport(clock)
        self._scheduler = Scheduler(self._transport, self._synth, (), lookahead)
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
        self._loop: LoopRegion | None = None
        self._ramp: Ramp | None = None
        self._lap_seen = 0
        self._looping = False
        self._base_rate = 1.0
        self._picture_delay = 0.0

    def listen(self, listener: SoundListener | None) -> None:
        """Tell ``listener`` of every sound from now on, or nobody with None."""
        self._synth.listener = listener

    # The score ------------------------------------------------------------------------------

    def load(self, score: Score) -> None:
        """Play this score from now on. Playback goes on from the same moment if it was playing."""
        self._score = score
        self._timeline = Timeline(score)
        self._notes = performance(score, self._timeline)
        self._transport.duration = self._timeline.duration
        self._count_clicks()
        self._scheduler.set_cues(self._cues())
        self._apply_loop()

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
        """Start or resume. From a stop, a count-in comes first if one is set (none by default).

        With a loop on, playing starts at the loop's start when it would start outside the
        loop, so only the looped bars are heard (B6).
        """
        self.stop_pulse()
        seconds = self.loop_seconds if self._looping else None
        if seconds is not None and not seconds[0] <= self._transport.position() < seconds[1]:
            self._transport.seek(seconds[0])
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
        """Stop and go back to the start, or to the start of the loop."""
        self._transport.stop()
        self._restart_ramp()

    def seek(self, position: Fraction) -> None:
        """Move to a written position, the first time it is played."""
        if self._timeline is None:
            return
        times = self._timeline.occurrences(position)
        if times:
            self._transport.seek(times[0])
            self._restart_ramp()

    def set_rate(self, rate: float) -> None:
        """Play faster or slower: 1.0 is the written tempo. A loop's ramp takes over next pass."""
        self._base_rate = rate
        self._transport.set_rate(rate)

    # Looping ----------------------------------------------------------------------------------

    @property
    def loop(self) -> LoopRegion | None:
        """The written region that repeats, or None."""
        return self._loop

    @property
    def loop_seconds(self) -> tuple[float, float] | None:
        """Where the loop starts and stops in performance seconds, or None without a loop."""
        if self._loop is None or self._timeline is None:
            return None
        return loop_seconds(self._timeline, self._loop)

    @property
    def laps(self) -> int:
        """How often playing has jumped back to the start of the loop."""
        return self._transport.laps

    def set_loop(self, region: LoopRegion | None, ramp: Ramp | None = None) -> None:
        """Repeat a region, or stop repeating with None.

        With a ramp, each pass is played faster than the one before, from the ramp's start
        tempo up to the written tempo. Without one, playing keeps the tempo chosen with
        :meth:`set_rate`.
        """
        self._loop, self._ramp = region, ramp
        self._apply_loop()
        self._restart_ramp()

    def _apply_loop(self) -> None:
        """Hand the loop to the transport, in seconds, or clear it."""
        seconds = self.loop_seconds
        self._looping = seconds is not None and seconds[1] - seconds[0] >= MIN_LOOP_SECONDS
        if seconds is not None and self._looping:
            self._transport.set_loop(*seconds)
        else:
            self._transport.clear_loop()

    def _restart_ramp(self) -> None:
        """Play the next pass from the start of the ramp, or at the chosen tempo without one."""
        self._lap_seen = 0
        slow = self._ramp is not None and self._looping
        self._transport.set_rate(ramp_rate(self._ramp, 0) if slow else self._base_rate)

    def _follow_ramp(self) -> None:
        """Speed up when playing has begun another pass of the loop."""
        if self._ramp is None or not self._looping:
            return
        lap = self._transport.laps
        if lap != self._lap_seen:
            self._lap_seen = lap
            self._transport.set_rate(ramp_rate(self._ramp, lap))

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
        """Where a metronome pendulum is seen: with the stand-alone metronome or with the music.

        It is :attr:`picture_delay` behind the clock, so that it swings with the clicks heard.
        None when neither runs, or when the score has fewer than two beats.
        """
        if self._pulse is not None:
            seen = self._clock.now() - self._picture_delay - self._pulse_origin
            return self._pulse.swing_at(max(seen, 0.0))
        if self.state is TransportState.STOPPED:
            return None
        return self._pendulum.at(self.shown_position())

    def position(self) -> float:
        """Where playback is, in performance seconds. Negative during a count-in."""
        return self._transport.position()

    def written_position(self) -> Fraction:
        """Where playback is, as a written position."""
        if self._timeline is None:
            return Fraction(0)
        return self._timeline.locate(self.position()).position

    # What is seen -----------------------------------------------------------------------------

    @property
    def picture_delay(self) -> float:
        """How far the picture (cursor, pendulum, beat views) stays behind the clock, in seconds."""
        return self._picture_delay

    def set_picture_delay(self, seconds: float) -> None:
        """Hold the picture back so it moves with the sound heard, which comes this much later.

        The clock counts the sound handed to the sound card, and the ears hear it after the
        card's own delay; how notes are timed, and how played notes are judged, stay on the clock.
        """
        self._picture_delay = max(seconds, 0.0)

    def shown_position(self) -> float:
        """Where playback is seen to be: where it was :attr:`picture_delay` ago while playing."""
        if self._picture_delay <= 0.0 or self.state is not TransportState.PLAYING:
            return self.position()
        return self._transport.position_at(self._clock.now() - self._picture_delay)

    def shown_written_position(self) -> Fraction:
        """Where playback is seen to be, as a written position: where the cursor stands."""
        if self._timeline is None:
            return Fraction(0)
        return self._timeline.locate(self.shown_position()).position

    def tick(self) -> None:
        """Hand the synthesiser what is due soon. Call this often, from one thread."""
        self._follow_ramp()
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

    @property
    def pulse_origin(self) -> float:
        """The clock time of the first click of the stand-alone metronome."""
        return self._pulse_origin

    def _tick_pulse(self) -> None:
        if self._pulse is None:
            return
        horizon = self._clock.now() + self._lookahead - self._pulse_origin
        for click in self._pulse.clicks_between(self._pulse_sent, horizon):
            self._synth.click(click.accent, self._pulse_origin + click.time)
        self._pulse_sent = max(self._pulse_sent, horizon)
