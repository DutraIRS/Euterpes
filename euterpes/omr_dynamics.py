"""The dynamics of a scanned page, each read by itself where its letters are printed.

homr reads *f*, *pp* or *sfz* among the notes, as signs, and names one wrong or sees none where
the letters are not cut as it learned them. The finder of words passes many by, for they are as
small as a fingering. So each is read where letters alone are found (:mod:`euterpes.omr_letters`).
Where the reader of words says a dynamic, that is what is printed: homr's own stays only where
nothing was read beside it.

It knows nothing of homr: it is given what was read, the staves, and where the notes were seen.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import replace
from itertools import zip_longest
from typing import Any
from xml.etree import ElementTree

from euterpes.core.lilypond.mark_reader import DYNAMICS
from euterpes.omr_wedges import staff_beside, staff_of_mark
from euterpes.omr_words import MIN_SCORE, Line, Staff, Whose, dynamic_of, write_direction

Place = tuple[float, float]

# Lengths are in staff spaces: the distance between two lines of a staff.
SAME = 2.0, 1.5
"""How far apart, across and down, what was read twice stands at most."""
SEEN = 4.0, 5.0
"""How far from where it is printed, across and down, homr sees a dynamic at most."""
OTHER_STAFF = 1.0
"""How much nearer a dynamic between two staves stands to a note of the lower one to be its."""
WORDS = 3
"""How many words a line has at most that a dynamic is a part of: *sempre pp*, no sentence."""

_NAMES = "|".join(sorted(DYNAMICS, key=len, reverse=True))
_BEFORE = re.compile(rf"({_NAMES})[\s.,]+(?=[^\W\d_]{{2}})")
_AFTER = re.compile(rf"(?<=[^\W\d_]{{2}})(?:\.|,?)(\s+)({_NAMES})\W*$")


def dynamics_among(lines: Sequence[Line], space: float) -> list[Line]:
    """The dynamics among what was read on a page, each once and said as LilyPond names it."""
    out: list[Line] = []
    for line in sorted(with_dynamics_apart(lines), key=lambda each: -each.score):
        said = dynamic_of(line.text)
        if said is None or line.score < MIN_SCORE:
            continue
        if not any(_are_within(line.middle, each.middle, SAME, space) for each in out):
            out.append(replace(line, text=said))
    return out


def with_dynamics_apart(lines: Sequence[Line]) -> list[Line]:
    """The lines read, a dynamic before or after a word or two a line of its own.

    What is printed *f marcato* or *sempre pp* is a dynamic and words, though it is read as one, and
    *sfzpp* are the dynamics of two notes close to one another.
    """
    out: list[Line] = []
    for line in lines:
        cut = _cut_at(line) if len(line.text.split()) <= WORDS else None
        if cut is None:
            out.append(line)
            continue
        first, second = line.text[: cut[0]].rstrip(" ,"), line.text[cut[1] :].lstrip()
        letters = len("".join(first.split()))
        if len(line.places) == len("".join(line.text.split())):
            ended, begun = (
                line.places[letters - 1][1],
                line.places[-len("".join(second.split()))][0],
            )
        else:
            ended = begun = line.left + (line.right - line.left) * cut[1] / len(line.text)
        out.append(replace(line, text=first, right=ended, places=line.places[:letters]))
        after = line.places[-len("".join(second.split())) :]
        out.append(replace(line, text=second, left=begun, places=after))
    return out


def _cut_at(line: Line) -> tuple[int, int] | None:
    """Where a dynamic at a line's begin or end ends, or begins; None where there is none."""
    before, after = _BEFORE.match(line.text), _AFTER.search(line.text)
    if before:
        return before.end(1), before.end()
    if after:
        return after.span(1)
    between = _between_two(line)
    return None if between is None else (between, between)


def _between_two(line: Line) -> int | None:
    """Where the second of two dynamics begins that are read as one; None for any other line.

    What may be one or two is one, and *ffp* is cut where its letters are farthest apart.
    """
    text = line.text
    if dynamic_of(text) or " " in text:
        return None
    ways = [at for at in range(1, len(text)) if dynamic_of(text[:at]) and dynamic_of(text[at:])]
    if len(line.places) != len(text):
        return ways[0] if ways else None
    return max(ways, key=lambda at: line.places[at][0] - line.places[at - 1][1], default=None)


def without_dynamics_read(
    voice: Sequence[Any], dynamics: Sequence[Line], space: float
) -> list[Any]:
    """The symbols homr read of a part without the dynamics that were read beside where they are.

    What joins one to the symbols it begins with goes too, or it would join two of those.

    Args:
        voice: The symbols, in homr's order.
        dynamics: What was read, from :func:`dynamics_among`.
        space: The staff space.
    """
    places = [line.middle for line in dynamics]
    out: list[Any] = []
    joined = False
    for symbol in voice:
        if (
            symbol.rhythm.startswith("dynamic")
            and symbol.image_coordinates
            and any(_are_within(symbol.image_coordinates, place, SEEN, space) for place in places)
        ):
            joined = not (out and out[-1].rhythm == "chord")
            if not joined:
                out.pop()
        elif joined and symbol.rhythm == "chord":
            joined = False
        else:
            joined = False
            out.append(symbol)
    return out


def place_dynamics(
    dynamics: Sequence[Line],
    systems: list[list[Staff]],
    notes: Sequence[Place],
    space: float,
    whose: Whose | None = None,
) -> list[tuple[Line, int, bool]]:
    """Each dynamic with the number of its note, and whether it stands over that note's staff.

    Its note is the one it is printed at the middle of, on the staff it stands beside; between a
    piano's two staves a note of the lower one where it is the nearer. No note has two.

    Args:
        dynamics: The dynamics, from :func:`dynamics_among`.
        systems: The page's staves, line by line, top to bottom.
        notes: Where each note or rest is, its middle, in the same pixels.
        space: The staff space.
        whose: What tells the lines of music that what is in a box may belong to.
    """
    if not any(systems):
        return []
    on = [staff_beside(x, x, y, systems, below=1.0) for x, y in notes]
    pairs = []
    for number, line in enumerate(dynamics):
        x, y = line.middle
        box = line.left, line.top, line.right, line.bottom
        row, staff = staff_of_mark(box, systems, whose)
        above = y < systems[row][staff].top
        other = staff + 1 if not above else staff - 1
        for at, (a, _b) in enumerate(notes):
            if on[at] in ((row, staff), (row, other)):
                far = abs(a - x) + (OTHER_STAFF * space if on[at][1] == other else 0)
                pairs.append((far, number, at, above == (on[at][1] == staff)))
    out: dict[int, tuple[Line, int, bool]] = {}
    taken: set[tuple[tuple[int, int], int]] = set()
    for _far, number, at, above in sorted(pairs):
        column = on[at], round(notes[at][0] / space)
        if number not in out and column not in taken:
            taken.add(column)
            out[number] = dynamics[number], at, above
    return [out[number] for number in sorted(out)]


def write_dynamics(
    placed: Sequence[tuple[ElementTree.Element, str, bool]],
    musicxml: ElementTree.Element,
    places: Sequence[Mapping[str, str] | None] = (),
) -> None:
    """Write each dynamic just before its note in a MusicXML score, above or below it.

    ``places`` is what each says of where it stands, if anything.
    """
    parents = {child: parent for parent in musicxml.iter() for child in parent}
    for (note, name, above), place in zip_longest(placed, places):
        dynamics = ElementTree.Element("dynamics", dict(place or {}))
        ElementTree.SubElement(dynamics, "other-dynamics").text = name
        write_direction(parents, note, dynamics, above)


def _are_within(one: Place, other: Place, reach: tuple[float, float], space: float) -> bool:
    return abs(one[0] - other[0]) <= reach[0] * space and abs(one[1] - other[1]) <= reach[1] * space
