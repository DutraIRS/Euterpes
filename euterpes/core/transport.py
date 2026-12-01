"""The transport: where playback is, now and in the near future.

Positions are seconds of the performance at the written tempo (see
:class:`~euterpes.core.timing.Timeline`). The transport turns the clock into a position: it
plays, pauses, seeks, loops a region, runs at another rate, and holds at a *gate* until the
player is ready, which is how "wait for me" practice works.

It never sleeps and never starts a thread. It answers questions about an injected
:class:`~euterpes.core.ports.Clock`, so tests drive it with a fake one. Arithmetic is exact
(fractions of the clock's readings), so a position computed twice for the same moment is the
same number, and the scheduler can hand every note to the synthesiser exactly once.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from euterpes.core.ports import Clock

MIN_LOOP_SECONDS = 0.05
"""The shortest loop region the transport accepts."""


class TransportState(Enum):
    """The three states of playback."""

    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"


class StretchEnd(Enum):
    """Why a :class:`Stretch` stops where it does."""

    HORIZON = "horizon"
    """It reaches the end of the window that was asked about."""
    GATE = "gate"
    """Playing holds at the gate there."""
    WRAP = "wrap"
    """The loop jumps back to its start there."""
    END = "end"
    """The piece ends there."""


@dataclass(frozen=True, slots=True)
class Stretch:
    """A stretch of the performance that will be played without a jump.

    Positions from ``start`` (included) to ``end`` (excluded) are played at ``rate`` performance
    seconds per clock second, from clock time ``clock_start``.
    """

    start: Fraction
    end: Fraction
    clock_start: Fraction
    rate: Fraction
    stop: StretchEnd

    @property
    def clock_end(self) -> Fraction:
        """The clock time at which the stretch ends."""
        return self.clock_of(self.end)

    def clock_of(self, position: float | Fraction) -> Fraction:
        """The clock time at which a position of the stretch is played."""
        return self.clock_start + (Fraction(position) - self.start) / self.rate


class _Phase(Enum):
    """What a motion is doing at a given distance from its origin."""

    MOVING = "moving"
    HELD = "held"
    ENDED = "ended"


@dataclass(frozen=True, slots=True)
class _Motion:
    """Playing from an origin, with the end, the loop and the gate ahead of it.

    Distances are performance seconds travelled from the origin.
    """

    origin: Fraction
    end: Fraction
    loop: tuple[Fraction, Fraction] | None
    gate: Fraction | None

    @property
    def wrap(self) -> tuple[Fraction, Fraction] | None:
        """The loop, if playing will reach its end and jump back; otherwise None."""
        if self.loop is not None and self.origin < self.loop[1] <= self.end:
            return self.loop
        return None

    @property
    def gate_distance(self) -> Fraction | None:
        """How far playing travels before it holds at the gate, or None if it never does."""
        if self.gate is None:
            return None
        wrap = self.wrap
        if wrap is None:
            return self.gate - self.origin if self.origin <= self.gate <= self.end else None
        start, stop = wrap
        if self.origin <= self.gate < stop:
            return self.gate - self.origin
        if start <= self.gate < self.origin:
            return stop - self.origin + self.gate - start
        return None

    def wraps(self, distance: Fraction) -> int:
        """How many times playing has jumped back to the loop start after ``distance``."""
        wrap = self.wrap
        if wrap is None:
            return 0
        held = self.gate_distance
        travelled = distance if held is None else min(distance, held)
        start, stop = wrap
        beyond = self.origin + travelled - stop
        return 0 if beyond < 0 else 1 + int(beyond // (stop - start))

    def place(self, distance: Fraction) -> tuple[Fraction, _Phase]:
        """Where playing is after travelling ``distance``, and what it is doing there."""
        held = self.gate_distance
        if held is not None and distance >= held:
            assert self.gate is not None
            return self.gate, _Phase.HELD
        position = self.origin + distance
        wrap = self.wrap
        if wrap is None:
            return (self.end, _Phase.ENDED) if position >= self.end else (position, _Phase.MOVING)
        start, stop = wrap
        if position < stop:
            return position, _Phase.MOVING
        return start + (position - stop) % (stop - start), _Phase.MOVING

    def stretches(
        self, begin: Fraction, finish: Fraction, clock_origin: Fraction, rate: Fraction
    ) -> list[Stretch]:
        """The stretches played between two distances from the origin."""
        found: list[Stretch] = []
        held = self.gate_distance
        distance = begin
        while distance < finish:
            position, phase = self.place(distance)
            if phase is not _Phase.MOVING:
                break
            wrap = self.wrap
            boundary, why = (wrap[1], StretchEnd.WRAP) if wrap else (self.end, StretchEnd.END)
            until = distance + boundary - position
            if held is not None and distance < held <= until:
                until, why = held, StretchEnd.GATE
            if finish < until:
                until, why = finish, StretchEnd.HORIZON
            end = position + until - distance
            found.append(Stretch(position, end, clock_origin + distance / rate, rate, why))
            if why is not StretchEnd.WRAP:
                break
            distance = until
        return found


class Transport:
    """The one authority on where playback is."""

    def __init__(self, clock: Clock, duration: float = 0.0) -> None:
        self._clock = clock
        self._end = Fraction(max(duration, 0.0))
        self._state = TransportState.STOPPED
        self._rate = Fraction(1)
        self._origin = Fraction(0)
        self._origin_clock = self.now()
        self._loop: tuple[Fraction, Fraction] | None = None
        self._gate: Fraction | None = None
        self._generation = 0
        self._laps = 0

    # Reading ------------------------------------------------------------------------------

    def now(self) -> Fraction:
        """The clock time, exactly."""
        return Fraction(self._clock.now())

    @property
    def state(self) -> TransportState:
        """Playing, paused or stopped. Reaching the end of the piece stops the transport."""
        self._settle()
        return self._state

    @property
    def rate(self) -> float:
        """The speed of playing: 1.0 is the written tempo, 0.5 half as fast."""
        return float(self._rate)

    @property
    def duration(self) -> float:
        """The length of the performance, in seconds."""
        return float(self._end)

    @duration.setter
    def duration(self, seconds: float) -> None:
        self._settle()
        self._fold()
        self._end = Fraction(max(seconds, 0.0))
        self._origin = min(self._origin, self._end)
        self._changed()

    @property
    def loop(self) -> tuple[float, float] | None:
        """The loop region, or None."""
        return None if self._loop is None else (float(self._loop[0]), float(self._loop[1]))

    @property
    def laps(self) -> int:
        """How often playing has jumped back to the loop start since the loop was set.

        A seek or a stop starts the count again from 0.
        """
        self._settle()
        return self._laps + self._motion().wraps(self._distance(self.now()))

    @property
    def gate(self) -> float | None:
        """Where playing holds until the gate is moved or cleared, or None."""
        return None if self._gate is None else float(self._gate)

    @property
    def generation(self) -> int:
        """A number that grows whenever the future changed from what :meth:`upcoming` said."""
        return self._generation

    def position(self) -> float:
        """Where playback is now, in performance seconds."""
        self._settle()
        return float(self._place(self.now())[0])

    def position_at(self, clock: float) -> float:
        """Where playback was at a clock time since the last change, such as a key press.

        Times before the last change of motion (a play, seek, pause or gate) are taken as that
        moment. Times after now are where playback will be if nothing changes.
        """
        self._settle()
        return float(self._place(Fraction(clock))[0])

    def upcoming(self, horizon: float, since: Fraction | None = None) -> tuple[Stretch, ...]:
        """The stretches that will be played up to ``horizon`` seconds of clock time from now.

        Args:
            horizon: How far ahead to look, in clock seconds.
            since: The clock time to start from, normally where the previous answer ended.
                None starts where the current motion began. A time before that is taken as
                that moment, so nothing played since is left out.

        Returns:
            The stretches in order: usually one; more when the loop wraps; none unless playing.
            They stop at the gate and at the end of the piece.
        """
        self._settle()
        if self._state is not TransportState.PLAYING:
            return ()
        begin = self._origin_clock if since is None else max(since, self._origin_clock)
        finish = self.now() + Fraction(horizon)
        if begin >= finish:
            return ()
        return tuple(
            self._motion().stretches(
                self._distance(begin), self._distance(finish), self._origin_clock, self._rate
            )
        )

    # Changing -----------------------------------------------------------------------------

    def play(self) -> None:
        """Start, or resume after a pause. From the end of the piece, start again."""
        self._settle()
        if self._state is TransportState.PLAYING:
            return
        if self._origin >= self._end:
            self._origin = self._restart_position()
        self._state = TransportState.PLAYING
        self._origin_clock = self.now()
        self._changed()

    def pause(self) -> None:
        """Freeze playback where it is."""
        self._settle()
        if self._state is TransportState.PLAYING:
            self._fold()
            self._state = TransportState.PAUSED
            self._changed()

    def stop(self) -> None:
        """Stop and go back to the start, or to the start of the loop when there is one."""
        self._settle()
        self._state = TransportState.STOPPED
        self._origin = self._restart_position()
        self._origin_clock = self.now()
        self._laps = 0
        self._changed()

    def seek(self, position: float) -> None:
        """Jump to a position. A negative one leaves room for a count-in before the music."""
        self._settle()
        self._laps = 0
        self._origin = min(Fraction(position), self._end)
        self._origin_clock = self.now()
        self._changed()

    def set_rate(self, rate: float) -> None:
        """Play faster or slower from here on, without a jump.

        Raises:
            ValueError: If ``rate`` is not positive.
        """
        if not rate > 0:
            raise ValueError(f"the rate must be positive, got {rate}")
        self._settle()
        self._fold()
        self._rate = Fraction(rate)
        self._changed()

    def set_loop(self, start: float, end: float) -> None:
        """Repeat the region from ``start`` to ``end`` whenever playing reaches ``end``.

        A loop that lies behind the play head starts working after the next jump back to it.

        Raises:
            ValueError: If ``start`` is negative or the region is shorter than
                :data:`MIN_LOOP_SECONDS`.
        """
        if start < 0 or end - start < MIN_LOOP_SECONDS:
            raise ValueError(f"not a loop region: {start} to {end}")
        self._settle()
        self._fold()
        self._loop = (Fraction(start), Fraction(end))
        self._laps = 0
        self._changed()

    def clear_loop(self) -> None:
        """Stop looping. Playing goes on from where it is."""
        self._settle()
        self._fold()
        self._loop = None
        self._laps = 0
        self._changed()

    def hold_at(self, position: float | None) -> None:
        """Set, move or clear the gate.

        Playing does not pass the gate: it holds there until the gate is moved or cleared, and
        then goes on from the gate at once. Moving the gate further along does not change what
        was already promised, so it leaves :attr:`generation` alone.
        """
        self._settle()
        self._fold()
        before = self._motion().gate_distance
        self._gate = None if position is None else Fraction(position)
        after = self._motion().gate_distance
        if after is not None and (before is None or after < before):
            self._changed()

    def hold_here(self) -> None:
        """Set the gate where playing is, at this very moment."""
        self._settle()
        self._fold()
        self._gate = self._origin
        self._changed()

    # Inside -------------------------------------------------------------------------------

    def _motion(self) -> _Motion:
        return _Motion(self._origin, self._end, self._loop, self._gate)

    def _distance(self, clock: Fraction) -> Fraction:
        """How far playing has travelled from the origin at a clock time."""
        if self._state is not TransportState.PLAYING:
            return Fraction(0)
        return max((clock - self._origin_clock) * self._rate, Fraction(0))

    def _place(self, clock: Fraction) -> tuple[Fraction, _Phase]:
        return self._motion().place(self._distance(clock))

    def _settle(self) -> None:
        """Stop the transport if playing has reached the end of the piece."""
        if self._state is TransportState.PLAYING:
            now = self.now()
            if self._place(now)[1] is _Phase.ENDED:
                self._state = TransportState.STOPPED
                self._origin, self._origin_clock = self._end, now

    def _fold(self) -> None:
        """Begin a new motion here and now that continues the current one."""
        now = self.now()
        self._laps += self._motion().wraps(self._distance(now))
        self._origin = self._place(now)[0]
        self._origin_clock = now

    def _restart_position(self) -> Fraction:
        return self._loop[0] if self._loop is not None else Fraction(0)

    def _changed(self) -> None:
        self._generation += 1
