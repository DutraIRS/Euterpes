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
from threading import Lock

from euterpes.core.metronome import Click
from euterpes.core.playback import PlayedNote
from euterpes.core.ports import Clock, StemMixer, StemRenderer, Synth
from euterpes.core.render_plan import (
    RenderPlan,
    RenderSettings,
    make_plan,
    soundfont_identity,
    staff_notes,
)
from euterpes.core.scheduler import voice_channel
from euterpes.core.transport import TransportState
from euterpes.services.score_playback import LOOKAHEAD, SILENCE, ScorePlayback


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


class RenderPlayer(ScorePlayback):
    """Plays one score at a time from rendered stems, with a metronome stem apart.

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
        self._generation = 0
        self._origin_clock = 0.0
        self._origin_position = 0.0
        self._audio = Lock()
        self._report: tuple[tuple[float, str, int, int, int], ...] = ()
        self._reported = 0

    # What happens ------------------------------------------------------------------------------

    def _score_changed(self) -> None:
        self._replan()
        self._reset_report()

    def _clicks_changed(self) -> None:
        """The count-in is part of the metronome stem: its key changes, and it renders again."""
        self._replan()

    def _rate_changed(self) -> None:
        """The tempo is rendered, not time-stretched (ADR 8, item 5): every stem again."""
        self._replan()

    def _jumped(self) -> None:
        """After a play, pause, stop, seek or rate change: resync, and cancel what sounded."""
        self._sync_origin()
        self._reset_report_at(self._transport.position())
        if self._synth.listener is not None:
            self._synth.listener(SILENCE, self._clock.now(), 0, 0, 0)

    def set_metronome(self, enabled: bool) -> None:
        """Click along with the score, or stop clicking. The metronome is a stem: its gain."""
        self._metronome = enabled

    def set_muted_staves(self, staves: Collection[int]) -> None:
        """Leave these staves out of what is heard, so that someone can play them.

        A muted stem's gain is zero: the mix changes at once and nothing is rendered.
        """
        self._muted = frozenset(staves)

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

    # The stems --------------------------------------------------------------------------------

    def _percent(self) -> float:
        """The playing tempo, as per cent of the written one."""
        return self._base_rate * 100.0

    def _replan(self) -> None:
        """Plan the stems again, forget the ones gone, and render the ones changed."""
        if self._score is None:
            return
        settings = RenderSettings(
            soundfont_identity(self._soundfont), self._percent(), self._sample_rate
        )
        fresh = make_plan(self._score, self._notes, self._clicks, settings)
        if self._plan is not None:
            self._forget_gone(fresh)
        grouped = staff_notes(self._notes)
        for number, key in fresh.stems.items():
            if not self._renders_fresh(key, number, fresh):
                continue
            render = self._renderer.render if self._in_process else self._renderer.render_async
            render(key, grouped.get(number, ()), self._sample_rate, self._percent())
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
