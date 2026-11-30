"""Drawing one line of music, with what the cursor and the mouse need to find things in it.

Each line is drawn with the top line of its first staff at y = 0. The layout moves whole lines
into place afterwards.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import (
    GRACE_ROOM,
    LYRIC_SIZE,
    Analysis,
    Placed,
    clef_before,
    key_before,
    lyric_width,
    positions,
)
from euterpes.core.engraving.metrics import Box
from euterpes.core.engraving.notation import (
    ACCIDENTAL_GLYPHS,
    CLEF_GLYPHS,
    beam_count,
    flag_glyph,
    has_stem,
    key_glyph,
    key_positions,
    ledger_positions,
    notehead,
    rest_glyph,
    rest_position,
    second_sides,
    y_of,
)
from euterpes.core.engraving.options import LayoutOptions
from euterpes.core.engraving.planning import (
    KEY_STEP,
    PREFIX_GAP,
    PREFIX_START,
    Plan,
    time_width,
)
from euterpes.core.engraving.primitives import (
    Anchor,
    Glyph,
    Line,
    Polygon,
    Primitive,
    Text,
    TextStyle,
)
from euterpes.core.model import (
    Barline,
    Clef,
    Event,
    EventKind,
    GroupKind,
    Score,
    Staff,
    Syllable,
    TempoMark,
    TimeSignature,
)
from euterpes.core.pitch import Key

STEM_LENGTH = 3.5
SHORTEST_BEAMED_STEM = 2.6
BEAM_STEP = 0.75
"""The distance between two beams, edge to edge plus one beam."""
STEEPEST_BEAM = 1.0
"""The most a beam may rise or fall from its first note to its last, in staff spaces."""
BEAMLET = 1.1
GRACE_SCALE = 0.65
GRACE_STEM = 2.5
REST_SHIFT = 4
"""How far the rests of an upper or lower voice move away from the middle, in half spaces."""
STEM_REACH = 6
"""How far past its end note a stem reaches, in half spaces, for keeping rests off it."""
REST_GAP = 0.7
"""The least room between a rest and a note of another voice, in staff spaces, past its head."""
LYRIC_TOP = 8.2
"""How far below a staff's top line the first line of lyrics stands: under the dynamics."""
LYRIC_LINE = 2.3
"""The distance between two lines of lyrics."""
LYRIC_CLEARANCE = 3.0
"""The least room from the last line of lyrics under a staff to the next staff's top line."""
PEDAL_TO_LYRICS = 2.2
"""From the pedal signs' line down to the first line of lyrics under them, in staff spaces."""
PEDAL_ROOM = 6.2
"""How much further down lyrics stand under a staff with pedal signs, as LilyPond sets the
pedal line between the staff and its lyrics: room for signs under notes down to a ledger line
below the staff, and the gap under them."""
TEXT_SIZE = 1.6
"""The size of words written at a note (``^"dolce"``, a markup), in staff spaces."""
TEXT_LINE = 2.0
"""The distance between two lines of such words, when one would run into another."""
TEXT_CAP = 1.15
"""How far a capital letter of such words rises above their baseline, in staff spaces."""
BOX_PAD = 0.35
"""The room between a rehearsal mark's letters and its frame, in staff spaces."""
BOX_LINE = 0.16
"""The thickness of a rehearsal mark's frame, in staff spaces."""


TEMPO_SIZE = 1.8
"""The size of a tempo mark's words, in staff spaces: a little larger than other words."""

TEMPO_RISE = 2.6
"""How far above the top staff line a tempo mark sits, in staff spaces."""

TEMPO_GAP = 0.8
"""The least room between a tempo mark and the notes or marks under it, in staff spaces."""

BEAT_SIGNS = {
    Fraction(1, 2): "𝅗𝅥",
    Fraction(1, 4): "♩",
    Fraction(3, 8): "♩.",
    Fraction(1, 8): "♪",
    Fraction(3, 4): "𝅗𝅥.",
}
"""The note a metronome mark counts, as a sign of the text font."""


def tempo_words(mark: TempoMark) -> str:
    """A tempo mark as it reads: ``Allegro ♩ = 120``, the word or the number alone."""
    parts = [mark.text] if mark.text else []
    if mark.per_minute is not None:
        sign = BEAT_SIGNS.get(mark.beat, "♩")
        parts.append(f"{sign} = {mark.per_minute:g}")
    return " ".join(parts)


def text_width(text: str) -> float:
    """About how wide words are at :data:`TEXT_SIZE`, in staff spaces: wide signs count double."""
    return sum(TEXT_SIZE * (1.0 if ord(char) > 0x2E7F else 0.52) for char in text)


_THIN = metrics.default("thinBarlineThickness")
_THICK = metrics.default("thickBarlineThickness")
_HAIRPIN = metrics.default("staffLineThickness")
ARTICULATION_SIDES = {
    side: {
        name: f"{base}{side.capitalize()}"
        for name, base in (
            ("staccato", "articStaccato"),
            ("accent", "articAccent"),
            ("tenuto", "articTenuto"),
            ("marcato", "articMarcato"),
            ("staccatissimo", "articStaccatissimo"),
            ("portato", "articTenutoStaccato"),
            ("snappizzicato", "pluckedSnapPizzicato"),
        )
    }
    for side in ("above", "below")
}
"""The glyph of each articulation on the head side: below when the stem is up, above if down."""

ARTICULATIONS = {
    "fermata": "fermataAbove",
    "shortfermata": "fermataShortAbove",
    "longfermata": "fermataLongAbove",
    "verylongfermata": "fermataVeryLongAbove",
    "veryshortfermata": "fermataVeryShortAbove",
    "trill": "ornamentTrill",
    "prall": "ornamentShortTrill",
    "mordent": "ornamentMordent",
    "prallprall": "ornamentTremblement",
    "prallmordent": "ornamentPrecompTrillWithMordent",
    "turn": "ornamentTurn",
    "reverseturn": "ornamentTurnInverted",
    "slashturn": "ornamentTurnSlash",
    "haydnturn": "ornamentHaydn",
    "upbow": "stringsUpBow",
    "downbow": "stringsDownBow",
    "flageolet": "stringsHarmonic",
    "thumb": "stringsThumbPosition",
    "open": "brassMuteOpen",
    "stopped": "brassMuteClosed",
    "halfopen": "brassMuteHalfClosed",
    "segno": "segno",
    "coda": "coda",
}
"""The marks always set above the note and the staff, stacked upwards in the order written."""

ARPEGGIO_GAP = 0.45
"""How far before a chord, or its accidentals, the arpeggio's wavy line stands."""
ARPEGGIO_STEP = 0.5
ARPEGGIO_SWING = 0.22
ARPEGGIO_LINE = 0.16
"""The height of each stroke of the arpeggio's wave, half its swing, and its thickness."""
DASH, DASH_GAP = 0.8, 0.5
"""The dashes of a line after words: a dashed crescendo, an octave sign."""
OTTAVA_SIGNS = {1: "8va", 2: "15ma", -1: "8vb", -2: "15mb"}
OTTAVA_CLEAR = 2.4
"""How far an octave sign's line stays from the staff and the notes it covers."""

HAIRPIN_HALF = 0.65
"""Half the opening of a crescendo or decrescendo, in staff spaces."""

STAFF_LINE_REACH = 12.0
"""A level line longer than this is taken for a staff line by what looks for clear room."""

TRILL_RISE = 1.6
"""How far above the highest note or the staff a trill line sits, in staff spaces."""
TRILL_WAVE = 0.35
"""The length of each stroke of a trill line's wave, in staff spaces."""
TRILL_DEPTH = 0.3
"""How far each stroke of the wave climbs or falls."""

INSIDE_STAFF = frozenset({"staccato", "staccatissimo", "tenuto", "portato"})
"""Marks that sit by the head even inside the staff, in a space, as LilyPond sets them."""

ESPRESSIVO_WIDTH = 2.4
"""How wide the espressivo's two little hairpins are together, in staff spaces."""
ESPRESSIVO_HALF = 0.4
"""Half the espressivo's opening, in staff spaces."""

ABOVE_ALWAYS = frozenset(ARTICULATIONS)
PEDAL_GLYPHS = {"down": "keyboardPedalPed", "up": "keyboardPedalUp"}
"""The sustain pedal's signs: Ped. as it goes down, a star as it comes up."""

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
}
_STEM = metrics.default("stemThickness")
_BEAM = metrics.default("beamThickness")
_LEDGER = metrics.default("legerLineThickness")
_LEDGER_EXTENSION = metrics.default("legerLineExtension")
_STAFF_LINE = metrics.default("staffLineThickness")

type _BeamLine = Callable[[float], float]


@dataclass(frozen=True, slots=True)
class Head:
    """Where a note head is drawn, for ties and hit-testing.

    Attributes:
        left: The left edge of the head.
        right: The right edge of the head.
        y: The y of its centre.
        below: Whether a tie from it curves below (the stem points up) or above.
    """

    left: float
    right: float
    y: float
    below: bool


@dataclass(frozen=True, slots=True)
class _Stem:
    """A stem waiting for its beam: where it is and the heads it joins."""

    x: float
    start: float
    near: float
    beams: int


@dataclass
class Drawn:
    """One line of music, drawn."""

    items: list[Primitive] = field(default_factory=list)
    heads: dict[tuple[int, int], Head] = field(default_factory=dict)
    targets: list[tuple[Box, int, int | None]] = field(default_factory=list)
    boxes: dict[int, Box] = field(default_factory=dict)
    staff_tops: list[float] = field(default_factory=list)
    staff_numbers: list[int] = field(default_factory=list)
    stops: list[tuple[Fraction, float]] = field(default_factory=list)


class SystemDrawer:
    """Draws one line of music from its plan."""

    def __init__(self, analysis: Analysis, plan: Plan, options: LayoutOptions, first: bool) -> None:
        self._analysis = analysis
        self._score = analysis.score
        self._plan = plan
        self._first = first
        self._bars = [self._score.bars[index] for index in plan.bars]
        self._start = self._bars[0].start
        self._end = self._bars[-1].end
        self._shown = self._visible_staves(first, options.hide_empty_staves)
        self._tops = self._staff_tops(4 + options.staff_distance)
        self._drawn = Drawn(
            staff_tops=list(self._tops.values()),
            staff_numbers=[staff.number for staff in self._shown],
        )
        self._stems: dict[int, _Stem] = {}
        self._ends: dict[int, float] = {}
        self._lanes: dict[tuple[int, bool], list[tuple[float, float, int]]] = {}
        self._pending: list[tuple[Event, int, float, float, float]] = []
        """Words placed so far in this line, by staff and side: (left, right, line)."""
        self._pending_dynamics: list[tuple[Event, int, float, float]] = []
        """Dynamics and pedal signs kept until every note is drawn: event, staff, centre, low."""
        self._lows: dict[int, float] = {}
        """The line each event's dynamics and pedals ended on, for the words under them."""
        self._pedal_foot: dict[int, float] = {}
        """The lowest pedal sign's baseline under each staff in this line."""

    def _staff_tops(self, stride: float) -> dict[int, float]:
        """Where each shown staff's top line is: a stride apart, more under verses of lyrics."""
        verses: dict[int, int] = {}
        for item in self._analysis.placed:
            for syllable in item.event.lyrics:
                number = item.staff.number
                verses[number] = max(verses.get(number, 0), syllable.verse + 1)
        pedalled = {
            item.staff.number
            for item in self._analysis.placed
            if item.event.pedal and self._start <= item.event.onset < self._end
        }
        tops: dict[int, float] = {}
        y = 0.0
        for staff in self._shown:
            tops[staff.number] = y
            words = verses.get(staff.number, 0)
            under = LYRIC_TOP + (words - 1) * LYRIC_LINE + LYRIC_CLEARANCE if words else 0.0
            if words and staff.number in pedalled:
                under += PEDAL_ROOM
            y += max(stride, under)
        return tops

    def _visible_staves(self, first: bool, hide: bool) -> list[Staff]:
        r"""The staves to draw in this line: all but those empty here that ask to be hidden.

        A staff asks with ``\RemoveEmptyStaves`` (from the second line on) or
        ``\RemoveAllEmptyStaves`` (on the first line too); every staff shows if none would.
        """
        staves = list(self._score.staves)
        if not hide or len(staves) < 2:
            return staves
        sounding = {
            item.staff.number
            for item in self._analysis.placed
            if item.event.kind is EventKind.NOTE and self._start <= item.event.onset < self._end
        }
        shown = [
            staff
            for staff in staves
            if staff.number in sounding or not (staff.remove_first if first else staff.remove_empty)
        ]
        return shown or staves

    def draw(self) -> Drawn:
        """Every primitive of the line, and where its notes are."""
        self._staff_lines()
        self._groups()
        self._prefix()
        for number, bar in enumerate(self._bars):
            if number:
                self._bar_start(bar.index)
            self._barline(self._plan.barlines[bar.index], bar.barline)
        for item in self._placed():
            self._event(item)
        # What hangs over or under the notes comes after all their ink, beams included, and
        # each kind clears what was placed before it.
        self._clef_changes()
        self._beams()
        self._tuplets()
        self._place_dynamics()
        self._trill_spans()
        self._place_texts()
        self._tempos()
        self._lyrics()
        self._hairpins()
        self._ottavas()
        self._voltas()
        self._bar_number()
        self._drawn.stops = [
            (column.onset, self._plan.centres[column.onset])
            for bar in self._bars
            for column in self._analysis.columns[bar.index]
        ] + [(self._end, self._plan.final_x)]
        return self._drawn

    # Helpers --------------------------------------------------------------------------------

    def _add(self, item: Primitive) -> None:
        self._drawn.items.append(item)

    def _top(self, staff: Staff) -> float:
        return self._tops[staff.number]

    def _placed(self) -> list[Placed]:
        return [
            item
            for item in self._analysis.placed
            if self._start <= item.event.onset < self._end and item.staff.number in self._tops
        ]

    def _record(self, event: Event, box: Box, note: int | None) -> None:
        self._drawn.targets.append((box, event.id, note))
        known = self._drawn.boxes.get(event.id)
        self._drawn.boxes[event.id] = box if known is None else known.union(box)

    # Staves and signs -------------------------------------------------------------------------

    def _staff_lines(self) -> None:
        for top in self._drawn.staff_tops:
            for line in range(5):
                self._add(Line(0.0, top + line, self._plan.right, top + line, _STAFF_LINE))
        if len(self._drawn.staff_tops) > 1:
            self._add(Line(_THIN / 2, 0.0, _THIN / 2, self._drawn.staff_tops[-1] + 4, _THIN))

    def _groups(self) -> None:
        self._drawn.items.extend(group_signs(self._score, self._tops))

    def _prefix(self) -> None:
        self._drawn.items.extend(
            opening_signs(
                self._score, self._start, self._shown, self._tops, self._plan.time_at_start
            )
        )

    def _key(self, staff: Staff, key: Key, x: float, cancel: Key | None = None) -> float:
        """Draw a key signature, after naturals cancelling the old one. Returns where it ends."""
        items, end = key_signature(key, staff.clef_at(self._start), x, self._top(staff), cancel)
        self._drawn.items.extend(items)
        return end

    def _time(self, staff: Staff, x: float, position: Fraction | None = None) -> None:
        time = self._score.time_at(self._start if position is None else position)
        self._drawn.items.extend(time_signature(time, x, self._top(staff)))

    def _bar_start(self, index: int) -> None:
        """Signs a bar starts with when it does not start the line: time, key and clef changes."""
        bar = self._score.bars[index]
        x = self._plan.bar_starts[index] + 0.4
        if bar.start in {change.position for change in self._score.times}:
            for staff in self._shown:
                self._time(staff, x, bar.start)
            time = self._score.time_at(bar.start)
            x += time_width(time.numerator, time.denominator) + PREFIX_GAP
        for staff in self._shown:
            old_key = key_before(staff, bar.start)
            if staff.key_at(bar.start) != old_key:
                self._key(staff, staff.key_at(bar.start), x, cancel=old_key)
            if staff.clef_at(bar.start) != clef_before(staff, bar.start):
                _glyph, small, line = CLEF_GLYPHS[staff.clef_at(bar.start)]
                self._add(Glyph(x, y_of(line, self._top(staff)), small))

    def _lyrics(self) -> None:
        """The syllables under each staff, line by line, with hyphens and extender lines.

        Lyrics stand under the pedal signs, as in LilyPond, never among them.
        """
        for staff in self._shown:
            first = self._top(staff) + LYRIC_TOP
            if staff.number in self._pedal_foot:
                first = max(first, self._pedal_foot[staff.number] + PEDAL_TO_LYRICS)
            sung = [
                (self._plan.centres[item.event.onset], syllable)
                for item in self._placed()
                if item.staff is staff and not item.event.grace
                for syllable in item.event.lyrics
            ]
            for verse in sorted({syllable.verse for _x, syllable in sung}):
                line = [(x, s) for x, s in sung if s.verse == verse]
                y = first + verse * LYRIC_LINE
                self._lyric_line(line, y)

    def _lyric_line(self, line: list[tuple[float, Syllable]], y: float) -> None:
        for index, (x, syllable) in enumerate(line):
            self._add(Text(x, y, syllable.text, LYRIC_SIZE, Anchor.CENTRE))
            end = x + lyric_width(syllable.text) / 2
            following = (
                line[index + 1][0] - lyric_width(line[index + 1][1].text) / 2
                if (index + 1 < len(line))
                else self._plan.right
            )
            if syllable.hyphen and following - end > 0.6:
                middle = (end + following) / 2
                self._add(Line(middle - 0.35, y - 0.45, middle + 0.35, y - 0.45, 0.13))
            elif syllable.extender and following - end > 1.2:
                self._add(Line(end + 0.2, y + 0.1, following - 0.8, y + 0.1, 0.1))

    def _clef_changes(self) -> None:
        """A small clef where a staff changes clef inside a bar, before the notes it governs."""
        for bar in self._bars:
            columns = {column.onset: column for column in self._analysis.columns[bar.index]}
            for staff in self._shown:
                for change in staff.clefs:
                    column = columns.get(change.position)
                    if column is None or not bar.start < change.position < bar.end:
                        continue
                    _glyph, small, line = CLEF_GLYPHS[change.clef]
                    x = self._plan.centres[change.position] - column.lead + 0.2
                    self._add(Glyph(x, y_of(line, self._top(staff)), small))

    def _barline(self, x: float, kind: Barline) -> None:
        cursor = x
        for part in _BARLINE_PARTS[kind]:
            if part == "dots":
                for top in self._drawn.staff_tops:
                    self._add(Glyph(cursor, top + 4, "repeatDots"))
                cursor += 0.4 + 0.16
                continue
            thickness = _THIN if part == "thin" else _THICK
            for top, bottom in self._spans():
                self._add(
                    Line(cursor + thickness / 2, top, cursor + thickness / 2, bottom, thickness)
                )
            cursor += thickness + 0.4

    def _spans(self) -> list[tuple[float, float]]:
        """The stretches a bar line covers: through braced or bracketed staves, else each staff."""
        tops = self._drawn.staff_tops
        joined = set()
        for group in self._score.groups:
            members = [number for number in group.staves if number in self._tops]
            joined.update(members[:-1])
        spans: list[tuple[float, float]] = []
        start = 0
        for place, number in enumerate(self._drawn.staff_numbers):
            if number not in joined:
                spans.append((tops[start], tops[place] + 4))
                start = place + 1
        return spans

    # Events -------------------------------------------------------------------------------------

    def _event(self, item: Placed) -> None:
        event = item.event
        centre = self._plan.centres.get(event.onset)
        if centre is None:
            return
        if event.grace:
            self._grace(item, centre)
        elif event.kind is EventKind.NOTE:
            self._note(item, centre)
        elif event.kind is EventKind.REST:
            self._rest(item, centre, rest_glyph(event.duration), rest_position(event.duration))
        elif event.kind is EventKind.MEASURE_REST:
            bar = self._score.bar_at(event.onset)
            assert bar is not None
            middle = (self._plan.bar_starts[bar.index] + self._plan.barlines[bar.index]) / 2
            self._rest(item, middle, "restWhole", 2)

    def _note(self, item: Placed, centre: float) -> None:
        event = item.event
        top = self._top(item.staff)
        places = positions(event, item.staff)
        up = self._analysis.up[event.id]
        head = notehead(event.duration)
        width = metrics.box(head).width
        far = second_sides(places, up)
        left = centre - width / 2
        rights = []
        for index, (position, aside) in enumerate(zip(places, far, strict=True)):
            x = left + ((width - _STEM) if up else -(width - _STEM)) if aside else left
            y = y_of(position, top)
            self._add(Glyph(x, y, head, event_id=event.id, note=index))
            self._record(event, metrics.box(head).moved(x, y), index)
            self._drawn.heads[(event.id, index)] = Head(x, x + width, y, up)
            for ledger in ledger_positions(position):
                line_y = y_of(ledger, top)
                self._add(
                    Line(
                        x - _LEDGER_EXTENSION,
                        line_y,
                        x + width + _LEDGER_EXTENSION,
                        line_y,
                        _LEDGER,
                    )
                )
            rights.append(x + width)
        edge = left - (width - _STEM) if any(far) and not up else left
        reached = self._accidentals(event, places, edge, top)
        if "arpeggio" in event.articulations:
            self._arpeggio(event, places, reached - ARPEGGIO_GAP, top)
        self._dots(event, places, max(rights), top)
        if has_stem(event.duration):
            self._stem(event, places, left, width, up, top)
        self._marks(item, centre, up)

    def _marks(self, item: Placed, centre: float, up: bool) -> None:
        """Articulations on the head side, fermata and trill above, a dynamic below the staff."""
        event, top = item.event, self._top(item.staff)
        ys = [y_of(position, top) for position in positions(event, item.staff)]
        reach = self._head_side_marks(event, centre, up, ys, top)
        high = self._marks_above(event, centre, min(min(ys), top, reach) - 1.2)
        if "breathe" in event.articulations:
            # A breath mark follows the note, just over the top line.
            self._add(Glyph(centre + 1.4, top - 0.4, "breathMarkComma", 1.0, event.id))
        dynamic = DYNAMICS.get(event.dynamic)
        low = max(max(ys) + 1.0, top + 4.0) + 3.4
        if dynamic is not None or event.pedal:
            self._pending_dynamics.append((event, item.staff.number, centre, low))
        self._texts(event, item.staff.number, centre, high, low)

    def _head_side_marks(
        self, event: Event, centre: float, up: bool, ys: list[float], top: float
    ) -> float:
        """Stack the marks that go on the head side; returns the height they reach."""
        side = ARTICULATION_SIDES["below" if up else "above"]
        reach = max(ys) if up else min(ys)
        inside = all(name in INSIDE_STAFF for name in event.articulations if name in side)
        if not inside:  # accents and the like stand clear of the staff itself
            reach = max(reach, top + 4.0) if up else min(reach, top)
        towards = 1.0 if up else -1.0
        last = 0.0  # the height of the previous mark on the head side
        for name in event.articulations:
            if name in side:
                glyph_box = metrics.box(side[name])
                reach += towards * max(0.9, last + 0.2)
                on_line = abs((reach - top) - round(reach - top)) < 0.2
                if inside and top < reach < top + 4.0 and on_line:
                    reach += towards * 0.5  # inside the staff, in a space, never on a line
                self._add(Glyph(centre - glyph_box.width / 2, reach, side[name], 1.0, event.id))
                last = glyph_box.height
            elif name == "espressivo":
                reach += towards * max(0.9, last + 0.2)
                self._espressivo(centre, reach - towards * ESPRESSIVO_HALF, event.id)
                last = 2 * ESPRESSIVO_HALF
        return reach

    def _marks_above(self, event: Event, centre: float, high: float) -> float:
        """Stack the marks that are always above, from ``high`` up; returns where they end."""
        for name in event.articulations:
            if name in ABOVE_ALWAYS:
                glyph = ARTICULATIONS[name]
                ink = metrics.box(glyph)
                y = high - max(ink.bottom, 0.0)  # the ink's foot on the line reached so far
                self._add(Glyph(centre - ink.width / 2 - ink.left, y, glyph, 1.0, event.id))
                high = y + min(ink.top, -1.0) - 0.35
        return high

    def _espressivo(self, centre: float, y: float, event_id: int) -> None:
        """LilyPond's espressivo: a little crescendo and diminuendo, ``<>``, at the head side."""
        left, right, half = centre - ESPRESSIVO_WIDTH / 2, centre + ESPRESSIVO_WIDTH / 2, centre
        for edge in (-ESPRESSIVO_HALF, ESPRESSIVO_HALF):
            self._add(Line(left, y, half, y + edge, _HAIRPIN, event_id))
            self._add(Line(half, y + edge, right, y, _HAIRPIN, event_id))

    def _pedal(self, event: Event, staff: int, centre: float, y: float) -> None:
        """Ped. where the sustain pedal goes down, a star where it comes up, under the dynamics.

        A change, up and down again at one note, sets the star just before the Ped.
        """
        x = centre - 0.8
        for move in event.pedal:
            if move in PEDAL_WORDS:
                words = PEDAL_WORDS[move]
                width = len(words) * PEDAL_WORD_SIZE * 0.45
                self._add(
                    Text(x, y, words, PEDAL_WORD_SIZE, Anchor.LEFT, TextStyle.ITALIC, event.id)
                )
            else:
                glyph = PEDAL_GLYPHS[move]
                width = metrics.box(glyph).width
                self._add(Glyph(x, y, glyph, 1.0, event.id))
            self._free_line((staff, True), x, x + width)
            x += width + 0.3
        if event.pedal:
            self._pedal_foot[staff] = max(self._pedal_foot.get(staff, y), y)

    def _texts(self, event: Event, staff: int, centre: float, high: float, low: float) -> None:
        """Keep an event's words to place once every note and dynamic of the line is drawn."""
        if event.texts:
            self._pending.append((event, staff, centre, high, low))

    def _place_dynamics(self) -> None:
        """Dynamics under each staff, once every note of the line is drawn.

        Drawn with their own note, a dynamic cannot know the ink still to come — a chord
        reaching under the staff from the next voice, or the next staff's high notes in the
        gap between grand staves. Placed last instead, each drops until its box clears
        whatever its span already holds, and the pedal signs and words under it follow.
        """
        pedalled: dict[int, list[tuple[Event, float, float]]] = {}
        for event, staff, centre, low in self._pending_dynamics:
            dynamic = DYNAMICS.get(event.dynamic)
            if dynamic is not None:
                box = metrics.box(dynamic)
                low = self._clear_of_ink(centre - 0.6, centre + box.width, box, low)
                self._add(Glyph(centre - 0.6, low, dynamic, 1.0, event.id))
                self._free_line((staff, True), centre - 0.6, centre + 1.6)
            self._lows[event.id] = low
            if event.pedal:
                pedalled.setdefault(staff, []).append((event, centre, low))
        for staff, marked in pedalled.items():
            # The pedal signs of a line stand level: under whatever reaches lowest at any.
            box = metrics.box(PEDAL_GLYPHS["down"])
            level = max(
                self._clear_of_ink(centre - 0.8, centre - 0.8 + box.width, box, low + PEDAL_DROP)
                for _event, centre, low in marked
            )
            for event, centre, _low in marked:
                self._pedal(event, staff, centre, level)

    def _clear_of_ink(self, left: float, right: float, box: Box, low: float) -> float:
        """The nearest baseline at or under ``low`` where the box meets nothing drawn."""
        for _ in range(40):  # bounded: room between staves is limited, but never stuck
            if not self._ink_between(
                left, right, low + box.top - DYNAMIC_GAP, low + box.bottom + DYNAMIC_GAP
            ):
                return low
            low += 0.5
        return low

    def _ink_between(self, left: float, right: float, top: float, bottom: float) -> bool:
        """Whether anything drawn so far between two x reaches between two y."""
        return self._ink_hits(left, right, top, bottom) > 0

    def _ink_hits(self, left: float, right: float, top: float, bottom: float) -> int:
        """How many things drawn so far between two x reach between two y."""
        hits = 0
        for item in self._drawn.items:
            if isinstance(item, Glyph):
                box = metrics.box(item.name)
                x1, x2 = item.x + box.left * item.scale, item.x + box.right * item.scale
                y1, y2 = item.y + box.top * item.scale, item.y + box.bottom * item.scale
            elif isinstance(item, Text):
                x1, x2 = item.x, item.x + text_width(item.text) * item.size / TEXT_SIZE
                y1, y2 = item.y - item.size * 0.8, item.y + item.size * 0.35
            elif isinstance(item, Line):
                x1, x2 = min(item.x1, item.x2), max(item.x1, item.x2)
                y1, y2 = min(item.y1, item.y2), max(item.y1, item.y2)
                if item.y1 == item.y2 and x2 - x1 > STAFF_LINE_REACH:
                    continue  # a line of a staff is not something to clear
            elif isinstance(item, Polygon):
                xs, ys = zip(*item.points, strict=True)
                x1, x2, y1, y2 = min(xs), max(xs), min(ys), max(ys)
            else:
                continue
            if x2 > left and x1 < right and y2 > top and y1 < bottom:
                hits += 1
        return hits

    def _clear_upwards(
        self, left: float, right: float, rise: float, drop: float, baseline: float
    ) -> float:
        """The nearest baseline at or over ``baseline`` where words or signs meet no ink."""
        y = baseline
        for _ in range(16):  # bounded: past eight spaces it stays where it was meant
            if not self._ink_between(left, right, y - rise, y + drop):
                return y
            y -= 0.5
        return baseline

    def _place_texts(self) -> None:
        """Words written at events: above the marks over them, or under the dynamics.

        Words that would run into words or dynamics already placed in the line go a line
        further from the staff.
        """
        for event, staff, centre, high, low in self._pending:
            self._place_words(event, staff, centre, high, low)

    def _place_words(
        self, event: Event, staff: int, centre: float, high: float, low: float
    ) -> None:
        """Set one event's words in the first free line of their side."""
        low = self._lows.get(event.id, low)  # the dynamics' line, where it ended
        for mark in event.texts:
            style = (
                TextStyle.BOLD
                if mark.bold
                else TextStyle.ITALIC
                if mark.italic
                else TextStyle.REGULAR
            )
            left = centre - 0.6
            right = left + text_width(mark.text)
            line = self._free_line((staff, mark.below), left, right)
            y = low + line * TEXT_LINE if mark.below else high - 0.3 - line * TEXT_LINE
            if mark.boxed and not mark.below:
                y -= BOX_PAD  # the frame keeps clear of the notes, as the words do
            if not mark.below:
                y = self._clear_upwards(left, right, TEXT_CAP, 0.1, y)
            self._add(Text(left, y, mark.text, TEXT_SIZE, Anchor.LEFT, style, event.id))
            if mark.boxed:
                self._frame(left, right, y, event.id)

    def _frame(self, left: float, right: float, baseline: float, event_id: int) -> None:
        """A box around words set on ``baseline`` from ``left`` to ``right``: a rehearsal mark."""
        top, bottom = baseline - TEXT_CAP - BOX_PAD, baseline + BOX_PAD
        west, east = left - BOX_PAD, right + BOX_PAD
        for x1, y1, x2, y2 in (
            (west, top, east, top),
            (east, top, east, bottom),
            (east, bottom, west, bottom),
            (west, bottom, west, top),
        ):
            self._add(Line(x1, y1, x2, y2, BOX_LINE, event_id))

    def _tempos(self) -> None:
        """Tempo marks over the top staff, at the notes they start from, the word in bold."""
        if not self._drawn.staff_numbers:
            return
        staff = self._drawn.staff_numbers[0]
        top = self._tops[staff]
        shown = self._score.tempo_shown
        for mark in self._score.tempos if shown != "none" else ():
            x = self._plan.centres.get(mark.position)
            if x is None or not self._start <= mark.position < self._end:
                continue
            words = mark.text if shown == "words" else tempo_words(mark)
            if not words:
                continue
            left = x - 0.6
            right = left + text_width(words) * TEMPO_SIZE / TEXT_SIZE
            line = self._free_line((staff, False), left, right)
            above = self._ink_top(left, right, top + 4.0) - TEMPO_GAP  # over high notes too
            y = min(top - TEMPO_RISE, above) - line * TEXT_LINE
            self._add(Text(left, y, words, TEMPO_SIZE, Anchor.LEFT, TextStyle.BOLD))

    def _ink_top(self, left: float, right: float, lowest: float) -> float:
        """The highest point drawn so far between two x, above ``lowest``; ``lowest`` if none."""
        top = lowest
        for item in self._drawn.items:
            if isinstance(item, Glyph):
                box = metrics.box(item.name)
                if (
                    item.x + box.right * item.scale > left
                    and item.x + box.left * item.scale < right
                ):
                    top = min(top, item.y + box.top * item.scale)
            elif (
                isinstance(item, Text) and left < item.x + text_width(item.text) and item.x < right
            ):
                top = min(top, item.y - item.size * 0.8)
        return top

    def _free_line(self, lane: tuple[int, bool], left: float, right: float) -> int:
        """The nearest line of a staff's side where nothing placed overlaps; it is taken."""
        taken = self._lanes.setdefault(lane, [])
        line = 0
        while any(at == line and left < end and right > start for start, end, at in taken):
            line += 1
        taken.append((left, right + 0.4, line))
        return line

    def _arpeggio(self, event: Event, places: list[int], x: float, top: float) -> None:
        """The wavy line before a chord that is played from its lowest note up."""
        y = y_of(max(places), top) - 0.6
        foot = y_of(min(places), top) + 0.6
        side = 1.0
        while y < foot:
            following = min(y + ARPEGGIO_STEP, foot)
            self._add(
                Line(
                    x - side * ARPEGGIO_SWING,
                    y,
                    x + side * ARPEGGIO_SWING,
                    following,
                    ARPEGGIO_LINE,
                    event.id,
                )
            )
            y, side = following, -side

    def _accidentals(self, event: Event, places: list[int], edge: float, top: float) -> float:
        """Accidentals left of the heads, in columns so that none overlap.

        Returns:
            The left edge of what stands before the heads: the leftmost accidental, or ``edge``.
        """
        reached = edge
        shown = [
            (
                places[index],
                self._analysis.shown[(event.id, index)],
                event.notes[index].cautionary,
                index,
            )
            for index in range(len(places))
            if (event.id, index) in self._analysis.shown
        ]
        columns: list[list[int]] = []
        for position, alter, cautionary, index in sorted(shown, reverse=True):
            column = next(
                (
                    n
                    for n, used in enumerate(columns)
                    if all(abs(position - other) >= 6 for other in used)
                ),
                len(columns),
            )
            if column == len(columns):
                columns.append([])
            columns[column].append(position)
            glyph = ACCIDENTAL_GLYPHS[alter]
            right = edge - 0.18 - column * 1.15
            y = y_of(position, top)
            self._add(
                Glyph(right - metrics.box(glyph).width, y, glyph, event_id=event.id, note=index)
            )
            left = right - metrics.box(glyph).width
            if cautionary:
                self._add(Glyph(right, y, "accidentalParensRight", event_id=event.id))
                left -= metrics.box("accidentalParensLeft").width
                self._add(Glyph(left, y, "accidentalParensLeft", event_id=event.id))
            reached = min(reached, left)
        return reached

    def _dots(self, event: Event, places: list[int], right: float, top: float) -> None:
        for position in places:
            y = y_of(position + 1 if position % 2 == 0 else position, top)
            for dot in range(event.duration.dots):
                self._add(Glyph(right + 0.3 + dot * 0.5, y, "augmentationDot", event_id=event.id))

    def _stem(
        self, event: Event, places: list[int], left: float, width: float, up: bool, top: float
    ) -> None:
        """A stem, waiting for its beam if the note has one, otherwise drawn with its flag."""
        lowest, highest = y_of(min(places), top), y_of(max(places), top)
        x = left + width - _STEM / 2 if up else left + _STEM / 2
        start = lowest - 0.17 if up else highest + 0.17
        near = highest if up else lowest
        if event.id in self._analysis.beamed:
            self._stems[event.id] = _Stem(x, start, near, beam_count(event.duration))
            return
        middle = y_of(0, top)
        length = STEM_LENGTH + max(beam_count(event.duration) - 1, 0) * 0.5
        end = min(near - length, middle) if up else max(near + length, middle)
        self._add(Line(x, start, x, end, _STEM, event.id))
        self._ends[event.id] = end
        flag = flag_glyph(event.duration, up)
        if flag is not None:
            ax, ay = metrics.anchor(flag, "stemUpNW" if up else "stemDownSW")
            self._add(Glyph(x - _STEM / 2 - ax, end - ay, flag, event_id=event.id))

    def _grace(self, item: Placed, centre: float) -> None:
        """A grace note: small, before its main note; graces of one beat share a beam."""
        event = item.event
        column = next(
            c
            for c in self._analysis.columns[self._bar_index(event.onset)]
            if c.onset == event.onset
        )
        siblings = [
            other for other in item.voice.events if other.grace and other.onset == event.onset
        ]
        rank = siblings.index(event)
        start = centre - column.lead + column.clef  # after the small clef, if one is there

        def x_of(index: int) -> float:
            return start + (index + 0.5) * GRACE_ROOM

        top = self._top(item.staff)
        width = metrics.box("noteheadBlack").width * GRACE_SCALE
        self._grace_heads(item, x_of(rank), width, top)
        places = positions(event, item.staff)
        low, high = y_of(min(places), top), y_of(max(places), top)
        beamed = len(siblings) > 1 and all(
            beam_count(other.duration) and self._analysis.up[other.id] for other in siblings
        )
        up = self._analysis.up[event.id]
        x_stem = x_of(rank) + (width / 2 - _STEM / 2 if up else -width / 2 + _STEM / 2)
        if beamed:
            stem_end = min(y_of(max(positions(s, item.staff)), top) for s in siblings) - GRACE_STEM
        else:
            stem_end = high - GRACE_STEM if up else low + GRACE_STEM
        self._add(Line(x_stem, low - 0.1 if up else low + 0.1, x_stem, stem_end, _STEM, event.id))
        if beamed and rank == len(siblings) - 1:
            stems_x = [x_of(index) + width / 2 - _STEM / 2 for index in range(len(siblings))]
            self._grace_beams(siblings, stems_x, stem_end)
        elif not beamed:
            self._grace_flag(event, x_stem, stem_end, up)
        if event.grace_slash and (not beamed or rank == 0):
            left, right = x_of(rank) - width / 2 - 0.3, x_of(rank) + width / 2 + 0.5
            top_y = high + 0.4 if up else high + 0.8
            bottom_y = low - 0.4 if up else low - 0.8
            self._add(Line(left, top_y, right, bottom_y, 0.14, event.id))

    def _grace_heads(self, item: Placed, x_centre: float, width: float, top: float) -> None:
        event = item.event
        for index, position in enumerate(positions(event, item.staff)):
            y = y_of(position, top)
            x = x_centre - width / 2
            self._add(Glyph(x, y, "noteheadBlack", GRACE_SCALE, event.id, index))
            self._record(event, Box(x, y - 0.35, x + width, y + 0.35), index)
            self._drawn.heads[(event.id, index)] = Head(x, x + width, y, True)

    def _grace_flag(self, event: Event, x_stem: float, stem_end: float, up: bool) -> None:
        flag = flag_glyph(event.duration, up)
        if flag is not None:
            anchor = metrics.anchor(flag, "stemUpNW" if up else "stemDownSW")
            x = x_stem - _STEM / 2 - anchor[0]
            self._add(Glyph(x, stem_end - anchor[1], flag, GRACE_SCALE, event.id))

    def _grace_beams(self, siblings: list[Event], stems_x: list[float], y: float) -> None:
        """The beams of a group of grace notes: a segment for each, meeting between the stems."""
        thickness = _BEAM * GRACE_SCALE
        bounds = [
            stems_x[0],
            *((stems_x[i] + stems_x[i + 1]) / 2 for i in range(len(stems_x) - 1)),
            stems_x[-1],
        ]
        for level in range(min(beam_count(other.duration) for other in siblings)):
            top = y + level * BEAM_STEP * GRACE_SCALE
            for index, event in enumerate(siblings):
                left, right = bounds[index], bounds[index + 1]
                corners = (
                    (left, top),
                    (right, top),
                    (right, top + thickness),
                    (left, top + thickness),
                )
                self._add(Polygon(corners, event.id))

    def _rest(self, item: Placed, centre: float, glyph: str, position: int) -> None:
        number = item.voice.number
        shift = 0 if number == 0 else (REST_SHIFT if number % 2 else -REST_SHIFT)
        shift = self._rest_clear_of_notes(item, glyph, position, shift)
        box = metrics.box(glyph)
        x = centre - box.width / 2 - box.left
        y = y_of(position + shift, self._top(item.staff))
        self._add(Glyph(x, y, glyph, event_id=item.event.id))
        self._record(item.event, box.moved(x, y), None)
        self._dots(item.event, [position + shift + 1], x + box.right, self._top(item.staff))
        self._rest_marks(item, centre, position + shift, box)

    def _rest_clear_of_notes(self, item: Placed, glyph: str, position: int, shift: int) -> int:
        """How far a rest moves, in half spaces, to stay clear of the other voices' notes.

        The notes of other voices sounding on the same staff while the rest lasts push it
        away, a whole space at a time so it stays on a line: an upper voice's rest above
        them, a lower voice's below. A rest of the only voice sounding stays where it was.
        """
        event = item.event
        end = event.onset + event.length
        sounding = [
            other.event
            for other in self._placed()
            if other.staff.number == item.staff.number
            and other.voice is not item.voice
            and other.event.kind is EventKind.NOTE
            and not other.event.grace
            and other.event.onset < end
            and other.event.onset + other.event.length > event.onset
        ]
        if not sounding:
            return shift
        heads = [place for other in sounding for place in positions(other, item.staff)]
        if event.stem:  # \stemUp or \stemDown: the voice keeps to its side
            up = event.stem > 0
        else:
            up = shift > 0 or (shift == 0 and sum(heads) / len(heads) < 0)
        others = list(heads)
        for other in sounding:  # a stem pointing the rest's way reaches out to it too
            places = positions(other, item.staff)
            stem_up = self._analysis.up.get(other.id, True)
            if stem_up and up and other.duration.log2 >= 1:
                others.append(max(places) + STEM_REACH)
            elif not stem_up and not up and other.duration.log2 >= 1:
                others.append(min(places) - STEM_REACH)
        box = metrics.box(glyph)
        while True:
            y = y_of(position + shift, 0.0)
            if up and y + box.bottom <= y_of(max(others), 0.0) - REST_GAP:
                return shift
            if not up and y + box.top >= y_of(min(others), 0.0) + REST_GAP:
                return shift
            shift += 2 if up else -2

    def _rest_marks(self, item: Placed, centre: float, position: float, box: Box) -> None:
        """The marks a rest can carry: a fermata above it, a dynamic below the staff."""
        event, top = item.event, self._top(item.staff)
        y = y_of(position, top)
        high = min(y - box.height - 0.6, top - 0.8)
        for name in event.articulations:
            glyph = ARTICULATIONS.get(name)
            if glyph is None:
                continue
            width = metrics.box(glyph).width
            self._add(Glyph(centre - width / 2, high, glyph, 1.0, event.id))
            high -= 1.6
        dynamic = DYNAMICS.get(event.dynamic)
        low = max(y, top + 4.0) + 3.4
        if dynamic is not None or event.pedal:
            self._pending_dynamics.append((event, item.staff.number, centre, low))
        self._texts(event, item.staff.number, centre, min(high, top - 1.2), low)

    def _bar_index(self, position: Fraction) -> int:
        bar = self._score.bar_at(position)
        assert bar is not None
        return bar.index

    # Beams ------------------------------------------------------------------------------------

    def _beams(self) -> None:
        for staff, group in self._analysis.beams:
            stems = [self._stems.get(event.id) for event in group]
            if any(stem is None for stem in stems):
                continue
            self._beam(staff, group, [stem for stem in stems if stem is not None])

    def _beam(self, staff: Staff, group: list[Event], stems: list[_Stem]) -> None:
        up = self._analysis.up[group[0].id]
        sign = -1.0 if up else 1.0
        first, last = stems[0], stems[-1]
        y1 = first.near + sign * STEM_LENGTH
        rise = max(-STEEPEST_BEAM, min(STEEPEST_BEAM, last.near + sign * STEM_LENGTH - y1))
        slope = rise / (last.x - first.x) if last.x > first.x else 0.0
        shift = 0.0
        middle = y_of(0, self._top(staff))
        for stem in stems:
            reach = SHORTEST_BEAMED_STEM + (stem.beams - 1) * BEAM_STEP
            at = y1 + slope * (stem.x - first.x)
            if up:
                shift = min(shift, stem.near - reach - at, middle - at)
            else:
                shift = max(shift, stem.near + reach - at, middle - at)
        y1 += shift

        def beam_y(x: float) -> float:
            return y1 + slope * (x - first.x)

        for event, stem in zip(group, stems, strict=True):
            self._add(Line(stem.x, stem.start, stem.x, beam_y(stem.x), _STEM, event.id))
            self._ends[event.id] = beam_y(stem.x)
        for level in range(max(stem.beams for stem in stems)):
            self._beam_level(group, stems, level, beam_y, -sign)

    def _beam_level(
        self, group: list[Event], stems: list[_Stem], level: int, beam_y: _BeamLine, inward: float
    ) -> None:
        """The beams of one level: whole runs, and short beamlets for single notes."""
        offset = level * BEAM_STEP * inward
        runs: list[list[int]] = []
        for index, stem in enumerate(stems):
            if stem.beams > level:
                if runs and runs[-1][-1] == index - 1:
                    runs[-1].append(index)
                else:
                    runs.append([index])
        for run in runs:
            x1 = stems[run[0]].x - _STEM / 2
            x2 = stems[run[-1]].x + _STEM / 2
            if len(run) == 1:
                if run[0] == len(stems) - 1:
                    x1 = x2 - BEAMLET
                else:
                    x2 = x1 + BEAMLET
                self._add(self._beam_polygon(x1, x2, beam_y, offset, inward, group[run[0]].id))
                continue
            # A segment for each note, ending halfway to the next, so each can take its own
            # note's colour while the run still reads as one beam.
            bounds = [x1, *((stems[i].x + stems[i + 1].x) / 2 for i in range(run[0], run[-1])), x2]
            for segment, here in enumerate(range(run[0], run[-1] + 1)):
                self._add(
                    self._beam_polygon(
                        bounds[segment],
                        bounds[segment + 1],
                        beam_y,
                        offset,
                        inward,
                        group[here].id,
                    )
                )

    def _beam_polygon(
        self, x1: float, x2: float, beam_y: _BeamLine, offset: float, inward: float, event_id: int
    ) -> Polygon:
        a, b = beam_y(x1) + offset, beam_y(x2) + offset
        thickness = _BEAM * inward
        return Polygon(((x1, a), (x2, b), (x2, b + thickness), (x1, a + thickness)), event_id)

    # Tuplets, voltas, bar numbers ---------------------------------------------------------------

    def _tuplets(self) -> None:
        """A bracket and numeral for each tuplet level, deepest innermost."""
        groups: dict[tuple[int, int, int], list[Placed]] = defaultdict(list)
        for item in self._placed():
            for depth, tuplet in enumerate(item.event.tuplets):
                if not item.event.grace:
                    groups[(id(item.voice), depth, tuplet.id)].append(item)
        # Sorted by staff, voice, depth and tuplet, never by id(): an address would make the
        # order, and so the display list, depend on what was allocated before (roadmap J5).
        seen = {key: order for order, key in enumerate(groups)}

        def stable(entry: tuple[tuple[int, int, int], list[Placed]]) -> tuple[int, ...]:
            (_voice, depth, tuplet_id), members = entry
            first = members[0]
            return (first.staff.number, first.voice.number, seen[entry[0]], depth, tuplet_id)

        for (_voice, depth, _id), members in sorted(groups.items(), key=stable):
            self._tuplet(members, depth)

    def _tuplet(self, members: list[Placed], depth: int) -> None:
        tuplet = members[0].event.tuplets[depth]
        assert tuplet is not None
        notes = [item for item in members if item.event.kind is EventKind.NOTE]
        up = self._analysis.up[notes[0].event.id] if notes else True
        top = self._top(members[0].staff)
        ends = [self._ends.get(item.event.id) for item in members]
        known = [end for end in ends if end is not None] or [y_of(4 if up else -4, top)]
        y = min(known) - 0.6 if up else max(known) + 0.6 + 1.5
        y = min(y, top - 0.6) if up else max(y, top + 4 + 2.1)
        xs = [self._plan.centres[item.event.onset] for item in members]
        digits = str(tuplet.numerator)
        width = sum(metrics.advance(f"tuplet{digit}") for digit in digits)
        x = (min(xs) + max(xs)) / 2 - width / 2
        y -= depth * 1.6 if up else -depth * 1.6
        for digit in digits:
            self._add(Glyph(x, y, f"tuplet{digit}", event_id=members[0].event.id))
            x += metrics.advance(f"tuplet{digit}")
        if not self._single_unbroken_beam(members):
            self._tuplet_bracket(min(xs) - 0.6, max(xs) + 0.6, y - 0.75, up)

    def _single_unbroken_beam(self, members: list[Placed]) -> bool:
        """Whether one unbroken beam spans every note of the tuplet group."""
        if any(item.event.kind is not EventKind.NOTE for item in members):
            return False
        member_ids = {item.event.id for item in members}
        for _staff, beam_events in self._analysis.beams:
            beam_ids = {event.id for event in beam_events}
            if member_ids.issubset(beam_ids):
                return True
        return False

    def _tuplet_bracket(self, left: float, right: float, y: float, up: bool) -> None:
        hook = 0.6 if up else -0.6
        middle = (left + right) / 2
        for start, end in ((left, middle - 1.0), (middle + 1.0, right)):
            if end > start:
                self._add(Line(start, y, end, y, 0.12))
        self._add(Line(left, y, left, y + hook, 0.12))
        self._add(Line(right, y, right, y + hook, 0.12))

    def _hairpins(self) -> None:
        """Draw each crescendo and decrescendo of this line as two lines that spread."""
        for item in self._placed():
            event = item.event
            if not event.hairpin_start:
                continue
            end = next(
                (
                    other.event
                    for other in self._placed()
                    if other.event.onset > event.onset and other.event.hairpin_end
                ),
                None,
            )
            left = self._plan.centres.get(event.onset)
            right = self._plan.centres.get(end.onset) if end is not None else None
            if left is None or right is None or right <= left:
                continue
            y = self._top(item.staff) + 4.0 + 2.2
            spread = HAIRPIN_HALF
            gap = 0.7
            if event.dynamic in DYNAMICS:  # it starts after its dynamic
                left += metrics.box(DYNAMICS[event.dynamic]).width - 0.2
            if end is not None and end.dynamic in DYNAMICS:
                gap = 1.2
            right = max(right, left + gap + 1.0)
            y = self._clearest(left, right - gap, spread, y)
            if event.hairpin_text:
                words = "cresc." if event.hairpin_start == "cresc" else "dim."
                left -= 0.6
                self._add(
                    Text(left, y + 0.5, words, TEXT_SIZE, Anchor.LEFT, TextStyle.ITALIC, event.id)
                )
                self._dashes(left + text_width(words) + 0.4, right - gap, y, event.id)
                continue
            for offset in (-spread, spread):
                if event.hairpin_start == "cresc":  # a point at the left, open at the right
                    self._add(Line(left, y, right - gap, y + offset, _HAIRPIN, event.id))
                else:  # open at the left, a point at the right
                    self._add(Line(left, y + offset, right - gap, y, _HAIRPIN, event.id))

    def _clearest(self, left: float, right: float, half: float, middle: float) -> float:
        """The height nearest ``middle`` where a hairpin crosses the least ink.

        Positions further from the staff are tried first; there is not always a clear one
        between two staves, and then the one crossing the fewest things is taken.
        """
        heights = [middle + step * 0.5 for step in (0, 1, 2, -1, 3, 4, 5, 6, 7, 8)]
        found: list[tuple[int, float]] = []
        for y in heights:
            hits = self._ink_hits(left, right, y - half - 0.15, y + half + 0.15)
            if not hits:
                return y
            found.append((hits, y))
        return min(found, key=lambda pair: pair[0])[1]

    def _dashes(self, left: float, right: float, y: float, event_id: int) -> None:
        """A dashed horizontal line."""
        while left < right:
            self._add(Line(left, y, min(left + DASH, right), y, _HAIRPIN, event_id))
            left += DASH + DASH_GAP

    def _ottavas(self) -> None:
        """Draw each octave sign of this line: its words, then a dashed line over its notes."""
        runs: list[list[Placed]] = []
        open_runs: dict[int, list[Placed]] = {}
        for item in self._placed():
            key = id(item.voice)
            run = open_runs.get(key)
            if run is not None and run[-1].event.ottava != item.event.ottava:
                del open_runs[key]
                run = None
            if item.event.ottava:
                if run is None:
                    run = open_runs[key] = []
                    runs.append(run)
                run.append(item)
        for run in runs:
            self._ottava_sign(run)

    def _ottava_sign(self, run: list[Placed]) -> None:
        first = run[0]
        shift = first.event.ottava
        top = self._top(first.staff)
        heads = [
            y_of(position, top)
            for member in run
            for position in positions(member.event, member.staff)
        ]
        above = shift > 0
        y = min([top, *heads]) - OTTAVA_CLEAR if above else max([top + 4.0, *heads]) + OTTAVA_CLEAR
        left = self._plan.centres.get(first.event.onset, self._plan.prefix) - 0.8
        right = self._plan.centres.get(run[-1].event.onset, left) + 1.0
        words = OTTAVA_SIGNS[shift]
        self._add(
            Text(left, y + 0.4, words, TEXT_SIZE, Anchor.LEFT, TextStyle.ITALIC, first.event.id)
        )
        start = left + text_width(words) + 0.3
        end = max(right, start + DASH)
        self._dashes(start, end, y, first.event.id)
        self._add(Line(end, y, end, y + (0.8 if above else -0.8), _HAIRPIN, first.event.id))

    def _trill_spans(self) -> None:
        r"""Draw each trill line of this line of music.

        "tr" over the note of ``\startTrillSpan``, then a wavy line that runs to the note of
        ``\stopTrillSpan``, or across the line break and on from the start of the next.
        """
        placed = self._placed()
        for number, item in enumerate(placed):
            starts = "start" in item.event.trill_span
            if not starts and "stop" not in item.event.trill_span:
                continue
            run = [item]
            if starts:
                for other in placed[number + 1 :]:
                    if other.voice is not item.voice:
                        continue
                    run.append(other)
                    if "stop" in other.event.trill_span:
                        break
                if "stop" not in run[-1].event.trill_span:
                    run.append(item)  # the line goes on to the end of this line
            elif any(
                "start" in o.event.trill_span for o in placed[:number] if o.voice is item.voice
            ):
                continue  # drawn from its start, on this line
            self._trill_line(run, starts)

    def _trill_line(self, run: list[Placed], starts: bool) -> None:
        first, last = run[0], run[-1]
        top = self._top(first.staff)
        heads = [
            y_of(position, top)
            for member in run
            for position in positions(member.event, first.staff)
        ]
        y = min([top, *heads]) - TRILL_RISE
        left = self._plan.centres.get(first.event.onset, self._plan.prefix) - 0.6
        reach = self._plan.centres.get(last.event.onset, self._plan.right)
        y = self._clear_upwards(left, max(reach - 0.8, left + 1.0), 1.2, 0.2, y)
        if starts:
            self._add(Glyph(left, y, "ornamentTrill", 1.0, first.event.id))
            left += metrics.advance("ornamentTrill") + 0.2
        else:
            left = self._plan.prefix  # going on from the line before
        ends = last is not first and "stop" in last.event.trill_span
        right = self._plan.centres.get(last.event.onset, self._plan.right) if ends else None
        right = (right - 0.8) if right is not None else self._plan.right - 0.4
        x, up = left, True
        while x + TRILL_WAVE <= right:
            rise = -TRILL_DEPTH if up else TRILL_DEPTH
            self._add(Line(x, y - 0.5, x + TRILL_WAVE, y - 0.5 + rise, _HAIRPIN, first.event.id))
            x, up = x + TRILL_WAVE, not up

    def _voltas(self) -> None:
        y = -3.0
        for volta in self._score.voltas:
            if volta.end <= self._start or volta.start >= self._end:
                continue
            starts_here = volta.start >= self._start
            left = self._x_of_bar_start(volta.start) if starts_here else self._plan.prefix
            right = self._x_of_bar_end(volta.end) if volta.end <= self._end else self._plan.right
            self._add(Line(left, y, right - 0.4, y, 0.16))
            if starts_here:
                self._add(Line(left, y, left, y + 1.8, 0.16))
                self._add(Text(left + 0.4, y + 1.6, volta.label, 1.5))

    def _x_of_bar_start(self, position: Fraction) -> float:
        bar = self._score.bar_at(position)
        return self._plan.bar_starts.get(bar.index, self._plan.prefix) if bar else self._plan.prefix

    def _x_of_bar_end(self, position: Fraction) -> float:
        for bar in self._bars:
            if bar.end == position:
                return self._plan.barlines[bar.index]
        return self._plan.right

    def _bar_number(self) -> None:
        if not self._first:
            number = str(self._bars[0].number)
            self._add(Text(PREFIX_START, -1.3, number, 1.3, Anchor.LEFT, TextStyle.ITALIC))


def opening_signs(
    score: Score,
    position: Fraction,
    staves: Sequence[Staff],
    tops: Mapping[int, float],
    with_time: bool,
) -> list[Primitive]:
    """The clefs, key signatures and time signature that open a line of music at ``position``.

    ``tops`` holds the y of the top line of each staff drawn, by staff number; x starts at 0,
    as in a line of music before the layout moves it into place. The key signatures of all
    staves start at one x, as do the time signatures, whichever staves are drawn.
    """
    clef_room = max(
        metrics.advance(CLEF_GLYPHS[staff.clef_at(position)][0]) for staff in score.staves
    )
    key_x = PREFIX_START + clef_room + PREFIX_GAP
    keys = max(
        len(key_positions(staff.key_at(position), staff.clef_at(position)))
        for staff in score.staves
    )
    time_x = key_x + (keys * KEY_STEP + PREFIX_GAP if keys else 0.0)
    items: list[Primitive] = []
    for staff in staves:
        clef = staff.clef_at(position)
        glyph, _small, line = CLEF_GLYPHS[clef]
        top = tops[staff.number]
        items.append(Glyph(PREFIX_START, y_of(line, top), glyph))
        items.extend(key_signature(staff.key_at(position), clef, key_x, top)[0])
        if with_time:
            items.extend(time_signature(score.time_at(position), time_x, top))
    return items


def group_signs(score: Score, tops: Mapping[int, float]) -> list[Primitive]:
    """The braces and brackets before a line, for the staves drawn in it (``tops`` by number)."""
    items: list[Primitive] = []
    for group in score.groups:
        members = [number for number in group.staves if number in tops]
        if not members or (group.kind is GroupKind.BRACE and len(members) < 2):
            continue
        top = tops[members[0]]
        bottom = tops[members[-1]] + 4
        if group.kind is GroupKind.BRACE:
            scale = (bottom - top) / 4
            width = metrics.box("brace").width * scale
            items.append(Glyph(-0.35 - width, bottom, "brace", scale))
        else:
            items.append(Line(-0.7, top - 0.6, -0.7, bottom + 0.6, _THICK))
            items.append(Glyph(-0.95, top - 0.6, "bracketTop"))
            items.append(Glyph(-0.95, bottom + 0.6, "bracketBottom"))
    return items


def key_signature(
    key: Key, clef: Clef, x: float, top: float, cancel: Key | None = None
) -> tuple[list[Primitive], float]:
    """A key signature at ``x``, after naturals cancelling the old one, and where it ends.

    Only what the new key drops is cancelled, as LilyPond does: from G major to D major the F
    sharp stays and nothing is cancelled; from D major to F major both sharps are.
    """
    items: list[Primitive] = []
    if cancel is not None:
        for position in _cancelled(cancel, key, clef):
            items.append(Glyph(x, y_of(position, top), "accidentalNatural"))
            x += KEY_STEP
    for position in key_positions(key, clef):
        items.append(Glyph(x, y_of(position, top), key_glyph(key)))
        x += KEY_STEP
    return items, x


def _cancelled(old: Key, new: Key, clef: Clef) -> tuple[int, ...]:
    """The positions of the old key's accidentals that the new key does not keep."""
    positions = key_positions(old, clef)
    if old.fifths * new.fifths > 0:  # the same kind of accidental: the new key keeps the first
        return positions[abs(new.fifths) :]
    return positions


def time_signature(time: TimeSignature, x: float, top: float) -> list[Primitive]:
    """The two numbers of a time signature from ``x``, each centred over the other."""
    width = time_width(time.numerator, time.denominator)
    items: list[Primitive] = []
    for number, line in ((time.numerator, 2), (time.denominator, -2)):
        digits = str(number)
        used = sum(metrics.advance(f"timeSig{digit}") for digit in digits)
        cursor = x + (width - used) / 2
        for digit in digits:
            items.append(Glyph(cursor, y_of(line, top), f"timeSig{digit}"))
            cursor += metrics.advance(f"timeSig{digit}")
    return items


_BARLINE_PARTS = {
    Barline.NORMAL: ("thin",),
    Barline.DOUBLE: ("thin", "thin"),
    Barline.FINAL: ("thin", "thick"),
    Barline.REPEAT_START: ("thick", "thin", "dots"),
    Barline.REPEAT_END: ("dots", "thin", "thick"),
    Barline.REPEAT_END_START: ("dots", "thin", "thick", "thin", "dots"),
    Barline.INVISIBLE: (),
}
