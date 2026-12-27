"""The slurs of a page: which notes each joins, and, set as LilyPond sets them, what it runs over.

A slur is over its notes or under them all the way, whatever line of music it reaches. Of what
stands by its notes it goes round a dot, a dash, a wedge, an accidental, a tuplet's figure, a clef
between them, a tie and a shorter slur; the accents and the like past it are moved off it after.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator, Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.engraving.analysis import Analysis
from euterpes.core.engraving.arcs import bulge
from euterpes.core.engraving.beams import BEAM_THICKNESS
from euterpes.core.engraving.canvas import STEM_THICKNESS, Drawn, Head, ink_box
from euterpes.core.engraving.grace_beams import are_beamed
from euterpes.core.engraving.primitives import Curve, Glyph, Line, Primitive
from euterpes.core.engraving.slur_shapes import (
    PHRASE_RATIO,
    RATIO,
    End,
    Mark,
    Passed,
    Point,
    Slur,
    Stem,
    shaped,
)
from euterpes.core.model import Event, grace_slurs, slur_pairs

Ink = tuple[float, float, float, float]

THICKNESS = 0.17
"""How thick a slur is in the middle, as LilyPond draws it."""

_HEAD_HALF = 0.545
"""How far a head reaches over its middle, in staff spaces."""
_GRACE_HEAD_HALF = 0.394
"""How far the head of a grace note does, as LilyPond counts it: its small heads are a little
larger than the ones drawn here, and a slur that starts by the top of a grace note's stem
clears it or not by that hair."""
_SHORTEST_PIECE = 1.5
"""The least length of the piece of a slur on a line that it does not start on."""
_ROUND_SLUR = 0.8
"""The room between a slur and a shorter one under it."""
_TIE_INK, _SLUR_INK = 0.09, 0.05
"""How far over the middle of its ink a tie, or a slur, is held to reach."""
_BESIDE_SIGN = 0.12
"""How far before a flat or a natural a slur over it is looked at: the sign leaves room there."""
_ASIDE_SHARP = 0.33
"""How far to the side of a sharp's middle a slur is looked at."""
_SCRIPTS = (
    "articStaccato",
    "articStaccatissimo",
    "articTenuto",
    "articMarcato",
    "ornamentTurn",
    "ornamentHaydn",
    "brassMuteClosed",
)
"""The marks of a note that a slur goes round: it is they that stand next to the head."""
_PAST_IT = "articTenutoStaccato"
_FARTHER = {"articStaccatissimo": -0.18, "articMarcato": 0.08}
"""How much farther than ours LilyPond's own wedge and hat reach, in staff spaces."""
_FIGURE = "tuplet"
_KEY = "key"
_KEY_APART = 0.6
"""The most room between two sharps or flats of one key."""
_SIGN = "accidental"
_SIGN_COST = 3.0
"""What it costs to run through an accidental, which many a slur does."""

Place = tuple[int, list[Head]]
"""Where a note stands: the number of its line of music, and its heads there."""


@dataclass(frozen=True, slots=True)
class Span:
    """A slur from one event of a voice to another.

    Attributes:
        ids: The ids of the two events.
        source: Where the first stands.
        landing: Where the last does.
        under: The ids of the events between them.
        passed: Those of them that have heads: id, line and heads.
        side: The side asked for: 1 over the notes, -1 under them, 0 for that the stems leave.
        across: Whether its ends stand on two staves.
        grace: Whether it starts at a grace note.
        phrase: Whether it is a phrasing slur.
    """

    ids: tuple[int, int]
    source: Place
    landing: Place
    under: tuple[int, ...] = ()
    passed: tuple[tuple[int, int, list[Head]], ...] = ()
    side: int = 0
    across: bool = False
    grace: bool = False
    phrase: bool = False

    def below(self, analysis: Analysis) -> bool:
        """Whether it is under its notes, by the side asked for or by itself."""
        members = (self.ids[0], *(each for each, _line, _heads in self.passed), self.ids[1])
        return self.side < 0 if self.side else hangs(analysis, members, self.grace)


def hangs(analysis: Analysis, notes: Iterable[int], grace: bool) -> bool:
    """Whether a slur over some notes goes under them where no side is asked for.

    That is where every stem goes up, and always from a ``grace`` note.
    """
    return grace or all(analysis.up.get(each, True) for each in notes)


def slur_spans(analysis: Analysis, drawn: Sequence[Drawn]) -> Iterator[Span]:
    """Every slur whose two ends are drawn, those of the grace notes that need no mark last."""
    where: dict[int, Place] = {}
    for number, lines in enumerate(drawn):
        for (event_id, _note), head in lines.heads.items():
            where.setdefault(event_id, (number, []))[1].append(head)
    voices: dict[int, list[Event]] = {}
    staff_of: dict[int, int] = {}
    for item in analysis.placed:  # grace notes too: a slur may start or end on one
        voices.setdefault(item.event.slur_voice or id(item.voice), []).append(item.event)
        staff_of[item.event.id] = item.staff.number
    for events in voices.values():
        events.sort(key=lambda event: (event.onset, event.id))
        place = {event.id: index for index, event in enumerate(events)}
        # Paired before asking what is drawn: a hidden slur's end pairs with its own start.
        for first, last, phrase in slur_pairs(events):
            if first.id in where and last.id in where:
                under = events[place[first.id] + 1 : place[last.id]]
                yield Span(
                    (first.id, last.id),
                    where[first.id],
                    where[last.id],
                    tuple(each.id for each in under),
                    tuple((each.id, *where[each.id]) for each in under if each.id in where),
                    first.phrase_side if phrase else first.slur_side,
                    staff_of[first.id] != staff_of[last.id],
                    first.grace,
                    phrase,
                )
    yield from _grace_spans(analysis, where)


def _grace_spans(analysis: Analysis, where: dict[int, Place]) -> Iterator[Span]:
    """The slur of each acciaccatura and appoggiatura, which no mark in the text asks for."""
    for staff in analysis.score.staves:
        for voice in staff.voices:
            ids = [event.id for event in voice.events]
            sides = {event.id: event.slur_side for event in voice.events if event.grace}
            for pair in grace_slurs(voice.events):
                if all(end in where for end in pair):
                    first, last = where[pair[0]], where[pair[1]]
                    under = tuple(ids[ids.index(pair[0]) + 1 : ids.index(pair[1])])
                    yield Span(pair, first, last, under, side=sides[pair[0]], grace=True)


def set_slurs(analysis: Analysis, drawn: Sequence[Drawn], spans: Iterable[Span]) -> dict[int, Span]:
    """Draw slurs as LilyPond sets them, on the lines their notes stand on; by the curves' ids.

    The shorter come first, and the phrasing slurs last: the longer go round them.
    """
    notes = _Notes(analysis)
    inks: dict[int, _Inks] = {}
    made: dict[int, Span] = {}
    for span in sorted(spans, key=lambda each: (each.phrase, len(each.under))):
        (first, _), (last, _) = span.source, span.landing
        for number in range(first, last + 1):  # a piece on every line it passes over
            ink = inks.setdefault(number, _Inks(drawn[number], notes))
            arc = _Piece(ink, span, number).drawn()
            drawn[number].items.append(arc)
            ink.arcs.append((span, arc))
            made[id(arc)] = span
    return made


class _Notes:
    """What a slur asks about the notes of a score, wherever they are drawn."""

    def __init__(self, analysis: Analysis) -> None:
        self.analysis = analysis
        self.up = analysis.up
        self.staff: dict[int, int] = {}
        self.grace: set[int] = set()
        graces: dict[tuple[int, Fraction], list[Event]] = {}
        for item in analysis.placed:
            event = item.event
            self.staff[event.id] = item.staff.number
            if event.grace:
                self.grace.add(event.id)
                if event.notes:
                    graces.setdefault((id(item.voice), event.onset), []).append(event)
        groups = [group for _staff, group in analysis.beams]
        groups += [each for each in graces.values() if are_beamed(each, self.up, near=True)]
        self.beams: dict[int, tuple[int, int]] = {}
        """The first and the last note of the beam that each is under."""
        for group in groups:
            shown = [event.id for event in group if not event.hidden]
            if len(shown) > 1:
                self.beams |= dict.fromkeys(shown, (shown[0], shown[-1]))


class _Inks:
    """What is drawn by each note of a line of music, for the slurs that run by it."""

    def __init__(self, line: Drawn, notes: _Notes) -> None:
        self.line = line
        self.notes = notes
        self.arcs: list[tuple[Span, Curve]] = []
        self.heads: dict[int, list[Head]] = {}
        for (event_id, _note), head in line.heads.items():
            self.heads.setdefault(event_id, []).append(head)
        self.stems: dict[int, Line] = {}
        self.flags: dict[int, Ink] = {}
        self.rests: dict[int, Ink] = {}
        self.ties: dict[int, list[Curve]] = {}
        self.marks: dict[int, list[tuple[str, Ink]]] = {}
        self.signs: list[tuple[str, Ink]] = []
        """The clefs and the keys, which are no note's."""
        for item in line.items:
            self._sort(item)
        self.middles = {
            number: top + 2.0
            for number, top in zip(line.staff_numbers, line.staff_tops, strict=False)
        }

    def _sort(self, item: Primitive) -> None:
        if isinstance(item, Glyph):
            self._sort_glyph(item)
        elif isinstance(item, Line) and item.event_id is not None:
            if item.x1 == item.x2 and item.width == STEM_THICKNESS:
                self.stems.setdefault(item.event_id, item)
        elif isinstance(item, Curve) and item.event_id is not None:
            self.ties.setdefault(item.event_id, []).append(item)

    def _sort_glyph(self, glyph: Glyph) -> None:
        name, event = glyph.name, glyph.event_id
        ink = ink_box(glyph)
        if ink is None:
            return
        if event is None:
            if "Clef" in name:
                self.signs.append((name, ink))
            elif name.startswith(_SIGN):
                self._sort_key(ink)
        elif name.startswith("flag"):
            self.flags[event] = ink
        elif name.startswith("rest"):
            self.rests[event] = ink
        elif name.startswith((*_SCRIPTS, _SIGN, _FIGURE)) and not name.startswith(_PAST_IT):
            marks = self.marks.setdefault(event, [])
            if name.startswith(_FIGURE) and marks and marks[-1][0].startswith(_FIGURE):
                before = marks.pop()[1]  # a figure of two digits is one mark
                ink = min(before[0], ink[0]), max(before[1], ink[1]), before[2], before[3]
            marks.append((name, ink))

    def _sort_key(self, ink: Ink) -> None:
        """A sharp or a flat of a key, which counts as one sign with those before it."""
        if self.signs and self.signs[-1][0] == _KEY:
            before = self.signs[-1][1]
            if abs(ink[0] - before[1]) < _KEY_APART and abs(ink[2] - before[2]) < 4.0:
                self.signs.pop()
                ink = before[0], ink[1], min(before[2], ink[2]), max(before[3], ink[3])
        self.signs.append((_KEY, ink))


class _Piece:
    """A slur on one line of music, seen with its notes under it."""

    def __init__(self, ink: _Inks, span: Span, number: int) -> None:
        self._ink = ink
        self._span = span
        self._below = span.below(ink.notes.analysis)
        first = ink.notes.staff[span.ids[0]]
        self._middle = ink.middles.get(first, 0.0)
        self._staff = first
        self._starts = number == span.source[0]
        self._stops = number == span.landing[0]
        self._members = [each for each in span.under if each in ink.heads or each in ink.rests]

    def drawn(self) -> Curve:
        """The slur here."""
        start, control1, control2, stop = (
            (x, self._middle + (height if self._below else -height))
            for x, height in shaped(self._slur())
        )
        return Curve(start, control1, control2, stop, THICKNESS, self._span.ids[0])

    def _slur(self) -> Slur:
        passed = [each for each in map(self._passed, self._members) if each is not None]
        first, last = self._span.ids
        left = self._end(first, starts=True) if self._starts else None
        right = self._end(last, starts=False) if self._stops else None
        before, after = self._ink.line.slurs
        if left is None:
            before = min(before, right.middle - _SHORTEST_PIECE) if right else before
            left = End(before, self._open(passed[:1], right), free=True)
        if right is None:
            right = End(after, self._open(passed[-1:], left), free=True)
        ids = (first, *self._members, last)
        return Slur(
            left,
            right,
            passed,
            [*self._marks(ids, left.middle, right.middle), *self._arcs(ids)],
            PHRASE_RATIO if self._span.phrase else RATIO,
            any(self._ink.notes.staff[each] != self._staff for each in ids),
        )

    @staticmethod
    def _open(nearest: Sequence[Passed], other: End | None) -> float:
        """How high what a slur starts over stands, where it goes on from the line before.

        That is the note nearest there, or the one at its other end if there is no other.
        """
        if nearest:
            return nearest[0].top[1]
        return other.base - 0.5 if other is not None else 2.0

    def _up(self, y: float) -> float:
        """A height on the page as one over the middle of the slur's staff, towards the slur."""
        return y - self._middle if self._below else self._middle - y

    def _far(self, ink: Ink) -> float:
        """The height of the edge of some ink that is nearest the slur."""
        return self._up(ink[3] if self._below else ink[2])

    def _outermost(self, event: int) -> tuple[Head, float]:
        """The head of a note that is nearest the slur, and the height of its far edge."""
        head = max(self._ink.heads[event], key=lambda each: self._up(each.y))
        half = _GRACE_HEAD_HALF if event in self._ink.notes.grace else _HEAD_HALF
        return head, self._up(head.y) + half

    def _sided(self, event: int) -> bool:
        """Whether a note's stem points to the slur's side."""
        return self._ink.notes.up.get(event, True) != self._below

    def _stem(self, event: int) -> Stem | None:
        """The stem of a note, if it is drawn on the slur's side; under a beam, to its far edge."""
        line = self._ink.stems.get(event) if self._sided(event) else None
        if line is None:
            return None
        end = max(self._up(line.y1), self._up(line.y2))
        if event in self._ink.notes.beams:
            end += BEAM_THICKNESS / 2
        half = STEM_THICKNESS / 2
        flag = self._ink.flags.get(event)
        right = max(line.x1 + half, flag[1]) if flag else line.x1 + half
        return Stem(line.x1, line.x1 - half, right, end)

    def _end(self, event: int, starts: bool) -> End:
        """An end of the slur at a note."""
        notes = self._ink.notes
        head, edge = self._outermost(event)
        own = self._ink.middles.get(notes.staff[event], self._middle)
        beam = notes.beams.get(event, ())
        runs_on = bool(beam) and event != beam[-1 if starts else 0]
        within = runs_on and self._is_within(beam)
        return End(
            (head.left + head.right) / 2,
            edge,
            head.right - head.left,
            self._up(head.y),
            self._up(own),
            self._stem(event),
            self._sided(event),
            bool(beam),
            runs_on and not within,
            within,
        )

    def _is_within(self, beam: tuple[int, ...]) -> bool:
        """Whether the slur is wholly under a beam: from or to a grace note between its stems."""
        heads, notes = self._ink.heads, self._ink.notes
        ends = [heads[each][0].left for each in beam if each in heads]
        first, last = min(ends, default=0.0), max(ends, default=0.0)
        return any(
            first < heads[each][0].left < last
            for each in self._span.ids
            if each in heads and each in notes.grace and notes.beams.get(each) != beam
        )

    def _passed(self, event: int) -> Passed | None:
        """A note or a rest under the slur."""
        if event not in self._ink.heads:
            ink = self._ink.rests[event]
            return Passed((ink[0] + ink[1]) / 2, self._far(ink))
        head, edge = self._outermost(event)
        stem = self._stem(event)
        past_beam = BEAM_THICKNESS / 2 if event in self._ink.notes.beams else 0.0
        end = None if stem is None else (stem.x, stem.end + past_beam)
        return Passed((head.left + head.right) / 2, edge, end)

    def _marks(self, ids: Iterable[int], left: float, right: float) -> Iterator[Mark]:
        """The signs by the notes that the slur goes round."""
        for event in ids:
            for name, ink in self._ink.marks.get(event, ()):
                yield self._mark(name, ink, _SIGN_COST if name.startswith(_SIGN) else 50.0)
        for name, ink in self._ink.signs:
            inside = left < ink[0] and ink[1] < right
            if inside and abs((ink[2] + ink[3]) / 2 - self._middle) < 4.0:
                yield self._mark(name, ink, 50.0)

    def _mark(self, name: str, ink: Ink, weight: float) -> Mark:
        reach = _FARTHER.get(name.removesuffix("Above").removesuffix("Below"), 0.0)
        middle, height = (ink[0] + ink[1]) / 2, self._far(ink) + reach
        x = middle
        if name == "accidentalSharp":
            x += -_ASIDE_SHARP if self._below else _ASIDE_SHARP
        elif name in ("accidentalFlat", "accidentalDoubleFlat") and not self._below:
            x = ink[0] - _BESIDE_SIGN
        elif name == "accidentalNatural":
            x = ink[1] + _BESIDE_SIGN if self._below else ink[0] - _BESIDE_SIGN
        held = name.startswith(_SCRIPTS)
        return Mark(x, height, (middle, height), (ink[0], ink[1]), weight, held)

    def _arcs(self, ids: Collection[int]) -> Iterator[Mark]:
        """The ties under the slur, and the shorter slurs."""
        for event in ids:
            for tie in self._ink.ties.get(event, ()):
                if (bulge(tie) > 0) == self._below:
                    yield self._arc(tie, _TIE_INK, 0.0)
        for span, arc in self._ink.arcs:
            if (span.ids[0] in ids or span.ids[1] in ids) and (bulge(arc) > 0) == self._below:
                yield self._arc(arc, _SLUR_INK, _ROUND_SLUR)

    def _arc(self, arc: Curve, ink: float, room: float) -> Mark:
        """A curve under the slur, by its middle."""
        points: tuple[Point, ...] = (arc.start, arc.control1, arc.control2, arc.end)
        x, y = (
            (points[0][at] + 3 * points[1][at] + 3 * points[2][at] + points[3][at]) / 8
            for at in (0, 1)
        )
        height = self._up(y)
        nowhere = float("-inf")
        return Mark(x, height + ink, (x, height + room), (nowhere, nowhere))
