"""Staves printed smaller than the others of their page, as a study's variants of bowing are.

homr finds a staff by the places where five even lines pass a clef or a bar line, and drops every
place whose lines are spaced far from the page's mean, for they are mostly beams or a table's
rules. How far is told by the spread of all the places, so a small staff alone on its page is
dropped whole: where fewer than one place in ten is of its size, it is always over three
deviations off. What is no staff seldom has five even lines of one size, at one height, in
several places across the page, though, and a small staff has.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

ALIKE = 0.15
"""How much two places of one staff may differ in the space of their lines, as a share of it."""
LEVEL = 1.0
"""How much higher one may stand than the other, in spaces: a scan is tilted a little."""
PLACES = 3
"""In how many places a staff of another size has to be seen, itself among them."""
APART = 4.0
"""How far from each other along the line, in spaces, for each to be a place of its own."""


def with_small_staves(
    usual: Callable[[list[Any]], list[Any]],
) -> Callable[[list[Any]], list[Any]]:
    """What stands in for homr's ``filter_unusual_anchors``: small staves are kept.

    Args:
        usual: homr's own function: the anchors of a page less those of an unusual size.
    """

    def of(anchors: list[Any]) -> list[Any]:
        kept = {id(anchor) for anchor in usual(anchors)}
        dropped = [anchor for anchor in anchors if id(anchor) not in kept]
        staves = {id(anchor) for anchor in dropped if _seen_across(anchor, dropped)}
        return [anchor for anchor in anchors if id(anchor) in kept | staves]

    return of


def _seen_across(anchor: Any, others: Sequence[Any]) -> bool:
    """Whether lines like an anchor's are seen at its height in several places of the page."""
    space = anchor.average_unit_size
    alike = sorted(
        other.symbol.center[0]
        for other in others
        if abs(other.average_unit_size - space) <= ALIKE * space
        and abs(_middle(other) - _middle(anchor)) <= LEVEL * space
    )
    places = 0
    last = float("-inf")
    for x in alike:
        if x - last >= APART * space:
            places, last = places + 1, x
    return places >= PLACES


def _middle(anchor: Any) -> float:
    at = anchor.symbol.center[0]
    rows = [line.staff_fragments[0].get_center_extrapolated(at) for line in anchor.staff_lines]
    return float(int(min(rows)) + int(max(rows))) / 2
