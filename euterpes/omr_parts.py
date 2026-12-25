"""Whose staff is whose, where some of a score's staves are left out while they rest.

A printed score leaves the staves of the parts that rest for a whole line out of it: a page may
have one voice and the piano on its first line, and three voices and the piano on the next. The
staves that are there keep their order, a pair of staves under a brace is one again, and a part
has its own clef. So the parts of a line, or of a page, are told among those of the fullest one
by these three; where they leave it open, the upper parts are the ones that are there.

homr tells it only where it cannot be otherwise, and reads the staves of the whole page one after
another where it can. And it knows nothing of the page before: a page with other parts than the
first is given the parts it lacks, resting, :func:`with_the_same_parts`, before they are joined.
"""

from __future__ import annotations

import copy
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from xml.etree import ElementTree

Slots = tuple[int, ...]
"""For each part of a line or a page, which it is of all the parts."""


@dataclass(frozen=True, slots=True)
class Look:
    """What is seen of a part: whether it is a pair of staves, and the clef it begins with."""

    is_pair: bool
    clef: str | None = None


def slots_of(shown: Sequence[Look], every: Sequence[Look]) -> Slots | None:
    """Which of all the parts those shown are, in their order; None where they are not of them.

    The fewest are given a place of another clef than their own, and of ways that are alike in
    that the one is taken that has the upper parts.
    """
    ways: dict[int, tuple[int, Slots]] = {-1: (0, ())}  # by the place of the last one given
    for look in shown:
        ways = {
            place: min(
                (cost + _is_other(look.clef, own.clef), (*slots, place)) for cost, slots in before
            )
            for place, own in enumerate(every)
            if own.is_pair == look.is_pair
            and (before := [way for last, way in ways.items() if last < place])
        }
    return min(ways.values())[1] if ways else None


def _is_other(one: str | None, other: str | None) -> bool:
    return None not in (one, other) and one != other


def slots_of_lines(lines: Sequence[Sequence[Look]]) -> list[Slots] | None:
    """Which parts the staves of each line of a page are, by the fullest line.

    None where a line has a part that this one has not.
    """
    fullest = max(lines, key=len, default=())
    found = [slots_of(line, fullest) for line in lines]
    return None if None in found else [slots for slots in found if slots is not None]


def with_the_same_parts(pages: Sequence[ElementTree.Element]) -> bool:
    """Give each page all the parts of the score, those it does not show resting in every bar.

    Returns whether a page lacked any.
    """
    if len({tuple(look.is_pair for look in _looks(page)) for page in pages}) <= 1:
        return False
    every: list[tuple[Look, ElementTree.Element | None]] = []
    slots: list[Slots] = []
    for page in pages:
        looks = _looks(page)
        own = slots_of(looks, [look for look, _named in every])
        if own is None:
            every, slots, own = _with_more(every, slots, looks)
        for at, look, named in zip(own, looks, page.findall("part-list/score-part"), strict=False):
            known, first = every[at]
            every[at] = (known if known.clef else look), first if first is not None else named
        slots.append(own)
    for page, own in zip(pages, slots, strict=True):
        _complete(page, own, [named for _look, named in every])
    return True


def _looks(page: ElementTree.Element) -> list[Look]:
    looks = []
    for part in page.findall("part"):
        staves = max((int(each.text or 1) for each in part.iter("staves")), default=1)
        clef = part.find("measure/attributes/clef")
        said = ("sign", "line", "clef-octave-change")
        shape = "" if clef is None else "".join(clef.findtext(each, "") for each in said)
        looks.append(Look(staves > 1, shape or None))
    return looks


def _with_more(
    every: Sequence[tuple[Look, ElementTree.Element | None]],
    slots: Sequence[Slots],
    looks: Sequence[Look],
) -> tuple[list[tuple[Look, ElementTree.Element | None]], list[Slots], Slots]:
    """All the parts with those of a page that are new, and which they are, and the page's are.

    A new part stands where the page has it, among those before it and after it that are known.
    """
    known = [look for look, _named in every]
    back = slots_of(known, looks)
    # where each has parts that the other has not, as many as can be are the same
    pairs = _alike(known, looks) if back is None else list(enumerate(back))
    out: list[tuple[Look, ElementTree.Element | None]] = []
    moved: dict[int, int] = {}
    own: list[int] = []
    old = new = 0
    for known_at, look_at in (*pairs, (len(known), len(looks))):
        for at in range(old, known_at):
            moved[at] = len(out)
            out.append(every[at])
        for at in range(new, look_at):
            own.append(len(out))
            out.append((looks[at], None))
        if known_at < len(known):
            moved[known_at] = len(out)
            own.append(len(out))
            out.append(every[known_at])
        old, new = known_at + 1, look_at + 1
    return out, [tuple(moved[at] for at in each) for each in slots], tuple(own)


def _alike(known: Sequence[Look], looks: Sequence[Look]) -> list[tuple[int, int]]:
    """The most parts that two lists have in common in their order, with as many of one clef."""
    best: dict[tuple[int, int], tuple[int, int, list[tuple[int, int]]]] = {}
    nothing: tuple[int, int, list[tuple[int, int]]] = (0, 0, [])
    for i, one in enumerate(known):
        for j, other in enumerate(looks):
            ways = [best.get((i - 1, j), nothing), best.get((i, j - 1), nothing)]
            if one.is_pair == other.is_pair:
                many, same, pairs = best.get((i - 1, j - 1), nothing)
                clef = not _is_other(one.clef, other.clef)
                ways.append((many + 1, same + clef, [*pairs, (i, j)]))
            best[i, j] = max(ways, key=lambda way: way[:2])
    return best.get((len(known) - 1, len(looks) - 1), nothing)[2]


def _complete(
    page: ElementTree.Element, own: Slots, names: Sequence[ElementTree.Element | None]
) -> None:
    """Give a page the parts of a score that it does not show, each a bar's rest in every bar."""
    parts, listed = page.findall("part"), page.find("part-list")
    if listed is None or not parts:
        return
    said = dict(zip(own, listed.findall("score-part"), strict=False))
    shown = dict(zip(own, parts, strict=True))
    for each in (*said.values(), *parts):
        (listed if each in said.values() else page).remove(each)
    ends = [at for at, each in enumerate(listed) if each.get("type") == "stop"]
    for at, name in enumerate(names):
        part = shown[at] if at in shown else _resting(parts[0])
        score_part = said[at] if at in said else copy.deepcopy(name)
        if score_part is None:
            score_part = ElementTree.Element("score-part")
            ElementTree.SubElement(score_part, "part-name")
        part.set("id", f"P{at + 1}")
        _name(score_part, f"P{at + 1}")
        listed.insert(ends[0] + at if ends else len(listed), score_part)
        page.append(part)


def _name(score_part: ElementTree.Element, number: str) -> None:
    """Give an entry of the list of parts its number, and its instruments with it."""
    was = score_part.get("id", "")
    for each in score_part.iter():
        own = each.get("id")
        if own is not None:
            each.set("id", number + own.removeprefix(was))


def _resting(beside: ElementTree.Element) -> ElementTree.Element:
    """A part that rests in every bar, each as long as that of another part."""
    part = ElementTree.Element("part")
    divisions = 1
    for measure in beside.findall("measure"):
        own = ElementTree.SubElement(part, "measure", dict(measure.attrib))
        for child in measure:
            if child.tag == "print":
                own.append(copy.deepcopy(child))
            elif child.tag == "attributes":
                divisions = int(child.findtext("divisions") or divisions)
                said = ElementTree.SubElement(own, "attributes")
                said.extend(
                    copy.deepcopy(e) for e in child if e.tag in ("divisions", "key", "time")
                )
        rest = ElementTree.SubElement(own, "note")
        ElementTree.SubElement(rest, "rest", measure="yes")
        ElementTree.SubElement(rest, "duration").text = str(_length(measure) or 4 * divisions)
        ElementTree.SubElement(rest, "voice").text = "1"
    return part


def _length(measure: ElementTree.Element) -> Fraction:
    """How long a measure is, in the units of its part."""
    now = end = Fraction(0)
    for child in measure:
        lasts = Fraction(child.findtext("duration") or 0)
        if child.tag == "backup":
            now -= lasts
        elif child.tag == "forward" or (
            child.tag == "note" and child.find("chord") is None and child.find("grace") is None
        ):
            now += lasts
        end = max(end, now)
    return end
