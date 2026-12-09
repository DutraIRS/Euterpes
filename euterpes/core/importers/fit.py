"""Holding each bar of a read page to its time signature.

A recognition engine often reads one value wrong, leaves a bar out of one part, or misses the
time signature. Taken as written, every later bar of that part would then stand off its place,
and the staves would drift apart. Instead every part is laid on one grid of bars, found by the
bars' numbers: each is as long as the meter says, what runs over is cut short or left out, and
what is missing is a rest.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from xml.etree import ElementTree

from euterpes.core.importers.notate import note_values
from euterpes.core.model import DEFAULT_TIME, Event, TimeSignature


@dataclass(frozen=True, slots=True)
class Grid:
    """Where the bars of a read file go.

    Attributes:
        spans: Each bar's start and end, by its number.
        meters: Where each time signature begins.
    """

    spans: dict[str, tuple[Fraction, Fraction]]
    meters: dict[Fraction, TimeSignature]


@dataclass(frozen=True, slots=True)
class _Measure:
    number: str
    time: TimeSignature | None
    """The time signature in force in its part, if one was declared."""
    length: Fraction
    """How much it holds."""
    implicit: bool


def grid(parts: Sequence[ElementTree.Element]) -> Grid:
    """The bars of a partwise score, shared by its parts.

    A bar's meter is the one most parts declare for it. A file that declares none is given the
    meter most of its bars add up to. A first bar marked as a pickup keeps its own length.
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
    spans: dict[str, tuple[Fraction, Fraction]] = {}
    meters: dict[Fraction, TimeSignature] = {}
    start = Fraction(0)
    for index, number in enumerate(order):
        if times[number]:
            meter = times[number].most_common(1)[0][0]
        if not meters or meter != list(meters.values())[-1]:
            meters[start] = meter
        length = meter.bar_length
        if index == 0 and any(m.implicit for m in held[number]):
            length = min(max(m.length for m in held[number]), length) or length
        spans[number] = (start, start + length)
        start += length
    return Grid(spans, meters)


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
    spans = grid(parts).spans
    complete = total = 0
    for part in parts:
        for measure in _measures(part):
            if measure.number in spans:
                start, end = spans[measure.number]
                total += 1
                complete += measure.length == end - start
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
            )
        )
    return found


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


def fitted(events: Sequence[Event], end: Fraction) -> list[Event]:
    """A voice's events of one bar, none overlapping the next or running past ``end``.

    A note that would is cut to the longest plain value that fits. One that starts too late,
    and any tuplet that does not fit whole, is left out.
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
        if event.onset < end and not (event.tuplets and event.tuplets[0].id in spoilt)
    ]
    sounding = [index for index, event in enumerate(kept) if not event.grace]
    result: list[Event | None] = list(kept)
    for here, after in zip(sounding, [*sounding[1:], None], strict=False):
        event = kept[here]
        limit = end if after is None else min(kept[after].onset, end)
        if event.onset + event.length > limit:
            result[here] = _shortened(event, limit)
    return [event for event in result if event is not None]


def _shortened(event: Event, limit: Fraction) -> Event | None:
    """The event cut to the longest value that ends by ``limit``, or None if there is none."""
    values = [] if event.tuplets else note_values(limit - event.onset)
    if not values:
        return None
    return replace(event, length=values[0].length, duration=values[0])
