"""The transport: a small state machine that maps wall-clock time to performance time.

The sound card gives us wall-clock time through the :class:`~euterpes.core.ports.Clock` port.
A performance has its own time: it pauses, seeks, loops a region, runs faster or slower, and
waits at a gate for the player. :class:`Transport` holds the few numbers that turn one into
the other. Every transition folds the elapsed wall time into an anchor, so between
transitions the arithmetic is a single multiply-add and exact whenever the clock is.
"""

from __future__ import annotations

from enum import Enum, auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from euterpes.core.ports import Clock


class State(Enum):
    """The three states of playback."""

    STOPPED = auto()
    PLAYING = auto()
    PAUSED = auto()


class Transport:
    """The playback state machine.

    The transport keeps two anchors: the wall-clock reading and the performance time that
    went with it. Between transitions::

        performance = anchor_perf + (clock.now() - anchor_wall) * tempo_scale

    wrapped into the loop region if one is set. Pauses, seeks, tempo changes and gate
    releases all re-fold the anchors, so nothing accumulates drift.

    Attributes:
        duration: The total length of the performance, in seconds at written tempo.
    """

    duration: float

    def __init__(self, clock: Clock, duration: float = 0.0) -> None:
        """Make a stopped transport reading ``clock``.

        Args:
            clock: The source of wall-clock time; a fake in tests.
            duration: The total length of the performance, in seconds.
        """
        self._clock = clock
        self.duration = duration
        self._state = State.STOPPED
        self._anchor_perf = 0.0
        self._anchor_wall = clock.now()
        self._scale = 1.0
        self._loop: tuple[float, float] | None = None
        self._held_at: float | None = None

    @property
    def state(self) -> State:
        """The current state."""
        return self._state

    @property
    def tempo_scale(self) -> float:
        """The tempo scale: 1.0 is written tempo, 2.0 twice as fast."""
        return self._scale

    @property
    def loop(self) -> tuple[float, float] | None:
        """The loop region ``(start, end)`` in performance seconds, or None."""
        return self._loop

    @property
    def holding(self) -> bool:
        """Whether the gate is held, freezing performance time."""
        return self._held_at is not None

    def play(self) -> None:
        """Start, or resume after a pause. Does nothing if already playing."""
        if self._state is not State.PLAYING:
            self._fold()
            self._state = State.PLAYING

    def pause(self) -> None:
        """Freeze performance time. Does nothing unless playing."""
        if self._state is State.PLAYING:
            self._fold()
            self._state = State.PAUSED

    def stop(self) -> None:
        """Return to the beginning and stop. Clears the hold; keeps loop and tempo scale."""
        self._held_at = None
        self._anchor_perf = 0.0
        self._anchor_wall = self._clock.now()
        self._state = State.STOPPED

    def seek(self, seconds: float) -> None:
        """Jump to ``seconds`` of performance time, in any state."""
        seconds = max(0.0, seconds)
        self._held_at = None
        self._anchor_perf = self._wrap(seconds)
        self._anchor_wall = self._clock.now()
        if self._state is State.PLAYING and seconds >= self.duration:
            self._state = State.STOPPED

    def set_tempo_scale(self, factor: float) -> None:
        """Set the tempo scale; 1.0 is written tempo, 2.0 twice as fast."""
        if factor <= 0.0:
            raise ValueError(f"tempo scale must be positive, not {factor}")
        self._fold()
        self._scale = factor

    def set_loop(self, start: float, end: float) -> None:
        """Loop the region ``start`` to ``end`` of performance time.

        Raises:
            ValueError: If the region is empty or negative.
        """
        if not 0.0 <= start < end:
            raise ValueError(f"loop region must satisfy 0 <= start < end, not {start}..{end}")
        self._fold()
        self._loop = (start, end)

    def clear_loop(self) -> None:
        """Stop looping. The unwrapped performance time is kept."""
        self._loop = None
        self._anchor_wall = self._clock.now()

    def hold(self) -> None:
        """Hold the gate: performance time freezes while the clock runs."""
        if self._held_at is None:
            self._held_at = self._clock.now()

    def release(self) -> None:
        """Release the gate: performance time runs again, the held time discarded."""
        if self._held_at is not None:
            self._fold()
            self._held_at = None

    def performance_time(self) -> float:
        """The current performance time in seconds, wrapped into the loop region."""
        if self._state is not State.PLAYING:
            return self._wrap(self._anchor_perf)
        return self._wrap(self._elapsed_perf())

    def position(self) -> float:
        """The place in the performance as a fraction, 0.0 to 1.0.

        Returns 0.0 when there is no duration to divide by.
        """
        if self.duration <= 0.0:
            return 0.0
        return self.performance_time() / self.duration

    def _elapsed_perf(self) -> float:
        """Performance time from the anchors to now, honouring pauses and a held gate."""
        if self._state is not State.PLAYING:
            return self._anchor_perf
        now = self._clock.now()
        wall = self._held_at if self._held_at is not None else now
        return self._anchor_perf + (wall - self._anchor_wall) * self._scale

    def _wrap(self, seconds: float) -> float:
        """Wrap ``seconds`` into the loop region once it passes the loop end."""
        if self._loop is None:
            return seconds
        start, end = self._loop
        if seconds < end:
            return seconds
        return start + (seconds - start) % (end - start)

    def _fold(self) -> None:
        """Fold the elapsed time since the anchors into them, at this instant."""
        self._anchor_perf = self._wrap(self._elapsed_perf())
        self._anchor_wall = self._clock.now()
        if self._held_at is not None:
            self._held_at = self._anchor_wall
