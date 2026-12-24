r"""Where a page has its tempo marks, and how large they are, as its file says it.

LilyPond sets a tempo mark over the note it begins at, or over the time signature there, as near
the staff as it can. MusicXML tells how far along its measure one begins (``default-x``) and how
far over the staff's top line it stands (``default-y``): once the score is engraved, how far that
is from where the mark falls is its ``extra-offset``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction
from xml.etree import ElementTree

from euterpes.core.engraving import Layout
from euterpes.core.engraving.manner import WORDS
from euterpes.core.importers.title_looks import number_in, steps_of
from euterpes.core.model import Score, TempoMark
from euterpes.core.page_scale import POINT_MM

_AWAY = 0.3
"""How far off its place a tempo mark is at least for the file to say so, in staff spaces."""


@dataclass(frozen=True, slots=True)
class PrintedTempo:
    """A tempo mark as a page has it.

    Attributes:
        along: How far from the left end of its line, or first from its measure's start, it
            begins, in staff spaces.
        over: How far over the top line of the first staff its letters stand.
        points: The size of its letters.
    """

    along: float
    over: float
    points: float


def read_tempo_place(direction: ElementTree.Element) -> PrintedTempo | None:
    """Where the first words or the metronome mark of a direction are printed; None if untold."""
    said = direction.find("direction-type/words")
    said = direction.find("direction-type/metronome") if said is None else said
    if said is None:
        return None
    along, over, points = (
        number_in(said.get(name)) for name in ("default-x", "default-y", "font-size")
    )
    if along is None or over is None or points is None or points <= 0:
        return None
    return PrintedTempo(along / 10, over / 10, points)


def with_tempos_sized(
    score: Score, printed: Mapping[Fraction, PrintedTempo], space: float
) -> Score:
    """The score with its tempo marks as large as printed, beside staves so spaced (mm)."""

    def sized(mark: TempoMark) -> TempoMark:
        place = printed.get(mark.position)
        if place is None:
            return mark
        return replace(mark, size=steps_of(place.points * POINT_MM / (WORDS * space)))

    return replace(score, tempos=tuple(map(sized, score.tempos)))


def with_tempos_moved(
    score: Score, printed: Mapping[Fraction, PrintedTempo], layout: Layout
) -> Score:
    """The score with its tempo marks moved to where they are printed.

    ``layout`` is the score's file engraved, its notes where they are printed.
    """
    drawn = {at: place for system in layout.systems for at, place in system.tempos.items()}

    def moved(mark: TempoMark) -> TempoMark:
        place, own = printed.get(mark.position), drawn.get(mark.position)
        if place is None or own is None:
            return mark
        right, up = place.along - own[0], place.over - own[1]
        shift = tuple(round(by, 1) if abs(by) >= _AWAY else 0.0 for by in (right, -up))
        return replace(mark, shift=(shift[0], shift[1]))

    return replace(score, tempos=tuple(map(moved, score.tempos)))
