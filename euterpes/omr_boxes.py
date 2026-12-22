"""homr's comparing of boxes, made quick: which of a page's thousands of marks touch each other.

homr compares every box with every other. Most pairs lie across the page from one another, and
finding that out took longer than its model does on a full page. The answers here are homr's own:
the boxes too far apart to touch are left out all at once, and homr is asked about the rest.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

SLACK = 0.01
"""How many pixels farther apart than homr allows two boxes are still asked about."""


def merged_boxes(
    merge: Callable[[list[list[Any]]], list[list[Any]]], groups_of: Callable[[int], Any]
) -> Callable[[list[list[Any]]], list[list[Any]]]:
    """What stands in for homr's ``_merge_groups_optimized``: boxes that touch, group by group.

    Args:
        merge: homr's own function, for groups of more than a box.
        groups_of: homr's ``UnionFind``.
    """

    def of(groups: list[list[Any]]) -> list[list[Any]]:
        import numpy

        if len(groups) < 2 or any(len(group) != 1 for group in groups):
            return merge(groups)
        boxes = [group[0] for group in groups]
        middles = numpy.array([box.box[0] for box in boxes], float)
        reaches = numpy.array([max(box.box[1]) for box in boxes], float) + SLACK
        found = groups_of(len(boxes))
        for index, box in enumerate(boxes[:-1]):
            aside, down = (middles[index + 1 :] - middles[index]).T
            near = numpy.hypot(aside, down) <= reaches[index + 1 :] + reaches[index]
            for other in (numpy.flatnonzero(near) + index + 1).tolist():
                if box.is_overlapping(boxes[other]):
                    found.union(index, other)
        merged: dict[int, list[Any]] = {}
        for index, box in enumerate(boxes):
            merged.setdefault(found.find(index), []).append(box)
        return list(merged.values())

    return of


def may_touch(straight: Any) -> Callable[[Any, Any], bool]:
    """What stands in for homr's ``_can_shapes_possibly_touch``, asked millions of times a page.

    Args:
        straight: homr's ``BoundingBox``, whose place has another name than a turned box's.
    """

    def of(box: Any, other: Any) -> bool:
        (x, y), (wide, high), _angle = box.box
        (x1, y1), (wide1, high1), _angle = (
            other.rotated_box if type(other) is straight else other.box
        )
        reach = (wide if wide > high else high) + (wide1 if wide1 > high1 else high1)
        return not ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5 > reach  # not a number: homr asks on

    return of
