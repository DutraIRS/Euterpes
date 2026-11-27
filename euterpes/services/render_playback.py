"""Playback from rendered stems: the render-first engine of ADR 8.

:class:`RenderPlayer` has the exact public surface of
:class:`~euterpes.services.player.Player`, so the composition root can hold either.
The score's notes are not scheduled live: on :meth:`load` the plan of stems is
computed (a content-addressed key per staff, and one for the metronome), and only
stems whose key changed are rendered, into segment files named by their keys. Playing
serves mixed blocks from the stems on disk through the mixer, counting a dropout
where rendering has not caught up. Mute, the metronome and the tempo percent are
gains and keys: muting changes the mix at once and renders nothing, while a change of
tempo, instrument or soundfont changes keys and re-renders.

The clock does not change (ADR 8, item 2): the cursor still reads the transport over
the sample clock, and the tick no longer schedules score notes.
"""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Collection, Sequence
from fractions import Fraction
from pathlib import Path
from threading import Lock

from euterpes.core.looping import LoopRegion, Ramp, loop_seconds
from euterpes.core.metronome import Click, Pendulum, Pulse, Swing, clicks
from euterpes.core.model import Score
from euterpes.core.playback import PlayedNote, performance
from euterpes.core.ports import Clock, StemMixer, StemRenderer, Synth
from euterpes.core.render_plan import RenderPlan, make_plan, soundfont_identity, staff_notes
from euterpes.core.scheduler import voice_channel
from euterpes.core.timing import Timeline
from euterpes.core.transport import MIN_LOOP_SECONDS, Transport, TransportState
from euterpes.services.player import LOOKAHEAD, SoundListener

SILENCE = "silence"
"""The sound kind reported to the listener when playing jumps or stops."""

LIVE_CHANNEL = 127
"""The synthesiser channel of notes played live, apart from the stems' channels."""


class _QuietStems:
    """A renderer that renders nothing, for a player nobody gave stems to."""

    def render(
        self,
        key: str,
        notes: Sequence[PlayedNote],
        sample_rate: int,
        tempo_percent: float = 100.0,
        origin: float = 0.0,
    ) -> None:
        """Nothing to render."""

    def render_clicks(
        self,
        key: str,
        clicks: Sequence[Click],
        sample_rate: int,
        tempo_percent: float = 100.0,
        origin: float = 0.0,
    ) -> None:
        """Nothing to render."""

    def render_async(
        self,
        key: str,
        notes: Sequence[PlayedNote],
        sample_rate: int,
        tempo_percent: float = 100.0,
        origin: float = 0.0,
    ) -> None:
        """Nothing to render."""

    def has(self, key: str) -> bool:
        """Nothing is ever on disk."""
        return False

    def frames(self, key: str) -> int:
        """No stem has length."""
        return 0

    def origin(self, key: str) -> int:
        """No stem has a first frame."""
        return 0

    def forget(self, key: str) -> None:
        """Nothing to forget."""

    def clear(self) -> None:
        """Nothing to empty."""


class _QuietMixer:
    """A mixer that serves silence, for a player nobody gave a mixer to."""

    def mix(
        self, keys: Sequence[str], gains: Sequence[float], start: int, frames: int
    ) -> tuple[object, int]:
        """Nothing, of the asked length; nothing is ever missing."""
        return None, 0


class RenderPlayer:
    """Plays one score at a time from rendered stems, with a metronome stem apart.

    Raises nothing on load that the renderer does not; a stem that cannot be rendered
    is heard as silence, and counted as dropouts while it should sound.
    """

    def __init__(
        self,
        clock: Clock,
        synth: Synth,
        lookahead: float = LOOKAHEAD,
        *,
        renderer: StemRenderer | None = None,
        mixer: StemMixer | None = None,
        sample_rate: int = 44100,
        soundfont: Path | None = None,
        in_process: bool = True,
    ) -> None:
        """A player on one clock, with the stems' renderer and mixer apart.

        Args:
            clock: The sample clock playback follows.
            synth: The synthesiser of live sound (played keys, the stand-alone pulse).
            lookahead: Kept for the surface of ``Player``; nothing is scheduled ahead.
            renderer: Where stems are rendered; silence when None.
            mixer: What mixes the stems for the sound card; silence when None.
            sample_rate: The stream's rate, which the stems are rendered at.
            soundfont: The SoundFont file the stems are rendered with, if any.
            in_process: Render in this process (tests) or in worker processes (the app).
        """
        self._clock = clock
        self._synth = _Tapped(synth, clock)
        self._lookahead = lookahead
        self._transport = Transport(clock)
        self._renderer: StemRenderer = renderer if renderer is not None else _QuietStems()
        self._mixer: StemMixer = mixer if mixer is not None else _QuietMixer()
        self._sample_rate = sample_rate
        self._soundfont = soundfont
        self._in_process = in_process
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
        self._looping = False
        self._ramp: Ramp | None = None
        self._base_rate = 1.0
        self._picture_delay = 0.0
        self._plan: RenderPlan | None = None
        self._dropouts = 0
        self._generation = 0
        self._origin_clock = 0.0
        self._origin_position = 0.0
        self._audio = Lock()
        self._report: tuple[tuple[float, str, int, int, int], ...] = ()
        self._reported = 0

    def listen(self, listener: SoundListener | None) -> None:
        """Tell ``listener`` of every sound from now on, or nobody with None."""
        self._synth.listener = listener

    # The score ------------------------------------------------------------------------------

    def load(self, score: Score) -> None:
        """Play this score from now on. Playback goes on from the same moment if it was playing.

        The plan is computed again, and only stems whose key changed are rendered; the
        metronome stem is re-rendered when the clicks (count-in included) changed.
        """
        self._score = score
        self._timeline = Timeline(score)
        self._notes = performance(score, self._timeline)
        self._transport.duration = self._timeline.duration
        self._count_clicks()
        self._apply_loop()
        self._replan()
        self._reset_report()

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
        self._jumped()

    def seek(self, position: Fraction) -> None:
        """Move to a written position, the first time it is played."""
        if self._timeline is None:
            return
        times = self._timeline.occurrences(position)
        if times:
            self._transport.seek(times[0])
            self._jumped()

    def set_rate(self, rate: float) -> None:
        """Play faster or slower: 1.0 is the written tempo.

        The tempo is rendered, not time-stretched (ADR 8, item 5): every stem key has
        the tempo percent in it, so this re-renders the stems.
        """
        self._base_rate = rate
        self._transport.set_rate(rate)
        self._jumped()
        self._replan()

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

        Version 1 keeps the chosen tempo on every pass: the loop ``ramp`` is accepted
        for the surface's sake but not yet rendered, since each pass would need stems
        of its own tempo percent.
        """
        self._loop, self._ramp = region, ramp
        self._apply_loop()

    def _apply_loop(self) -> None:
        """Hand the loop to the transport, in seconds, or clear it."""
        seconds = self.loop_seconds
        self._looping = seconds is not None and seconds[1] - seconds[0] >= MIN_LOOP_SECONDS
        if seconds is not None and self._looping:
            self._transport.set_loop(*seconds)
        else:
            self._transport.clear_loop()

    @property
    def rate(self) -> float:
        """The speed of playing: 1.0 is the written tempo."""
        return self._transport.rate

    def set_metronome(self, enabled: bool) -> None:
        """Click along with the score, or stop clicking. The metronome is a stem: its gain."""
        self._metronome = enabled

    def set_count_in(self, bars: int) -> None:
        """How many bars of clicks come before the music when playing starts from the top.

        The count-in is part of the metronome stem, so its key changes and the stem is
        rendered again.
        """
        if bars != self._count_in:
            self._count_in = max(bars, 0)
            self._count_clicks()
            self._replan()

    def set_muted_staves(self, staves: Collection[int]) -> None:
        """Leave these staves out of what is heard, so that someone can play them.

        A muted stem's gain is zero: the mix changes at once and nothing is rendered.
        """
        self._muted = frozenset(staves)

    def hold_at(self, seconds: float | None) -> None:
        """Hold playing at a performance time until the hold is moved on or cleared."""
        self._transport.hold_at(seconds)
        self._jumped()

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
        """Keep the pulse going and tell the listener what sounded.

        Call this often, from one thread.
        """
        self._tick_pulse()
        if self._transport.generation != self._generation:
            self._sync_origin()
        self._report_sounds()

    # The sound --------------------------------------------------------------------------------

    def blocks(self, frames: int) -> object:
        """The next mixed block for the sound card: the render callback of the mixer.

        The block begins at the stream frame the transport is at, so the cursor over
        ``AudioOutput.stream_time()`` and the sound cannot drift apart. Silence comes
        while it is not playing; during a count-in, only the metronome stem sounds.
        """
        if self.state is not TransportState.PLAYING:
            return self._mixer.mix((), (), 0, frames)[0]
        keys, gains = self._stems()
        block, missing = self._mixer.mix(keys, gains, self._block_start(), frames)
        self._dropouts += missing
        return block

    @property
    def dropouts(self) -> int:
        """How many frames were served as silence where a sounding stem was not ready."""
        return self._dropouts

    def render_everything_again(self) -> None:
        """Empty the stem cache and render the loaded score from scratch (ADR 8)."""
        self._renderer.clear()
        self._plan = None
        self._replan()

    def _block_start(self) -> int:
        """The stream frame the next block begins at, from the synced origin."""
        with self._audio:
            position = (
                self._origin_position
                + (self._clock.now() - self._origin_clock) * self._transport.rate
            )
            return round(position * self._sample_rate / self._transport.rate)

    def _sync_origin(self) -> None:
        """Note where playing started from, so blocks map positions to stream frames."""
        with self._audio:
            self._generation = self._transport.generation
            self._origin_clock = self._clock.now()
            self._origin_position = self._transport.position()

    def _jumped(self) -> None:
        """After a play, pause, stop, seek or rate change: resync, and cancel what sounded."""
        self._sync_origin()
        self._reset_report_at(self._transport.position())
        if self._synth.listener is not None:
            self._synth.listener(SILENCE, self._clock.now(), 0, 0, 0)

    # The stems --------------------------------------------------------------------------------

    def _percent(self) -> float:
        """The playing tempo, as per cent of the written one."""
        return self._base_rate * 100.0

    def _replan(self) -> None:
        """Plan the stems again, forget the ones gone, and render the ones changed."""
        if self._score is None:
            return
        fresh = make_plan(
            self._score,
            self._notes,
            self._clicks,
            soundfont=soundfont_identity(self._soundfont),
            tempo_percent=self._percent(),
            sample_rate=self._sample_rate,
        )
        if self._plan is not None:
            self._forget_gone(fresh)
        grouped = staff_notes(self._notes)
        for number, key in fresh.stems.items():
            if not self._renders_fresh(key, number, fresh):
                continue
            if self._in_process:
                self._renderer.render(
                    key, grouped.get(number, ()), self._sample_rate, self._percent()
                )
            else:
                self._renderer.render_async(
                    key, grouped.get(number, ()), self._sample_rate, self._percent()
                )
        if self._metronome_stale(fresh):
            self._renderer.render_clicks(
                fresh.metronome,
                self._clicks,
                self._sample_rate,
                self._percent(),
                min((click.time for click in self._clicks), default=0.0),
            )
        self._plan = fresh

    def _forget_gone(self, fresh: RenderPlan) -> None:
        """Delete the stems the fresh plan no longer has, and a replaced metronome stem."""
        assert self._plan is not None
        for key in set(self._plan.stems.values()) - set(fresh.stems.values()):
            self._renderer.forget(key)
        if fresh.metronome != self._plan.metronome:
            self._renderer.forget(self._plan.metronome)

    def _renders_fresh(self, key: str, number: int, fresh: RenderPlan) -> bool:
        """Whether a stem must be rendered: its key changed, or it is not on disk."""
        if self._plan is None or self._plan.stems.get(number) != key:
            return True
        return not self._renderer.has(key)

    def _metronome_stale(self, fresh: RenderPlan) -> bool:
        """Whether the metronome stem must be rendered: new, changed, or not on disk."""
        if self._plan is None or fresh.metronome != self._plan.metronome:
            return True
        return not self._renderer.has(fresh.metronome)

    def _stems(self) -> tuple[list[str], list[float]]:
        """The stem keys to mix now, and their gains: one per staff, plus the metronome."""
        if self._plan is None:
            return [], []
        keys = list(self._plan.stems.values())
        gains = [0.0 if number in self._muted else 1.0 for number in self._plan.stems]
        keys.append(self._plan.metronome)
        gains.append(self._metronome_gain())
        return keys, gains

    def _metronome_gain(self) -> float:
        """When the clicks are heard: with the metronome on, or a count-in before the music."""
        if self._metronome:
            return 1.0
        return 1.0 if self._count_in and self.position() < 0.0 else 0.0

    def _count_in_seconds(self) -> float:
        if not self._count_in:
            return 0.0
        return -min((click.time for click in self._clicks if click.time < 0), default=0.0)

    # What is told of the sounds -----------------------------------------------------------------

    def _reset_report(self) -> None:
        """The list of every sound of the score, for the listener, with a cursor on it."""
        events: list[tuple[float, str, int, int, int]] = []
        for note in self._notes:
            channel = voice_channel(note)
            events.append((note.start, "on", note.pitch, note.velocity, channel))
            events.append((note.end, "off", note.pitch, 0, channel))
        for click in self._clicks:
            events.append((click.time, "click", 0, int(click.accent), 0))
        events.sort()
        self._report = tuple(events)
        self._reported = bisect_left([event[0] for event in events], self._transport.position())

    def _reset_report_at(self, position: float) -> None:
        """Move the sound cursor to where playing is now."""
        self._reported = bisect_left([event[0] for event in self._report], position)

    def _report_sounds(self) -> None:
        """Tell the listener of the sounds that have come to pass since the last tick."""
        if self._synth.listener is None:
            self._reported = len(self._report)
            return
        position = self._transport.position()
        while self._reported < len(self._report) and self._report[self._reported][0] <= position:
            time, kind, pitch, velocity, channel = self._report[self._reported]
            at = self._clock.now() - (position - time) / max(self._transport.rate, 1e-9)
            self._synth.listener(kind, at, pitch, velocity, channel)
            self._reported += 1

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
            self.listener(SILENCE, self._clock.now(), 0, 0, 0)
        self.synth.silence()
