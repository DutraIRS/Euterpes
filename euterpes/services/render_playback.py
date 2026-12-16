"""Playback from rendered stems: the render-first engine of ADR 8.

:class:`RenderPlayer` plays as :class:`~euterpes.services.player.Player` does (both are a
:class:`~euterpes.services.score_playback.ScorePlayback`), so the composition root can hold
either. The score's notes are not scheduled live: on :meth:`RenderPlayer.load` the plan of
stems is computed (a content-addressed key per staff, and one for the metronome), and only
stems whose key changed are rendered, into segment files named by their keys. Playing serves
mixed blocks from the stems on disk through the mixer, counting a dropout where rendering has
not caught up. Mute, the metronome and the tempo percent are gains and keys: muting changes
the mix at once and renders nothing, while a change of tempo, instrument or soundfont changes
keys and re-renders. A loop's ramp is not rendered yet: each pass would need stems of its own
tempo, so every pass keeps the chosen one.

The clock does not change (ADR 8, item 2): the cursor still reads the transport over
the sample clock, and the tick no longer schedules score notes.
"""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from pathlib import Path

from euterpes.core.metronome import Click
from euterpes.core.playback import PlayedNote
from euterpes.core.ports import Clock, StemMixer, StemRenderer, Synth
from euterpes.core.render_plan import (
    RenderPlan,
    RenderSettings,
    StemJob,
    make_plan,
    soundfont_identity,
    staff_notes,
)
from euterpes.core.scheduler import voice_channel
from euterpes.core.transport import TransportState
from euterpes.services.player import Player
from euterpes.services.score_playback import LOOKAHEAD, SILENCE

RESYNC_SECONDS = 0.1
"""How far the sound may be from the transport before it jumps to it: more than the
unevenness of the clock between two blocks, less than can be seen on the cursor."""

PREPARE_SECONDS = 10.0
"""How much of the stems ahead of the playhead is read into memory."""


class _QuietStems:
    """A renderer that renders nothing, for a player nobody gave stems to."""

    def render(
        self,
        key: str,
        notes: Sequence[PlayedNote],
        sample_rate: int,
        tempo_percent: float = 100.0,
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
        jobs: Sequence[StemJob],
        sample_rate: int,
        tempo_percent: float = 100.0,
        start: int = 0,
    ) -> None:
        """Nothing to render."""

    def ready(self, key: str, frame: int) -> bool:
        """Nothing is ever on disk."""
        return False

    def busy(self) -> bool:
        """Nothing is ever being rendered."""
        return False

    def stop(self) -> None:
        """Nothing is running."""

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

    def mix_spans(
        self,
        keys: Sequence[str],
        gains: Sequence[float],
        spans: Sequence[tuple[int | None, int]],
    ) -> tuple[object, int]:
        """Nothing here either."""
        return None, 0

    def prepare(
        self, keys: Sequence[str], gains: Sequence[float], spans: Sequence[tuple[int, int]]
    ) -> None:
        """Nothing to read."""

    def drop(self) -> None:
        """Nothing is held."""


@dataclass(frozen=True, slots=True)
class Stems:
    """How a :class:`RenderPlayer` makes and mixes its stems.

    Attributes:
        renderer: Where stems are rendered; silence when None.
        mixer: What mixes the stems for the sound card; silence when None.
        sample_rate: The stream's rate, which the stems are rendered at.
        soundfont: The SoundFont file the stems are rendered with, if any.
        in_process: Render in this process (tests) or in worker processes (the app).
    """

    renderer: StemRenderer | None = None
    mixer: StemMixer | None = None
    sample_rate: int = 44100
    soundfont: Path | None = None
    in_process: bool = True


class RenderPlayer(Player):
    """Plays one score at a time from rendered stems, with a metronome stem apart.

    While a loop speeds up from pass to pass, notes are handed to the synthesiser as
    :class:`~euterpes.services.player.Player` does: each pass would need stems of its own.

    Raises nothing on load that the renderer does not; a stem that cannot be rendered
    is heard as silence, and counted as dropouts while it should sound.
    """

    def __init__(
        self,
        clock: Clock,
        synth: Synth,
        stems: Stems | None = None,
        lookahead: float = LOOKAHEAD,
    ) -> None:
        """A player on one clock, with the stems' renderer and mixer apart.

        Args:
            clock: The sample clock playback follows.
            synth: The synthesiser of live sound (played keys, the stand-alone pulse).
            stems: How the stems are made and mixed; silence when None.
            lookahead: How far ahead the stand-alone metronome's clicks are handed over.
        """
        super().__init__(clock, synth, lookahead)
        stems = stems or Stems()
        self._renderer: StemRenderer = stems.renderer or _QuietStems()
        self._mixer: StemMixer = stems.mixer or _QuietMixer()
        self._sample_rate = stems.sample_rate
        self._soundfont = stems.soundfont
        self._in_process = stems.in_process
        self._plan: RenderPlan | None = None
        self._dropouts = 0
        self._cursor: int | None = None  # the stream frame the next block begins at
        self._cursor_generation = 0
        self._asked_from = 0  # the frame the background rendering was last started at
        self._planned_rate = 1.0
        self._variant = ""  # which of the soundfont's presets plays
        self._waiting = False  # held until the sound at the playhead is rendered
        self._heard: set[tuple[str, int]] = set()  # stems known to be ready, by second
        self._report: tuple[tuple[float, str, int, int, int], ...] = ()
        self._reported = 0
        self._lapped = 0  # how often the loop had come round when sounds were last told

    # What happens ------------------------------------------------------------------------------

    @property
    def _live(self) -> bool:
        """Whether notes are scheduled live now: while a loop's tempo ramps up."""
        return self._ramp is not None and self._looping

    def _score_changed(self) -> None:
        super()._score_changed()
        self._replan()
        self._reset_report()

    def _clicks_changed(self) -> None:
        """The count-in is part of the metronome stem: its key changes, and it renders again."""
        super()._clicks_changed()
        self._replan()

    def _loop_changed(self) -> None:
        """Silence what was scheduled live, and tell of the sounds from here on."""
        super()._loop_changed()
        self._synth.silence()
        self._cursor = None
        self._reset_report_at(self._transport.position())

    def _rate_changed(self) -> None:
        """The tempo is rendered, not time-stretched (ADR 8, item 5): every stem again."""
        self._replan()

    def _jumped(self) -> None:
        """After a play, pause, stop, seek or rate change: resync, and cancel what sounded."""
        self._cursor = None
        self._render_from_here()
        if self._waiting:  # that hold was for the place just left
            self._waiting = False
            self._transport.hold_at(None)
        self._wait_for_the_sound()  # at once, or the first notes would pass unheard
        self._reset_report_at(self._transport.position())
        if self._synth.listener is not None:
            self._synth.listener(SILENCE, self._clock.now(), 0, 0, 0)

    def set_metronome(self, enabled: bool) -> None:
        """Click along with the score, or stop clicking. The metronome is a stem: its gain."""
        super().set_metronome(enabled)

    def set_muted_staves(self, staves: Collection[int]) -> None:
        """Leave these staves out of what is heard, so that someone can play them.

        A muted stem's gain is zero: the mix changes at once and nothing is rendered.
        """
        super().set_muted_staves(staves)

    def set_sound(self, soundfont: Path | None, variant: str = "") -> None:
        """Play with this soundfont and preset, or the built-in sound with None.

        The renderer must have been given the same sound: the stems are rendered again.
        """
        self._soundfont, self._variant = soundfont, variant
        self._replan()

    def hold_at(self, seconds: float | None) -> None:
        """Hold playing at a performance time until the hold is moved on or cleared."""
        self._waiting = False
        super().hold_at(seconds)

    def tick(self) -> None:
        """Keep the pulse going and tell the listener what sounded.

        Call this often, from one thread.
        """
        if self._live:
            self._wait_for_the_sound()  # lets go of a hold taken before the ramp began
            super().tick()
            return
        self._tick_pulse()
        self._prepare_ahead()  # before playing goes on: nothing is left to read then
        self._wait_for_the_sound()
        self._report_sounds()

    # The sound --------------------------------------------------------------------------------

    def blocks(self, frames: int) -> object:
        """The next mixed block for the sound card: the render callback of the mixer.

        One block goes on where the last one ended, around a loop and up to the gate
        where practice waits; it jumps only when playing does, or when it has strayed
        from the transport the cursor reads. Silence comes while it is not playing.
        """
        if self.state is not TransportState.PLAYING or self._live:
            self._cursor = None
            return self._mixer.mix((), (), 0, frames)[0]
        keys, gains = self._stems()
        block, missing = self._mixer.mix_spans(keys, gains, self._spans(frames))
        self._dropouts += missing
        return block

    @property
    def waiting_for_sound(self) -> bool:
        """Whether playing is held while the sound at the playhead is still being rendered."""
        return self._waiting and self.state is TransportState.PLAYING

    @property
    def dropouts(self) -> int:
        """How many frames were served as silence where a sounding stem was not ready."""
        return self._dropouts

    def render_everything_again(self) -> None:
        """Empty the stem cache and render the loaded score from scratch (ADR 8)."""
        self._renderer.clear()
        self._mixer.drop()
        self._heard.clear()
        self._plan = None
        self._replan()

    def _frame(self, seconds: float) -> int:
        """The frame of the stems at a performance time: they are rendered at the chosen tempo."""
        return round(seconds * self._sample_rate / self._base_rate)

    def _loop_frames(self) -> tuple[int, int] | None:
        """The frames the loop starts and stops at, or None without a loop."""
        loop = self._transport.loop
        return None if loop is None else (self._frame(loop[0]), self._frame(loop[1]))

    def _spans(self, frames: int) -> list[tuple[int | None, int]]:
        """The stretches of the stems the next block is made of; None stands for silence."""
        start = self._resynced()
        loop = self._loop_frames()
        held = self._transport.gate
        gate = None if held is None else self._frame(held)
        spans: list[tuple[int | None, int]] = []
        left = frames
        while left:
            count = left
            wraps = loop is not None and start < loop[1]
            if loop is not None and wraps:
                count = min(count, loop[1] - start)
            if gate is not None and start <= gate:
                count = min(count, gate - start)
            if count <= 0:  # waiting at the gate: a held note falls silent (ADR 8)
                spans.append((None, left))
                break
            spans.append((start, count))
            start += count
            left -= count
            if loop is not None and wraps and start == loop[1]:
                start = loop[0]
        self._cursor = start
        return spans

    def _resynced(self) -> int:
        """Where the next block begins: after the last one, unless playing is elsewhere."""
        expected = self._frame(self._transport.position())
        generation = self._transport.generation
        cursor = self._cursor
        if (
            cursor is None
            or generation != self._cursor_generation
            or self._apart(cursor, expected) > RESYNC_SECONDS * self._sample_rate
        ):
            cursor = expected
        self._cursor_generation = generation
        return cursor

    def _apart(self, one: int, other: int) -> int:
        """How many frames lie between two places, the short way round a loop they are in."""
        apart = abs(one - other)
        loop = self._loop_frames()
        if loop is not None and all(loop[0] <= place <= loop[1] for place in (one, other)):
            return min(apart, loop[1] - loop[0] - apart)
        return apart

    def _prepare_ahead(self) -> None:
        """Have the mixer read what is about to be played, so the sound card never waits."""
        if self._plan is None:
            return
        keys, gains = self._stems()
        here = self._cursor
        if here is None:
            here = self._frame(self._transport.position())
        ahead = round(PREPARE_SECONDS * self._sample_rate)
        spans = [(here, ahead)]
        loop = self._loop_frames()
        if loop is not None:
            spans.append((loop[0], ahead))
        self._mixer.prepare(keys, gains, spans)

    def _wait_for_the_sound(self) -> None:
        """Hold the playhead while what is to be heard there is still being rendered.

        Pressing play just after an edit then starts a moment late instead of losing
        the first notes. A gate somebody else set, as practice does, is left alone. Nothing is
        waited for that nothing is rendering, as after a worker failed: it is heard as silence.
        """
        if self._in_process or self.state is not TransportState.PLAYING:
            return
        if not self._waiting and self._transport.gate is not None:
            return
        coming = not self._live and not self._ready_at(max(self._transport.position(), 0.0))
        ready = not (coming and self._renderer.busy())
        if self._waiting and ready:
            self._waiting = False
            self._transport.hold_at(None)
        elif not self._waiting and not ready:
            self._waiting = True
            self._transport.hold_here()

    def _ready_at(self, position: float) -> bool:
        """Whether every stem that would be heard at a performance time can be."""
        frame = self._frame(position)
        second = frame // self._sample_rate
        for key, gain in zip(*self._stems(), strict=True):
            if gain and (key, second) not in self._heard:
                if not self._renderer.ready(key, frame):
                    return False
                self._heard.add((key, second))
        return True

    # The stems --------------------------------------------------------------------------------

    def _percent(self) -> float:
        """The playing tempo, as per cent of the written one."""
        return self._base_rate * 100.0

    def _replan(self) -> None:
        """Plan the stems again, forget the ones gone, and render the ones missing."""
        if self._score is None:
            return
        sound = f"{soundfont_identity(self._soundfont)}:{self._variant}"
        settings = RenderSettings(sound, self._percent(), self._sample_rate)
        fresh = make_plan(self._score, self._notes, self._clicks, settings)
        if self._plan is not None:
            self._renderer.stop()
            self._forget_gone(fresh)
            self._heard.clear()
        self._plan = fresh
        self._planned_rate = self._base_rate
        self._render_missing(self._frame(self._transport.position()))
        self._wait_for_the_sound()  # at once: nothing is counted as lost meanwhile

    def _missing(self) -> list[StemJob]:
        """The stems of the plan that are not fully on disk, the metronome's among them."""
        if self._plan is None:
            return []
        grouped = staff_notes(self._notes)
        jobs = [
            StemJob(key, grouped.get(number, ()))
            for number, key in self._plan.stems.items()
            if not self._renderer.has(key)
        ]
        if not self._renderer.has(self._plan.metronome):
            jobs.append(StemJob(self._plan.metronome, clicks=tuple(self._clicks)))
        return jobs

    def _render_missing(self, start: int) -> None:
        """Render what is missing: here and now, or in the background from ``start`` on."""
        jobs = self._missing()
        if not jobs:
            return
        if self._in_process:
            for job in jobs:
                self._render_now(job)
            return
        self._asked_from = max(start, 0)
        self._renderer.render_async(jobs, self._sample_rate, self._percent(), self._asked_from)

    def _render_now(self, job: StemJob) -> None:
        """Render one stem in this process."""
        assert self._plan is not None
        if job.key != self._plan.metronome:
            self._renderer.render(job.key, job.notes, self._sample_rate, self._percent())
            return
        origin = min((click.time for click in job.clicks), default=0.0)
        self._renderer.render_clicks(
            job.key, job.clicks, self._sample_rate, self._percent(), origin
        )

    def _render_from_here(self) -> None:
        """After a jump to a place not rendered yet, have the rendering go there first."""
        if self._in_process or self._plan is None or self._planned_rate != self._base_rate:
            return
        here = max(self._frame(self._transport.position()), 0)
        if 0 <= here - self._asked_from < PREPARE_SECONDS * self._sample_rate:
            return  # it is being rendered first already
        if any(not self._renderer.ready(job.key, here) for job in self._missing()):
            self._render_missing(here)

    def _forget_gone(self, fresh: RenderPlan) -> None:
        """Delete the stems the fresh plan no longer has, and a replaced metronome stem."""
        assert self._plan is not None
        for key in set(self._plan.stems.values()) - set(fresh.stems.values()):
            self._renderer.forget(key)
        if fresh.metronome != self._plan.metronome:
            self._renderer.forget(self._plan.metronome)

    def _stems(self) -> tuple[list[str], list[float]]:
        """The stem keys to mix now, and their gains: one per staff, plus the metronome."""
        if self._plan is None:
            return [], []
        keys = list(self._plan.stems.values())
        gains = [0.0 if self._silent(number) else 1.0 for number in self._plan.stems]
        keys.append(self._plan.metronome)
        gains.append(self._metronome_gain())
        return keys, gains

    def _metronome_gain(self) -> float:
        """When the clicks are heard: with the metronome on, or a count-in before the music."""
        if self._metronome:
            return 1.0
        return 1.0 if self._count_in and self.position() < 0.0 else 0.0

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
        self._reset_report_at(self._transport.position())

    def _reset_report_at(self, position: float) -> None:
        """Move the sound cursor to where playing is now."""
        self._reported = bisect_left([event[0] for event in self._report], position)
        self._lapped = self._transport.laps

    def _report_sounds(self) -> None:
        """Tell the listener of the sounds that have come to pass since the last tick."""
        if self._synth.listener is None:
            self._reported = len(self._report)
            return
        position = self._transport.position()
        loop = self._transport.loop
        if loop is not None and self._transport.laps != self._lapped:
            self._report_until(loop[1], position + loop[1] - loop[0])  # the pass just ended
            self._reset_report_at(loop[0])
        self._report_until(position, position)

    def _report_until(self, until: float, position: float) -> None:
        """Tell of the sounds up to a performance time, with playing now at ``position``."""
        assert self._synth.listener is not None
        while self._reported < len(self._report) and self._report[self._reported][0] <= until:
            time, kind, pitch, velocity, channel = self._report[self._reported]
            self._reported += 1
            if kind == "on" and self._silent(channel // 8):
                continue  # a muted staff is not heard, so it is no part of a recording
            if kind == "click" and not (self._metronome or (self._count_in and time < 0.0)):
                continue
            at = self._clock.now() - (position - time) / max(self._transport.rate, 1e-9)
            self._synth.listener(kind, at, pitch, velocity, channel)
