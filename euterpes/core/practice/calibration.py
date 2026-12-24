"""Delay calibration: tap along with the clicks, and the input delay is measured.

A player hears a click, presses a key, and the program receives the note some
milliseconds later. The distance from each click to the tap that answers it is that input's
delay. :class:`Calibration` keeps the taps that answer clicks and takes the median of their
distances, so one stray tap does not spoil the measurement.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from statistics import median

MIN_TAPS = 4
"""How many taps a measurement needs at the least."""

MAX_TAPS = 16
"""How many taps are kept; older ones are dropped, so the run stays short."""

WINDOW = 0.2
"""How many seconds after a click a tap still answers it."""


@dataclass(frozen=True, slots=True)
class Tap:
    """One tap, and the click it answers.

    Attributes:
        at: When the tap reached the program, on the clock the clicks were scheduled on.
        click: The time of the click it answers, or None for one that answers nothing.
    """

    at: float
    click: float | None


@dataclass(frozen=True, slots=True)
class Measurement:
    """What a calibration found.

    Attributes:
        taps: The taps counted, each with the click it answered, in tap order.
        delay: The median distance from each counted tap to its click, in seconds.
    """

    taps: tuple[Tap, ...]
    delay: float


class Calibration:
    """Collects taps against the clicks of a run and measures the input delay."""

    def __init__(self, clicks: tuple[float, ...]) -> None:
        if not clicks:
            raise ValueError("calibration needs at least one click")
        self._clicks = tuple(sorted(clicks))
        self._taps: list[Tap] = []
        self._answered: set[float] = set()

    @property
    def clicks(self) -> tuple[float, ...]:
        """The click times, in order."""
        return self._clicks

    @property
    def taps(self) -> tuple[Tap, ...]:
        """The taps so far, each with the click it answers, in tap order."""
        return tuple(self._taps)

    def tap(self, at: float) -> bool:
        """Record a tap and return whether it answered a click.

        A tap answers the latest click before it, when it comes within :data:`WINDOW` seconds
        of it and no other tap has answered that click. Taps that answer nothing are kept out
        of the count, and a click nobody answers is passed over.
        """
        click = self._last_click(at)
        answered = click if click not in self._answered else None
        if answered is not None:
            self._answered.add(answered)
        self._taps.append(Tap(at, answered))
        del self._taps[:-MAX_TAPS]
        return answered is not None

    def _last_click(self, at: float) -> float | None:
        """The latest click at or before a moment, if it is near enough to be answered."""
        index = bisect_right(self._clicks, at) - 1
        if index < 0 or at - self._clicks[index] > WINDOW:
            return None
        return self._clicks[index]

    @property
    def ready(self) -> bool:
        """Whether enough taps have been counted to measure the delay."""
        return self.counted >= MIN_TAPS

    @property
    def counted(self) -> int:
        """How many taps answered a click."""
        return len(self._answered)

    def measure(self) -> float | None:
        """The median delay of the counted taps, or None before there are enough."""
        if not self.ready:
            return None
        distances = [tap.at - tap.click for tap in self._taps if tap.click is not None]
        return median(distances)
