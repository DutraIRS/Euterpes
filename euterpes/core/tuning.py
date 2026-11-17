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
