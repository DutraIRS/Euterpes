"""Practice: comparing what the player plays with what is written.

Every kind of input (a MIDI keyboard, the computer keyboard, the microphone) produces attempts:
a pitch played at a moment of the performance. The expected notes come from the part the player
chose (:func:`expected_notes`). A follower compares the two:

- :class:`WaitFollower` holds the music at each expected chord until it has been played.
- :class:`TempoFollower` lets the music run and judges each note on time, early, late, wrong
  or missed.

Every :class:`Judgement` names the written event it concerns, so the score can colour it, and
:func:`summarise` turns a run into figures.
"""

from euterpes.core.practice.calibration import Calibration, Measurement, Tap
from euterpes.core.practice.expected import Chord, Expected, chords, expected_notes
from euterpes.core.practice.followers import Follower, TempoFollower, WaitFollower
from euterpes.core.practice.judging import (
    LENGTHS,
    Attempt,
    Judgement,
    Summary,
    Verdict,
    counted,
    marks,
    summarise,
    worse,
)
from euterpes.core.practice.segment import HeardNote, Segmenter
from euterpes.core.practice.suggest import Suggestion, suggest
from euterpes.core.practice.weakness import Stats, analyse, piece_key

__all__ = [
    "LENGTHS",
    "Attempt",
    "Calibration",
    "Chord",
    "Expected",
    "Follower",
    "HeardNote",
    "Judgement",
    "Measurement",
    "Segmenter",
    "Stats",
    "Suggestion",
    "Summary",
    "Tap",
    "TempoFollower",
    "Verdict",
    "WaitFollower",
    "analyse",
    "chords",
    "counted",
    "expected_notes",
    "marks",
    "piece_key",
    "suggest",
    "summarise",
    "worse",
]
