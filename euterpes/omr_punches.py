"""What the accidentals of a page look like: all of a plate were struck with the same punches.

On a worn print the strokes of a sign are broken, or touch what is beside them, and it is not told
by them. It is told by the page's whole ones. How alike these are says how worn the plate is, and
all else is measured by that: no page asks for more, or for less, than its own signs give.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from statistics import median
from typing import Any

BOWL = 0.72
"""How far down a flat the line or space it stands on is, over its height."""
NEAR = 0.9
"""How far left of a head, or of another sign before it, a sign ends at most, in staff spaces."""
OVER = 0.35
"""How far past the left end of a head its sign may go, in staff spaces."""
LEVEL = 0.3
"""How far up or down from its head a sign stands at most, in staff spaces: another note's, a step
off, is half a space away."""
ONE_KIND = 0.55
"""How much of the ink of two signs of a kind is in one place at least, one laid over the other."""
OF_A_KIND = 3
"""How many of a page's signs are alike at least where they show what their kind looks like."""
COMPARED = 12
"""How many of the signs of a kind are compared with one another at most."""
ALIKE = 0.75
"""How much a flat is like those of its page at least, beside how much these are like each other."""
SURE = 0.9
"""How much a sharp or a natural is, for these two are alike themselves, and how much any sign is
where none was seen."""
UNLIKE = 0.2
"""How much less like those of any other kind the page has such a sign is at least."""
DOUBLED = 0.55, 1.1
"""How far apart the two strokes of a double flat are, in staff spaces."""


@dataclass(frozen=True)
class Punches:
    """What each kind of sign looks like on a page that has enough of it.

    That is the shape most like the others of its kind, and how much they are like it.
    """

    kinds: Mapping[str, tuple[Any, float]]

    def kind_of(self, shape: Any) -> str | None:
        """The kind a shape is like, or None where it is like none, or like two."""
        if not self.kinds:
            return None
        kind, like = _likeliest(
            {kind: _likeness(shape, own) / usual for kind, (own, usual) in self.kinds.items()}
        )
        return kind if like >= _enough(kind) else None

    def before(self, paper: Any, seen: str | None, space: float) -> str | None:
        """The kind that the ink right before a head is like, or what was ``seen`` there.

        More is asked for where nothing was seen before the head. It is unclear then whether there
        is something, if the ink is a little like a sign.

        Args:
            paper: The page to the left of the head, with that head at mid height.
            seen: ``""`` where nothing was, None where it was not to be told.
            space: The staff space.
        """
        if not self.kinds:
            return seen
        like = {
            kind: _likeness_before(paper, shape, kind, space) / usual
            for kind, (shape, usual) in self.kinds.items()
        }
        two = _two_flats_before(paper, *self.kinds["b"], space) if "b" in like else 0.0
        is_double = two > like.get("b", 0.0)
        if is_double:
            like["b"] = two
        kind, most = _likeliest(like)
        if most >= (_enough(kind) if seen is None else SURE):
            return "bb" if is_double and kind == "b" else kind
        return None if most >= ALIKE else seen


def punches_of(shapes: Mapping[str, Sequence[Any]]) -> Punches:
    """What each kind of sign looks like, by the shapes that were told on a page."""
    kinds = {}
    for kind, every in shapes.items():
        ordered = sorted(every, key=lambda shape: int(shape.sum()))
        middle, half = len(ordered) // 2, COMPARED // 2
        some = ordered[max(middle - half, 0) : middle + half]
        like = [[_likeness(one, other) for other in some] for one in some]
        alike = [[each for each in row if each >= ONE_KIND] for row in like]
        best = max(range(len(some)), key=lambda at: sum(alike[at]), default=None)
        if best is not None and len(alike[best]) >= OF_A_KIND:
            kinds[kind] = some[best], median(alike[best])
    return Punches(kinds)


def height_in(kind: str | None) -> float:
    """How far down a sign the line or space it stands on is, over its height."""
    return BOWL if kind in ("b", "bb") else 0.5


def _likeliest(like: Mapping[str, float]) -> tuple[str, float]:
    """The kind that something is most like, and how much: not at all where it is as another."""
    ((most, kind), *others) = sorted(((each, kind) for kind, each in like.items()), reverse=True)
    is_another = bool(others) and most - others[0][0] < UNLIKE
    return kind, 0.0 if is_another else most


def _enough(kind: str) -> float:
    return ALIKE if kind == "b" else SURE


def _likeness(one: Any, other: Any) -> float:
    """How much of the ink of two shapes is in one place, the one laid over the other as it fits."""
    import cv2
    import numpy

    aside = [max(b - a, 0) + 2 for a, b in zip(one.shape, other.shape, strict=True)]
    paper = numpy.pad(one, [(each, each) for each in aside]).astype(numpy.float32)
    both = float(cv2.matchTemplate(paper, other.astype(numpy.float32), cv2.TM_CCORR).max())
    return both / (float(one.sum()) + float(other.sum()) - both)


def _two_flats_before(paper: Any, shape: Any, usual: float, space: float) -> float:
    """How much two flats side by side are like the ink before a head."""
    first, last = (round(apart * space) for apart in DOUBLED)
    return max(
        _likeness_before(paper, _side_by_side(shape, apart), "b", space) / usual
        for apart in range(first, last + 1)
    )


def _likeness_before(paper: Any, shape: Any, kind: str, space: float) -> float:
    """How much a shape is like the ink before a head, laid where a sign of a kind stands."""
    import cv2
    import numpy

    height, width = shape.shape
    top = len(paper) / 2 - height_in(kind) * height
    rows = slice(round(top - LEVEL * space), round(top + LEVEL * space) + height)
    window = paper[rows, -width - round((NEAR + OVER) * space) :].astype(numpy.float32)
    if window.shape[0] < height or window.shape[1] < width:
        return 0.0
    form = shape.astype(numpy.float32)
    both = cv2.matchTemplate(window, form, cv2.TM_CCORR)
    there = cv2.matchTemplate(window, numpy.ones_like(form), cv2.TM_CCORR)
    return float((both / (form.sum() + there - both)).max())


def _side_by_side(shape: Any, apart: int) -> Any:
    """Two of a shape, the one so far right of the other."""
    import numpy

    aside = numpy.zeros((shape.shape[0], apart), bool)
    return numpy.hstack([shape, aside]) | numpy.hstack([aside, shape])
