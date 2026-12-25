"""The marks of a line of music: articulations, dynamics, pedals, words and tempo marks."""

from __future__ import annotations

import itertools
import math
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import Placed, barline_middle, positions
from euterpes.core.engraving.canvas import OUTSIDE_GAP, TEXT_SIZE, THIN_LINE, Canvas, text_width
from euterpes.core.engraving.dynamic_lines import Dynamic, Hairpin, draw_dynamic_lines
from euterpes.core.engraving.fermatas import Waiting, set_waiting
from euterpes.core.engraving.letters import rise_of, tail_of
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.metrics import Box
from euterpes.core.engraving.notation import (
    flag_glyph,
    has_stem,
    notehead,
    rest_glyph,
    y_of,
)
from euterpes.core.engraving.planning import at_line_end
from euterpes.core.engraving.primitives import (
    Anchor,
    Glyph,
    Line,
    Polygon,
    Primitive,
    Text,
    TextStyle,
    magnified,
    text_style,
)
from euterpes.core.engraving.scripts import (
    ABOVE_ALWAYS,
    ARTICULATION_SIDES,
    ARTICULATIONS,
    ESPRESSIVO_HALF,
    MARK_PAD,
    TURNED,
    draw_espressivo,
    draw_stack,
    in_a_space,
    is_above,
    stacked,
)
from euterpes.core.engraving.tempo_marks import as_lilypond_sets, tempo_words
from euterpes.core.model import MARK_STEPS, Event, EventKind, OverBar, Staff, TempoMark, TextMark

NEAR_GAP = 0.55
"""How far words stand off the staff where they stand as near as LilyPond's: half a space off its
outer line's edge."""
_LINE_EDGE = 0.05
"""How far the ink of a staff's outer line reaches past its middle."""
NEAR_STEP = 0.1
"""How finely the nearest place is looked for."""
TEXT_LINE = 2.0
"""The distance between two lines of words, when one would run into another."""
FINGER_PAD = 0.5
"""Room between a fingering and what it stands off: the heads' ink or the staff's edge, a beam's
far edge, a flag's ink, the mark or digit before it in a stack. LilyPond's ``padding`` and
``staff-padding`` of a fingering."""
FINGER_LEFT_GAP = 0.3
"""The room between a fingering set left of a head and the head, in staff spaces."""
TEXT_CAP = 1.15
"""How far a capital letter of such words rises above their baseline, in staff spaces."""
TEXT_TAIL = 0.35
"""How far the letters of such words reach under their baseline, in staff spaces."""
WHITEOUT_PAD = 0.3
r"""The clear margin ``\whiteout`` leaves round the letters: LilyPond's three line widths."""
TEXT_DROP = 3.0
"""The furthest words under a staff move down to clear what is there."""
BOX_PAD = 0.35
"""The room between a rehearsal mark's letters and its frame, in staff spaces."""
BOX_LINE = 0.16
"""The thickness of a rehearsal mark's frame, in staff spaces."""

MARK_RISE = 0.85
r"""How far over the staff a ``\mark`` stands, as LilyPond's."""
MARK_BEFORE_NOTE = 1.1
"""How far before the middle of a head one inside a bar stands."""
FRAME_PAD, FRAME_LINE = 0.2, 0.1
"""The room between such a mark and its frame, before it is enlarged, and the frame's line."""
_RING_SIDES = 48
_HANGING = frozenset("gjpqyQ,;()")
"""The letters that reach under their line."""

TEMPO_RISE = 0.85
"""How far above the top staff line the letters of a tempo mark end, as LilyPond's."""


def _crossed(item: Placed, up: bool) -> list[str]:
    """The marks set by the head that go on the stem's side of a note, the nearest first."""
    names = [
        name
        for name in item.event.articulations
        if name in ARTICULATION_SIDES["above"] and is_above(item, name, up) == up
    ]
    return sorted(names, key=lambda name: _NEARNESS.get(name, len(_NEARNESS)))


_NEARNESS = {"staccato": 0, "staccatissimo": 0, "tenuto": 1}
"""The marks LilyPond keeps nearest the note among several (their ``script-priority``)."""
_OVER_STEM = frozenset({"staccato", "staccatissimo"})
"""The marks that stand over the stem, not the head, alone past its end."""
_STEM = metrics.default("stemThickness")


def _waits(item: Placed, up: bool) -> bool:
    """Whether the ornaments on a stem's side stand past its end, not just off the staff."""
    return not up or bool(item.number) or bool(_crossed(item, up))


INSIDE_STAFF = frozenset({"staccato", "staccatissimo", "tenuto", "portato"})
"""Marks that sit by the head even inside the staff, in a space, as LilyPond sets them."""

PEDAL_GLYPHS = {"down": "keyboardPedalPed", "up": "keyboardPedalUp"}
"""The sustain pedal's signs: Ped. as it goes down, a star as it comes up."""

STAFF_PAD = 0.25
"""The least room between a mark and the staff's outer line, for those that keep out of it."""
ORNAMENT_PAD = 0.7
"""How much further than a fingering a fermata, a trill or a bow stands."""

PEDAL_WORDS = {
    "sostenuto down": "Sost. Ped.",
    "sostenuto up": "*",
    "una corda": "una corda",
    "tre corde": "tre corde",
}
"""The sostenuto and soft pedals' signs, set as italic words."""

PEDAL_WORD_SIZE = 1.5
"""The size of the sostenuto and soft pedals' words, in staff spaces."""

PEDAL_DROP = 2.8
"""How far under the dynamics' line the pedal signs stand, in staff spaces."""

_DYNAMIC_ASIDE = (0.8, 1.6, 2.4, -0.8, -1.6, -2.4)
"""How far a dynamic may move aside to stay between the staves: right first, then left."""
DYNAMIC_GAP = 0.5
"""The least room between a dynamic and any ink over it, in staff spaces."""

DYNAMICS = {
    "ppp": "dynamicPPP",
    "pp": "dynamicPP",
    "p": "dynamicPiano",
    "mp": "dynamicMP",
    "mf": "dynamicMF",
    "f": "dynamicForte",
    "ff": "dynamicFF",
    "fff": "dynamicFFF",
    "sf": "dynamicSforzando1",
    "sfz": "dynamicSforzato",
    "fp": "dynamicFortePiano",
    "fz": "dynamicForzando",
    "rfz": "dynamicRinforzando2",
    "sfp": "dynamicSforzandoPiano",
}


TEXT_GAP = 0.8
"""The room between words and a dynamic set on their line, in staff spaces."""

STACK_STEP = 1.5
"""How far apart the signs of a stack (a turn with its accidentals) stand, in staff spaces."""

STACK_SMALL = 0.7
"""The scale of an accidental stacked with a turn."""


def dynamic_glyphs(name: str) -> tuple[str, ...]:
    """The SMuFL glyphs that make one written dynamic."""
    direct = DYNAMICS.get(name)
    if direct is not None:
        return (direct,)
    if name.startswith("sf") and set(name[2:]) <= {"f"}:
        forte = {"": (), "f": ("dynamicForte",), "ff": ("dynamicFF",), "fff": ("dynamicFFF",)}
        return ("dynamicSforzando1", *forte.get(name[2:], ("dynamicFFF", "dynamicForte")))
    if name in ("sp", "spp"):
        return ("dynamicSforzando", DYNAMICS[name[1:]])
    if name and set(name) == {"p"}:
        return ("dynamicPPP", "dynamicPP" if len(name) == 5 else "dynamicPiano")
    if name and set(name) == {"f"}:
        return ("dynamicFFF", "dynamicFF" if len(name) == 5 else "dynamicForte")
    return ()


def dynamic_width(name: str) -> float:
    """The advance used by every glyph making one dynamic."""
    return sum(metrics.advance(glyph) for glyph in dynamic_glyphs(name))


def _at_the_note(event: Event) -> tuple[TextMark, ...]:
    r"""The words of an event that stand at it: not those of a ``\mark``, which is the score's."""
    return tuple(mark for mark in event.texts if mark.over_bar is None)


@dataclass(frozen=True, slots=True)
class _Said:
    """Words to set at an event.

    Attributes:
        event: The event.
        mark: The words.
        staff: The number of its staff.
        centre: Where its middle is.
        across: From where to where the words go.
        high: Where what stands over the event ends.
        low: Where what stands under it does.
    """

    event: Event
    mark: TextMark
    staff: int
    centre: float
    across: tuple[float, float]
    high: float
    low: float


def _in_passes(words: Sequence[_Said]) -> Iterator[_Said]:
    """Words in the order LilyPond sets them, each as near its staff as what was set lets it.

    It goes along each side of a staff from the left, passing over those that would stand over
    the ones just set, and begins again with these.
    """
    left = sorted(words, key=lambda said: said.across[0])
    while left:
        ends: dict[tuple[int, bool], float] = {}
        passed = []
        for said in left:
            lane = said.staff, said.mark.below
            if said.across[0] < ends.get(lane, -math.inf):
                passed.append(said)
                continue
            ends[lane] = said.across[1]
            yield said
        left = passed


class _Words:
    """The lines of a mark's words at one size: how much room they take, and setting them."""

    def __init__(self, canvas: Canvas, mark: TextMark, size: float) -> None:
        self._canvas = canvas
        self._mark = mark
        self._lines = mark.text.split("\n")
        self._step = TEXT_LINE * size / TEXT_SIZE
        self.size = size
        self.width = max(self._long(line) for line in self._lines)
        self.rise = (TEXT_CAP * size) / TEXT_SIZE + self._step * (len(self._lines) - 1)
        self.drop = _tail(self._lines[-1], size)

    def _long(self, line: str) -> float:
        return self._canvas.words_width(line, self.size, self._mark.bold)

    def set(self, left: float, baseline: float, event_id: int) -> None:
        """Draw them, the last line on ``baseline``."""
        mark = self._mark
        style = text_style(mark.bold, mark.italic)
        for above, line in enumerate(reversed(self._lines)):
            spare = self.width - self._long(line)
            x = left + {"centre": spare / 2, "right": spare}.get(mark.align, 0.0)
            y = baseline - above * self._step
            self._canvas.add(
                Text(x, y, line, self.size, Anchor.LEFT, style, event_id, colour=mark.colour)
            )


def _tail(words: str, size: float) -> float:
    """How far the letters of some words hang under their line."""
    return 0.0 if _HANGING.isdisjoint(words) else TEXT_TAIL * size / TEXT_SIZE


def _frame_pad(mark: TextMark, width: float, rise: float, pad: float) -> tuple[float, float]:
    """How far a mark's frame stands off its words, across and up: a circle is as wide as high."""
    if mark.circled:
        radius = max(width, rise) / 2 + pad
        return radius - width / 2, radius - rise / 2
    return (pad, pad) if mark.boxed else (0.0, 0.0)


def _ring(middle: tuple[float, float], radius: float, event_id: int) -> Polygon:
    """A circle's outline: a round polygon, and its inside gone round the other way."""
    x, y = middle
    turns = [2 * math.pi * step / _RING_SIDES for step in range(_RING_SIDES + 1)]
    outer, inner = radius + FRAME_LINE / 2, radius - FRAME_LINE / 2
    return Polygon(
        (
            *((x + outer * math.cos(turn), y + outer * math.sin(turn)) for turn in turns),
            *((x + inner * math.cos(turn), y + inner * math.sin(turn)) for turn in reversed(turns)),
        ),
        event_id,
    )


def _in_words(event: Event) -> bool:
    """Whether an event's dynamic is set in its words, on their line."""
    return any(mark.dynamic == event.dynamic for mark in event.texts)


def _words_of(event: Event, near: bool) -> tuple[TextMark, ...]:
    r"""The words set on one line at an event, a dynamic over the staff (``^\mf``) first.

    Set as LilyPond's (``near``), such a dynamic has a line of its own.
    """
    texts = tuple(mark for mark in _at_the_note(event) if not _set_apart(mark))
    if near:
        return texts
    if event.dynamic_above and not any(mark.dynamic == event.dynamic for mark in texts):
        own = TextMark("", dynamic=event.dynamic, dynamic_first=True, shift=event.dynamic_shift)
        return (own, *texts)
    return texts


def _set_apart(mark: TextMark) -> bool:
    r"""Whether words are set line under line (``\column``) or hang taking no room."""
    return mark.hangs or "\n" in mark.text


def _dynamic_box(name: str) -> Box:
    x = 0.0
    boxes = []
    for glyph in dynamic_glyphs(name):
        boxes.append(metrics.box(glyph).moved(x, 0.0))
        x += metrics.advance(glyph)
    return Box(
        min((box.left for box in boxes), default=0.0),
        min((box.top for box in boxes), default=0.0),
        max((box.right for box in boxes), default=0.0),
        max((box.bottom for box in boxes), default=0.0),
    )


def _slant(mark: TextMark, width: float) -> float:
    r"""How much further turned words (``\rotate``) reach, over their line and under it."""
    return abs(math.sin(math.radians(mark.angle))) * width / 2


class MarkDrawer:
    """Draws the marks of one line of music.

    Marks over a note are drawn with it. Dynamics, pedal signs and words are kept until every
    note is drawn, so that they can clear all of them.

    Attributes:
        pedal_foot: The lowest pedal sign's baseline under each staff in this line.
    """

    def __init__(self, canvas: Canvas) -> None:
        self._canvas = canvas
        self.pedal_foot: dict[int, float] = {}
        self._words: list[tuple[Event, int, float, float, float]] = []
        """Words kept for later: event, staff, centre, high, low."""
        self._dynamics: list[tuple[Event, int, float, float]] = []
        """Dynamics and pedal signs kept until every note is drawn: event, staff, centre, low."""
        self._lows: dict[int, float] = {}
        """The line each event's dynamics and pedals ended on, for the words under them."""
        self._waiting: list[Waiting] = []
        """The fermatas of a file that places its lines, kept until the slurs are drawn."""
        self._stem_side: list[tuple[Placed, float, bool, float]] = []
        """What stands on a stem's side, kept until its end is known: the note, its centre,
        whether the stem is up, and the nearest a fingering may stand."""

    # At a note or a rest ----------------------------------------------------------------------

    def note(self, item: Placed, centre: float, up: bool) -> None:
        """Articulations on the head side, fingerings, fermata and trill above, a dynamic below.

        Among several voices the marks go to the voice's own side instead. A fingering stands
        ``FINGER_PAD`` off the heads' ink, the marks on their side and the staff's outer line,
        as in LilyPond; those on the stem's side may have a beam to clear too, and are drawn
        once the beams are.
        """
        event, top = item.event, self._canvas.top(item.staff)
        ys = [y_of(position, top) for position in positions(event, item.staff)]
        stemmed = has_stem(event.duration)
        if item.number and not stemmed:  # no stem in the way of its voice's side
            up = item.number % 2 == 0
        if self._canvas.manner.near:
            for above in (True, False):
                if stemmed and up == above:
                    self._stem_side.append((item, centre, up, min(ys) if up else max(ys)))
                else:
                    self._stack(item, centre, up, above, min(ys) if above else max(ys))
            self._after(event, centre, top)
            self._keep(event, item.staff.number, centre, top, top + 4.0)
            return
        reach, edge = self._head_side(item, centre, up, ys, top)
        half = metrics.box("noteheadBlack").height / 2
        over = min(min(ys) - half, top - THIN_LINE / 2, edge) - FINGER_PAD
        under = max(max(ys) + half, top + 4.0 + THIN_LINE / 2, edge) + FINGER_PAD
        marks_over = min(min(ys), top, reach) - 1.2  # where the marks always above start
        crossed = _crossed(item, up)
        if stemmed:  # those on its side may go past the stem or its beam, drawn later
            self._stem_side.append((item, centre, up, over if up else under))
        elif crossed:
            self._past(event, crossed, centre, up, over if up else under)
        fingered = None if stemmed and up else self._fingers(event, centre, over)
        high = marks_over if fingered is None else min(marks_over, fingered - FINGER_PAD)
        deep = None if stemmed and not up else self._fingers_below(event, centre, under)
        if not (stemmed and up and _waits(item, up)):  # else past the stem, later
            high = self._outside(item, centre, up, high, above=True)
        if up or not stemmed:
            deep = self._outside(item, centre, up, under if deep is None else deep, above=False)
        self._after(event, centre, top)
        low = max(max(ys) + 1.0, top + 4.0) + 3.4
        if deep is not None and deep != under:  # a dynamic under the fingerings
            low = max(low, deep + 2.65)
        self._keep(event, item.staff.number, centre, high, low)

    def _stack(
        self,
        item: Placed,
        centre: float,
        up: bool,
        above: bool,
        head: float,
        tip: float | None = None,
        held: bool = False,
    ) -> None:
        """What stands on one side of a note, as LilyPond stacks it: marks and fingerings.

        ``head`` is the middle of the outermost head there, and ``tip`` the end of the stem when
        that is the stem's side. A fingering clears the stem only where that has a mark, or is
        ``held`` by a beam or a flag.
        """
        away, furthest = (-1.0, min) if above else (1.0, max)
        top = self._canvas.top(item.staff)
        head += away * metrics.box("noteheadBlack").height / 2
        near, far = stacked(item, up, above)
        edge = head if tip is None else tip
        after = draw_stack(
            self._canvas, item, near, centre, above, edge, self._waiting, tip is not None
        )
        start = furthest(head, top - THIN_LINE / 2 if above else top + 4.0 + THIN_LINE / 2)
        if near or held:
            start = furthest(start, after)
        fingers = self._fingers if above else self._fingers_below
        fingered = fingers(item.event, centre, start + away * FINGER_PAD)
        edge = after if fingered is None else furthest(after, fingered)
        draw_stack(self._canvas, item, far, centre, above, edge, self._waiting)

    def rest(self, item: Placed, centre: float, position: float, box: Box) -> None:
        """The marks a rest can carry: a fermata above it, a dynamic below the staff."""
        event, top = item.event, self._canvas.top(item.staff)
        y = y_of(position, top)
        if self._canvas.manner.near:
            for above in (True, False):
                names = [*itertools.chain(*stacked(item, False, above))]
                edge = y + (box.top if above else box.bottom)
                draw_stack(self._canvas, item, names, centre, above, edge, self._waiting)
            self._after(event, centre, top)
            self._keep(event, item.staff.number, centre, top, top + 4.0)
            return
        high = min(y - box.height - 0.6, top - 0.8)
        for name in event.articulations:
            glyph = ARTICULATIONS.get(name)
            if glyph is None:
                continue
            width = metrics.box(glyph).width
            self._canvas.add(Glyph(centre - width / 2, high, glyph, 1.0, event.id))
            high -= 1.6
        self._after(event, centre, top)
        low = max(y, top + 4.0) + 3.4
        self._keep(event, item.staff.number, centre, min(high, top - 1.2), low)

    def spacer(self, item: Placed, centre: float) -> None:
        """The marks on a spacer rest, which draws nothing itself.

        Dynamics, pedal signs, words and a fermata, as pianists' files set them in a voice of
        their own.
        """
        event, top = item.event, self._canvas.top(item.staff)
        if self._canvas.manner.near:
            for above in (True, False):
                names = [*itertools.chain(*stacked(item, False, above))]
                draw_stack(self._canvas, item, names, centre, above, top + 2.0, self._waiting)
            self._keep(event, item.staff.number, centre, top, top + 4.0)
            return
        high = top - 1.2
        for name in event.articulations:
            glyph = ARTICULATIONS.get(name)
            if glyph is None:
                continue
            width = metrics.box(glyph).width
            self._canvas.add(Glyph(centre - width / 2, high, glyph, 1.0, event.id))
            high -= 1.6
        self._keep(event, item.staff.number, centre, high, top + 4.0 + 3.4)

    def _after(self, event: Event, centre: float, top: float) -> None:
        """The pauses that follow a note: a breath mark over the top line, a caesura through it."""
        if "breathe" in event.articulations:
            self._canvas.add(Glyph(centre + 1.4, top - 0.4, "breathMarkComma", 1.0, event.id))
        if "caesura" in event.articulations:
            self._canvas.add(Glyph(centre + 1.5, top + 0.9, "caesura", 1.0, event.id))

    def _keep(self, event: Event, staff: int, centre: float, high: float, low: float) -> None:
        """Keep an event's dynamic, pedals and words for after every note of the line."""
        above = event.dynamic_above and bool(dynamic_glyphs(event.dynamic))
        above = above and not self._canvas.manner.near  # else with those under the staff
        if (dynamic_glyphs(event.dynamic) and not above) or event.pedal:
            self._dynamics.append((event, staff, centre, low))
        if _at_the_note(event) or above:
            self._words.append((event, staff, centre, high, low))

    def _head_side(
        self, item: Placed, centre: float, up: bool, ys: list[float], top: float
    ) -> tuple[float, float]:
        """Stack the marks that go on the head side.

        Returns the height they reach, where the last of them stands, and the far edge of
        their ink: the outermost head's own edge when there is none.
        """
        event = item.event
        side = ARTICULATION_SIDES["below" if up else "above"]
        reach = max(ys) if up else min(ys)
        towards = 1.0 if up else -1.0
        edge = reach + towards * metrics.box("noteheadBlack").height / 2
        crossed = _crossed(item, up)  # those are drawn on the stem's side instead
        here = [name for name in event.articulations if name not in crossed]
        inside = all(name in INSIDE_STAFF for name in here if name in side)
        if not inside:  # accents and the like stand clear of the staff itself
            reach = max(reach, top + 4.0) if up else min(reach, top)
        last = 0.0  # the height of the previous mark on the head side
        for name in here:
            if name in side:
                glyph_box = metrics.box(side[name])
                reach += towards * max(0.9, last + 0.2)
                on_line = abs((reach - top) - round(reach - top)) < 0.2
                if inside and top < reach < top + 4.0 and on_line:
                    reach += towards * 0.5  # inside the staff, in a space, never on a line
                x = centre - glyph_box.width / 2
                self._canvas.add(Glyph(x, reach, side[name], 1.0, event.id))
                last = glyph_box.height
                edge = reach + (glyph_box.bottom if up else glyph_box.top)
            elif name == "espressivo":
                reach += towards * max(0.9, last + 0.2)
                y = reach - towards * ESPRESSIVO_HALF
                draw_espressivo(self._canvas, centre, y, event.id)
                last = 2 * ESPRESSIVO_HALF
                edge = reach
        return reach, edge

    def finger_left(self, event: Event, index: int, left: float, y: float, scale: float) -> None:
        r"""A note's fingering left of its head, level with it.

        As ``fingeringOrientations = #'(left)`` sets it. ``left`` is the ink the finger stands
        before — the accidental's when the note shows one, else the head's left edge — and
        ``y`` the head's middle.
        """
        note = event.notes[index]
        if note.finger is None or not note.finger_left:
            return
        glyph = f"fingering{note.finger}"
        ink = metrics.box(glyph)
        x = left - FINGER_LEFT_GAP - ink.right * scale
        self._canvas.add(Glyph(x, y - (ink.top + ink.bottom) / 2 * scale, glyph, scale, event.id))

    def fingers_left(
        self, entries: Sequence[tuple[Event, int, float, float]], clear: float, scale: float
    ) -> None:
        r"""A chord's fingerings set to its left, as ``fingeringOrientations = #'(left)`` does.

        ``entries`` are (event, note index, the head's left edge, the head's middle); ``clear``
        is the left edge of the ink they stand before — the moment's accidental ink where it
        shows one, else the head's own edge. The digits share one left ink edge,
        ``FINGER_LEFT_GAP`` before it, each level with its own head, as LilyPond sets them.
        """
        asked = []
        for event, index, _left, y in entries:
            note = event.notes[index]
            if note.finger is None or not note.finger_left:
                continue
            asked.append((note.finger, event.id, y, metrics.box(f"fingering{note.finger}")))
        if not asked:
            return
        x = clear - FINGER_LEFT_GAP - max(ink.width for _n, _i, _y, ink in asked) * scale
        for number, event_id, y, ink in asked:
            self._canvas.add(
                Glyph(
                    x - ink.left * scale,
                    y - (ink.top + ink.bottom) / 2 * scale,
                    f"fingering{number}",
                    scale,
                    event_id,
                )
            )

    def fingers_right(
        self, entries: Sequence[tuple[Event, int, float, float]], clear: float, scale: float
    ) -> None:
        r"""A chord's fingerings set to its right, as ``fingeringOrientations = #'(right)`` does.

        ``entries`` are (event, note index, the head's right edge, the head's middle); ``clear``
        is the right edge of the ink they stand after — the dots' where the chord has them, else
        the head's own edge. The digits share one left ink edge, ``FINGER_LEFT_GAP`` past it,
        each level with its own head, as LilyPond sets them.
        """
        asked = []
        for event, index, _right, y in entries:
            note = event.notes[index]
            if note.finger is None or not note.finger_right:
                continue
            asked.append((note.finger, event.id, y, metrics.box(f"fingering{note.finger}")))
        if not asked:
            return
        x = clear + FINGER_LEFT_GAP
        for number, event_id, y, ink in asked:
            self._canvas.add(
                Glyph(
                    x - ink.left * scale,
                    y - (ink.top + ink.bottom) / 2 * scale,
                    f"fingering{number}",
                    scale,
                    event_id,
                )
            )

    def grace_fingers(
        self, event: Event, centre: float, high: float, low: float, scale: float
    ) -> None:
        """A grace note's fingerings, small: stacked up from ``high``.

        Those set under it go down from ``low``; those set to its left are drawn with its
        heads.
        """
        for below in (False, True):
            ordered = sorted(
                event.notes, key=lambda note: note.pitch.diatonic * (-1 if below else 1)
            )
            for number in (number for note in ordered for number in note.stacked_fingers(below)):
                glyph = f"fingering{number}"
                ink = metrics.box(glyph)
                x = centre - (ink.width / 2 + ink.left) * scale
                if below:
                    y = low - ink.top * scale
                    low = y + ink.bottom * scale + 0.2
                else:
                    y = high - ink.bottom * scale
                    high = y + ink.top * scale - 0.2
                self._canvas.add(Glyph(x, y, glyph, scale, event.id))

    def _fingers(self, event: Event, centre: float, high: float) -> float | None:
        """Stack a note's fingerings above it, the lowest note's lowest, ``FINGER_PAD`` apart.

        ``high`` is where the first one's foot stands. Returns the top of their ink, or None
        when the note has none.
        """
        top = None
        for note in sorted(event.notes, key=lambda note: note.pitch.diatonic):
            for number in note.stacked_fingers(False):
                glyph = f"fingering{number}"
                ink = metrics.box(glyph)
                y = high - max(ink.bottom, 0.0)
                x = centre - ink.width / 2 - ink.left
                self._canvas.add(Glyph(x, y, glyph, 1.0, event.id))
                top = y + ink.top
                self._canvas.drawn.fingered[event.id] = top
                high = top - FINGER_PAD
        return top

    def _fingers_below(self, event: Event, centre: float, low: float) -> float | None:
        """Stack the fingerings set under a note, the highest note's highest, ``FINGER_PAD`` apart.

        ``low`` is where the first one's top stands. Returns the foot of their ink, or None
        when the note has none.
        """
        foot = None
        for note in sorted(event.notes, key=lambda note: -note.pitch.diatonic):
            for number in note.stacked_fingers(True):
                glyph = f"fingering{number}"
                ink = metrics.box(glyph)
                y = low - min(ink.top, 0.0)
                x = centre - ink.width / 2 - ink.left
                self._canvas.add(Glyph(x, y, glyph, 1.0, event.id))
                foot = y + ink.bottom
                low = foot + FINGER_PAD
        return foot

    def _outside(
        self, item: Placed, centre: float, up: bool, start: float, *, above: bool
    ) -> float:
        """Stack the fermatas, trills, bows and ornaments of one side, from ``start`` outwards.

        Returns where they end: ``start`` when there are none.
        """
        for name in item.event.articulations:
            if name not in ABOVE_ALWAYS or is_above(item, name, up) != above:
                continue
            glyph = ARTICULATIONS[name] if above else TURNED[ARTICULATIONS[name]]
            ink = metrics.box(glyph)
            y = start - (max(ink.bottom, 0.0) if above else min(ink.top, 0.0))
            x = centre - ink.width / 2 - ink.left
            self._canvas.add(Glyph(x, y, glyph, 1.0, item.event.id))
            start = y + (min(ink.top, -1.0) - 0.35 if above else max(ink.bottom, 1.0) + 0.35)
        return start

    # After every note -------------------------------------------------------------------------

    def place_fingers(self, stem_ends: Mapping[int, float]) -> None:
        """The marks and the fingerings on a stem's side, as LilyPond sets them.

        The marks go past the stem's end, then the fingerings, then the ornaments. A fingering
        with no mark before it goes past the far edge of the beam, when the note has one; else
        off the heads and the staff, across the stem if need be: a stem alone supports no
        fingering in LilyPond, and an up stem's flag hangs right of the stem, clear of the
        digit. A down stem's flag curls back over the digit, which keeps clear of its ink
        (LilyPond's digit stands higher, under the thinner hook of its own font). Drawn once
        the beams are, since a note cannot know where its beam will run.
        """
        beamed = self._canvas.analysis.beamed
        for item, centre, up, nearest in self._stem_side:
            event = item.event
            away = -1.0 if up else 1.0
            furthest = min if up else max
            end = stem_ends.get(event.id)
            flag = None if up or event.id in beamed else flag_glyph(event.duration, up)
            tip = nearest - away * FINGER_PAD if end is None else end
            if end is not None and flag is not None:  # hung from the stem's end by its anchor
                tip = end - metrics.anchor(flag, "stemDownSW")[1] + metrics.box(flag).bottom
            if self._canvas.manner.near:
                held = event.id in beamed or flag is not None
                self._stack(item, centre, up, up, nearest, None if end is None else tip, held)
                continue
            start = nearest
            if event.id in beamed or flag is not None:
                start = furthest(nearest, tip + away * FINGER_PAD)
            crossed = _crossed(item, up)
            if crossed:
                tip = self._past(event, crossed, centre, up, tip + away * MARK_PAD, item.staff)
                start = furthest(start, tip + away * (FINGER_PAD - MARK_PAD))
            edge = (self._fingers if up else self._fingers_below)(event, centre, start)
            if edge is not None:
                start = edge + away * FINGER_PAD
            if _waits(item, up):
                start = furthest(start, tip + away * MARK_PAD, nearest + away * ORNAMENT_PAD)
                self._outside(item, centre, up, start, above=up)

    def _past(
        self,
        event: Event,
        names: Sequence[str],
        centre: float,
        up: bool,
        free: float,
        staff: Staff | None = None,
    ) -> float:
        """Draw the marks of a stem's side, from ``free`` outwards; returns where they end.

        Inside the ``staff`` a dot or a dash stands in a space, and the others keep out of it. A
        dot alone past a stem stands over the stem, the others over the head.
        """
        side = ARTICULATION_SIDES["above" if up else "below"]
        away = -1.0 if up else 1.0
        for name in names:
            ink = metrics.box(side[name])
            near, far = (ink.bottom, ink.top) if up else (ink.top, ink.bottom)
            x = centre - ink.width / 2 - ink.left
            if staff is not None:
                top = self._canvas.top(staff)
                if name in INSIDE_STAFF:
                    free = in_a_space(free + away * ink.height / 2, top, away)
                    free -= away * ink.height / 2
                else:
                    free = min(free, top - STAFF_PAD) if up else max(free, top + 4.0 + STAFF_PAD)
                if name in _OVER_STEM and len(names) == 1:
                    x -= away * (metrics.box("noteheadBlack").width - _STEM) / 2
            y = free - near
            self._canvas.add(Glyph(x, y, side[name], 1.0, event.id))
            free = y + far + away * MARK_PAD
        return free

    def set_fermatas(self) -> None:
        """The fermatas as LilyPond sets them, once the slurs and the ties are drawn."""
        set_waiting(self._canvas, self._waiting)

    def set_dynamics(self, hairpins: Sequence[Hairpin]) -> None:
        """Dynamics and hairpins as LilyPond sets them, then the pedal signs under them."""
        dynamics = [
            Dynamic(event, centre, dynamic_glyphs(event.dynamic))
            for event, _staff, centre, _low in self._dynamics
            if dynamic_glyphs(event.dynamic) and not _in_words(event)
        ]
        self._lows |= draw_dynamic_lines(self._canvas, dynamics, hairpins)
        pedalled: dict[int, list[tuple[Event, float, float]]] = {}
        for event, staff, centre, low in self._dynamics:
            if event.pedal:
                pedalled.setdefault(staff, []).append((event, centre, low))
        self._place_pedals(pedalled)

    def place_dynamics(self) -> None:
        """Dynamics under each staff, once every note of the line is drawn.

        Drawn with their own note, a dynamic cannot know the ink still to come — a chord
        reaching under the staff from the next voice, or the next staff's high notes in the
        gap between grand staves. Placed last instead, each drops until its box clears
        whatever its span already holds, and the pedal signs and words under it follow.
        """
        pedalled: dict[int, list[tuple[Event, float, float]]] = {}
        for event, staff, centre, low in self._dynamics:
            inline = event.dynamic_above or _in_words(event)
            dynamic = () if inline else dynamic_glyphs(event.dynamic)  # set in words instead
            if dynamic:
                box = _dynamic_box(event.dynamic)
                pedal_low = low
                x, low = self._dynamic_place(staff, centre - 0.6, box, low)
                start = x
                right_by, down_by = event.dynamic_shift
                for glyph in dynamic:
                    self._canvas.add(Glyph(x + right_by, low + down_by, glyph, 1.0, event.id))
                    x += metrics.advance(glyph)
                self._canvas.free_line((staff, True), start, x)
            self._lows[event.id] = low
            if event.pedal:
                pedalled.setdefault(staff, []).append(
                    (event, centre, pedal_low if dynamic else low)
                )
        self._place_pedals(pedalled)

    def _place_pedals(self, pedalled: Mapping[int, list[tuple[Event, float, float]]]) -> None:
        """The pedal signs under each staff, each event's with its middle and what is over it."""
        for staff, marked in pedalled.items():
            # The pedal signs of a line stand level: under whatever reaches lowest at any.
            box = metrics.box(PEDAL_GLYPHS["down"])
            level = max(
                self._clear_of_ink(centre - 0.8, centre - 0.8 + box.width, box, low + PEDAL_DROP)
                for _event, centre, low in marked
            )
            for event, centre, _low in marked:
                self._pedal(event, staff, centre, level)

    def _dynamic_place(self, staff: int, left: float, box: Box, low: float) -> tuple[float, float]:
        """Where a dynamic starts and stands: clear of ink, and above the staff below if it can.

        Rather than pass that staff, it moves a little aside, right and then left, past what
        is in its way.
        """
        below = min((top for top in self._canvas.tops.values() if top > low - 4), default=None)
        first = (left, self._clear_of_ink(left, left + box.width + 0.6, box, low))
        if below is None or first[1] < below:
            return first
        for aside in _DYNAMIC_ASIDE:
            x = left + aside
            found = self._clear_of_ink(x, x + box.width + 0.6, box, low)
            if found < below:
                return x, found
        return first

    def _pedal(self, event: Event, staff: int, centre: float, y: float) -> None:
        """Ped. where the sustain pedal goes down, a star where it comes up, under the dynamics.

        A change, up and down again at one note, sets the star just before the Ped.
        """
        x = centre - 0.8
        for move in event.pedal:
            if move in PEDAL_WORDS:
                words = PEDAL_WORDS[move]
                width = len(words) * PEDAL_WORD_SIZE * 0.45
                self._canvas.add(
                    Text(x, y, words, PEDAL_WORD_SIZE, Anchor.LEFT, TextStyle.ITALIC, event.id)
                )
            else:
                glyph = PEDAL_GLYPHS[move]
                width = metrics.box(glyph).width
                self._canvas.add(Glyph(x, y, glyph, 1.0, event.id))
            self._canvas.free_line((staff, True), x, x + width)
            x += width + 0.3
        if event.pedal:
            self.pedal_foot[staff] = max(self.pedal_foot.get(staff, y), y)

    def _clear_of_ink(self, left: float, right: float, box: Box, low: float) -> float:
        """The nearest baseline at or under ``low`` where the box meets nothing drawn."""
        for _ in range(40):  # bounded: room between staves is limited, but never stuck
            if not self._canvas.ink_between(
                left, right, low + box.top - DYNAMIC_GAP, low + box.bottom + DYNAMIC_GAP
            ):
                return low
            low += 0.5
        return low

    def place_texts(self) -> None:
        """Words written at events: above the marks over them, or under the dynamics.

        Words that would run into words or dynamics already placed in the line go a line
        further from the staff.
        """
        near = self._canvas.manner.near
        words = [
            _Said(event, mark, staff, centre, self._across(event, mark, centre), high, low)
            for event, staff, centre, high, low in self._words
            for mark in _words_of(event, near)
        ]
        for said in _in_passes(words) if near else words:
            self._place_words(said)
        for event, staff, centre, high, low in self._words:
            sides = (high, self._lows.get(event.id, low))
            for mark in filter(_set_apart, _at_the_note(event)):
                self._place_column(event, staff, centre, sides, mark)

    def over_bars(self) -> None:
        r"""The marks written with ``\mark``, each over the bar line where it was written.

        They stand over the whole line of music, whichever part writes them, and past
        everything else there: tempo marks too. One that falls where a line starts is set at
        the first bar's notes, just after the clef and the key; one inside a bar, before its
        note; one that closes what came before (:attr:`OverBar.ends`) stays at the line's end.
        """
        canvas = self._canvas
        if not canvas.drawn.staff_numbers:
            return
        for event, mark, over in canvas.analysis.over_bars():
            if not self._in_line(over):
                continue
            x, side = self._bar_place(over)
            self._over_bar(event, mark, x, side)

    def _in_line(self, over: OverBar) -> bool:
        """Whether a mark is drawn in this line, not in the one before it or after it."""
        canvas = self._canvas
        if over.moment == canvas.end:
            return over.ends or canvas.bars[-1] is canvas.score.bars[-1]
        if over.moment == canvas.start and over.ends:
            return over.moment == canvas.score.bars[0].start
        return canvas.start <= over.moment < canvas.end

    def _bar_place(self, over: OverBar) -> tuple[float, str]:
        """Where a mark stands across the line, and which end of it."""
        canvas = self._canvas
        if over.moment == canvas.start:
            return canvas.signed, over.align or "left"
        side = over.align or "centre"
        for bar in canvas.bars:
            if bar.end == over.moment:
                last = bar is canvas.bars[-1]
                kind = at_line_end(bar.barline) if last else bar.barline
                return canvas.plan.barlines[bar.index] + barline_middle(kind), side
        later = [onset for onset in canvas.plan.centres if onset >= over.moment]
        x = canvas.plan.centres[min(later)] if later else canvas.plan.final_x
        return x - MARK_BEFORE_NOTE, side

    def _over_bar(self, event: Event, mark: TextMark, x: float, side: str) -> None:
        """Set one mark with its ``side`` at ``x``: its lines, or the sign it is, and its frame."""
        steps = MARK_STEPS + mark.size
        sign = "" if mark.text else ARTICULATIONS.get(mark.marks[0], "") if mark.marks else ""
        words = _Words(self._canvas, mark, self._canvas.manner.words * magnified(steps))
        scale = words.size / WORDS
        box = metrics.box(sign) if sign else Box(0.0, -words.rise, words.width, words.drop)
        if sign:
            box = Box(box.left * scale, box.top * scale, box.right * scale, box.bottom * scale)
        pad = _frame_pad(mark, box.width, -box.top, FRAME_PAD * magnified(steps) + FRAME_LINE / 2)
        left = x - {"left": 0.0, "centre": box.width / 2, "right": box.width}[side] - box.left
        west, east = left + box.left - pad[0], left + box.right + pad[0]
        reach = Box(west, box.top - pad[1], east, max(box.bottom, pad[1]))
        y = self._over_bar_line(mark, reach) + mark.shift[1]
        left += mark.shift[0]
        if sign:
            self._canvas.add(Glyph(left, y, sign, scale, event.id))
            return
        words.set(left, y, event.id)
        if mark.circled:
            middle = left + words.width / 2, y - words.rise / 2
            self._canvas.add(_ring(middle, words.width / 2 + pad[0], event.id))
        elif mark.boxed:
            self._frame(left, left + words.width, y, event.id, words.rise, pad[0], FRAME_LINE)

    def _over_bar_line(self, mark: TextMark, reach: Box) -> float:
        """The baseline nearest the staves where a mark meets no ink.

        ``reach`` is how far it comes from that line, its frame with it.
        """
        canvas = self._canvas
        numbers = canvas.drawn.staff_numbers
        left, right, rise, drop = reach.left, reach.right, -reach.top, reach.bottom
        if mark.below:
            meant = canvas.tops[numbers[-1]] + 4.0 + MARK_RISE + rise
            return canvas.clear_downwards(left, right, rise + OUTSIDE_GAP, drop, meant, NEAR_STEP)
        meant = canvas.tops[numbers[0]] - MARK_RISE
        return min(meant, canvas.sky.edge(left, right) - OUTSIDE_GAP) - drop

    def _word_scale(self, mark: TextMark) -> float:
        """How large a mark's words are set, against :data:`TEXT_SIZE`."""
        return magnified(mark.size) * self._canvas.manner.words / TEXT_SIZE

    def _across(self, event: Event, mark: TextMark, centre: float) -> tuple[float, float]:
        """From where to where the words of an event go: from the left of its head or its rest.

        Those of a rest of whole bars stand in the middle of it.
        """
        stack = () if mark.below else mark.glyphs
        sign = dynamic_width(mark.dynamic) + TEXT_GAP if mark.dynamic else 0.0
        wide = max(self._long(mark) + sign, 1.6 if stack else 0.0)
        half = 0.6
        if self._canvas.manner.near:
            if event.kind is EventKind.MEASURE_REST:
                half = wide / 2
            elif event.kind is not EventKind.SKIP:
                sign_of = rest_glyph if event.kind is EventKind.REST else notehead
                half = metrics.box(sign_of(event.duration)).width / 2
        return centre - half, centre - half + wide

    def _long(self, mark: TextMark) -> float:
        """How wide the words of a mark are."""
        if self._canvas.manner.near:
            return self._canvas.words_width(
                mark.text, TEXT_SIZE * self._word_scale(mark), mark.bold
            )
        return text_width(mark.text) * self._word_scale(mark)

    def _place_words(self, said: _Said) -> None:
        """Set words at an event in the first free line of their side."""
        event, mark, (left, right) = said.event, said.mark, said.across
        cap = TEXT_CAP * self._word_scale(mark)
        stack = () if mark.below else mark.glyphs
        rise = STACK_STEP * len(stack)  # the signs stand under the words, nearest the notes
        slant = _slant(mark, right - left)
        height = (cap + rise if mark.text or mark.dynamic else rise + 0.4) + slant
        tail = _dynamic_box(mark.dynamic).bottom if mark.dynamic else 0.0  # f's foot
        reach = Box(left, -height, right, max(tail, 0.1) + slant)
        if self._canvas.manner.near:
            y = self._near(said.staff, mark, reach)
        else:
            low = self._lows.get(event.id, said.low)  # the dynamics' line, where it ended
            y = self._clear(said.staff, mark, reach, low if mark.below else said.high)
        for place, name in enumerate(stack):
            small = STACK_SMALL if "ornamentTurn" in stack and name != "ornamentTurn" else 1.0
            x = said.centre - 0.5 * metrics.advance(name) * small
            lift = STACK_STEP * (len(stack) - 1 - place)
            self._canvas.add(Glyph(x, y - lift, name, small, event.id))
        y -= rise
        sign = dynamic_width(mark.dynamic) + TEXT_GAP if mark.dynamic_first else 0.0
        if mark.text:
            self._set_words(event, mark, left + sign, y)
        if mark.dynamic:
            x = left if mark.dynamic_first else left + self._long(mark) + TEXT_GAP
            for glyph in dynamic_glyphs(mark.dynamic):
                self._moves(mark)
                self._canvas.add(Glyph(x, y, glyph, 1.0, event.id))
                x += metrics.advance(glyph)
        pad, line, foot = BOX_PAD, BOX_LINE, 0.0
        if self._canvas.manner.near:
            pad, line = FRAME_PAD + FRAME_LINE / 2, FRAME_LINE
            foot = tail_of(mark.text, TEXT_SIZE * self._word_scale(mark))
            cap = foot + rise_of(mark.text, TEXT_SIZE * self._word_scale(mark))
        if mark.boxed:
            self._frame(left, right, y + foot, event.id, cap, pad, line)
        elif mark.circled:
            middle = (left + right) / 2, y + foot - cap / 2
            self._canvas.add(_ring(middle, max(right - left, cap) / 2 + pad, event.id))

    def _clear(self, staff: int, mark: TextMark, reach: Box, side: float) -> float:
        """The baseline of words in the first free line past the notes, which end at ``side``.

        ``reach`` is how far the words come from that line.
        """
        line = self._canvas.free_line((staff, mark.below), reach.left, reach.right)
        if not mark.below:
            y = side - 0.3 - line * TEXT_LINE
            if mark.boxed or mark.circled:
                y -= BOX_PAD  # the frame keeps clear of the notes, as the words do
            return self._canvas.clear_upwards(reach.left, reach.right, -reach.top, reach.bottom, y)
        scale = self._word_scale(mark)
        slant = _slant(mark, reach.width)
        cap = TEXT_CAP * scale
        y = side + line * TEXT_LINE + cap - TEXT_CAP  # larger words' tops hang where small ones' do
        letters = Box(reach.left, -cap - slant, reach.right, TEXT_TAIL * scale + slant)
        lower = self._clear_of_ink(reach.left, reach.right, letters, y)
        return lower if lower - y <= TEXT_DROP else y  # but not far from its note

    def _near(self, staff: int, mark: TextMark, reach: Box) -> float:
        """The baseline nearest the staff where words meet no ink, their own reach given."""
        top = self._canvas.tops[staff]
        shape = [reach]
        if not (mark.dynamic or mark.glyphs or mark.angle):
            size = TEXT_SIZE * self._word_scale(mark)
            letters = self._canvas.outline(mark.text, size, mark.bold)
            shape = [box.moved(reach.left, 0.0) for box in letters] or shape
        if mark.boxed or mark.circled:
            rise, foot = -min(box.top for box in shape), max(box.bottom for box in shape)
            across, up = _frame_pad(mark, reach.width, rise + foot, FRAME_PAD + FRAME_LINE)
            shape = [Box(reach.left - across, -rise - up, reach.right + across, foot + up)]
        edge = _LINE_EDGE + OUTSIDE_GAP
        if mark.below:
            meant = top + 4.0 + edge - min(box.top for box in shape)
            return self._canvas.nearest(shape, meant, up=False)
        meant = min(top - NEAR_GAP, top - edge - max(box.bottom for box in shape))
        return self._canvas.nearest(shape, meant, up=True)

    def _place_column(
        self, event: Event, staff: int, centre: float, sides: tuple[float, float], mark: TextMark
    ) -> None:
        r"""Words set line under line (``\column``), or taking no room (``\with-dimensions``).

        Over the staff the last line stands where one line of words would, the others above
        it; under the staff the first does, the others below. Words that take no room hang
        from the staff's top line, or from its bottom line when written below, the rest going
        down, and nothing moves for them: so they stand where a stopped staff was. A
        ``\translate`` moves them after.
        """
        high, low = sides
        style = text_style(mark.bold, mark.italic)
        scale = self._word_scale(mark)
        lines = mark.text.split("\n")
        step = TEXT_LINE * scale
        left = centre - 0.6
        right = left + max(text_width(line) * scale for line in lines)
        if mark.hangs:  # under the notes: from the staff's bottom line, as LilyPond hangs them
            top = self._canvas.tops.get(staff, high)
            if mark.below:
                top = self._canvas.tops[staff] + 4.0 if staff in self._canvas.tops else low
            first = top + TEXT_CAP * scale
        elif mark.below:
            line = self._canvas.free_line((staff, True), left, right)
            first = low + line * TEXT_LINE + TEXT_CAP * scale
        else:
            line = self._canvas.free_line((staff, False), left, right)
            last = high - 0.3 - line * TEXT_LINE
            height = TEXT_CAP * scale + step * (len(lines) - 1)
            first = self._canvas.clear_upwards(left, right, height, 0.1, last) - step * (
                len(lines) - 1
            )
        dx, dy = mark.shift
        widest = right - left
        for place, words in enumerate(lines):
            room = widest - text_width(words) * scale
            x = left + {"centre": room / 2, "right": room}.get(mark.align, 0.0)
            if mark.hangs:
                self._canvas.drawn.roomless.add(len(self._canvas.drawn.items))
            self._moves(mark)
            self._canvas.add(
                Text(
                    x,
                    first + step * place,
                    words,
                    TEXT_SIZE * scale,
                    Anchor.LEFT,
                    style,
                    event.id,
                    colour=mark.colour,
                    angle=mark.angle,
                )
            )
            if mark.whiteout:
                self._white_out(x + dx, first + dy + step * place, words, scale)

    def _moves(self, mark: TextMark) -> None:
        """Say how far what is drawn next is moved in the end, if it is."""
        if mark.shift != (0.0, 0.0):
            self._canvas.drawn.moved[len(self._canvas.drawn.items)] = mark.shift

    def _set_words(self, event: Event, mark: TextMark, left: float, baseline: float) -> None:
        """A mark's words on one line, from ``left`` on ``baseline``."""
        scale = self._word_scale(mark)
        style = text_style(mark.bold, mark.italic)
        right_by, down_by = mark.shift  # extra-offset, \translate
        self._moves(mark)
        self._canvas.add(
            Text(
                left,
                baseline,
                mark.text,
                TEXT_SIZE * scale,
                Anchor.LEFT,
                style,
                event.id,
                colour=mark.colour,
                angle=mark.angle,
            )
        )
        if mark.whiteout:
            self._white_out(left + right_by, baseline + down_by, mark.text, scale)

    def _white_out(self, left: float, baseline: float, words: str, scale: float) -> None:
        r"""Keep the staff lines out of words set from ``left`` on ``baseline`` (``\whiteout``)."""
        right = left + text_width(words) * scale
        self._canvas.drawn.whiteouts.append(
            Box(
                left - WHITEOUT_PAD,
                baseline - TEXT_CAP * scale - WHITEOUT_PAD,
                right + WHITEOUT_PAD,
                baseline + TEXT_TAIL * scale + WHITEOUT_PAD,
            )
        )

    def _frame(
        self,
        left: float,
        right: float,
        baseline: float,
        event_id: int,
        cap: float = TEXT_CAP,
        pad: float = BOX_PAD,
        width: float = BOX_LINE,
    ) -> None:
        """A box around words set on ``baseline`` from ``left`` to ``right``: a rehearsal mark."""
        top, bottom = baseline - cap - pad, baseline + pad
        west, east = left - pad, right + pad
        for x1, y1, x2, y2 in (
            (west, top, east, top),
            (east, top, east, bottom),
            (east, bottom, west, bottom),
            (west, bottom, west, top),
        ):
            self._canvas.add(Line(x1, y1, x2, y2, width, event_id))

    def tempos(self) -> None:
        """Tempo marks over the top staff, at the notes they start from, the word in bold.

        Where the words of a file stand as LilyPond's do, one at a time signature starts with it.
        """
        canvas = self._canvas
        if not canvas.drawn.staff_numbers:
            return
        staff = canvas.drawn.staff_numbers[0]
        top = canvas.tops[staff]
        shown = canvas.score.tempo_shown
        for mark in canvas.score.tempos if shown != "none" else ():
            x = canvas.plan.centres.get(mark.position)
            if x is None or not canvas.start <= mark.position < canvas.end:
                continue
            mark = replace(mark, per_minute=None) if shown == "words" else mark
            words = tempo_words(mark)
            if not words:
                continue
            left = x - 0.6
            if canvas.manner.near:
                left = canvas.times.get(mark.position, left)
                parts, y = self._as_lilypond_sets(mark, left, top)
            else:
                size = canvas.manner.tempo * 2 ** (mark.size / 6)
                parts = [
                    Text(left, 0.0, words, size, Anchor.LEFT, text_style(mark.bold, mark.italic))
                ]
                right = left + canvas.words_width(words, size, bold=mark.bold)
                above = canvas.sky.edge(left, right) - OUTSIDE_GAP  # over high notes too
                y = min(top - TEMPO_RISE, above) - _tail(words, size)
            canvas.drawn.tempos[mark.position] = left, top - y
            for part in parts:
                if any(mark.shift):  # once all has its place: nothing makes room for it there
                    canvas.drawn.moved[len(canvas.drawn.items)] = mark.shift
                canvas.add(part.moved(0.0, y))

    def _as_lilypond_sets(
        self, mark: TempoMark, left: float, top: float
    ) -> tuple[list[Primitive], float]:
        """A tempo mark from an x on, on a line at 0, and the y of that line: LilyPond's.

        Its lowest letter stands so far over the staff; it goes up until each clears the notes.
        """
        canvas = self._canvas
        parts, _width = as_lilypond_sets(mark, canvas.manner.tempo, canvas.words_width)
        parts = [part.moved(left, 0.0) for part in parts]
        shape = [box for part in parts for box in canvas.boxes(part)]
        lowest = top - TEMPO_RISE - max(box.bottom for box in shape)
        return parts, canvas.nearest(shape, lowest, up=True)
