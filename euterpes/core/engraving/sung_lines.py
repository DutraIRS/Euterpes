"""The syllables under the staves of a file that places its own lines, as LilyPond sets them.

A syllable stands under the middle of its note, or begins at its left where it is held over
others. A hyphen is centred between two syllables, and there are more of them where these are far
apart; the line of a held syllable ends with its last note. Both go on over the end of a line of
music where the notes they are held over do.

The numbers are LilyPond 2.26's, read from its PDF in staff spaces.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from euterpes.core.engraving import metrics
from euterpes.core.engraving.canvas import Canvas
from euterpes.core.engraving.manner import Manner
from euterpes.core.engraving.notation import notehead
from euterpes.core.engraving.primitives import Anchor, Line, Text
from euterpes.core.lyrics import Sung
from euterpes.core.model import Event, Staff

LYRIC_GAP = 0.5
"""The room lyrics keep from the staff and its ink."""
LYRIC_UNDER = 1.55
"""The room they keep over the top line of the next staff, which draws them nearer their own."""
LYRIC_CAP, LYRIC_LOW = 0.72, 0.47
"""How far tall letters and low ones (``a``, ``n``) reach over their line, per unit of size."""
_LOW_LETTERS = frozenset("acegmnopqrsuvwxyz.,")
LYRIC_MOST = 8.0
"""The furthest such lyrics go down to clear what is over them, in staff spaces."""

HYPHEN, SHORTEST_HYPHEN = 0.66, 0.3
"""How long a hyphen is, and how short at least where there is less room; with less, none."""
HYPHEN_PAD = 0.07
"""The room a hyphen keeps from the syllables beside it."""
HYPHEN_EACH = 10.0
"""How far apart several hyphens between two syllables are."""
HYPHEN_RISE, HYPHEN_WIDE = 0.485, 0.13
"""How far over the line of the letters the middle of a hyphen is, and how thick it is."""
HELD_PAD = 0.1
"""The room the line of a held syllable keeps from the syllables beside it."""
HELD_RISE, HELD_WIDE = 0.04, 0.08
"""How far over the line of the letters the middle of such a line is, and how thick it is."""


@dataclass(frozen=True, slots=True)
class _Set:
    """A syllable with the edges of its letters; nothing of it where it began on a line before."""

    sung: Sung
    left: float | None = None
    right: float | None = None


class SungLines:
    """Draws the syllables under one staff of a line of music."""

    def __init__(self, canvas: Canvas, staff: Staff) -> None:
        self._canvas, self._staff = canvas, staff
        self._sung = [self._set(each) for each in canvas.analysis.sung(staff) if self._here(each)]

    def draw(self, following: Staff | None) -> None:
        """Draw them, line by line; ``following`` is the next staff of the line of music."""
        if not self._sung:
            return
        first = self._first(following)
        for verse in sorted({each.sung.syllable.verse for each in self._sung}):
            line = [each for each in self._sung if each.sung.syllable.verse == verse]
            self._draw_line(line, first + verse * self._canvas.manner.verse)

    def _here(self, sung: Sung) -> bool:
        """Whether a syllable is sung on this line, or held on into it."""
        canvas = self._canvas
        return sung.event.onset < canvas.end and sung.last.onset >= canvas.start

    def _begins_here(self, event: Event | None) -> bool:
        return event is not None and self._canvas.start <= event.onset < self._canvas.end

    def _set(self, sung: Sung) -> _Set:
        if not self._begins_here(sung.event):
            return _Set(sung)
        canvas = self._canvas
        style = canvas.manner.sung_style
        wide = canvas.words_width(sung.syllable.text, canvas.manner.lyrics, style.bold)
        middle = canvas.plan.centres[sung.event.onset]
        held = sung.last is not sung.event
        left = middle - (_half(sung.event) if held else wide / 2)
        return _Set(sung, left, left + wide)

    def _first(self, following: Staff | None) -> float:
        """The first line they can stand on under the staff, clear of all that reaches below it.

        They keep to one distance from their staff, less where the next one is near.
        """
        canvas, manner = self._canvas, self._canvas.manner
        nearest = canvas.tops[self._staff.number] + 2 + manner.sung
        if following is not None:
            last = max(each.sung.syllable.verse for each in self._sung) * manner.verse
            nearest = min(nearest, canvas.tops[following.number] - LYRIC_UNDER - last)
        spans = [
            (each.left, each.right, each.sung.syllable.verse * manner.verse, _rise(each, manner))
            for each in self._sung
            if each.left is not None and each.right is not None
        ]
        for step in range(round(LYRIC_MOST * 10)):
            y = nearest + step / 10
            if not any(
                canvas.ink_between(left, right, y + down - rise, y + down)
                for left, right, down, rise in spans
            ):
                return y
        return nearest

    def _draw_line(self, line: Sequence[_Set], y: float) -> None:
        manner = self._canvas.manner
        for each in line:
            if each.left is not None:
                words = each.sung.syllable.text
                self._canvas.add(
                    Text(each.left, y, words, manner.lyrics, Anchor.LEFT, manner.sung_style)
                )
        for each, after in zip(line, [*line[1:], None], strict=True):
            if each.sung.syllable.hyphen:
                self._hyphens(each, after, y - HYPHEN_RISE)
            elif each.sung.syllable.extender:
                self._held(each, after, y - HELD_RISE)

    def _hyphens(self, each: _Set, after: _Set | None, y: float) -> None:
        left = self._canvas.opened if each.right is None else each.right
        right = self._canvas.plan.right if after is None or after.left is None else after.left
        length = min(HYPHEN, right - left - 2 * HYPHEN_PAD)
        if length < SHORTEST_HYPHEN:
            return
        count = max(1, round((right - left) / HYPHEN_EACH))
        first = (left + right - (count - 1) * HYPHEN_EACH) / 2
        for number in range(count):
            x = first + number * HYPHEN_EACH
            self._canvas.add(Line(x - length / 2, y, x + length / 2, y, HYPHEN_WIDE))

    def _held(self, each: _Set, after: _Set | None, y: float) -> None:
        """The line after a held syllable, to the end of its last note or to the next syllable."""
        plan = self._canvas.plan
        left = each.right
        if left is None:  # it goes on from the line of music before
            left = min(plan.centres[event.onset] - _half(event) for event in self._held_over(each))
        right = plan.right if after is None or after.left is None else after.left
        right -= HELD_PAD
        last = each.sung.last
        if last is not each.sung.event and self._begins_here(last):
            right = min(right, plan.centres[last.onset] + _half(last))
        if right > left + HELD_PAD:
            self._canvas.add(Line(left + HELD_PAD, y, right, y, HELD_WIDE))

    def _held_over(self, each: _Set) -> list[Event]:
        """The notes of this line that a syllable of one before is held over."""
        return [event for event in each.sung.held if self._begins_here(event)]


def _half(event: Event) -> float:
    return metrics.box(notehead(event.duration)).width / 2


def _rise(each: _Set, manner: Manner) -> float:
    """How far over their line the letters of a syllable and the room over them reach."""
    low = _LOW_LETTERS.issuperset(each.sung.syllable.text)
    return LYRIC_GAP + manner.lyrics * (LYRIC_LOW if low else LYRIC_CAP)
