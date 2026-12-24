"""How much room a page leaves between the words sung under a staff and the notes about them.

The words under a line of music stand at one distance from their staff, and lower where a note, a
slur or a hyphen's own note would come too near. Where the next staff or its notes would, they
stand higher. How near that is, is a habit of the edition. A page tells how low each line of words
stands; once the score is engraved with its words against the notes, the room that puts most of
them where they are printed is the page's.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from statistics import median

from euterpes.core.engraving import Layout, LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Text
from euterpes.core.model import LyricLook, Score

_LEVEL = 0.15
"""How near one another two heights are taken to be one, in staff spaces."""
_AGAINST = 3.0
"""How far under the middle of its staff a line of words is set for the notes to push it."""
_UNTIL = 40.0
"""The same for the next staff to stop it."""
_FAR = 1.0
"""A line of words further than this from its place says no more than that it is out of it."""

type _Row = tuple[Fraction, int]
"""A line of words: the position its line of music begins at, and its staff's number."""


@dataclass(frozen=True, slots=True)
class _Told:
    """How far under the middle of its staff a line of words is printed, and what it says."""

    under: float
    syllables: frozenset[str]


def with_lyric_room(score: Score, written: Score, sung: Mapping[int, float], width: float) -> Score:
    """The score with the room its lines of words keep from the notes as it is printed.

    Args:
        score: The score, as read.
        written: The score as its LilyPond file reads back, its notes where they are printed.
        sung: How far under the middle of its staff the first verse of a note stands, by the
            note's id in ``score``.
        width: The room for a line of music, in staff spaces.
    """
    look = score.lyric_look
    rows = _rows(score, sung)
    if any(told.under > look.under + _LEVEL for told in rows.values()):
        against = _feet(written, replace(look, under=_AGAINST, room=0.0), rows, width)
        pairs = [(rows[row].under, at) for row, at in against.items()]
        look = replace(look, room=_fitted(look, pairs))
    if rows and len(score.staves) > 1:
        look = replace(look, next_room=_next_room(written, look, rows, width))
    return replace(score, lyric_look=look)


def _next_room(written: Score, look: LyricLook, rows: Mapping[_Row, _Told], width: float) -> float:
    """The room to the next staff that puts most lines of words where they are printed.

    It is LilyPond's own, or less where the page has words nearer to that staff than it would.
    """
    usual = _feet(written, look, rows, width)
    if not any(at < rows[row].under - _LEVEL for row, at in usual.items()):
        return look.next_room
    nearest = _feet(written, replace(look, under=_UNTIL, next_room=0.0), rows, width)

    def off(room: float) -> float:
        return sum(
            min(abs(max(at, min(look.under, nearest[row] - room)) - rows[row].under), _FAR)
            for row, at in usual.items()
        )

    asked = {math.floor((nearest[row] - rows[row].under) * 10) / 10 for row in usual}
    less = sorted((room for room in asked if 0 <= room < look.next_room), reverse=True)
    return min([look.next_room, *less], key=off)


def _feet(
    written: Score, look: LyricLook, rows: Mapping[_Row, _Told], width: float
) -> dict[_Row, float]:
    """How far under the middle of its staff each line of words is engraved with such a look."""
    layout = layout_score(replace(written, lyric_look=look), LayoutOptions(width=width))
    feet = {row: _foot(layout, row, told) for row, told in rows.items()}
    return {row: at for row, at in feet.items() if at is not None}


def _rows(score: Score, sung: Mapping[int, float]) -> dict[_Row, _Told]:
    """The lines of words of a score that are printed under their staves."""
    starts = [place.position for place in score.system_places]
    heights: dict[_Row, list[float]] = {}
    said: dict[_Row, set[str]] = {}
    for staff in score.staves:
        for voice in staff.voices:
            for event in voice.events:
                before = [start for start in starts if start <= event.onset]
                if event.id in sung and before:
                    row = before[-1], staff.number
                    heights.setdefault(row, []).append(sung[event.id])
                    said.setdefault(row, set()).update(
                        each.text for each in event.lyrics if each.verse == 0
                    )
    return {row: _Told(median(own), frozenset(said[row])) for row, own in heights.items()}


def _foot(layout: Layout, row: _Row, told: _Told) -> float | None:
    """How far under the middle of its staff a line of words is engraved."""
    start, number = row
    for system in layout.systems:
        if system.start != start or number not in system.staff_numbers:
            continue
        place = system.staff_numbers.index(number)
        middle = system.staff_tops[place] + 2.0
        until = [*system.staff_tops[place + 1 :], float("inf")][0]
        found = Counter(
            round(item.y - middle, 3)
            for item in system.items
            if isinstance(item, Text)
            and item.text in told.syllables
            and middle + 2 < item.y < until
        )
        return found.most_common(1)[0][0] if found else None
    return None


def _fitted(look: LyricLook, rows: Sequence[tuple[float, float]]) -> float:
    """The room that puts most lines of words where they are printed.

    ``rows`` are how low each is printed, and how low it is with no room at all.
    """

    def off(room: float) -> float:
        return sum(
            min(abs(max(look.under, against + room) - printed), _FAR) for printed, against in rows
        )

    usual = look.room
    asked = {round(printed - against, 1) for printed, against in rows if printed > against}
    best = min(sorted(asked), key=off, default=usual)
    return best if off(best) < off(usual) - _LEVEL else usual
