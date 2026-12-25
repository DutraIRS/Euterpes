"""A page of symbols: what a page of printed music shows, each thing with its place.

Lengths are millimetres from the page's top-left corner; y grows downward. A page comes from a
PDF's own glyphs and paths (:mod:`euterpes.adapters.pdf_glyphs`) or, later, from the symbols
found in a picture. What reads the symbols as music knows nothing of where they came from.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from functools import cached_property, wraps
from typing import Any, Concatenate


@dataclass(frozen=True, slots=True)
class Box:
    """A rectangle on the page: ``left < right`` and ``top < bottom`` (y grows downward)."""

    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self) -> float:
        """How wide it is."""
        return self.right - self.left

    @property
    def height(self) -> float:
        """How tall it is."""
        return self.bottom - self.top

    @property
    def middle_x(self) -> float:
        """Where its middle stands, across."""
        return (self.left + self.right) / 2

    @property
    def middle_y(self) -> float:
        """Where its middle stands, down."""
        return (self.top + self.bottom) / 2

    def holds(self, x: float, y: float) -> bool:
        """Whether a point lies in the box, its edges included."""
        return self.left <= x <= self.right and self.top <= y <= self.bottom

    def overlaps(self, other: Box) -> bool:
        """Whether the two boxes share more than an edge."""
        return (
            self.left < other.right
            and other.left < self.right
            and self.top < other.bottom
            and other.top < self.bottom
        )

    def within(self, outer: Box, slack: float = 0.0) -> bool:
        """Whether the box lies in another, or sticks out of it by ``slack`` at most."""
        return (
            outer.left - slack <= self.left
            and self.right <= outer.right + slack
            and outer.top - slack <= self.top
            and self.bottom <= outer.bottom + slack
        )

    def grown(self, by: float) -> Box:
        """The box with ``by`` added on every side."""
        return Box(self.left - by, self.top - by, self.right + by, self.bottom + by)

    @classmethod
    def around(cls, points: Iterable[tuple[float, float]]) -> Box:
        """The smallest box holding these points.

        Raises:
            ValueError: If there are no points.
        """
        found = list(points)
        if not found:
            raise ValueError("a box needs at least one point")
        xs = [point[0] for point in found]
        ys = [point[1] for point in found]
        return cls(min(xs), min(ys), max(xs), max(ys))

    @classmethod
    def of(cls, boxes: Iterable[Box]) -> Box:
        """The smallest box holding these boxes."""
        return cls.around(
            corner for box in boxes for corner in ((box.left, box.top), (box.right, box.bottom))
        )


@dataclass(frozen=True, slots=True)
class Glyph:
    """One sign set from a music font.

    Attributes:
        name: The sign's name in its font, as ``noteheads.s2`` or ``clefs.G``; empty when the
            font does not tell.
        box: The ink's bounds.
        x: Where the sign's reference point stands, across.
        y: Where the sign's reference point stands, down. A note head's is at its middle height.
        size: The font's size as set, in points.
        font: The font's name, without a subset prefix such as ``ABCDEF+``.
        sure: How sure the name is, from 0 to 1; 1 for a name the page's own font gives.
    """

    name: str
    box: Box
    x: float
    y: float
    size: float
    font: str
    sure: float = 1.0


@dataclass(frozen=True, slots=True)
class Word:
    """A run of letters set in a text font, with no space in it.

    Attributes:
        text: The letters.
        box: Their bounds.
        size: The font's size as set, in points.
        font: The font's name, without a subset prefix.
        bold: Whether the face is bold.
        italic: Whether the face is italic.
    """

    text: str
    box: Box
    size: float
    font: str
    bold: bool = False
    italic: bool = False


_CLOSE = 0.02
"""How near the last point must be to the first for a shape to be said closed."""


@dataclass(frozen=True)
class Stroke:
    """A path drawn on the page: a line, a closed shape or a curve.

    Attributes:
        codes: One letter for each point: ``M`` begins the path, ``L`` is a straight line to
            the point, ``C`` is one of the three points of a Bézier curve (two control points,
            then its end).
        points: The points, as (x, y).
        width: The pen's width when the path is stroked; 0 when it is only filled.
        filled: Whether the shape is filled.
        dashed: Whether the pen draws dashes (the line of an octave sign, of a "cresc.").
    """

    codes: str
    points: tuple[tuple[float, float], ...]
    width: float = 0.0
    filled: bool = False
    dashed: bool = False

    def __post_init__(self) -> None:
        if len(self.codes) != len(self.points):
            raise ValueError("a stroke needs one code for each point")
        if not self.codes or self.codes[0] != "M":
            raise ValueError("a stroke begins with M")

    @cached_property
    def corners(self) -> tuple[tuple[float, float], ...]:
        """The points, without the last when it only says the first again to close the shape."""
        if len(self.points) > 2 and self.codes[-1] == "L":
            first, last = self.points[0], self.points[-1]
            if abs(first[0] - last[0]) <= _CLOSE and abs(first[1] - last[1]) <= _CLOSE:
                return self.points[:-1]
        return self.points

    @cached_property
    def shape(self) -> str:
        """What it is: ``line``, ``polygon``, ``curve`` or ``other``."""
        if self.codes.count("M") > 1:
            return "other"
        if "C" in self.codes:
            return "curve"
        corners = self.corners
        if len(corners) == 2:
            return "line"
        if len(corners) >= 3 and (self.filled or len(corners) < len(self.points)):
            return "polygon"
        return "other"

    @cached_property
    def box(self) -> Box:
        """The ink's bounds: the points' bounds, grown by half the pen's width."""
        return Box.around(self.points).grown(self.width / 2)


@dataclass(frozen=True, slots=True)
class Page:
    """One page and what it shows.

    Attributes:
        number: Which page of its file, from 0.
        width: The page's width.
        height: The page's height.
        glyphs: Its music signs.
        words: Its words.
        strokes: Its lines, shapes and curves.
        pictures: How many pictures it holds: a scanned page is one picture and nothing else.
    """

    number: int
    width: float
    height: float
    glyphs: tuple[Glyph, ...] = ()
    words: tuple[Word, ...] = ()
    strokes: tuple[Stroke, ...] = ()
    pictures: int = 0
    _found: dict[str, list[tuple[object, Any]]] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )
    """What :func:`once_a_page` keeps."""


def scaled(page: Page, by: float) -> Page:
    """A page with everything on it as many times larger, the paper and the letters too."""

    def larger(box: Box) -> Box:
        return Box(box.left * by, box.top * by, box.right * by, box.bottom * by)

    return replace(
        page,
        width=page.width * by,
        height=page.height * by,
        glyphs=tuple(
            replace(g, box=larger(g.box), x=g.x * by, y=g.y * by, size=g.size * by)
            for g in page.glyphs
        ),
        words=tuple(replace(w, box=larger(w.box), size=w.size * by) for w in page.words),
        strokes=tuple(
            replace(s, points=tuple((x * by, y * by) for x, y in s.points), width=s.width * by)
            for s in page.strokes
        ),
    )


def once_a_page[**P, R](
    find: Callable[Concatenate[Page, P], R],
) -> Callable[Concatenate[Page, P], R]:
    """A function that is worked out once for a page and the rest it is asked with.

    What it finds is kept on the page and goes with it. The same answer is given each time, so
    it must be one that nobody changes.
    """
    name = f"{find.__module__}.{find.__qualname__}"

    @wraps(find)
    def found(page: Page, /, *rest: P.args, **named: P.kwargs) -> R:
        kept = page._found.setdefault(name, [])
        for asked, answer in kept:
            if asked == (rest, named):
                return answer  # type: ignore[no-any-return]
        answer = find(page, *rest, **named)
        kept.append(((rest, named), answer))
        return answer

    return found


def _r(value: float) -> float:
    return round(value, 3)


def to_json(page: Page) -> str:
    """A page as JSON text, the same text for the same page."""
    document = {
        "number": page.number,
        "width": _r(page.width),
        "height": _r(page.height),
        "pictures": page.pictures,
        "glyphs": [
            [
                glyph.name,
                _r(glyph.box.left),
                _r(glyph.box.top),
                _r(glyph.box.right),
                _r(glyph.box.bottom),
                _r(glyph.x),
                _r(glyph.y),
                _r(glyph.size),
                glyph.font,
                _r(glyph.sure),
            ]
            for glyph in page.glyphs
        ],
        "words": [
            [
                word.text,
                _r(word.box.left),
                _r(word.box.top),
                _r(word.box.right),
                _r(word.box.bottom),
                _r(word.size),
                word.font,
                word.bold,
                word.italic,
            ]
            for word in page.words
        ],
        "strokes": [
            [
                stroke.codes,
                _r(stroke.width),
                stroke.filled,
                stroke.dashed,
                [_r(value) for point in stroke.points for value in point],
            ]
            for stroke in page.strokes
        ],
    }
    return json.dumps(document, ensure_ascii=False, separators=(",", ":"))


def from_json(text: str) -> Page:
    """The page a JSON text of :func:`to_json` holds.

    Raises:
        ValueError: If the text is not such a page.
    """
    try:
        data: Any = json.loads(text)
        glyphs = tuple(
            Glyph(
                str(row[0]),
                Box(float(row[1]), float(row[2]), float(row[3]), float(row[4])),
                float(row[5]),
                float(row[6]),
                float(row[7]),
                str(row[8]),
                float(row[9]),
            )
            for row in data["glyphs"]
        )
        words = tuple(
            Word(
                str(row[0]),
                Box(float(row[1]), float(row[2]), float(row[3]), float(row[4])),
                float(row[5]),
                str(row[6]),
                bool(row[7]),
                bool(row[8]),
            )
            for row in data["words"]
        )
        strokes = tuple(_stroke(row) for row in data["strokes"])
        return Page(
            int(data["number"]),
            float(data["width"]),
            float(data["height"]),
            glyphs,
            words,
            strokes,
            int(data["pictures"]),
        )
    except (json.JSONDecodeError, KeyError, TypeError, IndexError, ValueError) as error:
        raise ValueError("not a page of symbols") from error


def _stroke(row: Any) -> Stroke:
    flat = [float(value) for value in row[4]]
    points = tuple((flat[index], flat[index + 1]) for index in range(0, len(flat), 2))
    return Stroke(str(row[0]), points, float(row[1]), bool(row[2]), bool(row[3]))
