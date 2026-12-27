r"""Writing a score model as MusicXML (partwise, version 4.0).

The reverse of :mod:`euterpes.core.importers.musicxml`: what the importer reads, the exporter
writes, so a score that goes out and comes back keeps its notes, ties, staves, voices, tuplets,
grace notes, keys, clefs, metres, tempo, dynamics, hairpins, articulations, slurs, lyrics, words
at notes, the sustain pedal, bar lines, the names of the staves and the title, subtitle,
composer, poet and arranger. Voltas are written for other programs; the importer does not read
them. Words set under the music (``\markup`` paragraphs) have no place in MusicXML.

Each staff is a part, except that staves joined by a brace share one part, as a piano does.
``divisions`` is chosen so every position and length is a whole number of ticks. A bar is
a measure; a note that runs past its bar line makes its measure longer rather than being cut,
so the notes come back exactly as they went.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import takewhile
from math import lcm
from xml.etree.ElementTree import Element, SubElement, indent, tostring

from euterpes.core.duration import Duration
from euterpes.core.general_midi import NAMES
from euterpes.core.jumps import is_jump
from euterpes.core.model import (
    Bar,
    Barline,
    Clef,
    Event,
    EventKind,
    GroupKind,
    Note,
    Score,
    Staff,
    TempoMark,
    TextMark,
    TimeSignature,
    grace_slurs,
)
from euterpes.core.musicxml_names import (
    ARTICULATIONS,
    CREATORS,
    NOTE_TYPES,
    ORNAMENTS,
    SIDELESS,
    TECHNICAL,
    stand_on_side,
    tell_arpeggio,
)
from euterpes.core.pitch import Key, Pitch, instrument_pitch
from euterpes.core.repeats import volta_numbers

_PROLOG = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" '
    '"http://www.musicxml.org/dtds/partwise.dtd">\n'
)
_CLEFS = {
    Clef.TREBLE: ("G", 2, None),
    Clef.BASS: ("F", 4, None),
    Clef.ALTO: ("C", 3, None),
    Clef.TENOR: ("C", 4, None),
    Clef.TREBLE_8VB: ("G", 2, "-1"),
    Clef.SOPRANO: ("C", 1, None),
    Clef.MEZZOSOPRANO: ("C", 2, None),
    Clef.BARITONE: ("C", 5, None),
}
_NAMED = frozenset({*ARTICULATIONS, *ORNAMENTS, *TECHNICAL, "fermata", "arpeggio", "glissando"})
"""The marks MusicXML has an element for."""
_DYNAMICS = frozenset(
    {"pppp", "ppp", "pp", "p", "mp", "mf", "f", "ff", "fff", "ffff"}
    | {"sf", "sfp", "sfpp", "fp", "rf", "rfz", "sfz", "sffz", "fz", "n"}
)
_BAR_STYLES = {
    Barline.DOUBLE: "light-light",
    Barline.FINAL: "light-heavy",
    Barline.INVISIBLE: "none",
    Barline.REPEAT_END: "light-heavy",
    Barline.REPEAT_END_START: "light-heavy",
    Barline.REPEAT_END_START_THICK: "heavy-heavy",
}
_BACKWARD = (Barline.REPEAT_END, Barline.REPEAT_END_START, Barline.REPEAT_END_START_THICK)
_FORWARD = (Barline.REPEAT_START, Barline.REPEAT_END_START, Barline.REPEAT_END_START_THICK)
_MOST_SLURS = 16  # the numbers MusicXML allows
_GRACE_SLUR = "grace-slur"
"""What names the slur of an acciaccatura or appoggiatura, which no text writes out."""
_PHRASE = "phrase"
"""What a phrasing slur is until it is written: MusicXML has one kind of slur."""
_SLUR_ELEMENTS = (_GRACE_SLUR, "slur", _PHRASE)
"""What each kind of slur is called, each paired apart: a grace's, a slur, a phrasing slur."""
type _Span = tuple[str, str, int]
"""An end of a line between notes: what it is (slur, glissando), start or stop, and number."""


SPACER_VOICES = 100
"""Marks on spacer rests are written in voice 100 + their staff, which no note uses, so that
they are read back onto spacers rather than onto a note of another voice."""


def write_musicxml(score: Score) -> str:
    """The score as the text of a MusicXML file.

    Raises:
        ValueError: If a length cannot be written exactly, which a valid score never has.
    """
    score = _bar_by_bar_rests(score)
    measures = _measures(score)
    divisions = _divisions(score, measures)
    root = Element("score-partwise", version="4.0")
    _header(root, score)
    parts = _parts(score)
    listing = SubElement(root, "part-list")
    for number, staves in enumerate(parts, 1):
        entry = SubElement(listing, "score-part", id=f"P{number}")
        first = staves[0]
        name = _text(entry, "part-name", first.instrument or first.name or f"Part {number}")
        if not first.instrument:
            name.set("print-object", "no")  # a name for the staff, not printed beside it
        if first.program is not None:  # the sound it plays, 1 to 128 as MusicXML counts
            identifier = f"P{number}-I1"
            sound = SubElement(entry, "score-instrument", id=identifier)
            _text(sound, "instrument-name", NAMES[first.program])
            _text(
                SubElement(entry, "midi-instrument", id=identifier),
                "midi-program",
                first.program + 1,
            )
    for number, staves in enumerate(parts, 1):
        writer = _Part(score, staves, measures, divisions, number == 1)
        root.append(writer.element(f"P{number}"))
    indent(root, space="  ")
    return _PROLOG + tostring(root, encoding="unicode") + "\n"


def _text(parent: Element, tag: str, text: object = None, **attributes: str) -> Element:
    child = SubElement(parent, tag, attributes)
    if text is not None:
        child.text = str(text)
    return child


def _header(root: Element, score: Score) -> None:
    if score.title:
        _text(SubElement(root, "work"), "work-title", score.title)
    _identification(root, score)
    subtitle = score.header_field("subtitle")
    if subtitle:
        credit = SubElement(root, "credit", page="1")
        _text(credit, "credit-type", "subtitle")
        _text(credit, "credit-words", subtitle)


def _identification(root: Element, score: Score) -> None:
    """Who made the piece, its rights, and every other header field."""
    creators = [(kind, score.header_field(field)) for field, kind in CREATORS.items()]
    others = [
        (name, value)
        for name, value in score.header
        if value and name not in CREATORS and name not in ("title", "subtitle")
    ]
    if not (any(value for _kind, value in creators) or others):
        return
    identification = SubElement(root, "identification")
    for kind, value in creators:
        if value:
            _text(identification, "creator", value, type=kind)
    for name, value in others:
        if name == "copyright":
            _text(identification, "rights", value)
    fields = [(name, value) for name, value in others if name != "copyright"]
    if fields:
        miscellaneous = SubElement(identification, "miscellaneous")
        for name, value in fields:  # every other header field, by its LilyPond name
            _text(miscellaneous, "miscellaneous-field", value, name=name)


def _parts(score: Score) -> list[list[Staff]]:
    """The staves of each part: braced staves together, every other staff alone."""
    by_number = {staff.number: staff for staff in score.staves}
    together = {
        number: group.staves
        for group in score.groups
        if group.kind is GroupKind.BRACE and len(group.staves) > 1
        for number in group.staves
        if all(member in by_number for member in group.staves)
    }
    parts: list[list[Staff]] = []
    seen: set[int] = set()
    for staff in score.staves:
        if staff.number in seen:
            continue
        members = together.get(staff.number, (staff.number,))
        seen.update(members)
        parts.append([by_number[number] for number in members])
    return parts


@dataclass(frozen=True, slots=True)
class _Measure:
    """One measure: the bar it writes and what to draw at its two ends."""

    start: Fraction
    end: Fraction
    number: int
    implicit: bool = False  # it has no number of its own: a pickup, the rest of a bar cut in two
    left_repeat: bool = False
    right: Barline = Barline.NORMAL
    closes: bool = False
    """Whether a repeat ends here, and :attr:`opens` whether one begins."""
    opens: bool = False
    times: int = 0
    """How often the repeat that ends here is played, when more than twice."""
    ending_start: str = ""
    ending_stop: str = ""
    passed: tuple[Fraction, ...] = ()
    """The bar lines inside it, which a note is held over."""


def _bar_by_bar_rests(score: Score) -> Score:
    """The score with each multi-bar rest (``R1*8``) or skip (``s1*8``) cut at its bar lines.

    A long event stretches the measure it starts in, which would turn eight bars of rest into
    one measure eight bars long and shift every bar line after it. Only an event that starts
    and stops on bar lines is cut; the marks it carries stay with its first bar.
    """
    spread = False
    next_id = max((event.id for event in score.events()), default=0) + 1
    staves = []
    for staff in score.staves:
        voices = []
        for voice in staff.voices:
            events: list[Event] = []
            for event in voice.events:
                bars = [
                    bar
                    for bar in score.bars
                    if event.kind in (EventKind.MEASURE_REST, EventKind.SKIP)
                    and event.onset <= bar.start
                    and bar.end <= event.end
                ]
                if len(bars) < 2 or bars[0].start != event.onset or bars[-1].end != event.end:
                    events.append(event)
                    continue
                spread = True
                events.append(replace(event, length=bars[0].end - bars[0].start))
                for bar in bars[1:]:
                    events.append(
                        Event(next_id, event.kind, bar.start, bar.end - bar.start, event.duration)
                    )
                    next_id += 1
            voices.append(replace(voice, events=tuple(events)))
        staves.append(replace(staff, voices=tuple(voices)))
    return replace(score, staves=tuple(staves)) if spread else score


def _measures(score: Score) -> list[_Measure]:
    """Cut the score into measures at its bars. A long event stretches the measure it starts in.

    So does one that starts in the stretch: every voice ends its measure at the same moment.
    """
    events = sorted(score.events(), key=lambda event: event.onset)
    unshown = dict(score.inner_signs)  # some stand at a bar line drawn as something else
    passes = dict(score.repeat_passes)
    measures: list[_Measure] = []
    cursor = Fraction(0)
    taken = 0
    for number, bar in enumerate(score.bars):
        if bar.end <= cursor:
            continue
        end = bar.end
        while taken < len(events) and events[taken].onset < end:
            if events[taken].onset >= cursor:
                end = max(end, events[taken].end)
            taken += 1
        right = bar.barline if bar.end == end else Barline.NORMAL
        signs = (right, unshown.get(end, Barline.NORMAL))
        measures.append(
            _Measure(
                cursor,
                end,
                bar.number,
                implicit=not bar.number or bar.goes_on or cursor > bar.start,
                left_repeat=bool(measures) and measures[-1].opens,
                right=right,
                closes=any(sign in _BACKWARD for sign in signs),
                opens=any(sign in _FORWARD for sign in signs),
                times=passes.get(end, 0),
                ending_start=_ending(score, cursor, opening=True),
                ending_stop=_ending(score, end, opening=False),
                passed=_passed(score.bars[number:], end),
            )
        )
        cursor = end
    trailing = [event for event in events[taken:] if event.onset >= cursor]
    if trailing or not measures:
        number = measures[-1].number + 1 if measures else 1
        end = max([cursor, *(event.end for event in trailing)])
        measures.append(_Measure(cursor, end, number))
    return measures


def _passed(bars: Sequence[Bar], end: Fraction) -> tuple[Fraction, ...]:
    """Where the first of these bars end, but for one that ends where their measure does."""
    return tuple(bar.end for bar in takewhile(lambda bar: bar.end < end, bars))


def _ending(score: Score, position: Fraction, *, opening: bool) -> str:
    """The label of the volta that opens or closes at ``position``, or an empty string."""
    for volta in score.voltas:
        if (volta.start if opening else volta.end) == position:
            return volta.label.strip() or "1."
    return ""


def _ending_numbers(label: str) -> str:
    """The passes a volta is taken on, as MusicXML numbers them: ``1, 2``."""
    return ", ".join(str(number) for number in volta_numbers(label)) or "1"


def _divisions(score: Score, measures: Sequence[_Measure]) -> int:
    """Ticks per crotchet: the smallest number that makes every time a whole number of ticks."""
    values: set[Fraction] = set()
    for event in score.events():
        values.update((event.onset, event.length))
    for measure in measures:
        values.update((measure.start, measure.end))
    values.update(mark.position for mark in score.tempos)
    for staff in score.staves:
        values.update(clef.position for clef in staff.clefs)
        values.update(key.position for key in staff.keys)
    values.update(change.position for change in score.times)
    return lcm(*(Fraction(value * 4).denominator for value in values), 1)


def _ticks(length: Fraction, divisions: int) -> int:
    ticks = length * 4 * divisions
    if ticks.denominator != 1:
        raise ValueError(f"{length} of a whole note is not a whole number of ticks")
    return ticks.numerator


@dataclass
class _Lane:
    """One voice of one staff of a part, with what carries over from measure to measure."""

    staff: int
    voice: str
    events: list[Event]
    items: dict[int, list[tuple[Fraction, int, Event | Element]]] = field(default_factory=dict)
    tied: frozenset[Pitch] = frozenset()
    hyphened: dict[int, bool] = field(default_factory=dict)
    """For each verse, whether the last syllable sung was joined to the next by a hyphen."""
    roles: dict[tuple[int, int], tuple[bool, bool]] = field(default_factory=dict)
    ottava: int = 0

    def __post_init__(self) -> None:
        for index, event in enumerate(self.events):
            for depth, _tuplet in enumerate(event.tuplets):
                before = self.events[index - 1] if index else None
                after = self.events[index + 1] if index + 1 < len(self.events) else None
                same = (
                    before is not None and before.tuplets[: depth + 1] == event.tuplets[: depth + 1]
                )
                after_same = (
                    after is not None and after.tuplets[: depth + 1] == event.tuplets[: depth + 1]
                )
                starts = before is None or len(before.tuplets) <= depth or not same
                stops = after is None or len(after.tuplets) <= depth or not after_same
                self.roles[(event.id, depth)] = (starts, stops)

    def add(self, measure: int, position: Fraction, order: int, item: Event | Element) -> None:
        """Put an event (order 1) or a marker (order 0) in a measure's items."""
        self.items.setdefault(measure, []).append((position, order, item))


class _Part:
    """Writes one part: its measures, with a lane for every voice."""

    def __init__(
        self,
        score: Score,
        staves: Sequence[Staff],
        measures: Sequence[_Measure],
        divisions: int,
        lead: bool,
    ) -> None:
        self._staves = staves
        self._measures = measures
        self._divisions = divisions
        self._multi = len(staves) > 1
        self._starts = [measure.start for measure in measures]
        self._times = {change.position: change.time for change in score.times if change.printed}
        self._long_rests = {score.bars[first].start: count for first, count in score.joined}
        self._numeric_time = score.numeric_time
        self._changes: dict[int, list[tuple[int, str, Clef | Key | int]]] = {}
        self._voice_lanes: dict[int, _Lane] = {}
        """The lane of each voice with notes, by the voice's ``id``."""
        self._lanes = self._make_lanes()
        self._spans = _pair_spans(staves)
        for lane in self._lanes:
            for event in lane.events:
                lane.add(self._index(event.onset), event.onset, 1, event)
        self._place_changes()
        self._place_spacer_marks()
        self._place_inner_signs(score.inner_signs, dict(score.repeat_passes))
        if self._lanes:
            self._place_passed_lines()
        if lead:
            self._place_tempos(score.tempos)

    def _index(self, position: Fraction) -> int:
        return max(bisect_right(self._starts, position) - 1, 0)

    def _make_lanes(self) -> list[_Lane]:
        lanes: list[_Lane] = []
        for number, staff in enumerate(self._staves, 1):
            for voice in staff.voices:
                events = [event for event in voice.events if event.kind is not EventKind.SKIP]
                if events:
                    lanes.append(_Lane(number, str(len(lanes) + 1), events))
                    self._voice_lanes[id(voice)] = lanes[-1]
        return lanes

    def _lane_of(self, staff: int) -> _Lane | None:
        return next((lane for lane in self._lanes if lane.staff == staff), None)

    def _place_spacer_marks(self) -> None:
        """Marks written on spacer rests, as directions where they stand, naming their voice.

        A spacer among a voice's notes names that voice; one in a voice of spacers alone (the
        pianist's dynamics) names a voice no note has.
        """
        for number, staff in enumerate(self._staves, 1):
            for voice in staff.voices:
                own = self._voice_lanes.get(id(voice))
                for event in voice.events:
                    if event.kind is EventKind.SKIP and _marked(event):
                        lane = own or self._spacer_lane(number)
                        for mark in self._directions(lane, event):
                            _in_voice(mark, lane.voice if own else str(SPACER_VOICES + number))
                            lane.add(self._index(event.onset), event.onset, 0, mark)

    def _spacer_lane(self, staff: int) -> _Lane:
        """The staff's first lane, or a lane of its own when the staff has no notes."""
        lane = self._lane_of(staff)
        if lane is None:
            lane = _Lane(staff, str(len(self._lanes) + 1), [])
            self._lanes.append(lane)
        return lane

    def _place_changes(self) -> None:
        for number, staff in enumerate(self._staves, 1):
            lane = self._lane_of(number)
            sounding = dict(staff.sounding_changes)
            if staff.sounding:
                sounding.setdefault(Fraction(0), staff.sounding)
            changes: list[tuple[Fraction, str, Clef | Key | int]] = [
                *((c.position, "clef", c.clef) for c in staff.clefs),
                *((c.position, "key", c.key) for c in staff.keys),
                *((position, "transpose", value) for position, value in sorted(sounding.items())),
            ]
            for position, kind, value in changes:
                index = self._index(position)
                if lane is None or position == self._starts[index]:
                    self._changes.setdefault(index, []).append((number, kind, value))
                else:
                    attributes = Element("attributes")
                    self._attribute(attributes, number, kind, value)
                    lane.add(index, position, 0, attributes)

    def _place_inner_signs(
        self, signs: Sequence[tuple[Fraction, Barline]], passes: Mapping[Fraction, int]
    ) -> None:
        """Signs inside a bar (repeats, double bars), as bar lines in the middle of its measure."""
        if signs and not self._lanes:
            self._lanes.append(_Lane(1, "1", []))
        ends = {measure.end for measure in self._measures}  # written at the measure's end
        for position, sign in signs:
            if position in ends:
                continue
            index = self._index(position)
            for signs_of, direction in ((_BACKWARD, "backward"), (_FORWARD, "forward")):
                if sign in signs_of:
                    closing = _BAR_STYLES.get(sign, "") if direction == "backward" else ""
                    barline = _middle_barline(closing or "heavy-light")
                    repeat = SubElement(barline, "repeat", direction=direction)
                    if direction == "backward" and position in passes:
                        repeat.set("times", str(passes[position]))
                    self._lanes[0].add(index, position, 0, barline)
            if sign in (Barline.DOUBLE, Barline.FINAL):
                self._lanes[0].add(index, position, 0, _middle_barline(_BAR_STYLES[sign]))

    def _place_passed_lines(self) -> None:
        """The bar lines that a note is held over, in the measure that it stretches."""
        for index, measure in enumerate(self._measures):
            for position in measure.passed:
                self._lanes[0].add(index, position, 0, _middle_barline("none"))

    def _place_tempos(self, tempos: Sequence[TempoMark]) -> None:
        if not self._lanes and tempos:
            self._lanes.append(_Lane(1, "1", []))
        for mark in tempos:
            self._lanes[0].add(
                self._index(mark.position), mark.position, 0, self._tempo(mark, self._lanes[0])
            )

    def element(self, identifier: str) -> Element:
        """The ``part`` element."""
        part = Element("part", id=identifier)
        for index, measure in enumerate(self._measures):
            part.append(self._measure(index, measure))
        return part

    def _measure(self, index: int, measure: _Measure) -> Element:
        element = Element("measure", number=str(measure.number))
        due = self._measures[index - 1].number + 1 if index else 1
        if measure.implicit:
            element.set("implicit", "yes")
        elif measure.number != due:  # not the next in the count, so the number it shows is said
            element.set("text", str(measure.number))
        self._attributes(element, index, measure)
        _left_barline(element, measure)
        cursor = measure.start
        for lane in self._lanes:
            cursor = self._lane(element, lane, index, measure, cursor)
        if cursor < measure.end:
            self._move(element, cursor, measure.end, None)
        _right_barline(element, measure)
        return element

    def _attributes(self, parent: Element, index: int, measure: _Measure) -> None:
        attributes = Element("attributes")
        changes = self._changes.get(index, [])
        if index == 0:
            _text(attributes, "divisions", self._divisions)
        self._changed(attributes, changes, "key")
        time = self._times.get(measure.start)
        if time is not None:
            _time(attributes, time, self._numeric_time)
        if index == 0 and self._multi:
            _text(attributes, "staves", len(self._staves))
        self._changed(attributes, changes, "clef")
        if index == 0:
            _one_lined(attributes, self._staves)
        self._changed(attributes, changes, "transpose")
        if measure.start in self._long_rests:
            style = SubElement(attributes, "measure-style")
            _text(style, "multiple-rest", self._long_rests[measure.start])
        if len(attributes):
            parent.append(attributes)

    def _changed(
        self, attributes: Element, changes: Sequence[tuple[int, str, Clef | Key | int]], kind: str
    ) -> None:
        """Write the changes of one kind."""
        for number, each, value in changes:
            if each == kind:
                self._attribute(attributes, number, each, value)

    def _attribute(
        self, attributes: Element, staff: int, kind: str, value: Clef | Key | int
    ) -> None:
        number = str(staff) if self._multi else None
        if isinstance(value, Key):
            _key(attributes, value, number)
        elif isinstance(value, Clef):
            _clef(attributes, value, number)
        else:
            _transpose(attributes, value, number)

    def _lane(
        self, element: Element, lane: _Lane, index: int, measure: _Measure, cursor: Fraction
    ) -> Fraction:
        cursor = self._move(element, cursor, measure.start, lane)
        for position, _order, item in sorted(
            lane.items.get(index, []), key=lambda entry: entry[:2]
        ):
            cursor = self._move(element, cursor, position, lane)
            if isinstance(item, Event):
                for note in self._notes(lane, item):
                    element.append(note)
                cursor += item.length
            else:
                element.append(item)
        return cursor

    def _move(
        self, element: Element, cursor: Fraction, target: Fraction, lane: _Lane | None
    ) -> Fraction:
        """Write a ``backup`` or a ``forward`` from ``cursor`` to ``target``."""
        if target == cursor:
            return cursor
        step = SubElement(element, "forward" if target > cursor else "backup")
        _text(step, "duration", _ticks(abs(target - cursor), self._divisions))
        if lane is not None and target > cursor:
            _text(step, "voice", lane.voice)
            if self._multi:
                _text(step, "staff", lane.staff)
        return target

    def _tempo(self, mark: TempoMark, lane: _Lane) -> Element:
        direction = Element(
            "direction", placement="above", system="only-top"
        )  # read back as a tempo
        if mark.text:  # in bold, as tempo words are printed
            words = SubElement(SubElement(direction, "direction-type"), "words")
            words.text = mark.text
            words.set("font-weight", "bold")
        sound = None
        if mark.per_minute is not None:
            sound = _metronome(direction, mark)
        if self._multi:
            _text(direction, "staff", lane.staff)
        if sound is not None:
            direction.append(sound)
        return direction

    def _notes(self, lane: _Lane, event: Event) -> list[Element]:
        elements = self._directions(lane, event)
        marks = self._spans.get(event.id, [])
        previous = lane.tied
        for index, note in enumerate(event.notes or (None,)):
            elements.append(self._note(lane, event, note, index, previous, marks))
        if event.lyrics and event.notes:
            _lyrics(elements[-len(event.notes)], event, lane.hyphened)
        lane.tied = frozenset(note.pitch for note in event.notes if note.tie)
        return elements

    def _directions(self, lane: _Lane, event: Event) -> list[Element]:
        """The marks an event carries that MusicXML writes as directions before it."""
        elements = self._line_directions(lane, event)
        if event.hairpin_end:
            elements.append(self._direction(lane, "wedge", type="stop"))
        if event.hairpin_start:
            growing = "crescendo" if event.hairpin_start == "cresc" else "diminuendo"
            attributes = {"type": growing}
            if event.hairpin_text:
                attributes["line-type"] = "dashed"
            elements.append(self._direction(lane, "wedge", **attributes))
        for state in event.pedal:
            if state in ("down", "up"):
                kind = "start" if state == "down" else "stop"
                elements.append(self._direction(lane, "pedal", type=kind, line="yes"))
            else:  # the sostenuto and una corda pedals have no element of their own
                direction = self._direction(lane, "other-direction")
                (other,) = direction.iter("other-direction")
                other.text = state
                elements.append(direction)
        if event.dynamic:
            elements.append(self._dynamic(event.dynamic, lane, event.dynamic_above))
        words = (mark for mark in event.texts if not _on_the_note(event, mark))
        elements.extend(self._words(mark, lane) for mark in words)
        return elements

    def _line_directions(self, lane: _Lane, event: Event) -> list[Element]:
        """Octave and trill lines which start or stop at an event."""
        elements: list[Element] = []
        if lane.ottava != event.ottava:
            if lane.ottava:
                elements.append(self._octave_shift(lane, "stop", abs(lane.ottava)))
            if event.ottava:
                shift = "down" if event.ottava > 0 else "up"
                elements.append(self._octave_shift(lane, shift, abs(event.ottava)))
            lane.ottava = event.ottava
        for mark in event.trill_span:
            kind = "start" if mark == "start" else "stop"
            elements.append(self._direction(lane, "wavy-line", type=kind, number="1"))
        return elements

    def _octave_shift(self, lane: _Lane, kind: str, octaves: int) -> Element:
        """An octave sign at a note: up, down, or stopped."""
        direction = Element("direction", placement="above")
        SubElement(
            SubElement(direction, "direction-type"),
            "octave-shift",
            type=kind,
            size=str(octaves + 7),
        )
        if self._multi:
            _text(direction, "staff", lane.staff)
        return direction

    def _words(self, mark: TextMark, lane: _Lane) -> Element:
        """Words at a note (dolce, rit.) as a direction, in italics or bold as written.

        One written over a bar line is a rehearsal mark, unless it is a jump; or a segno, a coda.
        """
        direction = Element("direction", placement="below" if mark.below else "above")
        kind = SubElement(direction, "direction-type")
        if mark.over_bar is not None and not mark.text:
            sign = mark.marks[0]
            if sign in ("segno", "coda"):
                SubElement(kind, sign)
            else:
                _text(kind, "other-direction", sign)
        else:
            rehearsal = mark.over_bar is not None and not is_jump(mark.text)
            words = SubElement(kind, "rehearsal" if rehearsal else "words")
            words.text = mark.text
            if mark.italic:
                words.set("font-style", "italic")
            if mark.bold:
                words.set("font-weight", "bold")
            if rehearsal or mark.boxed or mark.circled:
                frame = "circle" if mark.circled else "rectangle" if mark.boxed else "none"
                words.set("enclosure", frame)
        if self._multi:
            _text(direction, "staff", lane.staff)
        return direction

    def _direction(self, lane: _Lane, tag: str, **attributes: str) -> Element:
        """A direction under the staff holding one mark: a wedge or the pedal."""
        direction = Element("direction", placement="below")
        SubElement(SubElement(direction, "direction-type"), tag, attributes)
        if self._multi:
            _text(direction, "staff", lane.staff)
        return direction

    def _dynamic(self, name: str, lane: _Lane, above: bool = False) -> Element:
        direction = Element("direction", placement="above" if above else "below")
        dynamics = SubElement(SubElement(direction, "direction-type"), "dynamics")
        if name in _DYNAMICS:
            SubElement(dynamics, name)
        else:
            _text(dynamics, "other-dynamics", name)
        if self._multi:
            _text(direction, "staff", lane.staff)
        return direction

    def _note(
        self,
        lane: _Lane,
        event: Event,
        note: Note | None,
        index: int,
        previous: frozenset[Pitch],
        marks: list[_Span],
    ) -> Element:
        element = Element("note")
        if event.grace:
            SubElement(element, "grace", {"slash": "yes"} if event.grace_slash else {})
        if index:
            SubElement(element, "chord")
        _sounding(element, event, note)
        if not event.grace:
            _text(element, "duration", _ticks(event.length, self._divisions))
        ties = _ties(note, previous)
        for kind in ties:
            SubElement(element, "tie", type=kind)
        _text(element, "voice", lane.voice)
        _shape(element, event)
        if self._multi:
            _text(element, "staff", lane.staff)
        notations = Element("notations")
        for kind in ties:
            _on_side(SubElement(notations, "tied", type=kind), _tie_side(note, kind))
        if index == 0:
            _marks(notations, event, marks, lane.roles)
        elif index == len(event.notes) - 1 and event.arpeggio_shape in _TOGETHER:
            SubElement(notations, "non-arpeggiate", type="top")
        _fingerings(notations, note, event.texts if index == len(event.notes) - 1 else ())
        if len(notations):
            element.append(notations)
        return element


def _on_the_note(event: Event, mark: TextMark) -> bool:
    """Whether words are a change of finger on a note's key, written among the note's marks."""
    return mark.fingering and bool(event.notes)


def _fingerings(notations: Element, note: Note | None, texts: Sequence[TextMark]) -> None:
    """A note's fingers, among the technical marks of its notations.

    A change of finger on one key (``3-5``, one of ``texts``) is its first finger, then each
    other as a substitution.
    """
    if note is None:
        return
    first = () if note.finger is None else ((note.finger, note.finger_below),)
    marks = [(str(finger), below, False) for finger, below in (*first, *note.extra_fingers)]
    for change in (text for text in texts if text.fingering):
        fingers = re.split("[-~]", change.text)
        marks += [(finger, change.below, bool(place)) for place, finger in enumerate(fingers)]
    if not marks:
        return
    technical = notations.find("technical")
    if technical is None:
        technical = SubElement(notations, "technical")
    for finger, below, substitution in marks:
        asked = {"substitution": "yes"} if substitution else {}
        if below:
            asked["placement"] = "below"
        _text(technical, "fingering", finger, **asked)


def _in_voice(direction: Element, voice: str) -> None:
    """Name the voice a direction belongs to, before its staff as MusicXML orders them."""
    element = Element("voice")
    element.text = voice
    staff = direction.find("staff")
    direction.insert(list(direction).index(staff) if staff is not None else len(direction), element)


def _marked(event: Event) -> bool:
    """Whether an event carries a mark written as a direction."""
    return bool(
        event.dynamic or event.hairpin_start or event.hairpin_end or event.pedal or event.texts
    )


def _pair_spans(staves: Sequence[Staff]) -> dict[int, list[_Span]]:
    """The ends of the slurs and glissandos at each event, by event id."""
    found = _pair_slurs(staves)
    for staff in staves:
        for voice in staff.voices:
            sliding = False
            for event in (e for e in voice.events if e.notes and not e.grace):
                if sliding:
                    found.setdefault(event.id, []).append(("glissando", "stop", 1))
                sliding = "glissando" in event.articulations
                if sliding:
                    found.setdefault(event.id, []).append(("glissando", "start", 1))
    return found


class _SlurNumbers:
    """The numbers of the slurs open at once, as MusicXML asks each to have its own."""

    def __init__(self) -> None:
        self._open: set[int] = set()

    def marks(
        self,
        stacks: tuple[list[int], list[int], list[int]],
        stopping: tuple[int, int, int],
        starting: tuple[int, int, int],
    ) -> Iterator[_Span]:
        """One event's slur ends, then its starts; by kind, as ``_SLUR_ELEMENTS`` has them."""
        for element, stack, count in zip(_SLUR_ELEMENTS, stacks, stopping, strict=True):
            for _ in range(min(count, len(stack))):
                number = stack.pop()
                self._open.discard(number)
                yield element, "stop", number
        for element, stack, count in zip(_SLUR_ELEMENTS, stacks, starting, strict=True):
            for _ in range(count):
                number = next((n for n in range(1, _MOST_SLURS + 1) if n not in self._open), 0)
                if number:
                    stack.append(number)
                    self._open.add(number)
                    yield element, "start", number


def _pair_slurs(staves: Sequence[Staff]) -> dict[int, list[_Span]]:
    """The slurs that stop and start at each event, as (type, number), by event id.

    A slur may start in one voice and end in another, as when a passage splits into voices
    for a while, or on another staff of the part, so they are paired in time order across the
    part's voices and staves, and numbered as MusicXML asks: each open slur its own number.
    """
    found: dict[int, list[_Span]] = {}
    logical: dict[int, list[Event]] = {}
    for staff in staves:
        for voice in staff.voices:
            for event in voice.events:
                logical.setdefault(event.slur_voice or id(voice), []).append(event)
    # The slurs of acciaccaturas and appoggiaturas are written out: MusicXML has no other way.
    pairs = [pair for staff in staves for v in staff.voices for pair in grace_slurs(v.events)]
    starts = Counter(start for start, _end in pairs)
    ends = Counter(end for _start, end in pairs)
    numbers = _SlurNumbers()
    for events in logical.values():
        stacks: tuple[list[int], list[int], list[int]] = ([], [], [])
        for event in sorted(events, key=lambda item: (item.onset, not item.grace)):
            stopping = (ends[event.id], event.slur_ends, event.phrase_ends)
            starting = (starts[event.id], event.slur_starts, event.phrase_starts)
            found.setdefault(event.id, []).extend(numbers.marks(stacks, stopping, starting))
    return found


def _lyrics(element: Element, event: Event, hyphened: dict[int, bool]) -> None:
    """The syllables sung on a note, each with its place in its word and any extender line."""
    for syllable in event.lyrics:
        joined = hyphened.get(syllable.verse, False)
        place = {(False, False): "single", (False, True): "begin", (True, True): "middle"}.get(
            (joined, syllable.hyphen), "end"
        )
        lyric = SubElement(element, "lyric", number=str(syllable.verse + 1))
        _text(lyric, "syllabic", place)
        _text(lyric, "text", syllable.text)
        if syllable.extender:
            SubElement(lyric, "extend")
        hyphened[syllable.verse] = syllable.hyphen


def _ties(note: Note | None, previous: frozenset[Pitch]) -> list[str]:
    """``stop`` if a tie arrives at this note and ``start`` if one leaves it."""
    if note is None:
        return []
    return [kind for kind, on in (("stop", note.pitch in previous), ("start", note.tie)) if on]


def _sounding(element: Element, event: Event, note: Note | None) -> None:
    """The ``pitch`` of a note, or the ``rest``."""
    if note is None:
        rest = SubElement(element, "rest")
        if event.kind is EventKind.MEASURE_REST:
            rest.set("measure", "yes")
        return
    pitch = SubElement(element, "pitch")
    _text(pitch, "step", "CDEFGAB"[note.pitch.step])
    if note.pitch.alter:
        _text(pitch, "alter", note.pitch.alter)
    _text(pitch, "octave", note.pitch.octave)


def _shape(element: Element, event: Event) -> None:
    """The notated ``type``, the dots and each tuplet level's ``time-modification``."""
    duration: Duration = event.duration
    if event.kind is not EventKind.MEASURE_REST:
        _text(element, "type", NOTE_TYPES.get(duration.log2, "quarter"))
        for _ in range(duration.dots):
            SubElement(element, "dot")
    for tuplet in event.tuplets:
        modification = SubElement(element, "time-modification")
        _text(modification, "actual-notes", tuplet.numerator)
        _text(modification, "normal-notes", tuplet.denominator)


def _on_side(curve: Element, side: int) -> None:
    """Say which side of its notes a slur or a tie is on: 1 over them, -1 under them, 0 nothing."""
    if side:
        curve.set("placement", "above" if side > 0 else "below")


def _tie_side(note: Note | None, kind: str) -> int:
    """The side asked for the tie that starts at a note; 0 for none, and for a tie's end."""
    if note is None or kind != "start" or note.tie_up is None:
        return 0
    return 1 if note.tie_up else -1


def _slur(notations: Element, event: Event, element: str, kind: str, number: int) -> None:
    """One end of a slur, a slur's beginning with the side of the notes it is on."""
    slur = SubElement(notations, "slur", type=kind, number=str(number))
    side = event.phrase_side if element == _PHRASE else event.slur_side
    _on_side(slur, side if kind == "start" else 0)
    if element == _GRACE_SLUR:  # named, so that reading it back finds the appoggiatura
        slur.set("id", f"{_GRACE_SLUR}-{kind}-{event.id}")


def _marks(
    notations: Element,
    event: Event,
    spans: list[_Span],
    roles: dict[tuple[int, int], tuple[bool, bool]],
) -> None:
    """Slurs, glissandos, tuplet brackets, articulations, ornaments and a fermata."""
    for element, kind, number in spans:
        if element in _SLUR_ELEMENTS:
            _slur(notations, event, element, kind, number)
        else:
            SubElement(notations, element, type=kind, number=str(number))
    _tuplet_marks(notations, event, roles)
    names = event.articulations
    groups = (
        ("articulations", ARTICULATIONS),
        ("ornaments", ORNAMENTS),
        ("technical", TECHNICAL),
    )
    for group, tags in groups:
        written = [name for name in names if name in tags]
        ornaments = group == "ornaments"
        others = [name for name in names if name not in _NAMED] if ornaments else []
        trembles = ornaments and event.tremolo
        if written or others or trembles:
            container = SubElement(notations, group)
            for name in written:
                _on_its_side(SubElement(container, tags[name]), event, name)
            for name in others:  # no element of their own: by their LilyPond name
                mark = SubElement(container, "other-ornament")
                mark.text = name
                _on_its_side(mark, event, name)
            if trembles:
                strokes = event.duration.tremolo_strokes(event.tremolo)
                kind = {1: "start", 2: "stop"}.get(event.tremolo_pair, "single")
                SubElement(container, "tremolo", type=kind).text = str(strokes)
    if "fermata" in names:
        _on_its_side(SubElement(notations, "fermata"), event, "fermata")
    if "arpeggio" in names:
        _arpeggio(notations, event)


def _arpeggio(notations: Element, event: Event) -> None:
    """The sign of an arpeggio, at the lowest note of its chord."""
    if event.arpeggio_shape in _TOGETHER:
        SubElement(notations, "non-arpeggiate", type="bottom")
    else:
        rolled = SubElement(notations, "arpeggiate")
        tell_arpeggio(rolled, event.arpeggio_shape, event.arpeggio_joined)


_TOGETHER = frozenset({"bracket", "parenthesis"})
"""The signs of an arpeggio that ask for the notes together: MusicXML has one for both, said of
the lowest and of the highest note."""


def _on_its_side(mark: Element, event: Event, name: str) -> None:
    """Say which side of its note a mark stands on, where the score itself does."""
    if name not in SIDELESS and name in (*event.forced_above, *event.forced_below):
        stand_on_side(mark, below=name in event.forced_below)


def _tuplet_marks(
    notations: Element, event: Event, roles: dict[tuple[int, int], tuple[bool, bool]]
) -> None:
    """A bracket start or stop for each nesting level the event ends or begins."""
    for depth in range(len(event.tuplets)):
        role = roles.get((event.id, depth))
        if role is None:
            continue
        if role[0]:
            SubElement(notations, "tuplet", type="start", bracket="yes")
        if role[1]:
            SubElement(notations, "tuplet", type="stop")


def _time(attributes: Element, time: TimeSignature, numeric: bool) -> None:
    element = SubElement(attributes, "time")
    if time.sign and not numeric:
        element.set("symbol", time.sign)
    _text(element, "beats", time.numerator)
    _text(element, "beat-type", time.denominator)


def _key(attributes: Element, key: Key, number: str | None) -> None:
    element = SubElement(attributes, "key")
    if number:
        element.set("number", number)
    _text(element, "fifths", key.fifths)
    _text(element, "mode", key.mode)


def _clef(attributes: Element, clef: Clef, number: str | None) -> None:
    sign, line, octave = _CLEFS[clef]
    element = SubElement(attributes, "clef")
    if number:
        element.set("number", number)
    _text(element, "sign", sign)
    _text(element, "line", line)
    if octave:
        _text(element, "clef-octave-change", octave)


def _one_lined(attributes: Element, staves: Sequence[Staff]) -> None:
    """Say which staves are of one line, not five."""
    for number, staff in enumerate(staves, 1):
        if staff.rhythm:
            details = SubElement(attributes, "staff-details", number=str(number))
            _text(details, "staff-lines", 1)


def _transpose(attributes: Element, semitones: int, number: str | None) -> None:
    """How far from what is written a staff sounds: steps, semitones and whole octaves."""
    element = SubElement(attributes, "transpose")
    if number:
        element.set("number", number)
    octaves = int(semitones / 12)  # towards zero: a tenor saxophone is a second and an octave
    steps = instrument_pitch(semitones).diatonic - instrument_pitch(0).diatonic
    _text(element, "diatonic", steps - 7 * octaves)
    _text(element, "chromatic", semitones - 12 * octaves)
    if octaves:
        _text(element, "octave-change", octaves)


def _metronome(direction: Element, mark: TempoMark) -> Element:
    """Add the metronome mark to a direction and return the ``sound`` that goes with it."""
    unit = Duration.from_length(mark.beat) or Duration(2)
    per_minute = float(mark.per_minute or 0)
    if unit.length != mark.beat:
        per_minute = per_minute * float(mark.beat) * 4
    metronome = SubElement(SubElement(direction, "direction-type"), "metronome")
    _text(metronome, "beat-unit", NOTE_TYPES.get(unit.log2, "quarter"))
    for _ in range(unit.dots):
        SubElement(metronome, "beat-unit-dot")
    last = "" if mark.up_to is None else f"-{mark.up_to * per_minute / (mark.per_minute or 1):g}"
    _text(metronome, "per-minute", repr(per_minute) + last)
    crotchets = float(mark.per_minute or 0) * float(mark.beat) * 4
    return Element("sound", tempo=f"{crotchets:g}")


def _middle_barline(style: str) -> Element:
    """A bar line of this style inside a measure."""
    barline = Element("barline", location="middle")
    _text(barline, "bar-style", style)
    return barline


def _left_barline(measure: Element, spec: _Measure) -> None:
    if not (spec.left_repeat or spec.ending_start):
        return
    barline = SubElement(measure, "barline", location="left")
    if spec.left_repeat:
        _text(barline, "bar-style", "heavy-light")
    if spec.ending_start:
        ending = SubElement(
            barline, "ending", number=_ending_numbers(spec.ending_start), type="start"
        )
        ending.text = spec.ending_start
    if spec.left_repeat:
        SubElement(barline, "repeat", direction="forward")


def _right_barline(measure: Element, spec: _Measure) -> None:
    style = _BAR_STYLES.get(spec.right) or ("light-heavy" if spec.closes else None)
    if not (style or spec.ending_stop):
        return
    barline = SubElement(measure, "barline", location="right")
    if style:
        _text(barline, "bar-style", style)
    if spec.ending_stop:
        kind = "stop" if spec.closes else "discontinue"
        SubElement(barline, "ending", number=_ending_numbers(spec.ending_stop), type=kind)
    if spec.closes:
        repeat = SubElement(barline, "repeat", direction="backward")
        if spec.times:
            repeat.set("times", str(spec.times))
