"""Frequencies, note names and cents, in equal temperament.

This is what the tuner shows: the nearest note to a frequency and how many cents it is off.
A cent is a hundredth of a semitone.
"""

from __future__ import annotations

import math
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


_NATURAL_PITCH = (("C", 0), ("D", 2), ("E", 4), ("F", 5), ("G", 7), ("A", 9), ("B", 11))
_ACCIDENTAL = {-1: "♭", 0: "", 1: "♯"}


def spellings(midi: int) -> tuple[tuple[str, int], ...]:
    """Every name and octave a MIDI number can be written as, with one or no accidental.

    ``spellings(60)`` is ``(("C", 4), ("B♯", 3))``; ``spellings(61)`` is ``(("C♯", 4), ("D♭", 4))``.
    """
    found = []
    for letter, natural in _NATURAL_PITCH:
        for alter in (-1, 0, 1):
            if (natural + alter) % 12 == midi % 12:
                octave = (midi - alter - natural) // 12 - 1
                found.append((letter + _ACCIDENTAL[alter], octave))
    return tuple(found)


def plain_first(midi: int) -> tuple[tuple[str, int], ...]:
    """A note's :func:`spellings` with the one without an accidental first."""
    return tuple(sorted(spellings(midi), key=lambda item: len(item[0]) > 1))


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

    @property
    def trend(self) -> int:
        """Which way the tuning went: -1 flatter, 1 sharper, 0 steady (under a cent a minute)."""
        if abs(self.drift_per_minute) < 1:
            return 0
        return 1 if self.drift_per_minute > 0 else -1


CHART_POINTS = 600
"""The most points a session's chart keeps: however long the session, all of it fits."""

FIRST_SLICE = 0.25
"""The length of a chart point at the start of a session, in seconds; it doubles as needed."""

TUNING_RANGE = 50.0
"""Readings further off than this, in cents, are another note: not counted as tuning."""


class TuningLog:
    """A tuning session: a summary of all its readings and a chart of the whole of it.

    Memory stays the same however long the session lasts. The summary is kept as running
    sums, so a twenty-minute session is summarised whole, not its last minutes. The chart
    keeps the mean cents of slices of time that double in length whenever more than
    :data:`CHART_POINTS` would be needed. A reading more than :data:`TUNING_RANGE` cents
    off (a string still far from its note, in fixed mode) is not tuning and is left out.
    """

    def __init__(self, points: int = CHART_POINTS, first_slice: float = FIRST_SLICE) -> None:
        self._points = points
        self._first_slice = first_slice
        self.clear()

    def clear(self) -> None:
        """Forget the session."""
        self._slice = self._first_slice
        self._slices: list[list[float]] = []  # [start, sum of cents, count], oldest first
        self._origin: float | None = None
        self._count = 0
        self._last = 0.0
        self._sums = [0.0] * 5  # t, cents, t², t × cents, |cents|
        self._in_tune = 0

    def add(self, seconds: float, cents: float, unfolded: bool = False) -> None:
        """Count one reading: when it was taken, and how many cents off it was.

        Args:
            seconds: When the reading was taken, on the input stream's clock.
            cents: How many cents off it was. In auto mode this is folded into -50 to 50,
                and readings beyond that band are noise the log ignores. In fixed mode
                (``unfolded``) the cents are not folded: a string a whole tone low reads
                -200 and is exactly what the chart and the summary are for, so it counts.
            unfolded: Whether the cents are an unfolded distance to the chosen note.
        """
        if not unfolded and abs(cents) > TUNING_RANGE:
            return
        if self._origin is None:
            self._origin = seconds
        elapsed = seconds - self._origin
        self._count += 1
        self._last = max(self._last, elapsed)
        for index, value in enumerate(
            (elapsed, cents, elapsed * elapsed, elapsed * cents, abs(cents))
        ):
            self._sums[index] += value
        self._in_tune += abs(cents) <= IN_TUNE_CENTS
        self._chart(elapsed, cents)

    def _chart(self, elapsed: float, cents: float) -> None:
        start = math.floor(elapsed / self._slice) * self._slice
        if self._slices and self._slices[-1][0] == start:
            self._slices[-1][1] += cents
            self._slices[-1][2] += 1
            return
        self._slices.append([start, cents, 1])
        while len(self._slices) > self._points:
            self._widen()

    def _widen(self) -> None:
        """Merge the slices in pairs: the chart keeps the whole session in half the points."""
        self._slice *= 2
        merged: list[list[float]] = []
        for start, total, count in self._slices:
            start = math.floor(start / self._slice) * self._slice
            if merged and merged[-1][0] == start:
                merged[-1][1] += total
                merged[-1][2] += count
            else:
                merged.append([start, total, count])
        self._slices = merged

    @property
    def slice_seconds(self) -> float:
        """How long each point of the chart is, in seconds."""
        return self._slice

    @property
    def readings(self) -> tuple[tuple[float, float], ...]:
        """The chart of the whole session, oldest first: (seconds, mean cents) of each slice."""
        origin = self._origin or 0.0
        return tuple(
            (origin + start + self._slice / 2, total / count)
            for start, total, count in self._slices
        )

    def summary(self) -> SessionSummary | None:
        """How the whole session went, or None before two readings."""
        count = self._count
        if count < 2:
            return None
        times, cents, squares, products, distances = self._sums
        variance = count * squares - times * times
        slope = (count * products - times * cents) / variance if variance > 1e-9 else 0.0
        return SessionSummary(
            readings=count,
            minutes=self._last / 60,
            mean_cents=cents / count,
            spread_cents=distances / count,
            in_tune_share=self._in_tune / count,
            drift_per_minute=slope * 60,
        )
