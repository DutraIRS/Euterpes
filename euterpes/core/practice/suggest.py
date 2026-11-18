"""From long-term statistics to plain advice on what to practise next.

Each suggestion is a template marked for translation and its numbers, kept apart: the interface
translates the template and fills it in. A template may name ``{part}``, the staff it is about,
which the interface knows the name of; the number is in :attr:`Suggestion.staff`.

A single slip is not a pattern. Kinds of note need a fair number of tries and several mistakes,
and must go wrong clearly more often than the rest of the music; bars need to have gone wrong
in at least two runs.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from euterpes.core.model import Score
from euterpes.core.practice.weakness import (
    ACCIDENTAL,
    CHORD,
    DOTTED,
    FAST,
    KEY_PREFIX,
    LEAP,
    LEDGER,
    SYNCOPATED,
    BarRecord,
    Stats,
    Tally,
)
from euterpes.core.text import N_

MIN_NOTES = 8
"""The fewest notes of one kind that can show a pattern."""
MIN_ERRORS = 3
"""The fewest mistakes on one kind that can show a pattern."""
MIN_RATE = 0.25
"""A kind must go wrong at least this often."""
MIN_GAP = 0.2
"""And at least this much more often than the rest of the music."""
MIN_BAD_RUNS = 2
"""A bar must have gone wrong in at least this many runs."""
MIN_BAR_RATE = 0.3
"""And at least this share of its notes."""
MAX_RANGE = 4
"""The most bars one suggestion to loop covers."""

_KIND_TEXTS = {
    LEAP: N_(
        "Leaps of a sixth or more: {errors} of {notes} notes went wrong. "
        "Practise them slowly, one jump at a time."
    ),
    ACCIDENTAL: N_(
        "Notes with accidentals: {errors} of {notes} went wrong. "
        "Play the passages that have them slowly, naming each accidental."
    ),
    DOTTED: N_("Dotted rhythms: {errors} of {notes} notes went wrong. Count the short note aloud."),
    SYNCOPATED: N_(
        "Syncopated rhythms: {errors} of {notes} notes went wrong. Clap them before you play."
    ),
    FAST: N_(
        "Fast passages (sixteenth notes or shorter): {errors} of {notes} notes went wrong. "
        "Start slowly and speed up a little at a time."
    ),
    LEDGER: N_(
        "Notes on ledger lines: {errors} of {notes} went wrong. "
        "Learn where they lie, one at a time."
    ),
    CHORD: N_("Chords of three notes or more: {errors} of {notes} went wrong."),
}
_SHARPS = N_("Music with {count} sharps in the key: {errors} of {notes} notes went wrong.")
_FLATS = N_("Music with {count} flats in the key: {errors} of {notes} notes went wrong.")
_ONE_SHARP = N_("Music with one sharp in the key: {errors} of {notes} notes went wrong.")
_ONE_FLAT = N_("Music with one flat in the key: {errors} of {notes} notes went wrong.")
_BARS = N_(
    "{part}, bars {first} to {last}: {errors} of {notes} notes went wrong over {runs} runs. "
    "Practise it slowly."
)
_BAR = N_(
    "{part}, bar {first}: {errors} of {notes} notes went wrong over {runs} runs. "
    "Practise it slowly."
)


@dataclass(frozen=True, slots=True)
class Suggestion:
    """One thing to practise.

    Attributes:
        message: The English template, marked with ``N_``, with named fields.
        arguments: The numbers for the fields. ``{part}`` is not among them.
        severity: How much it matters, for ranking: higher is worse.
        staff: The staff to loop, for a suggestion about bars.
        first_bar: The printed number of the first bar to loop, or None if no bars are named.
        last_bar: The printed number of the last bar to loop.
    """

    message: str
    arguments: Mapping[str, int]
    severity: float
    staff: int | None = None
    first_bar: int | None = None
    last_bar: int | None = None

    @property
    def has_bars(self) -> bool:
        """Whether it names bars that can be looped."""
        return self.first_bar is not None and self.last_bar is not None


def suggest(stats: Stats, score: Score | None = None) -> list[Suggestion]:
    """What to practise, the most pressing first.

    Args:
        stats: The counts so far, of one piece or of all.
        score: The piece, when ``stats`` are about it; bars it does not have are not named.
            None gives suggestions about kinds of note only.
    """
    found = _kind_suggestions(stats)
    if score is not None:
        found += _bar_suggestions(stats, score)
    return sorted(found, key=lambda item: -item.severity)


def _kind_suggestions(stats: Stats) -> list[Suggestion]:
    found = []
    for kind, tally in stats.kinds.items():
        rest = stats.total - tally
        weak = (
            tally.notes >= MIN_NOTES
            and tally.errors >= MIN_ERRORS
            and tally.rate >= MIN_RATE
            and tally.rate - rest.rate >= MIN_GAP
        )
        message = _kind_message(kind, tally) if weak else None
        if message is not None:
            template, arguments = message
            severity = tally.errors * (tally.rate - rest.rate)
            found.append(Suggestion(template, arguments, severity))
    return found


def _kind_message(kind: str, tally: Tally) -> tuple[str, dict[str, int]] | None:
    arguments = {"errors": tally.errors, "notes": tally.notes}
    if kind in _KIND_TEXTS:
        return _KIND_TEXTS[kind], arguments
    if not kind.startswith(KEY_PREFIX):
        return None
    try:
        fifths = int(kind.removeprefix(KEY_PREFIX))
    except ValueError:
        return None
    if abs(fifths) == 1:
        return (_ONE_SHARP if fifths > 0 else _ONE_FLAT), arguments
    if fifths == 0:
        return None
    return (_SHARPS if fifths > 0 else _FLATS), {**arguments, "count": abs(fifths)}


def _bar_suggestions(stats: Stats, score: Score) -> list[Suggestion]:
    numbers = {bar.number for bar in score.bars}
    staves = {staff.number for staff in score.staves}
    weak: dict[int, list[int]] = {}
    for (staff, number), record in stats.bars.items():
        if staff in staves and number in numbers and _weak_bar(record):
            weak.setdefault(staff, []).append(number)
    found = []
    for staff, bars in weak.items():
        for group in _ranges(sorted(bars)):
            records = [stats.bars[(staff, number)] for number in group]
            found.append(_range_suggestion(staff, group, records))
    return found


def _weak_bar(record: BarRecord) -> bool:
    return record.bad_runs >= MIN_BAD_RUNS and record.tally.rate >= MIN_BAR_RATE


def _ranges(bars: list[int]) -> list[list[int]]:
    """Runs of consecutive bar numbers, none longer than :data:`MAX_RANGE`."""
    groups: list[list[int]] = []
    for number in bars:
        if groups and number == groups[-1][-1] + 1 and len(groups[-1]) < MAX_RANGE:
            groups[-1].append(number)
        else:
            groups.append([number])
    return groups


def _range_suggestion(staff: int, group: list[int], records: list[BarRecord]) -> Suggestion:
    tally = Tally()
    for record in records:
        tally += record.tally
    arguments = {
        "first": group[0],
        "last": group[-1],
        "errors": tally.errors,
        "notes": tally.notes,
        "runs": max(record.runs for record in records),
    }
    template = _BAR if len(group) == 1 else _BARS
    return Suggestion(
        template, arguments, tally.errors * tally.rate * 1.5, staff, group[0], group[-1]
    )
