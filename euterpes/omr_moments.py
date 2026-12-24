"""What begins together, told by where the heads stand.

The notes of one moment stand over each other, or side by side where they are a step or less apart
and no beam goes from the one to the other. The recogniser now and then joins a note to the
chord before it, or reads two that stand over each other one after the other: the heads tell which
it is.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from typing import Any

from euterpes.omr_beams import Stem, beamed, stem_of
from euterpes.omr_put_in import Group, Music, Place, sounds

SAME = 0.5
"""How far to the side heads that stand over each other are at most, in staff spaces."""
BESIDE = 1.6
"""How far those of two notes a step or less apart are."""
A_STEP = 0.75
"""How far up or down such notes are apart at most, in staff spaces."""

Together = Callable[[Place, Place], bool]
"""Whether what stands at two places begins together."""


def with_moments_as_printed(music: Music, rests: Mapping[Place, bool], ink: Any) -> list[list[Any]]:
    """The symbols of each part, those joined that stand over each other, and no others.

    Args:
        music: The symbols of the page.
        rests: Where its rests are, and whether each begins where it stands: that of a whole bar
            stands in the middle of it. What was seen neither at one that does nor at a head
            stays as it was read.
        ink: The page's ink, true on false.
    """
    known = (music.heads.keys() - rests.keys()) | {at for at, is_there in rests.items() if is_there}
    is_with = _is_with(music, ink)
    for lines in music.parts:
        for line in lines:
            runs = [*_runs(line)]
            line[:] = [
                each for run in runs for each in _regrouped(run, known, is_with, music.space)
            ]
    return music.voices()


def _is_with(music: Music, ink: Any) -> Together:
    """Whether two heads or rests are of one moment."""
    stems: dict[Place, Stem | None] = {}

    def stem(place: Place) -> Stem | None:
        if place not in stems:
            head = music.heads.get(place)
            stems[place] = stem_of(ink, [head], music.space) if head else None
        return stems[place]

    def is_with(one: Place, other: Place) -> bool:
        across, down = abs(one[0] - other[0]), abs(one[1] - other[1])
        if across <= SAME * music.space:
            return True
        if across > BESIDE * music.space or down > A_STEP * music.space:
            return False
        first, last = map(stem, sorted((one, other)))
        return not (first and last and beamed(ink, first, last, music.space))

    return is_with


def _runs(line: Sequence[Group]) -> Iterator[list[Group]]:
    """The groups between two signs, a bar line or a clef, and each such sign by itself."""
    run: list[Group] = []
    for group in line:
        if sounds(group):
            run.append(group)
            continue
        if run:
            yield run
        yield [group]
        run = []
    if run:
        yield run


def _regrouped(
    run: Sequence[Group], known: Collection[Place], is_with: Together, space: float
) -> list[Group]:
    out: list[Group] = []
    parted = [part for group in run for part in _parted(group, known, is_with)]
    for group in parted:
        x = _across(group, known)
        at = len(out)
        while x is not None and at and (before := _across(out[at - 1], known)) and before > x:
            at -= 1
        if x is not None and at and _is_over(group, out[at - 1], known, space):
            _join(out[at - 1], group)
        elif x is not None and at < len(out) and _is_over(group, out[at], known, space):
            _join(out[at], group)
        else:
            out.insert(at, group)
    return out


def _across(group: Group, known: Collection[Place]) -> float | None:
    """Where a group stands along the line; None where one of its heads was not found."""
    if any(each.image_coordinates not in known for each in group):
        return None
    return sum(float(each.image_coordinates[0]) for each in group) / len(group)


def _is_over(group: Group, other: Group, known: Collection[Place], space: float) -> bool:
    """Whether two groups stand in one column."""
    return _across(other, known) is not None and any(
        abs(one.image_coordinates[0] - each.image_coordinates[0]) <= SAME * space
        for one in group
        for each in other
    )


def _parted(group: Group, known: Collection[Place], is_with: Together) -> list[Group]:
    """The notes of a group by the moments they begin at, from the left."""
    moments: list[Group] = []
    for each in group:
        if each.image_coordinates not in known:
            continue
        own, others = [each], []
        for moment in moments:
            if any(is_with(each.image_coordinates, one.image_coordinates) for one in moment):
                own += moment
            else:
                others.append(moment)
        moments = [*others, own]
    if len(moments) < 2:
        return [group]
    moments.sort(key=lambda moment: min(each.image_coordinates[0] for each in moment))
    of = {id(each): at for at, moment in enumerate(moments) for each in moment}
    return [[each for each in group if of.get(id(each), 0) == at] for at in range(len(moments))]


def _join(group: Group, others: Group) -> None:
    """Add notes to those they begin with, as a second voice where they are not as long."""
    lengths = {each.position: each.rhythm for each in group}
    for each in others:
        if lengths.get(each.position, each.rhythm) != each.rhythm and each.position[-1:] != "2":
            each.position = f"{each.position}2"
        group.append(each)
