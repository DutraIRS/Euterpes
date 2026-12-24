"""Two notes that were read at one head: each at its own.

Two voices that meet on a note share its head, with a stem up and another one down, or where
their lengths differ have a head each, side by side. homr reads both notes either way, but may
see them at the same head. Where that has one stem, it is one note's alone: the other's is the
head beside it. Without any there, only one of the two is printed.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from euterpes.omr_beams import Head, Stem, stem_of
from euterpes.omr_heads import Place, centre, is_white
from euterpes.omr_values import beams_at, beams_read, is_plain

BESIDE = 0.7, 2.0
"""How far along the line the second of two heads side by side is, in staff spaces."""
LEVEL = 0.25
"""How much higher or lower than the first it is at most, in staff spaces."""


def with_a_head_each(
    groups: Sequence[list[Any]],
    heads: tuple[Sequence[Head], Sequence[Head]],
    taken: Iterable[Place | None],
    ink: Any,
    space: float,
) -> None:
    """Part the notes that were read at one head, in place.

    Args:
        groups: What begins together, each in one list, the notes seen at their heads.
        heads: The filled heads of the page, and the white ones.
        taken: Where notes were seen.
        ink: The page's ink, true on false.
        space: The staff space.
    """
    black, seen = {centre(head): head for head in heads[0]}, set(taken)
    free = [(head, is_long) for is_long, own in enumerate(heads) for head in own]
    free = [(head, is_long) for head, is_long in free if centre(head) not in seen]
    for group in groups:
        for place, pair in _pairs(group, black).items():
            head = black[place]
            stems = [stem for up in (True, False) if (stem := stem_of(ink, [head], space, up))]
            is_long = any(map(is_white, pair))
            if len(stems) > 1 or not (stems or is_long):
                continue
            other = _beside(head, stems, free, is_long, ink, space)
            goes = max(pair, key=lambda note: _ill_at(note, head, stems, ink, space))
            if other is not None:
                goes.image_coordinates = centre(other)
            elif not is_white(goes):
                group[:] = [each for each in group if each is not goes]


def _pairs(group: Sequence[Any], black: Mapping[Place, Head]) -> dict[Place, list[Any]]:
    """The notes of two voices that were seen at one filled head, by its middle."""
    at: dict[Place, list[Any]] = defaultdict(list)
    for each in group:
        if is_plain(each) and each.image_coordinates in black:
            at[each.image_coordinates].append(each)
    return {
        place: own
        for place, own in at.items()
        if len(own) == 2 and own[0].position != own[1].position
    }


def _beside(
    head: Head,
    stems: Sequence[Stem],
    free: Sequence[tuple[Head, int]],
    long: bool,
    ink: Any,
    space: float,
) -> Head | None:
    """The head that no note has beside another at its height, white for a ``long`` note.

    Its stem does not go the way of the other's, where that has one of its own: two that touch may
    have their stems so near each other that they are seen as one, the white head's.
    """
    x, y = centre(head)
    near = [
        (abs(centre(other)[0] - x), other)
        for other, is_long in free
        if is_long == long
        and BESIDE[0] * space <= abs(centre(other)[0] - x) <= BESIDE[1] * space
        and abs(centre(other)[1] - y) <= LEVEL * space
        and all(stem_of(ink, [other], space, stem.up) is None for stem in stems)
    ]
    return min(near)[1] if near else None


def _ill_at(
    note: Any, head: Head, stems: Sequence[Stem], ink: Any, space: float
) -> tuple[bool, bool, bool]:
    """How ill a note goes with a filled head on one stem or none, compared with another one's.

    A white note has no such head. Of others the one as short as the stem has beams goes with it;
    where that tells nothing, the first voice's stem goes up and the second one's down.
    """
    if is_white(note) or not stems:
        return is_white(note), False, False
    beams = beams_at(ink, stems[0], [head], space)
    wrong = not beams.may_be(beams_read(note))
    return False, wrong, note.position.endswith("2") == stems[0].up
