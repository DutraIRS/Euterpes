"""Playing a score: the transport, the synthesiser and the metronome on one clock.

The interface calls :meth:`Player.tick` about sixty times a second. Everything else answers at
once: where playback is, whether it plays. Nothing here touches a sound card or a window: the
clock and the synthesiser come in through their ports.
"""

from __future__ import annotations

from collections.abc import Collection

from euterpes.core.looping import ramp_rate
from euterpes.core.ports import Clock, Synth
from euterpes.core.scheduler import Cue, Scheduler, cues, sounds_of
from euterpes.services.score_playback import (
    LIVE_CHANNEL,
    LOOKAHEAD,
    ScorePlayback,
    SoundListener,
)

__all__ = ["LIVE_CHANNEL", "LOOKAHEAD", "Player", "SoundListener"]


class Player(ScorePlayback):
    """Plays one score at a time, handing its notes to a synthesiser as they come due.

    With a ramp on the loop, each pass is played faster than the one before.
    """

    def __init__(self, clock: Clock, synth: Synth, lookahead: float = LOOKAHEAD) -> None:
        super().__init__(clock, synth, lookahead)
        self._scheduler = Scheduler(self._transport, self._synth, (), lookahead)
        self._lap_seen = 0

    def _score_changed(self) -> None:
        self._synth.use_sounds(sounds_of(self._notes))
        self._scheduler.set_cues(self._cues())

    def _clicks_changed(self) -> None:
        self._scheduler.set_cues(self._cues())

    def _sought(self) -> None:
        self._restart_ramp()

    def _loop_changed(self) -> None:
        self._restart_ramp()

    def _cues(self) -> tuple[Cue, ...]:
        if self._score is None or self._timeline is None:
            return ()
        heard = self._clicks if self._metronome else ()
        if not self._metronome and self._count_in:
            heard = tuple(click for click in self._clicks if click.time < 0)
        notes = [note for note in self._notes if not self._silent(note.staff)]
        return cues(notes, heard)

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

    def set_metronome(self, enabled: bool) -> None:
        """Click along with the score, or stop clicking."""
        if enabled != self._metronome:
            self._metronome = enabled
            self._scheduler.set_cues(self._cues())

    def set_muted_staves(self, staves: Collection[int]) -> None:
        """Leave these staves out of what is heard, so that someone can play them."""
        muted = frozenset(staves)
        if muted != self._muted:
            self._muted = muted
            self._scheduler.set_cues(self._cues())

    def set_solo(self, staff: int | None) -> None:
        """Hear one staff alone, or all of them again with None. Muted staves stay muted."""
        if staff != self._solo:
            self._solo = staff
            self._scheduler.set_cues(self._cues())

    def tick(self) -> None:
        """Hand the synthesiser what is due soon. Call this often, from one thread."""
        self._follow_ramp()
        self._scheduler.tick()
        self._tick_pulse()

    def companion(self, synth: Synth | None = None) -> Player:
        """Another player on this one's clock, for a score of its own.

        The exercises play their short scores on it, leaving this player's score alone. It
        sounds in the synthesiser's sounds as they are, and changes none of them, unless
        ``synth`` names a synthesiser of its own, as the rhythm game's woodblock is.
        """
        return _Companion(self._clock, synth or self._synth.synth, self._lookahead)


class _Companion(Player):
    """A player that leaves the synthesiser's sounds as another player chose them."""

    def _score_changed(self) -> None:
        self._scheduler.set_cues(self._cues())
