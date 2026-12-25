"""The marks of the notes under a slur or a tie that stand past it, as LilyPond sets them.

A slur goes round the dot, the dash, the wedge, the hat, the turns and the cross of a stopped note
(:mod:`~euterpes.core.engraving.slurs`). A trill, the signs of a segno and a coda, the ring of an
open note and a snap pizzicato always stand past it; an accent, a mordent, a bow, a harmonic and a
fingering where it would run through them, and stay by their note where it leaves them room. The
fermatas are set past all that is there, later. The numbers are LilyPond 2.26's, in staff spaces.

No mark stays between a tie and its note: the dot, the dash, the wedge and the hat, which stand
in the spaces of the staff, go to the next space where the tie would touch them, or outside the
staff just past it.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from itertools import pairwise

from euterpes.core.engraving.arcs import along, bulge
from euterpes.core.engraving.canvas import Drawn, ink_box
from euterpes.core.engraving.primitives import Curve, Glyph
from euterpes.core.engraving.scripts import glyphs_of
from euterpes.core.engraving.slurs import Span

SLUR_PAD = 0.2
"""The room between such a mark and the middle of the slur's ink."""

_PAST = glyphs_of("snappizzicato", "trill", "open", "halfopen", "segno", "coda")
"""What stands past every slur over its note."""
_ROUND = glyphs_of(
    "accent",
    "portato",
    "prall",
    "mordent",
    "prallprall",
    "prallmordent",
    "upbow",
    "downbow",
    "flageolet",
    "thumb",
)
"""What does so where the slur would run through it, as a fingering does."""
_IN_SPACES = glyphs_of("staccato", "tenuto", "staccatissimo", "marcato")
"""The marks that stand in the middle of a space inside the staff."""
_FINGER_PAD = 0.5
"""The room between a fingering and the mark it is stacked past."""
_MARK_PAD = 0.2
_STEP = 0.05
"""How finely a mark outside the staff is moved off a tie."""
_POINTS = 60


def clear_ties(lines: Sequence[Drawn], ties: Collection[int]) -> None:
    """Move the dots, dashes, wedges and hats that a tie touches to the next space.

    ``ties`` has the ids of the ties' curves. What is stacked past such a mark makes room.
    """
    for line in lines:
        marks = [
            index
            for index, item in enumerate(line.items)
            if isinstance(item, Glyph) and item.name in _IN_SPACES
        ]
        for arc in line.items if marks else ():
            if isinstance(arc, Curve) and id(arc) in ties:
                for index in marks:
                    _next_space(line, arc, index)


def _next_space(line: Drawn, arc: Curve, index: int) -> None:
    away = bulge(arc)
    mark = line.items[index]
    assert isinstance(mark, Glyph) and mark.event_id is not None
    outwards = _outwards(line, mark.event_id, _marks(line, _IN_SPACES)[mark.event_id], away)
    if index not in outwards or not _touching(arc, _ink(line, index)):
        return
    inside = any(top < mark.y < top + 4 for top in line.staff_tops)
    while _touching(arc, _ink(line, index)):
        line.items[index] = line.items[index].moved(0.0, away * (1.0 if inside else _STEP))
    for inner, outer in pairwise(outwards[outwards.index(index) :]):
        *_, upper, lower = _ink(line, inner)
        *_, top, bottom = _ink(line, outer)
        glyph = line.items[outer]
        assert isinstance(glyph, Glyph)
        pad = _FINGER_PAD if glyph.name.startswith("fingering") else _MARK_PAD
        wanting = pad + (lower - top if away > 0 else bottom - upper)
        if wanting > 0:
            line.items[outer] = glyph.moved(0.0, wanting * away)


def _touching(arc: Curve, ink: tuple[float, float, float, float]) -> bool:
    left, right, top, bottom = ink
    return any(
        left - _MARK_PAD < x < right + _MARK_PAD and top - _MARK_PAD < y < bottom + _MARK_PAD
        for x, y in along(arc, _POINTS)
    )


def clear_slurs(lines: Sequence[Drawn], slurs: Mapping[int, Span]) -> None:
    """Move the marks of the notes under each slur past it, and what is stacked past them too.

    ``slurs`` has what each slur joins, by the id of its curve; the shorter come first.
    """
    for line in lines:
        arcs = [item for item in line.items if isinstance(item, Curve) and id(item) in slurs]
        if not arcs:
            continue
        marks = _marks(line)
        for arc in arcs:
            span = slurs[id(arc)]
            for event in {*span.ids, *span.under} & marks.keys():
                _clear(line, arc, _outwards(line, event, marks[event], bulge(arc)))


def _marks(line: Drawn, also: Collection[str] = ()) -> dict[int, list[int]]:
    """The marks a slur may move, and what may be stacked past them, by their events."""
    found: dict[int, list[int]] = {}
    for index, item in enumerate(line.items):
        if (
            isinstance(item, Glyph)
            and item.event_id is not None
            and (_is_mark(item.name) or item.name in also)
        ):
            found.setdefault(item.event_id, []).append(index)
    return found


def _is_mark(name: str) -> bool:
    return name in _PAST or name in _ROUND or name.startswith("fingering")


def _outwards(line: Drawn, event: int, marks: Sequence[int], away: float) -> list[int]:
    """The marks on one side of a note, the nearest first; a fingering beside a head is not one."""
    heads = [head.y for (each, _note), head in line.heads.items() if each == event]
    if not heads:
        return []
    furthest = (min if away < 0 else max)(heads)
    side = {
        index: reach
        for index in marks
        if (reach := (_ink(line, index)[2 if away > 0 else 3] - furthest) * away) > 0
    }
    return sorted(side, key=side.__getitem__)


def _clear(line: Drawn, arc: Curve, marks: Sequence[int]) -> None:
    """Move each mark past a slur, where it must be, with those further out."""
    away = bulge(arc)
    for place, index in enumerate(marks):
        left, right, top, bottom = _ink(line, index)
        met = _height(arc, left, right)
        if met is None:
            continue
        near, far = (top, bottom) if away > 0 else (bottom, top)
        wanting = (met - near) * away + SLUR_PAD
        glyph = line.items[index]
        assert isinstance(glyph, Glyph)
        room = (met - far) * away >= SLUR_PAD and glyph.name not in _PAST
        if wanting <= 0 or room:
            continue
        for other in marks[place:]:
            line.items[other] = line.items[other].moved(0.0, wanting * away)


def _ink(line: Drawn, index: int) -> tuple[float, float, float, float]:
    box = ink_box(line.items[index])
    assert box is not None
    return box


def _height(arc: Curve, left: float, right: float) -> float | None:
    """How far out a slur goes between two x, or None if it does not reach there."""
    points = along(arc, _POINTS)
    inside = [y for x, y in points if left <= x <= right]
    for (x1, y1), (x2, y2) in pairwise(points):
        inside += [y1 + (y2 - y1) * (x - x1) / (x2 - x1) for x in (left, right) if x1 < x < x2]
    return (min if bulge(arc) < 0 else max)(inside, default=None)
