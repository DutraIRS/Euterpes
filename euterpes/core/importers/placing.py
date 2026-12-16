r"""Where a file's layout puts each line of music, as LilyPond's ``Y-offset`` places lines.

A MusicXML layout places a line by its first staff's top line, so far below the top margin.
LilyPond's ``line-break-system-details`` places it by the top of its ink, whatever stands over
the staff: a high note, a fingering, a word. How far the ink reaches over the staff is known
once the line is engraved: so the score is laid out once, each line's reach measured, and the
``Y-offset`` set that puts the staff where the layout asks, exactly as Euterpes engraves it.

What is engraved later is the LilyPond file the score is written to, not the score as read:
the file spells a second voice only in the bars that have one, so the stems of the others
fall as the pitches say, and a file that places its lines sets its words at LilyPond's size.
So the score is written and read back before it is laid out, with every placed line marked
as placed, and the reach is the file's.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import Score
from euterpes.core.page_scale import staff_space_mm

DEFAULT_WIDTH = 120.0
"""The room for a line of music, in staff spaces, when the file sets no sheet."""


def fit_system_places(score: Score, staff_tops: Mapping[Fraction, float]) -> Score:
    """The score with each placed line's ``Y-offset`` fitted to where its staff is asked.

    ``staff_tops`` says, by position, how many spaces below the top margin a line's first
    staff's top line stands; the line's ``Y-offset`` is set to put it there as Euterpes
    engraves the line. A line the layout does not place keeps its place as given.
    """
    if not staff_tops or not score.system_places or not score.bars:
        return score
    layout = layout_score(_as_written(score, staff_tops), LayoutOptions(width=line_width(score)))
    # A beam across two staves, its stems and marks do not count for where a line stands.
    reaches = {
        system.start: system.staff_tops[0]
        - (system.top if system.skyline is None else system.skyline[0])
        for system in layout.systems
        if system.staff_tops
    }
    places = tuple(
        replace(place, y_offset=round(staff_tops[place.position] - reaches[place.position], 2))
        if place.position in staff_tops and place.position in reaches
        else place
        for place in score.system_places
    )
    return replace(score, system_places=places)


def _as_written(score: Score, staff_tops: Mapping[Fraction, float]) -> Score:
    """The score as its LilyPond file reads back, each line to be placed marked as placed.

    The ``Y-offset`` given is a stand-in: the lines fall where they fall, and only the reach
    of each over its staff is measured. The score itself is kept when its file cannot be read.
    """
    marked = replace(
        score,
        system_places=tuple(
            replace(place, y_offset=0.0) if place.position in staff_tops else place
            for place in score.system_places
        ),
    )
    try:
        read = parse(write_score(marked)).score
    except Exception:  # a score the writer cannot spell is measured as it is
        return marked
    return read if read.bars and len(read.bars) == len(score.bars) else marked


def line_width(score: Score) -> float:
    """The room for a line of music on the file's sheet, in staff spaces."""
    if score.paper_mm is None or score.margins_mm is None:
        return DEFAULT_WIDTH
    width = score.paper_mm[0] - score.margins_mm[2] - score.margins_mm[3]
    space = staff_space_mm(score)
    return width / space if width > 0 and space > 0 else DEFAULT_WIDTH
