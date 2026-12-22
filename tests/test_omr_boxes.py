"""homr's comparing of boxes, made quick without changing what it finds."""

import types

import numpy
import pytest

from euterpes import omr_worker
from euterpes.omr_boxes import may_touch, merged_boxes


class Straight:
    """A box as homr's ``BoundingBox``: its place is under another name than a turned box's."""

    def __init__(self, middle, size):
        self.rotated_box = (middle, size, 0)


class Turned:
    """A box as homr's ``AngledBoundingBox``, whose closer look is counted."""

    looks = 0

    def __init__(self, middle, size, angle=0.0):
        self.box = (middle, size, angle)

    def _can_shapes_possibly_touch(self, other):
        (x, y), size, _ = self.box
        (x1, y1), size1, _ = other.rotated_box if isinstance(other, Straight) else other.box
        return not ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5 > max(size) + max(size1)

    def is_overlapping(self, other):
        Turned.looks += 1
        if not self._can_shapes_possibly_touch(other):
            return False
        return all(
            abs(self.box[0][k] - other.box[0][k]) * 2 <= self.box[1][k] + other.box[1][k]
            for k in (0, 1)
        )


class Groups:
    """homr's ``UnionFind``, without its ranks."""

    def __init__(self, count):
        self.parent = list(range(count))

    def find(self, x):
        while self.parent[x] != x:
            x = self.parent[x]
        return x

    def union(self, x, y):
        self.parent[self.find(y)] = self.find(x)


def _merge(groups):
    found = Groups(len(groups))
    for i in range(len(groups)):
        for j in range(i + 1, len(groups)):
            if any(a.is_overlapping(b) for a in groups[i] for b in groups[j]):
                found.union(i, j)
    merged = {}
    for i, group in enumerate(groups):
        merged.setdefault(found.find(i), []).extend(group)
    return list(merged.values())


def _boxes(count, seed):
    chance = numpy.random.default_rng(seed)
    places, sizes = chance.uniform(0, 600, (count, 2)), chance.uniform(1, 40, (count, 2))
    return [Turned(tuple(place), tuple(size)) for place, size in zip(places, sizes, strict=True)]


@pytest.mark.parametrize("seed", range(5))
def test_the_same_boxes_are_merged_in_the_same_order_and_far_fewer_are_looked_at(seed):
    groups = [[box] for box in _boxes(200, seed)]
    Turned.looks = 0
    right = _merge(groups)
    every, Turned.looks = Turned.looks, 0
    assert merged_boxes(_merge, Groups)(groups) == right
    assert 1 < len(right) < 200
    assert Turned.looks < every / 5


def test_boxes_that_only_just_touch_are_merged():
    boxes = [[Turned((0.0, 0.0), (30.0, 10.0))], [Turned((30.0, 0.0), (30.0, 10.0))]]
    assert len(merged_boxes(_merge, Groups)(boxes)) == 1


def test_groups_of_several_boxes_are_left_to_homr():
    one, two, three = _boxes(3, 1)
    asked = []
    merge = merged_boxes(lambda groups: asked.append(groups) or "homr's", Groups)
    assert merge([[one, two], [three]]) == "homr's"
    assert merge([[one]]) == "homr's" and merge([]) == "homr's"
    assert len(asked) == 3


def test_whether_two_boxes_may_touch_is_answered_as_homr_does():
    boxes = _boxes(120, 7)
    others = [*boxes, *(Straight(*box.box[:2]) for box in _boxes(60, 8))]
    quick = may_touch(Straight)
    answers = [(quick(a, b), a._can_shapes_possibly_touch(b)) for a in boxes for b in others]
    assert all(own == homrs for own, homrs in answers)
    assert {own for own, _homrs in answers} == {True, False}


def test_a_homr_without_these_functions_is_left_as_it_is():
    assert omr_worker._comparing_patches(types.SimpleNamespace()) == []
    assert (
        omr_worker._comparing_patches(
            types.SimpleNamespace(_merge_groups_optimized=_merge, AngledBoundingBox=object)
        )
        == []
    )


def test_homrs_boxes_are_compared_quickly_while_a_page_is_read():
    boxes = types.SimpleNamespace(
        _merge_groups_optimized=_merge,
        AngledBoundingBox=Turned,
        BoundingBox=Straight,
        UnionFind=Groups,
    )
    own = Turned._can_shapes_possibly_touch
    with omr_worker._patched(*omr_worker._comparing_patches(boxes)):
        assert boxes._merge_groups_optimized is not _merge
        assert Turned._can_shapes_possibly_touch is not own
    assert boxes._merge_groups_optimized is _merge
    assert Turned._can_shapes_possibly_touch is own
