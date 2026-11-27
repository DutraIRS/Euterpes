"""Placement legality and the overwrite rules (ADR 9 §4-5, §8).

A stamp places over what is there (§5, overwrite only): the placed note covers its time,
what was there is replaced, the uncovered part of a note becomes a rest, and the bar's
length never changes. Everything here is computed in core and returned as plain data
(ADR 11): the interface draws the verdict, the reason, or the button the refusal names.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from euterpes.core.model import Event, Score

OUTSIDE_SCORE = "place.outside-score"
"""'Not here' reason: the position is outside any bar of the piece (ADR 9 §4)."""

UNKNOWN_STAFF = "place.unknown-staff"
"""'Not here' reason: the staff named does not exist in the score."""

UNKNOWN_VOICE = "place.unknown-voice"
"""'Not here' reason: the staff has no voice of that number (ADR 9 §4)."""

PAST_BAR_END = "overwrite.past-bar-end"
"""Refusal: the note is longer than the space left in its bar (ADR 9 §5)."""

ZERO_LENGTH = "overwrite.zero-length"
"""Refusal: a stamp cannot take a note that lasts no time."""

PASTE_EMPTY = "paste.empty"
"""Refusal: there is nothing in the clipboard to paste (ADR 9 §5)."""

PASTE_OUTSIDE_SCORE = "paste.outside-score"
"""Refusal: the selection start is outside any bar of the piece."""

INSERT_BARS_FIRST = "paste.insert-bars-first"
"""Refusal: the passage does not fit; the button inserts the bars named first (ADR 9 §5)."""


class StampKind(Enum):
    """What a Place tool carries (ADR 9 §3-4)."""

    NOTE = "note"
    REST = "rest"
    TEXT = "text"
    CHORD_SYMBOL = "chord-symbol"


@dataclass(frozen=True, slots=True)
class PlacementTarget:
    """Where a stamp would land, as the interface hit-tested it.

    Attributes:
        onset: The written position of the slot clicked, in whole notes.
        staff_index: The staff clicked, from 0 at the top.
        voice_number: The voice of that staff the click names, 0 for the only voice.
    """

    onset: Fraction
    staff_index: int
    voice_number: int = 0


@dataclass(frozen=True, slots=True)
class PlacementVerdict:
    """Whether a stamp may take the item, with a 'not here' reason when it may not (ADR 9 §4)."""

    ok: bool
    reason_id: str | None = None
    """Why not, as an id the interface localises and shows on the 'not here' pointer."""


@dataclass(frozen=True, slots=True)
class RestFill:
    """A rest that replaces the uncovered part of a note, the bar keeping its length (§5)."""

    onset: Fraction
    length: Fraction


@dataclass(frozen=True, slots=True)
class OverwritePlan:
    """What placing or moving one item over a stretch of a bar replaces (ADR 9 §5).

    The bar's length never changes: the window the item covers plus the rests left behind
    exactly cover what the removed events covered.

    Attributes:
        window_start: Where the placed item begins.
        window_length: How long the placed item is.
        removes: The ids of the events the item covers, fully or partly.
        rests: The uncovered parts of those events, each becoming a rest.
        marks_removed: The ids of removed events that carried marks, texts, dynamics or
            lyrics: the marks fixed to a deleted note go with it (ADR 9 §5).
        undo_units: Each place is one Undo (ADR 9 §4).
    """

    window_start: Fraction
    window_length: Fraction
    removes: tuple[int, ...] = ()
    rests: tuple[RestFill, ...] = ()
    marks_removed: tuple[int, ...] = ()
    undo_units: int = 1

    def replaced_length(self) -> Fraction:
        """The time the plan rewrites: the window plus the rests left behind."""
        return self.window_length + sum((rest.length for rest in self.rests), Fraction(0))


@dataclass(frozen=True, slots=True)
class Refusal:
    """A placement the core refuses, with a reason id for the ghost and status line (§5)."""

    reason_id: str


@dataclass(frozen=True, slots=True)
class Paste:
    """What Copy kept, as plain data: how long the passage runs (ADR 9 §5).

    Attributes:
        length: The passage's written length, in whole notes.
    """

    length: Fraction


@dataclass(frozen=True, slots=True)
class PasteVerdict:
    """Whether a paste fits from the selection start, and how to make it fit (ADR 9 §5).

    Attributes:
        ok: Whether the passage overwrites inside the bars there are.
        reason_id: Why not, as an id the interface localises, or None when it fits.
        insert_bars: How many bars the *Insert N bars first* button adds before the paste,
            0 when the paste fits.
    """

    ok: bool
    reason_id: str | None = None
    insert_bars: int = 0


def may_place(kind: StampKind, target: PlacementTarget, score: Score) -> PlacementVerdict:
    """Whether a stamp of ``kind`` may take the item at ``target`` (ADR 9 §4-5).

    A stamp may touch any slot inside a bar, over existing notes included: placing is
    overwrite (§5). It may not touch a position outside the piece, a staff the score has
    not, or a voice that staff does not carry.

    Args:
        kind: What the armed tool carries.
        target: Where the click lands.
        score: The score shown.

    Returns:
        The verdict, with a 'not here' reason id when the place cannot take the item.
    """
    del kind  # every Place kind may take any slot inside a bar; the length is checked later
    if not 0 <= target.staff_index < len(score.staves):
        return PlacementVerdict(False, UNKNOWN_STAFF)
    if score.bar_at(target.onset) is None:
        return PlacementVerdict(False, OUTSIDE_SCORE)
    staff = score.staves[target.staff_index]
    if not any(v.number == target.voice_number for v in staff.voices):
        return PlacementVerdict(False, UNKNOWN_VOICE)
    return PlacementVerdict(True)


def overwrite_plan(
    events_in_bar: Sequence[Event], start: Fraction, length: Fraction
) -> OverwritePlan | Refusal:
    """What placing one item of ``length`` at ``start`` overwrites in its bar (ADR 9 §5).

    The item covers its time: every event it touches is replaced, and the uncovered part of
    such an event becomes a rest, so the bar's length never changes. A note longer than the
    space left in its bar is refused, with the reason for the ghost. The bar's extent is
    read from ``events_in_bar``, which the interface fills with the events of the bar that
    holds ``start``.

    Args:
        events_in_bar: The events of one bar of one voice, any order.
        start: Where the placed item begins.
        length: How long the placed item is.

    Returns:
        The overwrite plan, or a refusal naming the reason.
    """
    if length <= 0:
        return Refusal(ZERO_LENGTH)
    bar_end = max((e.end for e in events_in_bar), default=start)
    if start < Fraction(0) or start + length > bar_end:
        return Refusal(PAST_BAR_END)
    covered = sorted(
        (e for e in events_in_bar if e.onset < start + length and e.end > start),
        key=lambda e: e.onset,
    )
    return OverwritePlan(
        window_start=start,
        window_length=length,
        removes=tuple(e.id for e in covered),
        rests=_uncovered(covered, start, length),
        marks_removed=tuple(e.id for e in covered if _carries_marks(e)),
    )


def paste_fit(paste: Paste, selection_start: Fraction, score: Score) -> PasteVerdict:
    """Whether a paste overwrites from the selection start without leaving the piece (§5).

    If the passage does not fit, the refusal carries the count of bars the *Insert N bars
    first* button adds: whole bars are the only way to make room, there being no Insert
    (push) mode (ADR 9 §5).

    Args:
        paste: What Copy kept.
        selection_start: Where the paste begins, the start of the selection.
        score: The score shown.

    Returns:
        The verdict, with the bar count in the refusal data when it does not fit.
    """
    if paste.length <= 0:
        return PasteVerdict(False, PASTE_EMPTY)
    if score.bar_at(selection_start) is None:
        return PasteVerdict(False, PASTE_OUTSIDE_SCORE)
    available = score.length - selection_start
    if paste.length <= available:
        return PasteVerdict(True)
    overage = paste.length - available
    meter = score.time_at(score.bars[-1].start).bar_length
    return PasteVerdict(False, INSERT_BARS_FIRST, -(-overage // meter))


def _uncovered(covered: Sequence[Event], start: Fraction, length: Fraction) -> tuple[RestFill, ...]:
    """The parts of the covered events the placed item does not cover, as rests (§5)."""
    window_end = start + length
    rests: list[RestFill] = []
    for event in covered:
        if event.onset < start:
            rests.append(RestFill(event.onset, start - event.onset))
        if event.end > window_end:
            rests.append(RestFill(window_end, event.end - window_end))
    return tuple(rests)


def _carries_marks(event: Event) -> bool:
    """Whether an event carries anything fixed to it that dies with the note (§5)."""
    return bool(
        event.articulations
        or event.dynamic
        or event.hairpin_start
        or event.hairpin_end
        or event.texts
        or event.lyrics
        or event.pedal
        or event.trill_span
    )
