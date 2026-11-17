"""Frequencies, note names and cents, in equal temperament.

This is what the tuner shows: the nearest note to a frequency and how many cents it is off.
A cent is a hundredth of a semitone.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

DEFAULT_REFERENCE = 440.0
"""The frequency of A4, in hertz."""

IN_TUNE_CENTS = 5.0
"""A note within this many cents of its target counts as in tune."""

A4_MIDI = 69
SHARP_NAMES = ("C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B")
FLAT_NAMES = ("C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B")


@dataclass(frozen=True, slots=True)
class TunerReading:
    """The nearest note to a frequency, and how far from it the frequency is.

    Attributes:
        frequency: The frequency heard, in hertz.
        midi: The MIDI number of the nearest note.
        cents: How far the frequency is from that note: -50 to 50, negative when flat.
        name: The note's name without its octave, such as ``"F♯"``.
        octave: The note's octave in scientific pitch notation: A4 is in octave 4.
    """

    frequency: float
    midi: int
    cents: float
    name: str
    octave: int

    @property
    def in_tune(self) -> bool:
        """Whether the frequency is within :data:`IN_TUNE_CENTS` of the note."""
        return abs(self.cents) <= IN_TUNE_CENTS


def midi_of(frequency: float, reference: float = DEFAULT_REFERENCE) -> float:
    """The MIDI number of a frequency, with a fraction: 69.5 is a quarter tone above A4.

    Raises:
        ValueError: If the frequency or the reference is not positive.
    """
    if frequency <= 0 or reference <= 0:
        raise ValueError(f"frequencies must be positive, got {frequency} and {reference}")
    return A4_MIDI + 12 * math.log2(frequency / reference)


def frequency_of(midi: float, reference: float = DEFAULT_REFERENCE) -> float:
    """The frequency of a MIDI number."""
    return reference * 2 ** ((midi - A4_MIDI) / 12)


def note_name(midi: int, sharps: bool = True) -> tuple[str, int]:
    """The name and octave of a MIDI number: ``note_name(61)`` is ``("C♯", 4)``."""
    names = SHARP_NAMES if sharps else FLAT_NAMES
    return names[midi % 12], midi // 12 - 1


def reading(
    frequency: float, reference: float = DEFAULT_REFERENCE, sharps: bool = True
) -> TunerReading:
    """What the tuner shows for a frequency.

    Raises:
        ValueError: If the frequency or the reference is not positive.
    """
    exact = midi_of(frequency, reference)
    nearest = round(exact)
    name, octave = note_name(nearest, sharps)
    return TunerReading(frequency, nearest, (exact - nearest) * 100, name, octave)


STRINGS: dict[str, tuple[int, ...]] = {
    "guitar": (40, 45, 50, 55, 59, 64),
    "bass": (28, 33, 38, 43),
    "ukulele": (67, 60, 64, 69),
    "violin": (55, 62, 69, 76),
    "viola": (48, 55, 62, 69),
    "cello": (36, 43, 50, 57),
}
"""The open strings of instruments in their standard tuning, as MIDI numbers, lowest string
first (the ukulele's re-entrant G first, as it is strung)."""


def reading_against(
    frequency: float, target: int, reference: float = DEFAULT_REFERENCE, sharps: bool = True
) -> TunerReading:
    """What the tuner shows in fixed mode: how far a frequency is from one chosen note.

    The cents are not folded into -50 to 50: a string a whole tone low reads -200.

    Raises:
        ValueError: If the frequency or the reference is not positive.
    """
    name, octave = note_name(target, sharps)
    return TunerReading(
        frequency, target, (midi_of(frequency, reference) - target) * 100, name, octave
    )


@dataclass(frozen=True, slots=True)
class SessionSummary:
    """How a tuning session went.

    Attributes:
        readings: How many readings it holds.
        minutes: How long it lasted, from the first reading to the last.
        mean_cents: The average offset: negative when the notes were flat on the whole.
        spread_cents: The average distance from the target, sharp or flat.
        in_tune_share: The share of readings within :data:`IN_TUNE_CENTS`, from 0 to 1.
        drift_per_minute: How the offset moved, in cents a minute: negative if the notes
            went flatter as the session went on.
    """

    readings: int
    minutes: float
    mean_cents: float
    spread_cents: float
    in_tune_share: float
    drift_per_minute: float

    def to_mapping(self) -> dict[str, float]:
        """The summary as plain numbers, for keeping between sessions."""
        return {
            "readings": self.readings,
            "minutes": self.minutes,
            "mean_cents": self.mean_cents,
            "spread_cents": self.spread_cents,
            "in_tune_share": self.in_tune_share,
            "drift_per_minute": self.drift_per_minute,
        }

    @staticmethod
    def from_mapping(data: dict[str, float]) -> SessionSummary:
        """A summary read back from :meth:`to_mapping`."""
        return SessionSummary(
            int(data["readings"]),
            float(data["minutes"]),
            float(data["mean_cents"]),
            float(data["spread_cents"]),
            float(data["in_tune_share"]),
            float(data["drift_per_minute"]),
        )


class TuningLog:
    """The cents of each reading over a session, the oldest dropped beyond a limit."""

    def __init__(self, limit: int = 6000) -> None:
        self._readings: deque[tuple[float, float]] = deque(maxlen=limit)

    def add(self, seconds: float, cents: float) -> None:
        """Keep one reading: when it was taken, and how many cents off it was."""
        self._readings.append((seconds, cents))

    def clear(self) -> None:
        """Forget every reading."""
        self._readings.clear()

    @property
    def readings(self) -> tuple[tuple[float, float], ...]:
        """The readings kept, oldest first, as (seconds, cents)."""
        return tuple(self._readings)

    def summary(self) -> SessionSummary | None:
        """How the session went, or None before two readings."""
        if len(self._readings) < 2:
            return None
        times = [seconds for seconds, _ in self._readings]
        cents = [value for _, value in self._readings]
        count = len(cents)
        mean_time, mean_cents = sum(times) / count, sum(cents) / count
        variance = sum((t - mean_time) ** 2 for t in times)
        slope = (
            sum((t - mean_time) * (c - mean_cents) for t, c in zip(times, cents, strict=True))
            / variance
            if variance
            else 0.0
        )
        return SessionSummary(
            readings=count,
            minutes=(times[-1] - times[0]) / 60,
            mean_cents=mean_cents,
            spread_cents=sum(abs(value) for value in cents) / count,
            in_tune_share=sum(abs(value) <= IN_TUNE_CENTS for value in cents) / count,
            drift_per_minute=slope * 60,
        )
