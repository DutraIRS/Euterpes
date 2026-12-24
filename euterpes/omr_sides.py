"""Which side of its note a sign of a scanned page stands on.

LilyPond sets the dots and the accents of a note at its head, and those of two voices away from
each other. Many editions keep them all over the staff, or on the stem's side: the side is
read off the page and said to the score, which is written to have them there.
"""

from __future__ import annotations

import xml.etree.ElementTree as ElementTree
from collections.abc import Iterable, Sequence

from euterpes.core.musicxml_names import stand_on_side

type Seen = Sequence[tuple[ElementTree.Element, tuple[float, float]]]
"""The notes of a chord, each with where its head was seen."""


def is_under(y: float, chord: Seen) -> bool:
    """Whether a sign so high on the picture is nearer the foot of a chord than its top."""
    heights = [where[1] for _note, where in chord]
    return y > (min(heights) + max(heights)) / 2


def say_sides(chords: Sequence[Seen], signs: Iterable[tuple[int, str, float]]) -> None:
    """Say of the articulations written at chords whether they stand over them or under them.

    Args:
        chords: The page's chords.
        signs: Of each sign the number of its chord, its name in MusicXML and how high it is.
    """
    for index, kind, y in signs:
        chord = chords[index]
        for note, _where in chord:
            for mark in note.findall(f"notations/articulations/{kind}"):
                stand_on_side(mark, below=is_under(y, chord))
