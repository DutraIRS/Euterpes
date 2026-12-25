"""Which side of its note a sign of a scanned page stands on, and where there.

LilyPond sets the dots and the accents of a note at its head, and those of two voices away from
each other. Many editions keep them all over the staff, or on the stem's side: the side is
read off the page and said to the score, which is written to have them there. How far off its
note a sign is printed is said with it.
"""

from __future__ import annotations

import xml.etree.ElementTree as ElementTree
from collections.abc import Iterable, Sequence

from euterpes.core.musicxml_names import stand_at, stand_on_side
from euterpes.omr_lines import Lines

type Seen = Sequence[tuple[ElementTree.Element, tuple[float, float]]]
"""The notes of a chord, each with where its head was seen."""


def is_under(y: float, chord: Seen) -> bool:
    """Whether a sign so high on the picture is nearer the foot of a chord than its top."""
    heights = [where[1] for _note, where in chord]
    return y > (min(heights) + max(heights)) / 2


def say_sides(
    chords: Sequence[Seen],
    signs: Iterable[tuple[int, str, tuple[float, float]]],
    staves: Sequence[Lines] = (),
) -> None:
    """Say of the articulations written at chords whether they stand over them, and where.

    Args:
        chords: The page's chords.
        signs: Of each sign the number of its chord, its name in MusicXML and its middle.
        staves: The lines of the page's staves, to measure the signs from.
    """
    for index, kind, where in signs:
        chord = chords[index]
        for note, _where in chord:
            for mark in note.findall(f"notations/articulations/{kind}"):
                stand_on_side(mark, below=is_under(where[1], chord))
                say_where(mark, where, chord, staves)


def say_where(
    mark: ElementTree.Element, where: tuple[float, float], chord: Seen, staves: Sequence[Lines]
) -> None:
    """Say how far the middle of a mark is from the nearest head and from the top of the staff."""
    heads = [head for _note, head in chord]
    over = [each for each in staves if each.staff.left <= where[0] <= each.staff.right]
    if not heads or not over:
        return
    staff = min(over, key=lambda each: abs(each.down(*heads[0])))
    aside = min((where[0] - x for x, _y in heads), key=abs)
    stand_at(mark, (aside / staff.space, staff.down(*where) / 2 + 2.0))
