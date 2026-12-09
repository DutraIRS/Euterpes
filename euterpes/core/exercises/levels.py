"""What each level of the exercises brings, in words, for the desktop and the Android app alike."""

from __future__ import annotations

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
