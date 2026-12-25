"""The grace notes of a page that the recogniser passed over, put in by their small heads.

A grace note's head is as black as another's and has a stem, but is two thirds as large: nothing
else on a staff is so but the ball of a clef. Each that was read has one near where it was seen,
and what is left over then was not read.
"""

from __future__ import annotations

from collections.abc import Collection, Iterator, Sequence
from statistics import median
from typing import Any

from euterpes.omr_beams import Head, each_head, stem_of
from euterpes.omr_heads import centre
from euterpes.omr_left_over import is_past_the_clef, staff_of
from euterpes.omr_lines import Lines
from euterpes.omr_put_in import Hand, Music
from euterpes.omr_steps import NOT_TOLD
from euterpes.omr_values import beams_at

SCALE = 0.7
"""How large a grace note is beside another note."""
ALIKE = 0.1
"""How much larger or smaller than that its head is at most, as a share of another head."""
OWN = 0.8, 0.7
"""How near the middle of another head, across and down, what is found is a part of that one, in
staff spaces."""
SEEN = 3.0, 1.2
"""How far from its head, across and down, homr sees a grace note at most, in staff spaces."""
CLEF = 3.0
"""How far from where a clef was seen its ball is at most, in staff spaces."""


def with_graces_passed_over(
    voices: Sequence[Sequence[Any]],
    staves: Sequence[Lines],
    heads: tuple[Sequence[Head], Sequence[Head]],
    bars: Sequence[Sequence[float]],
    ink: Any,
    space: float,
) -> list[list[Any]]:
    """The symbols of each part with the grace notes that are on the page and were not read.

    Args:
        voices: The symbols of each part, in homr's order, the notes seen at their heads.
        staves: The lines of the page's staves.
        heads: The filled heads of the page, and the white ones.
        bars: Where the bar lines of each line of music are printed, from the left.
        ink: The page's ink, true where there is some.
        space: The staff space.
    """
    of_page = {centre(head): head for own in heads for head in own}
    music = Music(voices, staves, of_page, bars, space)
    symbols = [each for voice in voices for each in voice if each.image_coordinates]
    read = [each.image_coordinates for each in symbols if _is_grace(each)]
    notes = [each.image_coordinates for each in symbols if each.rhythm.startswith("note")]
    small = _small_heads(ink, heads, [each for each in notes if each not in read], space)
    clefs = [each.image_coordinates for each in symbols if each.rhythm.startswith("clef")]
    for head in _not_read(small, read, space):
        staff = staff_of(head, staves)
        hand = music.hand_on(staff)
        x, _y = centre(head)
        ball = any(abs(x - clef[0]) <= CLEF * space for clef in clefs)
        if hand is not None and not ball and is_past_the_clef(head, staves, ink):
            _put_in(music, hand, head, ink, space)
    return music.voices()


def _is_grace(symbol: Any) -> bool:
    return symbol.rhythm.startswith("note") and "G" in symbol.rhythm


def _small_heads(
    ink: Any,
    heads: tuple[Sequence[Head], Sequence[Head]],
    notes: Collection[tuple[float, float]],
    space: float,
) -> list[Head]:
    """The heads of grace notes, from the left, each with a stem up and no part of a note read.

    They are small beside the filled heads that notes were read at: there are none without those.
    """
    sizes = [_size(head) for head in heads[0] if centre(head) in notes]
    if not sizes:
        return []
    usual = [median(each) for each in zip(*sizes, strict=True)]
    large = [centre(head) for own in heads for head in own if not _is_small(head, usual)]
    return sorted(
        head
        for head in each_head(ink, SCALE * space)
        if _is_small(head, usual)
        and not _is_at_one_of((*large, *notes), centre(head), space)
        and stem_of(ink, [head], SCALE * space, up=True) is not None
    )


def _is_small(head: Head, usual: Sequence[float]) -> bool:
    return all(abs(a / b - SCALE) <= ALIKE for a, b in zip(_size(head), usual, strict=True))


def _size(head: Head) -> tuple[int, int]:
    return head[2] - head[0], head[3] - head[1]


def _is_at_one_of(
    places: Sequence[tuple[float, float]], place: tuple[float, float], space: float
) -> bool:
    x, y = place
    return any(abs(x - a) < OWN[0] * space and abs(y - b) < OWN[1] * space for a, b in places)


def _not_read(
    small: Sequence[Head], read: Sequence[tuple[float, float]], space: float
) -> Iterator[Head]:
    """The small heads that no grace note that was read is near, each of those taking one."""
    left = list(small)
    pairs = sorted(
        (abs(x - a) + abs(y - b), at, number)
        for at, (x, y) in enumerate(read)
        for number, (a, b) in enumerate(map(centre, small))
        if abs(x - a) <= SEEN[0] * space and abs(y - b) <= SEEN[1] * space
    )
    known: set[int] = set()
    for _off, at, number in pairs:
        if at not in known and small[number] in left:
            known.add(at)
            left.remove(small[number])
    yield from left


def _put_in(music: Music, hand: Hand, head: Head, ink: Any, space: float) -> None:
    """Put a grace note before the first note past it, as short as its flag or its beams say."""
    part, line, position = hand
    kind = type(music.parts[part][line][0][0])
    stem = stem_of(ink, [head], SCALE * space, up=True)
    assert stem is not None
    beams = beams_at(ink, stem, [head], SCALE * space)
    new = kind(f"note_{8 * 2 ** max(beams.count - 1, 0)}G", "C4", NOT_TOLD, "_", "_", position)
    new.image_coordinates = centre(head)
    at = music.after(hand, centre(head)[0])
    if at is not None:
        music.parts[part][line].insert(at, [new])
