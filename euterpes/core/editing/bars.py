"""Bar create, read, update and delete as data (ADR 9 §6, §8).

Each operation returns a plan tagged as one Undo unit and names the bar it touches; a plan
carries its scope (``staff``: None for every staff, or one staff — ADR 9 §6 amended, the
"Bars, every staff" and "Bars, this staff" tools), and :func:`apply_bar_plan` turns a plan
into a new score without touching any text, so the interface can preview it and the text
layer can mirror it (ADR 11). The bar sequence is shared: a this-staff operation moves only
that staff's content and silence fills the rest. The other bars' content is left alone, and
no bar ever changes length.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import Enum
from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.model import Bar, Barline, Event, EventKind, Score, Staff, Voice

NO_BARS = "bars.no-bars"
"""Refusal: the score has no bar to act on yet."""

BAD_INDEX = "bars.no-such-bar"
"""Refusal: the bar named does not exist."""

BAD_STAFF = "bars.no-such-staff"
"""Refusal: the staff named does not exist."""

CANNOT_MOVE = "bars.cannot-move"
"""Refusal: Alt+Left on the first bar, or Alt+Right on the last (ADR 9 §6)."""

LENGTH_MISMATCH = "bars.length-mismatch"
"""Refusal: the two bars are not the same length, so their content cannot swap."""


class BarOp(Enum):
    """Which bar operation a plan carries (ADR 9 §6)."""

    INSERT = "insert"
    """Insert an empty bar, in every staff (Create)."""
    DUPLICATE = "duplicate"
    """Ctrl+D: copy the bar after itself (Update)."""
    MOVE = "move"
    """Alt+Left/Right: swap the bar's content with a neighbour's (Update)."""
    DELETE = "delete"
    """Remove the bar in every staff and close the gap (Delete)."""
    CLEAR = "clear"
    """Clear bar: make it rests, its length unchanged (Update)."""


@dataclass(frozen=True, slots=True)
class BarPlan:
    """One bar operation, as data the interface turns into text edits (ADR 9 §6).

    Attributes:
        op: Which operation it is.
        bar_index: The bar the operation names: the selected bar, or the bar before which
            an insertion lands.
        target_index: Where that bar sits after the operation: one later after a duplicate,
            the neighbour's index after a move, the drop position after a reorder.
        shift: How far the content moves, in bars: -1 or 1 for a move, 0 otherwise.
        staff: The only staff the operation touches, or None for every staff (ADR 9 §6,
            amended: "Bars, every staff" and "Bars, this staff"). The bar sequence stays
            shared; a this-staff operation moves only that staff's content and silence
            fills the rest.
        undo_units: How many Undo units the operation is, always 1 (ADR 9 §6).
    """

    op: BarOp
    bar_index: int
    target_index: int = 0
    shift: int = 0
    staff: int | None = None
    undo_units: int = 1


@dataclass(frozen=True, slots=True)
class BarRefusal:
    """A bar operation the core refuses, with a reason id for the status line."""

    reason_id: str


def insert_bar(score: Score, before: int | None = None) -> BarPlan | BarRefusal:
    """The plan for the barline's ⊕: an empty bar inserted in every staff (ADR 9 §6).

    Args:
        score: The score shown.
        before: The bar index the new bar goes before, or None to add one at the end, as
            the ⊕ after the last bar does.

    Returns:
        The plan, or a refusal when the score has no bar or ``before`` is out of range.
    """
    if not score.bars:
        return BarRefusal(NO_BARS)
    if before is not None and not 0 <= before < len(score.bars):
        return BarRefusal(BAD_INDEX)
    return BarPlan(BarOp.INSERT, len(score.bars) if before is None else before)


def duplicate_bar(score: Score, index: int) -> BarPlan | BarRefusal:
    """The plan for Ctrl+D: a copy of the bar, inserted after it in every staff (ADR 9 §6)."""
    if not score.bars:
        return BarRefusal(NO_BARS)
    if not 0 <= index < len(score.bars):
        return BarRefusal(BAD_INDEX)
    return BarPlan(BarOp.DUPLICATE, index, target_index=index + 1)


def move_bar(score: Score, index: int, step: int) -> BarPlan | BarRefusal:
    """The plan for Alt+Left/Right: the bar's content swaps with a neighbour's (ADR 9 §6).

    Args:
        score: The score shown.
        index: The selected bar.
        step: Bars to move: negative for Alt+Left, positive for Alt+Right.

    Returns:
        The plan, or a refusal when there is no such bar, no neighbour that way, or the
        two bars are not the same length.
    """
    if not score.bars:
        return BarRefusal(NO_BARS)
    target = index + step
    if not 0 <= index < len(score.bars) or not 0 <= target < len(score.bars):
        return BarRefusal(CANNOT_MOVE)
    if score.bars[index].length != score.bars[target].length:
        return BarRefusal(LENGTH_MISMATCH)
    return BarPlan(BarOp.MOVE, index, target_index=target, shift=step)


def delete_bar(score: Score, index: int) -> BarPlan | BarRefusal:
    """The plan for Delete on a bar: it goes from every staff, the gap closes (ADR 9 §6)."""
    if not score.bars:
        return BarRefusal(NO_BARS)
    if not 0 <= index < len(score.bars):
        return BarRefusal(BAD_INDEX)
    return BarPlan(BarOp.DELETE, index)


def clear_bar(score: Score, index: int) -> BarPlan | BarRefusal:
    """The plan for Clear bar: rests through the bar, its length unchanged (ADR 9 §6)."""
    if not score.bars:
        return BarRefusal(NO_BARS)
    if not 0 <= index < len(score.bars):
        return BarRefusal(BAD_INDEX)
    return BarPlan(BarOp.CLEAR, index)


def apply_bar_plan(plan: BarPlan, score: Score) -> Score:
    """Turn a bar plan into a new score, without touching any text (ADR 11).

    The other bars keep their content and length; the staves stay aligned; the ids of the
    events that survive are kept, and anything new (a cleared bar's rests, a duplicate's
    copy) is given a fresh id. The bars are renumbered and repositioned from scratch, so
    indexes and printed numbers stay consistent.

    Args:
        plan: A plan from :func:`insert_bar`, :func:`duplicate_bar`, :func:`move_bar`,
            :func:`delete_bar` or :func:`clear_bar`.
        score: The score the plan was computed from.

    Returns:
        The score with the operation applied.

    Raises:
        ValueError: If the plan names a bar the score has not. The one exception is an
            insertion at the very end, whose index is the bar count.
    """
    at_end = plan.op is BarOp.INSERT and plan.bar_index >= len(score.bars)
    if not at_end and not 0 <= plan.bar_index < len(score.bars):
        raise ValueError(f"the plan names bar {plan.bar_index}, which the score has not")
    if plan.op is BarOp.INSERT:
        return _insert(plan.bar_index, score)
    if plan.op is BarOp.DUPLICATE:
        return _duplicate(plan.bar_index, score)
    if plan.op is BarOp.MOVE:
        return _move(plan.bar_index, plan.target_index, score)
    if plan.op is BarOp.DELETE:
        return _delete(plan.bar_index, score)
    return _clear(plan.bar_index, score)


def _insert(before: int, score: Score) -> Score:
    """An empty bar in every staff; the music from there on moves one bar later (§6)."""
    bars = score.bars
    at_end = before >= len(bars)
    if at_end:
        length = score.time_at(bars[-1].start).bar_length
        start = bars[-1].end
    else:
        length = bars[before].length
        start = bars[before].start
    fresh = Bar(before, 0, start, length, Barline.NORMAL)
    rebuilt = (*bars[:before], fresh, *bars[before:])
    staves = score.staves
    if not at_end:
        staves = tuple(_shift(staff, start, length) for staff in score.staves)
    return _with_bars(score, staves, _rebuilt(rebuilt))


def _duplicate(index: int, score: Score) -> Score:
    """A copy of the bar after itself; the music after it moves one bar later (§6)."""
    bar = score.bars[index]
    shifted = tuple(_shift(staff, bar.end, bar.length) for staff in score.staves)
    next_id = max((e.id for e in score.events()), default=-1) + 1
    staves: list[Staff] = []
    for staff, moved in zip(score.staves, shifted, strict=True):
        voices: list[Voice] = []
        for voice in moved.voices:
            inside = [e for e in voice.events if bar.start <= e.onset < bar.end]
            copies = [
                replace(e, id=next_id + i, onset=e.onset + bar.length) for i, e in enumerate(inside)
            ]
            events = sorted((*voice.events, *copies), key=lambda e: e.onset)
            voices.append(replace(voice, events=tuple(events)))
            next_id += len(copies)
        staves.append(replace(staff, voices=tuple(voices)))
    fresh = Bar(index + 1, 0, bar.end, bar.length, bar.barline)
    return _with_bars(
        score, tuple(staves), _rebuilt((*score.bars[: index + 1], fresh, *score.bars[index + 1 :]))
    )


def _move(index: int, target: int, score: Score) -> Score:
    """Two bars of the same length swap content; the bars themselves do not move (§6)."""
    first, second = score.bars[index], score.bars[target]
    delta = second.start - first.start

    def swap(voice: Voice) -> Voice:
        events = tuple(_swapped(e, first, second, delta) for e in voice.events)
        return replace(voice, events=tuple(sorted(events, key=lambda e: e.onset)))

    staves = tuple(
        replace(staff, voices=tuple(swap(v) for v in staff.voices)) for staff in score.staves
    )
    return _with_bars(score, staves, score.bars)


def _delete(index: int, score: Score) -> Score:
    """The bar goes from every staff; the music after it closes the gap (§6)."""
    bar = score.bars[index]
    staves = tuple(_dropped(staff, bar) for staff in score.staves)
    return _with_bars(score, staves, _rebuilt((*score.bars[:index], *score.bars[index + 1 :])))


def _clear(index: int, score: Score) -> Score:
    """Rests through the bar, one per voice that had music there, length unchanged (§6)."""
    bar = score.bars[index]
    next_id = max((e.id for e in score.events()), default=-1) + 1
    staves: list[Staff] = []
    for staff in score.staves:
        voices: list[Voice] = []
        for voice in staff.voices:
            outside = tuple(e for e in voice.events if not _overlaps(e, bar))
            had_music = any(_overlaps(e, bar) for e in voice.events)
            events = outside
            if had_music:
                rest = Event(
                    next_id, EventKind.REST, bar.start, bar.length, Duration(0, 0, bar.length)
                )
                next_id += 1
                events = tuple(sorted((*outside, rest), key=lambda e: e.onset))
            voices.append(replace(voice, events=events))
        staves.append(replace(staff, voices=tuple(voices)))
    return _with_bars(score, tuple(staves), score.bars)


def _shift(staff: Staff, position: Fraction, delta: Fraction) -> Staff:
    """A staff's voices with every event from ``position`` on moved by ``delta``."""
    voices = tuple(
        replace(
            voice,
            events=tuple(
                replace(e, onset=e.onset + delta) if e.onset >= position else e
                for e in voice.events
            ),
        )
        for voice in staff.voices
    )
    return replace(staff, voices=voices)


def _dropped(staff: Staff, bar: Bar) -> Staff:
    """A staff without the bar's events; straddlers are cut at the bar's start."""
    voices: list[Voice] = []
    for voice in staff.voices:
        events = []
        for event in voice.events:
            if bar.start <= event.onset < bar.end:
                continue
            if event.onset < bar.start < event.end:
                event = replace(event, length=bar.start - event.onset)
            elif event.onset >= bar.end:
                event = replace(event, onset=event.onset - bar.length)
            events.append(event)
        voices.append(replace(voice, events=tuple(events)))
    return replace(staff, voices=tuple(voices))


def _swapped(event: Event, first: Bar, second: Bar, delta: Fraction) -> Event:
    """An event moved to the other bar of a swap; the rest left where they are."""
    if first.start <= event.onset < first.end:
        return replace(event, onset=event.onset + delta)
    if second.start <= event.onset < second.end:
        return replace(event, onset=event.onset - delta)
    return event


def _overlaps(event: Event, bar: Bar) -> bool:
    """Whether an event sounds at all inside a bar."""
    return event.onset < bar.end and event.end > bar.start


def _rebuilt(bars: Sequence[Bar]) -> tuple[Bar, ...]:
    """The bars with indexes, starts and printed numbers counted afresh."""
    base = bars[0].number if bars else 1
    start = Fraction(0)
    counted: list[Bar] = []
    for i, bar in enumerate(bars):
        counted.append(Bar(i, base + i, start, bar.length, bar.barline))
        start += bar.length
    return tuple(counted)


def _with_bars(score: Score, staves: tuple[Staff, ...], bars: tuple[Bar, ...]) -> Score:
    """The score with new staves and bars; the reading of the text is unchanged otherwise."""
    return replace(score, staves=staves, bars=bars)
