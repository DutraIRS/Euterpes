"""Exercises of the Practice page: a rhythm to play, and music to write down by ear.

:mod:`.rhythm` makes a few bars of rhythm in a time signature, at a level, and
:mod:`.dictation` a short melody in a key, in a clef. Both come out as LilyPond text, the
program's own format, which is read and shown like any score. :mod:`.marking` compares an answer
written down with the melody, in six independent ways. Everything here is plain values and seeded
random numbers: the same seed always makes the same exercise.
"""

from euterpes.core.exercises.dictation import Melody, melody
from euterpes.core.exercises.marking import DIMENSIONS, POINTS_OF, Marking, mark
from euterpes.core.exercises.rhythm import LEVELS, Meter, Rhythm, Value, meters, rhythm

__all__ = [
    "DIMENSIONS",
    "LEVELS",
    "POINTS_OF",
    "Marking",
    "Melody",
    "Meter",
    "Rhythm",
    "Value",
    "mark",
    "melody",
    "meters",
    "rhythm",
]
