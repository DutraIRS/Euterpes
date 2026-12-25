"""What every player of a score does: the transport, loop, count-in, pendulum and metronome.

:class:`ScorePlayback` keeps playing on one clock. How the score is made to sound is left to
the players built on it: :class:`~euterpes.services.player.Player` schedules notes on a
synthesiser, :class:`~euterpes.services.render_playback.RenderPlayer` mixes rendered stems.
They are told of what happens through the ``_score_changed``, ``_jumped``, ``_sought``,
``_loop_changed``, ``_clicks_changed`` and ``_rate_changed`` methods, which here do nothing.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from fractions import Fraction

from euterpes.core.looping import LoopRegion, Ramp, loop_seconds
from euterpes.core.metronome import LONGEST_COUNT_IN, Click, Pendulum, Pulse, Swing, clicks
from euterpes.core.model import Score
from euterpes.core.playback import PlayedNote, performance, written_notes
from euterpes.core.ports import Clock, Synth
from euterpes.core.timing import Timeline
from euterpes.core.transport import MIN_LOOP_SECONDS, Transport, TransportState

LOOKAHEAD = 0.12
"""How far ahead of the play head notes are handed to the synthesiser, in seconds."""

LIVE_CHANNEL = 127
"""The synthesiser channel of notes played live, apart from the channels of the score."""

SILENCE = "silence"
"""The sound kind reported to the listener when playing jumps or stops."""

SoundListener = Callable[[str, float, int, int, int], None]
"""Told of every sound: kind (``on``, ``off``, ``click``, ``silence``), clock time, pitch,
velocity (1 for an accented click) and channel."""


class TappedSynth:
    """A synthesiser that tells a listener what it is asked to sound, then sounds it."""

    def __init__(self, synth: Synth, clock: Clock) -> None:
        self.listener: SoundListener | None = None
        self.synth = synth
        self._clock = clock

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        """Start a note."""
        if self.listener is not None:
            self.listener("on", at, pitch, velocity, channel)
        self.synth.note_on(pitch, velocity, channel, at)

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        """End a note."""
        if self.listener is not None:
            self.listener("off", at, pitch, 0, channel)
        self.synth.note_off(pitch, channel, at)

    def click(self, accent: bool, at: float) -> None:
        """Click the metronome."""
        if self.listener is not None:
            self.listener("click", at, 0, int(accent), 0)
        self.synth.click(accent, at)

    def silence(self) -> None:
        """Stop every sound."""
        if self.listener is not None:
            self.listener(SILENCE, self._clock.now(), 0, 0, 0)
        self.synth.silence()

    def use_sounds(self, sounds: Mapping[int, int]) -> None:
        """Play these channels in these General MIDI sounds."""
        self.synth.use_sounds(sounds)


class ScorePlayback:
    """Plays one score at a time, with a loop, a count-in and a stand-alone metronome."""

    def __init__(self, clock: Clock, synth: Synth, lookahead: float = LOOKAHEAD) -> None:
        self._clock = clock
        self._synth = TappedSynth(synth, clock)
        self._lookahead = lookahead
        self._transport = Transport(clock)
        self._score: Score | None = None
        self._timeline: Timeline | None = None
        self._notes: tuple[PlayedNote, ...] = ()
        self._written: tuple[PlayedNote, ...] | None = None
        """The notes to practice, or None until a run of practice asks for them."""
        self._clicks: tuple[Click, ...] = ()
        self._pendulum = Pendulum(())
        self._muted: frozenset[int] = frozenset()
        self._solo: int | None = None
        self._metronome = False
        self._count_in = 0
        self._pulse: Pulse | None = None
        self._pulse_origin = 0.0
        self._pulse_sent = 0.0
        self._loop: LoopRegion | None = None
        self._looping = False
        self._ramp: Ramp | None = None
        self._base_rate = 1.0
        self._picture_delay = 0.0

    def listen(self, listener: SoundListener | None) -> None:
        """Tell ``listener`` of every sound from now on, or nobody with None."""
        self._synth.listener = listener

    # What a player does about what happens -------------------------------------------------------

    def _score_changed(self) -> None:
        """Another score, or another reading of it, is to be played."""

    def _jumped(self) -> None:
        """Playing started, paused, stopped, moved or was held."""

    def _sought(self) -> None:
        """Playing stopped or was moved to another place."""

    def _loop_changed(self) -> None:
        """The region that repeats, or its ramp, was changed."""

    def _clicks_changed(self) -> None:
        """The count-in was changed, and with it the clicks."""

    def _rate_changed(self) -> None:
        """The tempo of playing was changed."""

    # The score ------------------------------------------------------------------------------

    @property
    def solo(self) -> int | None:
        """The staff heard alone, or None while every staff is heard."""
        return self._solo

    def _silent(self, staff: int) -> bool:
        """Whether a staff is left out of what is heard: muted, or another one is soloed."""
        return staff in self._muted or (self._solo is not None and staff != self._solo)

    def load(self, score: Score) -> None:
        """Play this score from now on. Playback goes on from the same moment if it was playing."""
        self._score = score
        self._timeline = Timeline(score)
        self._notes = performance(score, self._timeline)
        self._written = None
        self._transport.duration = self._timeline.duration
        self._count_clicks()
        self._apply_loop()
        self._score_changed()

    @property
    def score(self) -> Score | None:
        """The score loaded, or None before one is."""
        return self._score

    @property
    def timeline(self) -> Timeline | None:
        """The timeline of the loaded score, or None before one is loaded."""
        return self._timeline

    @property
    def notes(self) -> tuple[PlayedNote, ...]:
        """The notes of the loaded score as they sound."""
        return self._notes

    @property
    def written_notes(self) -> tuple[PlayedNote, ...]:
        """The notes of the loaded score as they are written, its ornaments not played out."""
        if self._written is None:
            if self._score is None or self._timeline is None:
                return ()
            self._written = written_notes(self._score, self._timeline)
        return self._written

    def _count_clicks(self) -> None:
        """Every click of the loaded score, count-in included, for the sound and the pendulum."""
        if self._score is None or self._timeline is None:
            self._clicks = ()
        else:
            self._clicks = clicks(self._score, self._timeline, self._count_in)
        self._pendulum = Pendulum(self._clicks)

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
        self._jumped()

    def pause(self) -> None:
        """Pause where it is."""
        self._transport.pause()
        self._jumped()

    def toggle(self) -> None:
        """Play if paused or stopped, pause if playing."""
        if self.playing:
            self.pause()
        else:
            self.play()

    def stop(self) -> None:
        """Stop and go back to the start, or to the start of the loop."""
        self._transport.stop()
        self._sought()
        self._jumped()

    def seek(self, position: Fraction) -> None:
        """Move to a written position, the first time it is played."""
        if self._timeline is None:
            return
        times = self._timeline.occurrences(position)
        if times:
            self._transport.seek(times[0])
            self._sought()
            self._jumped()

    def set_rate(self, rate: float) -> None:
        """Play faster or slower: 1.0 is the written tempo."""
        self._base_rate = rate
        self._transport.set_rate(rate)
        self._jumped()
        self._rate_changed()

    @property
    def rate(self) -> float:
        """The speed of playing: 1.0 is the written tempo."""
        return self._transport.rate

    def hold_at(self, seconds: float | None) -> None:
        """Hold playing at a performance time until the hold is moved on or cleared."""
        self._transport.hold_at(seconds)
        self._jumped()

    def position(self) -> float:
        """Where playback is, in performance seconds. Negative during a count-in."""
        return self._transport.position()

    def position_at(self, clock_time: float) -> float:
        """Where playback was at a recent time on the clock, in performance seconds."""
        return self._transport.position_at(clock_time)

    def written_position(self) -> Fraction:
        """Where playback is, as a written position."""
        if self._timeline is None:
            return Fraction(0)
        return self._timeline.locate(self.position()).position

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

    # Looping and the count-in ---------------------------------------------------------------------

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

        With a ramp, each pass is to be played faster than the one before, from the ramp's
        start tempo up to the written tempo; a player that cannot, keeps the chosen tempo.
        """
        self._loop, self._ramp = region, ramp
        self._apply_loop()
        self._loop_changed()

    def _apply_loop(self) -> None:
        """Hand the loop to the transport, in seconds, or clear it."""
        seconds = self.loop_seconds
        self._looping = seconds is not None and seconds[1] - seconds[0] >= MIN_LOOP_SECONDS
        if seconds is not None and self._looping:
            self._transport.set_loop(*seconds)
        else:
            self._transport.clear_loop()

    def set_count_in(self, bars: int) -> None:
        """How many bars of clicks come before the music when playing starts from the top.

        Kept within what the program offers, for a number from a damaged preferences file.
        """
        bars = max(0, min(bars, LONGEST_COUNT_IN))
        if bars != self._count_in:
            self._count_in = bars
            self._count_clicks()
            self._clicks_changed()

    def _count_in_seconds(self) -> float:
        if not self._count_in:
            return 0.0
        return -min((click.time for click in self._clicks if click.time < 0), default=0.0)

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
