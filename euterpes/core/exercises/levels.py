"""What the exercises show alike on the desktop and in the Android app.

Each level's words, and dictation's marks and writing tools.
"""

from __future__ import annotations

from euterpes.core.symbols import Symbol
from euterpes.core.text import N_

RHYTHM_LEVELS = {
    1: N_("Level 1: quarter notes and half notes"),
    2: N_("Level 2: rests, dotted half notes and whole notes"),
    3: N_("Level 3: eighth notes"),
    4: N_("Level 4: dotted notes, eighth rests and 6/8"),
    5: N_("Level 5: sixteenth notes, syncopation and 5/4"),
    6: N_("Level 6: ties over the bar line, 9/8 and 12/8"),
}
"""The levels of the rhythms the rhythm game makes."""

MELODY_LEVELS = {
    1: N_("Level 1: steps, in C, G and F major"),
    2: N_("Level 2: thirds and rests, in D and B-flat major too"),
    3: N_("Level 3: leaps to a fifth and eighth notes"),
    4: N_("Level 4: dotted notes, 6/8 and three sharps or flats"),
    5: N_("Level 5: minor keys, ties, articulation and dynamics"),
    6: N_("Level 6: wide leaps, sixteenth notes and four sharps or flats"),
}
"""The levels of the melodies sight-reading and dictation make."""

DIMENSION_NAMES = {
    "intervals": (
        N_("Intervals"),
        N_("The steps from each note to the next, wherever the melody starts"),
    ),
    "pitch": (N_("Pitch"), N_("The notes themselves, in the right octave")),
    "rhythm": (N_("Rhythm"), N_("Where each note begins and how long it lasts")),
    "articulation": (N_("Articulation"), N_("Staccato, accents and the other marks")),
    "dynamics": (N_("Dynamics"), N_("The dynamic on each note: the same word at the same moment")),
    "rests": (N_("Rests and ties"), N_("The rests, where and how long, and the ties")),
}
"""The six ways a dictation is marked (:mod:`.marking`), each in words and with its tip."""

ANSWER_TOOLS = {
    "Note": ("value 0", "value 1", "value 2", "value 3", "value 4", "dot"),
    "Rests": ("rest", "rest 1", "rest 2", "rest 3"),
    "Accidentals": ("sharp", "flat", "natural"),
    "Articulations": ("legato", "mark staccato", "mark accent", "mark tenuto"),
    "Dynamics": (
        "dynamic pp",
        "dynamic p",
        "dynamic mp",
        "dynamic mf",
        "dynamic f",
        "dynamic ff",
    ),
}
"""The writing tools the answer staff offers, by the caption of their palette group."""

TIE = Symbol("mark tie", "‿", N_("Tie to the next note"))
"""The answer staff's own tool: the main palette has none, as a tie is written in the text."""

ANSWER_COMMANDS = frozenset(
    command for commands in ANSWER_TOOLS.values() for command in commands
) | {TIE.command, "delete"}
"""Every command the answer staff takes: its tools, the tie, and deleting the notes chosen."""
