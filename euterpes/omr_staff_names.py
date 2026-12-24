"""What the staves of a scanned page are called: the names printed left of them.

The first line of a score has each staff's whole name before it, the others a short one or none.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Sequence
from itertools import accumulate
from xml.etree import ElementTree

from euterpes.core.musicxml_names import STAFF_NAMES
from euterpes.omr_words import MIN_SCORE, Line, Staff

_INTO = 0.7
"""How far into the staff's lines the box around its name may reach, in staff spaces."""
_FULL, _SHORT = STAFF_NAMES


def names_before(
    words: Sequence[Line], staves: Sequence[Staff], pairs: Sequence[int], space: float
) -> list[str]:
    """What is written before each staff of a line of music, at its height; empty for nothing.

    What stands between the two staves of a pair, one instrument's, is said at its upper one.

    Args:
        words: The words read on the page.
        staves: The staves of the line, the top one first.
        pairs: The upper staff of each pair, by its number.
        space: The staff space.
    """
    names = [_said_before(words, staff, staff, space) for staff in staves]
    for upper in pairs:
        if not (names[upper] and names[upper + 1]):
            both = _said_before(words, staves[upper], staves[upper + 1], space)
            names[upper : upper + 2] = [both if len(both) > 1 else "", ""]  # a V is the brace
    return names


def _said_before(words: Sequence[Line], first: Staff, last: Staff, space: float) -> str:
    """What is written left of some staves, read row by row; a number alone is a bar's."""
    edge = min(first.left, last.left) + _INTO * space
    near = [
        word
        for word in words
        if word.right <= edge
        and first.top - space <= word.middle[1] <= last.bottom + space
        and word.score >= MIN_SCORE
        and re.search(r"[^\W\d_]", word.text)
    ]
    return " ".join(word.text.strip() for word in sorted(near, key=lambda word: word.top))


def write_names(
    score: ElementTree.Element,
    words: Sequence[Line],
    lines: Sequence[Sequence[Staff]],
    line_of: Callable[[ElementTree.Element], int | None],
    space: float,
    *,
    first_page: bool,
) -> None:
    """Write what the staves are called into a page's score, each where its line begins.

    Args:
        score: The page's ``score-partwise``.
        words: The words read on the page.
        lines: Its lines of music, top first, each its staves.
        line_of: Which of them a measure stands on; None where it does not tell.
        space: The staff space.
        first_page: Whether the score begins on it.
    """
    parts = score.findall("part")
    counts = [int(part.findtext("measure/attributes/staves") or 1) for part in parts]
    firsts = [0, *accumulate(counts)]
    pairs = [first for first, count in zip(firsts, counts, strict=False) if count == 2]
    begins: dict[int, int] = {}
    for index, measure in enumerate(parts[0].findall("measure") if parts else ()):
        line = line_of(measure)
        if line is not None and len(lines[line]) == firsts[-1]:
            begins.setdefault(line, index)
    called = {line: names_before(words, lines[line], pairs, space) for line in begins}
    whole = called.pop(0, []) if first_page else []
    kept = {0: whole} | called if _is_usual(called.values()) else {0: whole}
    for line, names in kept.items():
        kind = _FULL if first_page and line == 0 else _SHORT
        for part, first, count in zip(parts, firsts, counts, strict=False):
            measures = part.findall("measure")
            for staff, name in enumerate(names[first : first + count], 1):
                if name and begins[line] < len(measures):
                    _say(measures[begins[line]], f"{kind} {name}", staff)


def _is_usual(names: Collection[Sequence[str]]) -> bool:
    """Whether most of some lines have a name before them: a short name is before every line.

    What stands before one line among many is the name of a piece or a part that begins there.
    """
    return 2 * sum(1 for before in names if any(before)) > len(names)


def _say(measure: ElementTree.Element, what: str, staff: int) -> None:
    """Say something of a staff at the start of a measure: before its notes, after its signs."""
    direction = ElementTree.Element("direction")
    kind = ElementTree.SubElement(direction, "direction-type")
    ElementTree.SubElement(kind, "other-direction").text = what
    ElementTree.SubElement(direction, "staff").text = str(staff)
    signs = ("print", "attributes")
    after = next((i for i, child in enumerate(measure) if child.tag not in signs), len(measure))
    measure.insert(after, direction)
