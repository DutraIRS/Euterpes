"""What stands between the stems of a beam, and what each place of the beam costs for it.

The accidental of a note under a beam, the flag of a grace note, the note of another voice or a
change of clef reaches up to where the beam would run. LilyPond then lengthens the stems: a
place of the beam nearer to such a sign than :data:`PADDING` costs the more the nearer it is
and the wider the sign is. The rule and its figures are measured on its output, at beams of one,
two and three strokes over and under notes, with signs of every height; the padding and the
penalty are also what it says of itself (``Beam.details``).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace

from euterpes.core.engraving import metrics
from euterpes.core.engraving.canvas import STEM_THICKNESS, Canvas
from euterpes.core.engraving.primitives import Glyph, Line, Polygon

PADDING = 0.35
"""How near a sign may come to a beam before it costs anything, in staff spaces."""
PENALTY = 500.0
_SIZES = {
    "accidentalFlat": (0.92, 1.83, -0.63),
    "accidentalDoubleFlat": (1.57, 1.83, -0.63),
    "accidentalNatural": (0.667, 1.5, -1.5),
    "accidentalSharp": (1.1, 1.5, -1.5),
    "accidentalDoubleSharp": (1.0, 0.5, -0.5),
}
"""The width of an accidental, its top and its bottom, as LilyPond counts them: Bravura's are a
little shorter, and the beam would come a whole step nearer."""
_FLAG_BEYOND = 0.025
"""How far a flag reaches beyond the end of its stem, as LilyPond counts it: Bravura's reaches
further, and a beam over a grace note would go a step higher than LilyPond's."""
_COLLIDING = ("accidental", "notehead", "flag", "gClef", "fClef", "cClef", "keySig", "timeSig")


@dataclass(frozen=True, slots=True)
class Obstacle:
    """A sign standing between the stems, in staff spaces.

    As a beam sees it, ``left`` and ``right`` are counted from the beam's left end, ``top`` and
    ``bottom`` from the middle line of the staff the beam begins on, up positive. ``stem`` is 1
    for the stem of another voice's note that points up, -1 for one that points down, with the
    note's heads within its bounds, and 0 for any other sign.
    """

    left: float
    right: float
    top: float
    bottom: float
    stem: int = 0


@dataclass(frozen=True, slots=True)
class BeamRoom:
    """The signs between the stems of one beam.

    Attributes:
        obstacles: The signs, each with how far the beam's strokes reach from the outermost
            stroke's middle towards the notes where it stands.
        span: The width of the beam.
        half: Half the thickness of a stroke.
        up: Whether the stems point up.
    """

    obstacles: Sequence[tuple[Obstacle, float]]
    span: float
    half: float
    up: bool

    def cost(self, left_y: float, right_y: float) -> float:
        """What it costs to run the outermost stroke's middle from ``left_y`` to ``right_y``."""
        total = 0.0
        for sign, depth in self.obstacles:
            width = math.sqrt(sign.right - sign.left)
            for x in (max(0.0, sign.left), min(sign.right, self.span)):
                y = left_y + (right_y - left_y) * x / self.span
                inner = y - depth if self.up else y + depth
                low, high = min(y, inner) - self.half, max(y, inner) + self.half
                gap = max(0.0, low - sign.top, sign.bottom - high)
                total += width * max(0.0, 1.0 - gap / PADDING) ** 3
            if sign.stem and self._on_stem_side(sign, left_y, right_y):
                total += 1.0
        return PENALTY * total

    def _on_stem_side(self, sign: Obstacle, left_y: float, right_y: float) -> bool:
        """Whether the beam runs on the side of another voice's note that its stem leaves it by.

        LilyPond charges such a place its whole penalty wherever the beam then runs, through the
        stem or beyond its end: so a beam goes between the note and its own notes where its
        stems can be that short, and past the end of the stem otherwise.
        """
        x = min(max((sign.left + sign.right) / 2, 0.0), self.span)
        y = left_y + (right_y - left_y) * x / self.span if self.span else left_y
        return y > sign.bottom + 0.5 if sign.stem > 0 else y < sign.top - 0.5

    def reach(self, left_y: float, right_y: float) -> int:
        """How many spaces further out than there the beam may have to go to clear them all."""
        most = 0.0
        for sign, depth in self.obstacles:
            for x in (max(0.0, sign.left), min(sign.right, self.span)):
                y = left_y + (right_y - left_y) * x / self.span
                far = depth + self.half + PADDING
                most = max(most, sign.top + far - y if self.up else y - (sign.bottom - far))
        return math.ceil(most)

    def inward(self, left_y: float, right_y: float) -> float:
        """How far towards the notes the beam has to go from there to pass all that it meets.

        That is 0 where it meets nothing. What it would meet on its way counts as well.
        """
        slope = (right_y - left_y) / self.span if self.span else 0.0
        away = 1.0 if self.up else -1.0
        taken = []  # for each sign, the places of the left end that are too near to it
        for sign, depth in self.obstacles:
            near, far = (sign.bottom, sign.top) if self.up else (-sign.top, -sign.bottom)
            margin = self.half + PADDING
            for x in (max(0.0, sign.left), min(sign.right, self.span)):
                along = away * slope * x
                taken.append((near - margin - along, far + margin + depth - along))
        begun = place = away * left_y
        for near, far in sorted(taken, key=lambda each: each[1], reverse=True):
            if near < place <= far:
                place = near
        return begun - place


def _box(item: Glyph | Line | Polygon) -> Obstacle:
    """The bounds of a sign on the page, y down."""
    if isinstance(item, Line):
        side = item.width / 2
        top, bottom = sorted((item.y1, item.y2))
        return Obstacle(item.x1 - side, item.x1 + side, top, bottom)
    if isinstance(item, Polygon):
        along, down = zip(*item.points, strict=True)
        return Obstacle(min(along), max(along), min(down), max(down))
    box = metrics.box(item.name)
    left, right, top, bottom = box.left, box.right, box.top, box.bottom
    if item.name in _SIZES:
        width, over, under = _SIZES[item.name]
        left, top, bottom = right - width, -over, -under
    size = item.scale
    over, under = item.y + top * size, item.y + bottom * size
    if item.name.startswith("flag"):
        up = item.name.endswith("Up")
        end = item.y + metrics.anchor(item.name, "stemUpNW" if up else "stemDownSW")[1]
        over, under = (
            (end - _FLAG_BEYOND * size, under) if up else (over, end + _FLAG_BEYOND * size)
        )
    return Obstacle(item.x + left * size, item.x + right * size, over, under)


def _is_stem(line: Line) -> bool:
    return line.event_id is not None and line.x1 == line.x2 and line.width == STEM_THICKNESS


def _heads(canvas: Canvas) -> dict[int, list[Obstacle]]:
    """The bounds of the note heads of each event."""
    found: dict[int, list[Obstacle]] = {}
    for item in canvas.drawn.items:
        if isinstance(item, Glyph) and item.name.startswith("notehead") and item.event_id:
            found.setdefault(item.event_id, []).append(_box(item))
    return found


@dataclass(frozen=True, slots=True)
class _Sign:
    """A sign of a line of music: its bounds on the page, its staff and its event."""

    box: Obstacle
    staff: int | None
    event: int | None
    before_note: bool
    stem: int


class Signs:
    """The signs of one line of music that a beam gives way to, by the staff they are on.

    To be made when all but the beams is drawn: grace notes, whole, with the beams of theirs;
    the heads, the stems, the flags and the accidentals of every voice; the clefs, keys and times.
    """

    def __init__(self, canvas: Canvas) -> None:
        heads = _heads(canvas)
        self._signs: list[_Sign] = []
        for item in canvas.drawn.items:
            if isinstance(item, Glyph):
                collides = item.name.startswith(_COLLIDING)
            elif isinstance(item, Line):
                collides = _is_stem(item)
            else:  # a beam of grace notes
                collides = isinstance(item, Polygon) and item.event_id is not None
            if not collides or not isinstance(item, Glyph | Line | Polygon):
                continue
            box = _box(item)
            if isinstance(item, Line):  # a stem reaches to the far side of its heads
                for head in heads.get(item.event_id or 0, ()):
                    top, bottom = min(box.top, head.top), max(box.bottom, head.bottom)
                    box = replace(box, top=top, bottom=bottom)
            name = item.name if isinstance(item, Glyph) else ""
            self._signs.append(
                _Sign(
                    box,
                    canvas.staff_of(item),
                    item.event_id,
                    before_note=name.startswith("accidental"),
                    stem=(1 if item.y2 < item.y1 else -1) if isinstance(item, Line) else 0,
                )
            )

    def between(
        self, staff: int, own: Iterable[int], left: float, right: float, middle: float
    ) -> list[Obstacle]:
        """The signs of a staff standing between two x, as a beam from ``left`` sees them.

        One at the beam's end counts if its middle is under the beam: the head of another voice
        at the last of the stems that point up, or at the first of those that point down. A stem
        where the beam's first one is counts as that one: LilyPond moves such a note aside.
        ``own`` are the beam's notes, whose heads are no obstacle to it; ``middle`` is the y of
        the staff's middle line.
        """
        mine = set(own)
        found = []
        for sign in self._signs:
            box = sign.box
            begun = left + STEM_THICKNESS if sign.stem else left
            if (
                sign.staff == staff
                and begun < (box.left + box.right) / 2 < right
                and (sign.before_note or sign.event not in mine)
            ):
                found.append(
                    Obstacle(
                        box.left - left,
                        box.right - left,
                        middle - box.top,
                        middle - box.bottom,
                        sign.stem,
                    )
                )
        return found
