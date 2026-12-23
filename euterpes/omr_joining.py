"""The pages of a scanned score joined into one.

homr reads each page alone, so each begins with its own unit of length, clefs, key and time. Where
one of them is what already goes on from the page before, it is left out, or it would be printed
again; where it is not, it must stay. homr's own joining compares every page with the end of the
first: a page that goes back to what the first had, after one that had another, loses it, and all
its notes come out twice as long, or in another key or clef.

A page begins at one bar in all its parts. Where a bar of one was not read, that part has one less
than the others, and numbered on from its own last bar it would be ahead of them from there on.
"""

from __future__ import annotations

from collections.abc import Sequence
from xml.etree import ElementTree

Shape = tuple[tuple[str, str], ...]
InForce = dict[tuple[str, str], Shape]
"""The unit, key, time and clef of each staff of a part, as they are at some place in it."""

IN_FORCE = ("divisions", "key", "time", "clef")


def joined_pages(pages: Sequence[ElementTree.Element]) -> ElementTree.Element:
    """The first of some pages' scores with the measures of the others after its own.

    The first page's head is the score's. The parts of a page are those of the first in the same
    order.
    """
    score, *later = pages
    parts = score.findall("part")
    now = [_in_force(part) for part in parts]
    bars = _most_bars(score)
    for page in later:
        for part, begun, own in zip(parts, now, page.findall("part"), strict=False):
            measures = own.findall("measure")
            if measures:
                _leave_out(measures[0], begun)
            for number, measure in enumerate(measures, bars + 1):
                measure.set("number", str(number))
                part.append(measure)
            begun.update(_in_force(own))
        bars += _most_bars(page)
    return score


def _most_bars(page: ElementTree.Element) -> int:
    """How many bars a page has: as many as the part of it that has most."""
    return max((len(part.findall("measure")) for part in page.findall("part")), default=0)


def _in_force(part: ElementTree.Element) -> InForce:
    """What is in force at the end of a part, by what it is and the staff it is of."""
    return {
        _place(child): _shape(child)
        for attributes in part.iterfind("measure/attributes")
        for child in attributes
        if child.tag in IN_FORCE
    }


def _leave_out(measure: ElementTree.Element, begun: InForce) -> None:
    """Take out of a page's first measure what goes on from the page before.

    So does the metre where the page prints none, whatever homr worked out from its bars; one that
    it prints is printed again, as where a new piece begins. A clef
    that changes within the measure and back again is what went on before too: it stays.
    """
    now = dict(begun)
    for attributes in measure.findall("attributes"):
        for child in list(attributes):
            if child.tag not in IN_FORCE:
                continue
            unprinted = child.get("print-object") == "no"
            again = child.tag != "time" and now.get(_place(child)) == _shape(child)
            if unprinted or again:
                attributes.remove(child)
            now[_place(child)] = _shape(child)


def _place(child: ElementTree.Element) -> tuple[str, str]:
    return child.tag, child.get("number", "1")


def _shape(child: ElementTree.Element) -> Shape:
    return tuple((each.tag, (each.text or "").strip()) for each in child.iter())
