"""Dynamics and hairpins as LilyPond sets them, in a file that places its own lines of music.

A hairpin, the dynamics at its ends and a hairpin that goes on from there stand on one line. It is
as near their staff as the ink of that staff lets it, whatever the next staff has there. A dynamic
has the boxes of its letters centred on its note, not their ink, so a p stands a little to the
left. The numbers are LilyPond 2.26's, in staff spaces.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from itertools import pairwise

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import Placed, barline_middle
from euterpes.core.engraving.arcs import along
from euterpes.core.engraving.canvas import THIN_LINE, Canvas
from euterpes.core.engraving.notation import notehead, rest_glyph
from euterpes.core.engraving.primitives import (
    Anchor,
    Curve,
    Glyph,
    Line,
    Polygon,
    Primitive,
    Text,
)
from euterpes.core.engraving.primitives import TextStyle as Style
from euterpes.core.engraving.skyline import Roof, Skyline
from euterpes.core.model import Event, EventKind

NOTES_PAD = 0.6
"""How far a line of dynamics stands from the staff and from the notes of its own voice."""
INK_PAD = 0.46
"""How far it stands from all else there."""
INK_ASIDE = 0.02
"""How far beside it such ink still counts: LilyPond's 0.1, less what a stem of ours is nearer the
middle of its narrower head."""
STAFF_EDGE = 0.05
"""Half of a staff line's thickness."""

DYNAMIC_LINE = "DynamicLineSpanner.Y-offset"
"""What sets how high over the middle of its staff the middle of a line of dynamics stands."""
MIDDLE = 0.62
"""How far over the letters' line the middle of a line of dynamics is: the middle of an m."""
HAIRPIN_HALF = 2 / 3
"""Half of how wide a hairpin opens."""
_PIECE = 0.5
"""How long the pieces are that a hairpin's slope is measured in."""
_PIECE_OF_CURVE = 0.1
"""The same for a slur or a tie, which is steep near its ends."""
_SWELL = 0.045
"""How far the edge of a slur or a tie counts from the middle of its ink, halfway along it."""
_LEAST = 1.0
"""The least length of a hairpin."""
SPAN_PAD = 1.0
"""The room between a hairpin and the dynamic, or the bar line, at its end."""
_MEETING = 1 / 3
"""How far from the middle of a note one hairpin ends and the next begins."""
_BAR_EDGE = 0.095
"""Half of a thin bar line's thickness."""
_DASH, _DASHES = 0.6, 3.0
"""How long the dashes after *cresc.* are, and how far apart they begin."""
_TALL, _LOW = 0.72, 0.48
"""How far words rise over their line, in times their size: with tall letters and without."""


@dataclass(frozen=True, slots=True)
class _Letter:
    """A letter of LilyPond's dynamics.

    Attributes:
        advance: How wide its box is.
        before: Where its ink starts, from the left of its box.
        past: How far its ink reaches past the right of its box.
        tops: The top of its ink over its line, at each :data:`_STEP` from the ink's left.
        feet: The foot of its ink, likewise.
    """

    advance: float
    before: float
    past: float
    tops: tuple[float, ...]
    feet: tuple[float, ...]


_STEP = 0.15


def _tenths(*heights: int) -> tuple[float, ...]:
    return tuple(height / 10 for height in heights)


_LETTERS = {
    "f": _Letter(
        1.28,
        -0.41,
        0.47,
        _tenths(-1, -1, -1, -3, 11, 11, 14, 16, 17, 18, 19, 19, 19, 19, 18),
        _tenths(-6, -7, -7, -7, -6, -5, -3, -1, 3, 8, 10, 10, 13, 13, 14),
    ),
    "p": _Letter(
        1.46,
        -0.53,
        -0.03,
        _tenths(-5, -5, 8, 10, 12, 12, 12, 11, 11, 12, 12, 12, 11, 8),
        _tenths(-6, -6, -6, -6, -6, -6, -6, 0, 0, 0, 0, 1, 3, 6),
    ),
    "m": _Letter(1.75, -0.17, 0.07, _tenths(9, 11, *[12] * 10, 10, 4), _tenths(5, *[0] * 11, 1, 3)),
    "s": _Letter(0.82, 0.09, 0.14, _tenths(4, 11, 12, 12, 12, 11), _tenths(*[0] * 6)),
    "r": _Letter(0.87, -0.12, 0.28, _tenths(*[12] * 9), _tenths(0, 0, 0, 1, 7, 10, 9, 9, 9)),
    "z": _Letter(1.14, 0.0, 0.0, _tenths(9, *[10] * 7), _tenths(0, 0, 0, -1, -1, -1, -1, 0)),
}
_KERNS = {"ff": -0.15, "mp": 0.23, "mf": -0.1, "rf": 0.13, "sp": 0.34}
"""How much further apart than their boxes two letters stand."""


@dataclass(slots=True)
class _Sign:
    """A dynamic or a hairpin, drawn with the middle of its line at y = 0.

    Attributes:
        items: What it draws.
        tops: The tops of its ink.
        feet: The feet of its ink.
        shift: How far the file moves it from its place, right and down.
    """

    items: list[Primitive]
    tops: list[Roof]
    feet: list[Roof]
    shift: tuple[float, float] = (0.0, 0.0)


@dataclass(slots=True)
class _DynamicLine:
    """What stands on one line: its signs, with the events that a dynamic of it is at.

    ``at`` is how high over the middle of the staff the file sets the line, if it does.
    """

    staff: int
    voice: int
    above: bool
    at: tuple[float, ...] = ()
    signs: list[_Sign] = field(default_factory=list)
    events: list[int] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Dynamic:
    """A dynamic to set: its event, where its note's middle is, and the glyphs that make it."""

    event: Event
    centre: float
    glyphs: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Hairpin:
    """The part of a hairpin that stands on a line of music; ``end`` is where it closes."""

    start: Placed
    end: Event


def ink_middle(dynamic: str) -> float:
    """How far right of its note's middle the middle of a dynamic's ink is."""
    letters = [letter for letter in dynamic if letter in _LETTERS]
    left, right = _ends_of(letters)
    return (left + _LETTERS[letters[0]].before + right + _LETTERS[letters[-1]].past) / 2


def half_height(dynamic: str, down: bool, left: float = -9.0, right: float = 9.0) -> float:
    """How far a dynamic's ink goes over the middle of its line, or under it (``down``).

    ``left`` and ``right`` say what part of it counts, from its note's middle.
    """
    letters = [letter for letter in dynamic if letter in _LETTERS]
    edges = _edges(letters, _ends_of(letters)[0], down)
    away = 1.0 if down else -1.0
    return max((away * y for a, b, y in edges if b > left and a < right), default=0.0)


def draw_dynamic_lines(
    canvas: Canvas, dynamics: Sequence[Dynamic], hairpins: Sequence[Hairpin]
) -> dict[int, float]:
    """Set dynamics and hairpins round the staves, and tell where each dynamic's letters stand.

    That is their line's y, by event, of those under a staff.
    """
    outline = Outline(canvas)
    ends = _Ends(canvas, dynamics, hairpins)
    line_of: dict[int, _DynamicLine] = {}
    lines: list[_DynamicLine] = []
    for each in dynamics:
        staff, voice = outline.owner[each.event.id]
        at = each.event.place(DYNAMIC_LINE)
        line = _DynamicLine(staff, voice, each.event.dynamic_above, at)
        line.signs.append(_lettered(each))
        line.events.append(each.event.id)
        line_of[each.event.id] = line
        lines.append(line)
    for hairpin in hairpins:
        above = hairpin.start.event.hairpin_above
        at_ends = (line_of.get(hairpin.start.event.id), line_of.get(hairpin.end.id))
        joined = [line for line in at_ends if line is not None and line.above == above]
        if joined:
            line = joined[0]
        else:
            line = _DynamicLine(hairpin.start.staff.number, id(hairpin.start.voice), above)
            lines.append(line)
        if at_ends[0] not in joined:
            line.at = hairpin.start.event.place(DYNAMIC_LINE)
        for other in joined[1:]:
            if other is not line:
                line.signs += other.signs
                line.events += other.events
                lines.remove(other)
                line_of |= dict.fromkeys(other.events, line)
        line.signs.append(ends.drawn(hairpin))
        for event in (hairpin.start.event, hairpin.end):
            line_of.setdefault(event.id, line)
    return _placed(canvas, lines, outline)


def _placed(canvas: Canvas, lines: list[_DynamicLine], outline: Outline) -> dict[int, float]:
    """Draw each line as near its staff as it can stand, from left to right."""
    found: dict[int, float] = {}
    for line in sorted(lines, key=lambda line: min(sign.tops[0][0] for sign in line.signs)):
        y = outline.nearest(line)
        for sign in line.signs:
            for item in sign.items:
                if any(sign.shift):  # once all has its place: a tempo over it stays
                    canvas.drawn.moved[len(canvas.drawn.items)] = sign.shift
                canvas.add(item.moved(0.0, y))
        if not line.above:
            found |= dict.fromkeys(line.events, y + MIDDLE)
    return found


class Outline:
    """How far the ink of each staff reaches over it and under it, the next staff's apart.

    Attributes:
        owner: The number of the staff of each event of the line, and what stands for its voice.
    """

    def __init__(self, canvas: Canvas) -> None:
        self._canvas = canvas
        self.owner = {
            item.event.id: (item.staff.number, id(item.voice)) for item in canvas.placed()
        }
        self._ink: dict[tuple[int, bool], dict[int, Skyline]] = {}
        """By staff and side, the ink of each voice's notes, and under 0 all the rest."""
        for item in canvas.drawn.items:
            event_id = getattr(item, "event_id", None)
            if isinstance(item, Line | Polygon) and event_id is None:
                continue  # the lines of the staves
            if (staff := canvas.staff_of(item)) is not None:
                _staff, voice = self.owner.get(event_id or 0, (0, 0))
                self.add(staff, item, voice if _is_note(item) else 0)

    def edge(self, staff: int, above: bool, left: float, right: float) -> float:
        """The edge of what a staff has furthest over it, or under it, between two x."""
        voices = self._ink.get((staff, above), {}).values()
        reached = [ink.edge(left - INK_ASIDE, right + INK_ASIDE) for ink in voices]
        return min(reached, default=math.inf) if above else max(reached, default=-math.inf)

    def add(self, staff: int, item: Primitive, voice: int = 0) -> None:
        """Count one more thing of a staff."""
        for above in (False, True):
            ink = self._side(staff, above, voice)
            if isinstance(item, Curve):
                for roof in _along_curve(item, above):
                    ink.add_edge(roof)
            else:
                ink.add(item)

    def _side(self, staff: int, above: bool, voice: int) -> Skyline:
        voices = self._ink.setdefault((staff, above), {})
        if voice not in voices:
            voices[voice] = Skyline((), self._canvas.words_width, down=not above)
        return voices[voice]

    def nearest(self, line: _DynamicLine) -> float:
        """Where the middle of a line stands, which then counts for those after it."""
        away = -1.0 if line.above else 1.0
        top = self._canvas.tops[line.staff]
        edge = top - STAFF_EDGE if line.above else top + 4.0 + STAFF_EDGE
        voices = self._ink.get((line.staff, line.above), {})
        least = -math.inf
        notes_pad = NOTES_PAD
        if line.at:  # as the file says, or as near that as the ink there lets it
            least, notes_pad = away * (top + 2.0 - line.at[0]), INK_PAD
        for sign in line.signs:
            for left, right, reach in sign.feet if line.above else sign.tops:
                reached = [away * edge + notes_pad]
                for voice, ink in voices.items():
                    own = voice == line.voice
                    pad, aside = (notes_pad, 0.0) if own else (INK_PAD, INK_ASIDE)
                    reached.append(away * ink.edge(left - aside, right + aside) + pad)
                least = max(least, max(reached) - away * reach)
        y = away * least
        rest = self._side(line.staff, line.above, 0)
        for sign in line.signs:
            for left, right, reach in sign.tops if line.above else sign.feet:
                rest.add_edge((left, right, y + reach))
        return y


def _along_curve(curve: Curve, above: bool) -> Iterator[Roof]:
    """The upper edge of a slur or a tie, or its lower one, in short pieces.

    It is steep by its ends, and has no thickness there.
    """
    count = max(8, math.ceil((curve.end[0] - curve.start[0]) / _PIECE_OF_CURVE))
    away, outer = (-1.0, min) if above else (1.0, max)
    swell = away * 4 * _SWELL
    edge = [
        (x, y + swell * at * (count - at) / count**2)
        for at, (x, y) in enumerate(along(curve, count))
    ]
    for (left, one), (right, other) in pairwise(edge):
        yield left, right, outer(one, other)


def _is_note(item: Primitive) -> bool:
    """Whether some ink is a note's head, its flag or its stem."""
    if isinstance(item, Glyph):
        return item.name.startswith(("notehead", "flag"))
    return isinstance(item, Line)


def _lettered(dynamic: Dynamic) -> _Sign:
    """A dynamic over the middle of its note, its letters' line under the middle of its own."""
    letters = [letter for letter in dynamic.event.dynamic if letter in _LETTERS]
    middle = dynamic.centre + ink_middle(dynamic.event.dynamic)
    boxes: list[metrics.Box] = []
    x = 0.0
    for name in dynamic.glyphs:
        boxes.append(metrics.box(name).moved(x, 0.0))
        x += metrics.advance(name)
    x = middle - (min(box.left for box in boxes) + max(box.right for box in boxes)) / 2
    items: list[Primitive] = []
    for name in dynamic.glyphs:
        items.append(Glyph(x, MIDDLE, name, 1.0, dynamic.event.id))
        x += metrics.advance(name)
    return _Sign(
        items,
        list(_edges(letters, _box(dynamic)[0], down=False)),
        list(_edges(letters, _box(dynamic)[0], down=True)),
        dynamic.event.dynamic_shift,
    )


def _box(dynamic: Dynamic) -> tuple[float, float]:
    """The left and the right of a dynamic's box, which its note's middle halves."""
    left, right = _ends_of([each for each in dynamic.event.dynamic if each in _LETTERS])
    return dynamic.centre + left, dynamic.centre + right


def _ends_of(letters: Sequence[str]) -> tuple[float, float]:
    """The left and the right of the box of some letters, from its middle."""
    pairs = ("".join(pair) for pair in pairwise(letters))
    width = sum(_LETTERS[letter].advance for letter in letters)
    half = (width + sum(_KERNS.get(pair, 0.0) for pair in pairs)) / 2
    return -half, half


def _edges(letters: Sequence[str], left: float, down: bool) -> Iterator[Roof]:
    """The tops of the ink of some letters, or its feet, from the left of their box on."""
    before = ""
    for name in letters:
        letter = _LETTERS[name]
        left += _KERNS.get(before + name, 0.0)
        for place, reach in enumerate(letter.feet if down else letter.tops):
            x = left + letter.before + place * _STEP
            yield x, x + _STEP, MIDDLE - reach
        left += letter.advance
        before = name


class _Ends:
    """Where the hairpins of a line of music begin and end."""

    def __init__(
        self, canvas: Canvas, dynamics: Iterable[Dynamic], hairpins: Iterable[Hairpin]
    ) -> None:
        self._canvas = canvas
        self._boxes = {each.event.id: (each.event.dynamic_above, *_box(each)) for each in dynamics}
        self._begun = {each.start.event.id for each in hairpins}
        self._ended = {each.end.id for each in hairpins}
        self._bars = {
            bar.end: canvas.plan.barlines[bar.index] + 2 * barline_middle(bar.barline)
            for bar in canvas.bars
            if canvas.score.bar_lines and bar.end < canvas.end
        }
        """The right edge of the bar line at each place inside the line."""

    def drawn(self, hairpin: Hairpin) -> _Sign:
        """A hairpin's two lines, or its words and dashes."""
        canvas, event = self._canvas, hairpin.start.event
        opens, closes = event.onset >= canvas.start, hairpin.end.onset <= canvas.end
        left = self._left(event) if opens else canvas.opened + SPAN_PAD
        right = max(self._right(hairpin), left + _LEAST)
        if event.hairpin_text:
            return self._words(event, left, right, opens)
        # A hairpin broken between two lines does not come to a point at the break.
        first, last = (0.0 if opens else 1 / 3), (1.0 if closes else 2 / 3)
        if event.hairpin_start != "cresc":
            first, last = (1.0 if opens else 2 / 3), (0.0 if closes else 1 / 3)
        first, last = first * HAIRPIN_HALF, last * HAIRPIN_HALF
        items: list[Primitive] = [
            Line(left, side * first, right, side * last, THIN_LINE, event.id) for side in (-1, 1)
        ]
        tops: list[Roof] = []
        count = math.ceil((right - left) / _PIECE)
        for at in range(count):
            wide = max(first + (last - first) * (at + end) / count for end in (0, 1))
            span = left + (right - left) * at / count, left + (right - left) * (at + 1) / count
            tops.append((*span, -wide - THIN_LINE / 2))
        return _Sign(items, tops, [(west, east, -y) for west, east, y in tops])

    def _left(self, event: Event) -> float:
        centre = self._canvas.plan.centres[event.onset]
        above, _left, right = self._boxes.get(event.id, (None, 0.0, 0.0))
        if above == event.hairpin_above:
            return right + SPAN_PAD
        return centre + _MEETING if event.id in self._ended else centre - _half(event)

    def _right(self, hairpin: Hairpin) -> float:
        canvas, end = self._canvas, hairpin.end
        if end.onset > canvas.end:
            return canvas.plan.right + STAFF_EDGE
        if end.onset == canvas.end:
            return canvas.plan.right + STAFF_EDGE - SPAN_PAD
        if end.onset in self._bars:
            return self._bars[end.onset] - SPAN_PAD
        centre = canvas.plan.centres[end.onset]
        above, left, _right = self._boxes.get(end.id, (None, 0.0, 0.0))
        if above == hairpin.start.event.hairpin_above:
            return left - SPAN_PAD
        if end.id in self._begun:
            return centre - _MEETING
        return centre + (_half(end) if end.kind is not EventKind.SKIP else -_half(end))

    def _words(self, event: Event, left: float, right: float, opens: bool) -> _Sign:
        """The words of a *cresc.* and the dashes after them; the dashes alone on later lines."""
        canvas, size = self._canvas, self._canvas.manner.words
        items: list[Primitive] = []
        tops, feet = [(left, right, 0.0)], [(left, right, 0.0)]
        x = left
        if opens:
            words = event.hairpin_words or ("cresc." if event.hairpin_start == "cresc" else "dim.")
            wide = canvas.words_width(words, size)
            items.append(Text(left, MIDDLE, words, size, Anchor.LEFT, Style.ITALIC, event.id))
            rise = _LOW if set(words) <= set("acemnorsuvwxz.") else _TALL
            tops.append((left, left + wide, MIDDLE - rise * size))
            feet.append((left, left + wide, MIDDLE))
            x += wide + SPAN_PAD
        while event.hairpin_line and x < right:
            items.append(Line(x, 0.0, min(x + _DASH, right), 0.0, THIN_LINE, event.id))
            x += _DASHES
        return _Sign(items, tops, feet, event.offset("DynamicTextSpanner"))


def _half(event: Event) -> float:
    """Half of how wide the head or the rest of an event is; that of a head where it has none."""
    name = rest_glyph(event.duration) if event.kind is EventKind.REST else notehead(event.duration)
    return metrics.box(name).width / 2
