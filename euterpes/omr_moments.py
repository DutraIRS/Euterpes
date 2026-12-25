"""What begins together, told by where the heads stand.

The notes of one moment stand over each other, or side by side where they are a step or less apart
and no beam goes from the one to the other. The recogniser now and then joins a note to the
chord before it, or reads two that stand over each other, or a step apart on one stem, one after
the other: the heads and the stem tell which it is.
"""

from __future__ import annotations

from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import product
from typing import Any

from euterpes.omr_beams import Stem, are_one, beamed, stem_of
from euterpes.omr_put_in import Group, Music, Place, sounds

SAME = 0.5
"""How far to the side heads that stand over each other are at most, in staff spaces."""
BESIDE = 1.6
"""How far those of two notes a step or less apart are."""
A_STEP = 0.75
"""How far up or down such notes are apart at most, in staff spaces."""


@dataclass
class _Page:
    """What a page shows of the moment that its notes and rests begin at."""

    music: Music
    ink: Any
    known: Collection[Place]
    """Where the heads are, and the rests that begin where they stand."""
    stems: dict[tuple[Place, ...], Stem | None] = field(default_factory=dict)

    def stem(self, *places: Place) -> Stem | None:
        """The stem that all heads at some places are on."""
        if places not in self.stems:
            heads = [head for each in places if (head := self.music.heads.get(each))]
            is_whole = len(heads) == len(places)
            self.stems[places] = stem_of(self.ink, heads, self.music.space) if is_whole else None
        return self.stems[places]

    def is_over(self, one: Place, other: Place) -> bool:
        """Whether they stand in one column."""
        return abs(one[0] - other[0]) <= SAME * self.music.space

    def is_beside(self, one: Place, other: Place) -> bool:
        """Whether they are as near each other as two notes that make a second."""
        across, down = abs(one[0] - other[0]), abs(one[1] - other[1])
        return across <= BESIDE * self.music.space and down <= A_STEP * self.music.space

    def is_with(self, one: Place, other: Place) -> bool:
        """Whether two that were read as of one moment are."""
        if self.is_over(one, other):
            return True
        if not self.is_beside(one, other):
            return False
        first, last = map(self.stem, sorted((one, other)))
        return not (first and last and beamed(self.ink, first, last, self.music.space))

    def is_one_with(self, one: Place, other: Place) -> bool:
        """Whether two that were read one after the other are of one moment."""
        if self.is_over(one, other):
            return True
        if not self.is_beside(one, other):
            return False
        heads = [head for each in (one, other) if (head := self.music.heads.get(each))]
        alone = [self.stem(each) for each in (one, other)]
        return are_one(heads, alone, self.stem(one, other), self.music.space)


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
    page = _Page(music, ink, known)
    for lines in music.parts:
        for line in lines:
            runs = [*_runs(line)]
            line[:] = [each for run in runs for each in _regrouped(run, page)]
    return music.voices()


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


def _regrouped(run: Sequence[Group], page: _Page) -> list[Group]:
    out: list[Group] = []
    for group in (part for each in run for part in _parted(each, page)):
        x = _across(group, page)
        at = len(out)
        while x is not None and at and (before := _across(out[at - 1], page)) and before > x:
            at -= 1
        if x is not None and at and _begin_together(group, out[at - 1], page):
            _join(out[at - 1], group)
        elif x is not None and at < len(out) and _begin_together(group, out[at], page):
            _join(out[at], group)
        else:
            out.insert(at, group)
    return out


def _across(group: Group, page: _Page) -> float | None:
    """Where a group stands along the line; None where one of its heads was not found."""
    if any(each.image_coordinates not in page.known for each in group):
        return None
    return sum(float(each.image_coordinates[0]) for each in group) / len(group)


def _begin_together(group: Group, other: Group, page: _Page) -> bool:
    """Whether two groups are of one moment."""
    return _across(other, page) is not None and any(
        page.is_one_with(one.image_coordinates, each.image_coordinates)
        for one, each in product(group, other)
    )


def _parted(group: Group, page: _Page) -> list[Group]:
    """The notes of a group by the moments they begin at, from the left."""
    moments: list[Group] = []
    for each in group:
        if each.image_coordinates not in page.known:
            continue
        own, others = [each], []
        for moment in moments:
            if any(page.is_with(each.image_coordinates, one.image_coordinates) for one in moment):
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
