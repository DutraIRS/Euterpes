"""Holding each bar of a read page to its time signature.

A recognition engine often reads one value wrong, leaves a bar out of one part, or misses the
time signature. Taken as written, every later bar of that part would then stand off its place,
and the staves would drift apart. Instead every part is laid on one grid of bars, found by the
bars' numbers: each is as long as the meter says, a note that runs over is cut short, and what is
missing is a rest. Only a bar with notes that begin past its end is longer than the meter says:
they are on the page, and a bar plainly too long is seen and mended where a missing note is not.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import pairwise
from xml.etree import ElementTree

from euterpes.core.duration import Duration
from euterpes.core.importers.notate import note_values
from euterpes.core.model import DEFAULT_TIME, Event, EventKind, TimeSignature, Tuplet


@dataclass(frozen=True, slots=True)
class Grid:
    """Where the bars of a read file go.

    Attributes:
        spans: Each bar's start and end, by its number.
        meters: Where each time signature begins.
        unbarred: Whether the page prints no bar lines: each line of music is one measure,
            of its own length, and the meters only measure them out.
        unmetered: Whether the page prints no time signature: the meters are the reader's guess.
        partials: The bars not as long as the meter says, how long each is by where it begins: a
            pickup, at the start or after a repeat, or a bar that holds too much.
        quintuplets: Where the bars begin whose notes are five in the time of four, though the
            page says so of none or only some.
    """

    spans: dict[str, tuple[Fraction, Fraction]]
    meters: dict[Fraction, TimeSignature]
    unbarred: bool = False
    unmetered: bool = False
    partials: dict[Fraction, Fraction] = field(default_factory=dict)
    quintuplets: frozenset[Fraction] = frozenset()

    def overfull(self, start: Fraction) -> bool:
        """Whether the bar that begins here is longer than its meter says, for what it holds."""
        if self.unbarred or start not in self.partials:
            return False
        meter = self.meters[max(at for at in self.meters if at <= start)]
        return self.partials[start] > meter.bar_length


@dataclass(frozen=True, slots=True)
class _Measure:
    number: str
    time: TimeSignature | None
    """The time signature in force in its part, if one was declared."""
    length: Fraction
    """How much it holds."""
    implicit: bool
    closes: bool = False
    """Whether it ends with a double, final or repeat bar line: a section may end there."""
    opens_line: bool = False
    """Whether it begins a new line of music."""
    repeats_back: bool = False
    """Whether a repeated stretch ends at its right."""
    repeats_forward: bool = False
    """Whether one begins at one of its bar lines."""
    written: tuple[Fraction, ...] = ()
    """How much each voice writes: its notes and rests as plain values, tuplets ignored."""
    tupled: bool = False
    """Whether any of its notes is in a tuplet."""
    last_note: Fraction = Fraction(0)
    """How far into it its last note begins."""
    prints_time: bool = False
    """Whether a time signature is printed at its start, the one in force or another."""
    only_wholes: bool = False
    """Whether all it holds is whole notes and rests."""


_CLOSING_STYLES = frozenset({"light-light", "light-heavy", "heavy-light", "heavy-heavy"})

LONGEST_BAR = Fraction(3)
"""The longest a bar is that a meter measures, in whole notes."""

_HELD_SHARE = Fraction(3, 5)
"""How many of a section's bars must add up to one other length for it to be the meter."""

_FIVE_FOR_FOUR = Fraction(5, 4)

_NOTE_VALUES = {
    "whole": Fraction(1),
    "half": Fraction(1, 2),
    "quarter": Fraction(1, 4),
    "eighth": Fraction(1, 8),
    "16th": Fraction(1, 16),
    "32nd": Fraction(1, 32),
    "64th": Fraction(1, 64),
}


def grid(parts: Sequence[ElementTree.Element]) -> Grid:
    """The bars of a partwise score, shared by its parts.

    A bar's meter is the one most parts declare for it, unless what the bars hold says
    otherwise (:func:`_held_meters`). A file that declares none is given the meter most of its
    bars add up to. A pickup keeps its own length, and an empty measure at a repeat sign,
    which some engines read between its two halves, takes no time.
    """
    read = [_measures(part) for part in parts]
    longest = max(read, key=len, default=[])
    order = list(dict.fromkeys(m.number for each in [longest, *read] for m in each))
    if all(number.isdigit() for number in order):
        order.sort(key=int)
    times: dict[str, Counter[TimeSignature]] = {number: Counter() for number in order}
    held: dict[str, list[_Measure]] = {number: [] for number in order}
    for measure in (m for each in read for m in each):
        held[measure.number].append(measure)
        if measure.time is not None:
            times[measure.number][measure.time] += 1
    meter = _guessed([m for each in read for m in each])
    declared: list[TimeSignature] = []
    for number in order:
        if times[number]:
            meter = times[number].most_common(1)[0][0]
        declared.append(meter)
    unmetered = _prints_no_meter([m for each in read for m in each])
    if (unbarred := _unbarred(order, held, declared)) or (unmetered and _is_free(order, held)):
        return replace(_by_their_notes(order, held), unbarred=unbarred, unmetered=True)
    fives = _quintuplet_bars(order, held, declared)
    chosen = declared if fives else _held_meters(order, held, declared)
    spans: dict[str, tuple[Fraction, Fraction]] = {}
    meters: dict[Fraction, TimeSignature] = {}
    partials: dict[Fraction, Fraction] = {}
    start = Fraction(0)
    known = _cut_bars(order, held, chosen)
    known |= {number: chosen[order.index(number)].bar_length for number in fives}
    for index, number in enumerate(order):
        meter = chosen[index]
        again = any(each.prints_time and each.time == meter for each in held[number])
        if not meters or again or meter != list(meters.values())[-1]:
            meters[start] = meter
        length, partial = (
            (known[number], False)
            if number in known
            else _bar_length(order, held, index, meter.bar_length)
        )
        if partial:
            partials[start] = length
        spans[number] = (start, start + length)
        start += length
    starts = frozenset(spans[number][0] for number in fives)
    return Grid(spans, meters, unmetered=unmetered, partials=partials, quintuplets=starts)


def _quintuplet_bars(
    order: Sequence[str], held: dict[str, list[_Measure]], declared: Sequence[TimeSignature]
) -> list[str]:
    """The bars of quintuplets in a piece that runs in them, or none.

    A piece in quintuplets prints the figure over its first groups, or over none, and an engine
    reads plain notes, a quarter more than each bar holds, with a triplet here and there to make
    up the figures it saw. So: most full bars do not add up as read, have a voice that writes just
    five quarters of the bar, and some of their notes were taken for tuplets. A bar of triplets
    and quavers writes as much but adds up, and a piece in 5/4 has no figures.
    """
    full = five = 0
    found, figures = [], False
    for number, meter in zip(order, declared, strict=True):
        measures = held[number]
        written = [value for measure in measures for value in measure.written]
        if max(written, default=Fraction(0)) < meter.bar_length:
            continue
        full += 1
        if meter.bar_length * _FIVE_FOR_FOUR in written:
            found.append(number)
            if max(measure.length for measure in measures) != meter.bar_length:
                five += 1  # only a bar that does not add up shows the piece runs in them
                figures = figures or any(measure.tupled for measure in measures)
    return found if figures and five >= UNBARRED_LINES and five >= _HELD_SHARE * full else []


def quintupled(
    events: Sequence[Event], start: Fraction, end: Fraction, first_id: int
) -> list[Event] | None:
    """A voice's events of one bar of quintuplets, five in the time of four, or None.

    A group is as long as four of the voice's shortest value, five of them as printed, and the
    groups are numbered from ``first_id``. None is given for a voice that is no quintuplets: one
    that, as plain values, fits its bar or is more than five quarters of it. A voice with gaps
    fits it too, but where its last notes begin past the bar's end it is quintuplets all the same.
    """
    ordered = sorted(events, key=lambda each: (each.onset, not each.grace))
    values = [_printed(each).length for each in ordered if not each.grace]
    if not end - start < sum(values, Fraction(0)) <= (end - start) * _FIVE_FOR_FOUR:
        return _quintupled_in_place(ordered, start, end, first_id)
    group = min(values) * 4
    out: list[Event] = []
    cursor = start
    for event in ordered:
        if event.grace:
            out.append(replace(event, onset=cursor, tuplets=()))
            continue
        printed = _printed(event)
        length = printed.length / _FIVE_FOR_FOUR
        tuplets = (Tuplet(first_id + int((cursor - start) / group), 5, 4),)
        out.append(replace(event, onset=cursor, length=length, duration=printed, tuplets=tuplets))
        cursor += length
    return out


def _quintupled_in_place(
    events: Sequence[Event], start: Fraction, end: Fraction, first_id: int
) -> list[Event] | None:
    """The same for a voice that is silent for part of the bar: each note where it was read.

    None is given unless a note begins past the bar's end, all are plain and none is held from
    one group into the next. A grace note at the bar's end leads into the next, and is no such note.
    """
    reach = (end - start) * _FIVE_FOR_FOUR
    notes = [event for event in events if not event.grace]
    if not any(event.onset >= end for event in notes) or any(event.tuplets for event in notes):
        return None
    group = min(event.length for event in notes) * 5
    out = []
    for event in events:
        at = event.onset - start
        number = at // group
        if at + event.length > min((number + 1) * group, reach):
            return None
        tuplets = () if event.grace else (Tuplet(first_id + int(number), 5, 4),)
        onset, length = start + at / _FIVE_FOR_FOUR, event.length / _FIVE_FOR_FOUR
        out.append(replace(event, onset=onset, length=length, tuplets=tuplets))
    return out


def _bar_length(
    order: Sequence[str], held: dict[str, list[_Measure]], index: int, full: Fraction
) -> tuple[Fraction, bool]:
    """How long a measure lasts, and whether it is only part of a bar.

    A full bar lasts what the meter says. An empty measure at a repeat sign is no bar. A first
    measure marked as a pickup keeps its own length, as does a first measure, or one after a
    repeat sign, in which every part holds the same, less than a bar, before a full one. One
    with notes past its end is as long as it holds, unless as plain values they fill it.
    """
    lengths = {m.length for m in held[order[index]]}
    longest = max(lengths, default=Fraction(0))
    if (
        not longest
        and 0 < index < len(order) - 1
        and (
            any(m.repeats_back for m in held[order[index - 1]])
            or any(m.repeats_forward for m in held[order[index + 1]])
        )
    ):
        return Fraction(0), False
    if any(m.last_note >= full and full not in m.written for m in held[order[index]]):
        return longest, True
    if not 0 < longest < full:
        return full, False
    if index == 0 and any(m.implicit for m in held[order[index]]):
        return longest, True
    before = [number for number in order[:index] if any(m.length for m in held[number])]
    opens = not before or any(m.repeats_back for m in held[before[-1]])
    after = order[index + 1] if index + 1 < len(order) else None
    if opens and len(lengths) == 1 and after and max(m.length for m in held[after]) == full:
        return longest, True
    return full, False


def _cut_bars(
    order: Sequence[str], held: dict[str, list[_Measure]], meters: Sequence[TimeSignature]
) -> dict[str, Fraction]:
    """The measures that are each only a part of a bar, and how long each is.

    A repeat or a double bar line inside a bar, as at the end of a section whose next begins
    with a pickup, is read as two measures: each as long as it holds, the two make one bar. The
    piece's last measure stops short too, where it closes and a pickup makes up its bar.
    """
    sounding = []
    for index, number in enumerate(order):
        lengths = {m.length for m in held[number]}
        if max(lengths, default=Fraction(0)):
            sounding.append((index, number, max(lengths)))
    found: dict[str, Fraction] = {}
    pickups = {sounding[0][2]} if sounding else set()
    for (index, first, length), (_, second, rest) in pairwise(sounding):
        divided = any(m.closes or m.repeats_back for m in held[first]) or any(
            m.repeats_forward for m in held[second]
        )
        if divided and first not in found and length + rest == meters[index].bar_length:
            found[first], found[second] = length, rest
            pickups.add(rest)
    if len(sounding) > 1:
        index, last, length = sounding[-1]
        closes = any(m.closes or m.repeats_back for m in held[last])
        if closes and meters[index].bar_length - length in pickups:
            found.setdefault(last, length)
    return found


UNBARRED_LINES = 3
"""The fewest lines of music a page without bar lines is recognised by."""


def _unbarred(
    order: Sequence[str], held: dict[str, list[_Measure]], declared: Sequence[TimeSignature]
) -> bool:
    """Whether the page printed no bar lines: one measure a line, each of its own length.

    An engine then reads each line as one measure and works a meter out of the first
    (``13/4``); held to it, every other line would lose notes or gain rests. A score that
    merely sets one long bar a line keeps its meter: its bars all fill it.
    """
    if len(order) < UNBARRED_LINES:
        return False
    if not all(any(m.opens_line for m in held[number]) for number in order[1:]):
        return False
    lengths = [max((m.length for m in held[number]), default=Fraction(0)) for number in order]
    off = sum(
        1 for length, meter in zip(lengths, declared, strict=True) if length != meter.bar_length
    )
    return off * 2 >= len(order) and len(set(lengths)) > 1


def _prints_no_meter(measures: Sequence[_Measure]) -> bool:
    """Whether the only time signatures are an engine's guesses, marked as not printed."""
    guesses = [measure for measure in measures if measure.time is not None]
    return bool(guesses) and not any(measure.prints_time for measure in guesses)


def _is_free(order: Sequence[str], held: dict[str, list[_Measure]]) -> bool:
    """Whether the bars of a page that prints no meter are each as long as its notes.

    The first exercises of a method are so, whole notes in rows of four, six or eight, and plain
    chant. The bars of music in a meter, printed on a page before, mostly add up to it.
    """
    lengths = Counter(length for number in order if (length := _longest(held[number])))
    if not lengths:
        return False
    usual, count = lengths.most_common(1)[0]
    return usual > LONGEST_BAR or count * 2 <= lengths.total()


def _longest(measures: Sequence[_Measure]) -> Fraction:
    return max((m.length for m in measures), default=Fraction(0))


def _by_their_notes(order: Sequence[str], held: dict[str, list[_Measure]]) -> Grid:
    """Each measure as long as it holds, measured out by a meter of that length."""
    spans: dict[str, tuple[Fraction, Fraction]] = {}
    meters: dict[Fraction, TimeSignature] = {}
    start = Fraction(0)
    for number in order:
        length = _longest(held[number]) or DEFAULT_TIME.bar_length
        meter = _meter_of(length)
        if length.denominator == 1 and all(m.only_wholes for m in held[number]):
            meter = TimeSignature(length.numerator, 1)
        if not meters or meter != list(meters.values())[-1]:
            meters[start] = meter
        spans[number] = (start, start + length)
        start += length
    return Grid(spans, meters)


def _meter_of(length: Fraction) -> TimeSignature:
    if (length * 4).denominator == 1:
        return TimeSignature(int(length * 4), 4)
    if (length * 8).denominator == 1:
        return TimeSignature(int(length * 8), 8)
    return TimeSignature(length.numerator, length.denominator)


def _held_meters(
    order: Sequence[str], held: dict[str, list[_Measure]], declared: Sequence[TimeSignature]
) -> list[TimeSignature]:
    """Each bar's meter: the declared one, or the one its section's bars plainly add up to.

    An engine may not read a time signature's figures at all, but work them out from the bars
    of the whole page: a page that ends one study in 4/4 and holds more bars of the next, in
    2/4, then has its 4/4 declared as 2/4, and every bar of it would be cut in half. The bars
    hold what the page shows. A section runs from one declared change, or one double or final
    bar line, to the next; when most of its bars add up to one length the meter does not, that
    length is its meter. A few misread bars do not make a section's meter.
    """
    chosen = list(declared)
    first = 0
    for index in range(1, len(order) + 1):
        ends = index == len(order) or (
            declared[index] != declared[index - 1] or any(m.closes for m in held[order[index - 1]])
        )
        if ends:
            meter = _section_meter(order[first:index], held, declared[first], first == 0)
            chosen[first:index] = [meter] * (index - first)
            first = index
    return chosen


def _section_meter(
    numbers: Sequence[str], held: dict[str, list[_Measure]], declared: TimeSignature, opening: bool
) -> TimeSignature:
    lengths = Counter(
        max(m.length for m in held[number])
        for place, number in enumerate(numbers)
        if held[number]
        and max(m.length for m in held[number]) > 0
        and not (opening and place == 0 and any(m.implicit for m in held[number]))
    )
    if not lengths:
        return declared
    length, count = lengths.most_common(1)[0]
    if (
        length == declared.bar_length
        or count < 2
        or count < _HELD_SHARE * lengths.total()
        or count <= lengths[declared.bar_length]
    ):
        return declared
    beats = length * declared.denominator
    if beats.denominator == 1:
        return TimeSignature(int(beats), declared.denominator)
    if length.denominator <= 4:
        return TimeSignature(int(length * 4), 4)
    return TimeSignature(length.numerator, length.denominator)


def shared_spans(parts: Sequence[ElementTree.Element]) -> list[tuple[Fraction, Fraction]]:
    """Where each measure of a file begins and ends, counted in order and as written.

    A measure lasts as long as the part that holds most in it, so that a part that holds less,
    or nothing, still goes on with the others. One that is empty in every part lasts what the
    meter says, but for the last, which adds nothing.
    """
    read = [_measures(part) for part in parts]
    count = max((len(each) for each in read), default=0)
    spans: list[tuple[Fraction, Fraction]] = []
    start, time = Fraction(0), DEFAULT_TIME
    for index in range(count):
        held = [each[index] for each in read if index < len(each)]
        time = next((m.time for m in held if m.time is not None), time)
        length = max(m.length for m in held)
        if not length and index < count - 1:
            length = time.bar_length
        spans.append((start, start + length))
        start += length
    return spans


def complete_bars(parts: Sequence[ElementTree.Element]) -> tuple[int, int]:
    """How many measures of a read file hold just what their bar does, and how many there are.

    A reading whose bars add up more often is the better of two readings of one page: an
    engine that misreads a value, a dot or a beam leaves a bar too long or too short.
    """
    bars = grid(parts)
    complete = total = 0
    for part in parts:
        for measure in _measures(part):
            if measure.number in bars.spans:
                start, end = bars.spans[measure.number]
                total += 1
                complete += measure.length == end - start and not bars.overfull(start)
    return complete, total


def _measures(part: ElementTree.Element) -> list[_Measure]:
    divisions, time = 1, None
    found = []
    for measure in part.findall("measure"):
        divisions = int(measure.findtext("attributes/divisions") or divisions)
        time = _time_of(measure) or time
        found.append(
            _Measure(
                measure.get("number", ""),
                time,
                _content(measure, divisions),
                measure.get("implicit") == "yes",
                _closes(measure),
                any(  # where pages are joined, a page's first measure keeps only its time
                    "yes" in (p.get("new-system"), p.get("new-page"))
                    for p in measure.findall("print")
                )
                or measure.find("attributes/time") is not None,
                _repeats(measure, "backward"),
                _repeats(measure, "forward"),
                _written(measure),
                measure.find("note/time-modification") is not None,
                _last_note(measure, divisions),
                _time_of(measure) is not None
                and measure.find("attributes/time[@print-object='no']") is None,
                {note.findtext("type") for note in measure.findall("note")} == {"whole"},
            )
        )
    return found


def _closes(measure: ElementTree.Element) -> bool:
    for barline in measure.findall("barline"):
        if barline.get("location", "right") != "right":
            continue
        if barline.find("repeat") is not None or barline.findtext("bar-style") in _CLOSING_STYLES:
            return True
    return False


def _repeats(measure: ElementTree.Element, direction: str) -> bool:
    return any(repeat.get("direction") == direction for repeat in measure.findall("barline/repeat"))


def _written(measure: ElementTree.Element) -> tuple[Fraction, ...]:
    voices: dict[tuple[str, str], Fraction] = {}
    for note in measure.findall("note"):
        value = _NOTE_VALUES.get(note.findtext("type", ""))
        if value is None or note.find("chord") is not None or note.find("grace") is not None:
            continue
        key = (note.findtext("staff", ""), note.findtext("voice", ""))
        dotted = value * (2 - Fraction(1, 2 ** len(note.findall("dot"))))
        voices[key] = voices.get(key, Fraction(0)) + dotted
    return tuple(voices.values())


def _last_note(measure: ElementTree.Element, divisions: int) -> Fraction:
    """How far into a measure the last of its notes begins, in whole notes."""
    position = last = 0
    for child in measure:
        duration = int(child.findtext("duration") or 0)
        if child.tag == "backup":
            position = max(position - duration, 0)
        elif child.tag == "forward":
            position += duration
        elif child.tag == "note" and child.find("chord") is None:
            if child.find("pitch") is not None and child.find("grace") is None:
                last = max(last, position)
            position += duration
    return Fraction(last, max(divisions, 1) * 4)


def _content(measure: ElementTree.Element, divisions: int) -> Fraction:
    """How far a measure's furthest voice goes, in whole notes."""
    position = furthest = 0
    for child in measure:
        duration = int(child.findtext("duration") or 0)
        if child.tag == "backup":
            position = max(position - duration, 0)
        elif child.tag == "forward" or (child.tag == "note" and child.find("chord") is None):
            position += duration
        furthest = max(furthest, position)
    return Fraction(furthest, max(divisions, 1) * 4)


def _guessed(measures: Sequence[_Measure]) -> TimeSignature:
    """The meter most measures add up to, for a file that declares none."""
    lengths = Counter(m.length for m in measures if m.length > 0 and not m.implicit)
    if any(m.time is not None for m in measures) or not lengths:
        return DEFAULT_TIME
    length = lengths.most_common(1)[0][0]
    if length.denominator <= 4:
        return TimeSignature(int(length * 4), 4)
    return TimeSignature(length.numerator, length.denominator)


def _time_of(measure: ElementTree.Element) -> TimeSignature | None:
    time = measure.find("attributes/time")
    if time is None:
        return None
    beats, unit = time.findtext("beats") or "", time.findtext("beat-type") or ""
    try:
        return TimeSignature(sum(int(part) for part in beats.split("+")), int(unit))
    except ValueError:
        return None


def untupled(events: Sequence[Event], start: Fraction, end: Fraction) -> list[Event]:
    """A voice's events of one bar, as plain notes if the tuplets in it were made up.

    An engine whose bar does not add up, because it took a smudge or a pencilled figure for a
    rest, makes tuplets of the notes around it until it does: eight plain quavers and a
    "rest" become four quavers and three triplets, one of them the rest alone. Or it makes
    them and still falls short: four quavers, a triplet and a triplet of one note. A bar with
    such a tuplet, of one note or of rests only, whose notes as plain values fill it exactly
    where the bar as read does not, is what the page prints, and any rests that needed the
    tuplets are left out. So is a bar with a tuplet that no note value spans, four semiquavers
    as a triplet: a fingering or a bar number read as the figure of a tuplet, over notes that
    are plain. Real tuplets, whole groups, stay as they are.
    """
    sounding = [event for event in events if not event.grace]
    notes = [event for event in sounding if event.notes]
    groups: dict[int, list[Event]] = {}
    for event in sounding:
        if event.tuplets:
            groups.setdefault(event.tuplets[-1].id, []).append(event)
    made_up = any(  # no engraver prints a tuplet of one note, of a rest alone, or of no value
        len(group) == 1
        or not any(each.notes for each in group)
        or not _a_value(sum((each.length for each in group), Fraction(0)))
        for group in groups.values()
    )
    read = sum(event.length for event in sounding)
    if (
        not made_up
        or (len(notes) == len(sounding) and read == end - start)  # the bar adds up as read
        or sum(_printed(event).length for event in notes) != end - start
    ):
        return list(events)
    out: list[Event] = []
    cursor = start
    for event in sorted(events, key=lambda each: (each.onset, not each.grace)):
        if event.grace:
            out.append(replace(event, onset=cursor, tuplets=()))
        elif event.notes:
            printed = _printed(event)
            out.append(
                replace(event, onset=cursor, length=printed.length, duration=printed, tuplets=())
            )
            cursor += printed.length
    return out


def _printed(event: Event) -> Duration:
    """The value a note in a tuplet shows: its note value and dots, without a multiplier.

    An engine that opens one tuplet bracket after another without closing any nests them, and
    a note's length then differs from its written value by a factor the page knows nothing of.
    """
    duration = event.duration
    if event.tuplets and duration.multiplier != 1:
        return Duration(duration.log2, duration.dots)
    return duration


def _a_value(length: Fraction) -> bool:
    """Whether a length is one plain or dotted note value, as a whole tuplet's always is."""
    values = note_values(length)
    return len(values) == 1 and values[0].length == length


def fitted(events: Sequence[Event], end: Fraction) -> list[Event]:
    """A voice's events of one bar, none overlapping the next or running past ``end``.

    A note that would is cut to the longest plain value that fits. One that starts too late,
    and any tuplet that does not fit whole, is left out. Grace notes at the bar's very end, as
    the turn after a trill, take no time and stay.
    """
    ordered = sorted(events, key=lambda event: (event.onset, not event.grace))
    spoilt = {
        event.tuplets[0].id
        for event in ordered
        if event.tuplets and event.onset + event.length > end
    }
    kept = [
        event
        for event in ordered
        if (event.onset < end or (event.grace and event.onset == end))
        and not (event.tuplets and event.tuplets[0].id in spoilt)
    ]
    sounding = [index for index, event in enumerate(kept) if not event.grace]
    result: list[Event | None] = list(kept)
    for here, after in zip(sounding, [*sounding[1:], None], strict=False):
        event = kept[here]
        limit = end if after is None else min(kept[after].onset, end)
        if event.onset + event.length > limit:
            result[here] = _shortened(event, limit)
    return [event for event in result if event is not None]


def with_bars_rest(events: Sequence[Event], start: Fraction, end: Fraction) -> list[Event]:
    """A voice's events of one whole bar, a rest that fills it alone made the rest of the bar.

    A page prints one sign for it whatever the metre, a whole rest in the middle of the bar. An
    engine names that sign by the time it lasts: a half rest in a bar of 2/4, a dotted one in 3/4.
    """
    if len(events) == 1 and events[0].kind is EventKind.REST:
        (rest,) = events
        if (rest.onset, rest.onset + rest.length) == (start, end):
            return [replace(rest, kind=EventKind.MEASURE_REST)]
    return list(events)


def _shortened(event: Event, limit: Fraction) -> Event | None:
    """The event cut to the longest value that ends by ``limit``, or None if there is none."""
    values = [] if event.tuplets else note_values(limit - event.onset)
    if not values:
        return None
    return replace(event, length=values[0].length, duration=values[0])
