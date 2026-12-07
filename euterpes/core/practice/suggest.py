"""From long-term statistics to plain advice on what to practice next.

Each suggestion is a template marked for translation and its numbers, kept apart: the interface
translates the template and fills it in. A template may name ``{part}``, the staff it is about,
which the interface knows the name of; the number is in :attr:`Suggestion.staff`.

A single slip is not a pattern. Kinds of note need a fair number of tries and several mistakes,
and must go wrong clearly more often than the rest of the music; bars need to have gone wrong
in at least two runs.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from euterpes.core.model import Score
from euterpes.core.practice.weakness import (
    ACCIDENTAL,
    CHORD,
    DOTTED,
    EARLY,
    FAST,
    KEY_PREFIX,
    LATE,
    LEAP,
    LEDGER,
    SYNCOPATED,
    BarRecord,
    Stats,
    Tally,
)
from euterpes.core.text import NP_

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
MIN_TIMING_ERRORS = 5
"""The fewest early or late notes that can show a habit of rushing or dragging."""
MIN_TIMING_RATE = 0.25
"""And at least this share of the notes played."""
MIN_PART_NOTES = 16
"""The fewest notes of a part that can show it is weaker than the others."""
PART_RATIO = 2.0
"""A part must go wrong at least this many times as often as the others together."""

# Counted by {notes}, so that every language can make the notes agree with their number; the
# sharps and flats of a key are counted by {count}.
_KIND_TEXTS = {
    LEAP: NP_(
        "Leaps of a sixth or more: {errors} of {notes} note went wrong. "
        "Practice them slowly, one jump at a time.",
        "Leaps of a sixth or more: {errors} of {notes} notes went wrong. "
        "Practice them slowly, one jump at a time.",
    ),
    ACCIDENTAL: NP_(
        "Notes with accidentals: {errors} of {notes} went wrong. "
        "Play the passages that have them slowly, naming each accidental.",
        "Notes with accidentals: {errors} of {notes} went wrong. "
        "Play the passages that have them slowly, naming each accidental.",
    ),
    DOTTED: NP_(
        "Dotted rhythms: {errors} of {notes} note went wrong. Count the short note aloud.",
        "Dotted rhythms: {errors} of {notes} notes went wrong. Count the short note aloud.",
    ),
    SYNCOPATED: NP_(
        "Syncopated rhythms: {errors} of {notes} note went wrong. Clap them before you play.",
        "Syncopated rhythms: {errors} of {notes} notes went wrong. Clap them before you play.",
    ),
    FAST: NP_(
        "Fast passages (sixteenth notes or shorter): {errors} of {notes} note went wrong. "
        "Start slowly and speed up a little at a time.",
        "Fast passages (sixteenth notes or shorter): {errors} of {notes} notes went wrong. "
        "Start slowly and speed up a little at a time.",
    ),
    LEDGER: NP_(
        "Notes on ledger lines: {errors} of {notes} went wrong. "
        "Learn where they lie, one at a time.",
        "Notes on ledger lines: {errors} of {notes} went wrong. "
        "Learn where they lie, one at a time.",
    ),
    CHORD: NP_(
        "Chords of three notes or more: {errors} of {notes} went wrong.",
        "Chords of three notes or more: {errors} of {notes} went wrong.",
    ),
}
_SHARPS = NP_(
    "Music with {count} sharp in the key: {errors} of {notes} notes went wrong.",
    "Music with {count} sharps in the key: {errors} of {notes} notes went wrong.",
)
_FLATS = NP_(
    "Music with {count} flat in the key: {errors} of {notes} notes went wrong.",
    "Music with {count} flats in the key: {errors} of {notes} notes went wrong.",
)
_ONE_SHARP = NP_(
    "Music with one sharp in the key: {errors} of {notes} note went wrong.",
    "Music with one sharp in the key: {errors} of {notes} notes went wrong.",
)
_ONE_FLAT = NP_(
    "Music with one flat in the key: {errors} of {notes} note went wrong.",
    "Music with one flat in the key: {errors} of {notes} notes went wrong.",
)
_RUSHED = NP_(
    "Playing ahead of the beat: {errors} of {notes} note came early. "
    "Practice with the metronome, and listen for each beat.",
    "Playing ahead of the beat: {errors} of {notes} notes came early. "
    "Practice with the metronome, and listen for each beat.",
)
_DRAGGED = NP_(
    "Playing behind the beat: {errors} of {notes} note came late. "
    "Practice with the metronome, a little slower, and speed up step by step.",
    "Playing behind the beat: {errors} of {notes} notes came late. "
    "Practice with the metronome, a little slower, and speed up step by step.",
)
_ONE_PART = NP_(
    "{part} goes wrong more than the other parts: {errors} of {notes} note. "
    "Practice it alone first.",
    "{part} goes wrong more than the other parts: {errors} of {notes} notes. "
    "Practice it alone first.",
)
_BARS = NP_(
    "{part}, bars {first} to {last}: {errors} of {notes} note went wrong over {runs} runs. "
    "Practice it slowly.",
    "{part}, bars {first} to {last}: {errors} of {notes} notes went wrong over {runs} runs. "
    "Practice it slowly.",
)
_BAR = NP_(
    "{part}, bar {first}: {errors} of {notes} note went wrong over {runs} runs. "
    "Practice it slowly.",
    "{part}, bar {first}: {errors} of {notes} notes went wrong over {runs} runs. "
    "Practice it slowly.",
)


@dataclass(frozen=True, slots=True)
class Suggestion:
    """One thing to practice.

    Attributes:
        message: The English template, marked with ``N_``, with named fields.
        arguments: The numbers for the fields. ``{part}`` is not among them.
        severity: How much it matters, for ranking: higher is worse.
        staff: The staff to loop, for a suggestion about bars.
        first_bar: The printed number of the first bar to loop, or None if no bars are named.
        last_bar: The printed number of the last bar to loop.
        plural: For a counted message, its English plural; ``message`` is then the singular,
            and ``arguments[counted]`` the number it is counted by.
        counted: Which of the arguments a counted message is counted by.
    """

    message: str
    arguments: Mapping[str, int]
    severity: float
    staff: int | None = None
    first_bar: int | None = None
    last_bar: int | None = None
    plural: str = ""
    counted: str = "notes"

    def words(
        self,
        part: str,
        gettext: Callable[[str], str] = lambda text: text,
        ngettext: Callable[[str, str, int], str] | None = None,
    ) -> str:
        """The suggestion in words, naming ``part``, through the translators given (or English)."""
        if self.plural:
            count = self.arguments[self.counted]
            if ngettext is None:
                template = self.message if count == 1 else self.plural
            else:
                template = ngettext(self.message, self.plural, count)
        else:
            template = gettext(self.message)
        return template.format(part=part, **self.arguments)

    @property
    def has_bars(self) -> bool:
        """Whether it names bars that can be looped."""
        return self.first_bar is not None and self.last_bar is not None


def suggest(stats: Stats, score: Score | None = None) -> list[Suggestion]:
    """What to practice, the most pressing first.

    Args:
        stats: The counts so far, of one piece or of all.
        score: The piece, when ``stats`` are about it; bars it does not have are not named.
            None gives suggestions about kinds of note only.
    """
    found = _kind_suggestions(stats) + _timing_suggestions(stats)
    if score is not None:
        found += _bar_suggestions(stats, score) + _part_suggestions(stats, score)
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
            (singular, plural), arguments = message
            severity = tally.errors * (tally.rate - rest.rate)
            counted = "count" if "count" in arguments else "notes"
            found.append(Suggestion(singular, arguments, severity, plural=plural, counted=counted))
    return found


def _timing_suggestions(stats: Stats) -> list[Suggestion]:
    """A habit of playing early or late, of the notes that were played at all."""
    found = []
    for kind, (singular, plural) in ((EARLY, _RUSHED), (LATE, _DRAGGED)):
        tally = stats.kinds.get(kind, Tally())
        if (
            tally.notes >= MIN_NOTES
            and tally.errors >= MIN_TIMING_ERRORS
            and tally.rate >= MIN_TIMING_RATE
        ):
            arguments = {"errors": tally.errors, "notes": tally.notes}
            severity = tally.errors * tally.rate
            found.append(Suggestion(singular, arguments, severity, plural=plural))
    return found


def _part_suggestions(stats: Stats, score: Score) -> list[Suggestion]:
    """A staff that goes wrong clearly more often than the others, which to practice alone."""
    numbers = {bar.number for bar in score.bars}
    tallies: dict[int, Tally] = {staff.number: Tally() for staff in score.staves}
    for (staff, number), record in stats.bars.items():
        if staff in tallies and number in numbers:
            tallies[staff] += record.tally
    if len(tallies) < 2:
        return []
    found = []
    for staff, tally in tallies.items():
        others = Tally()
        for other, each in tallies.items():
            if other != staff:
                others += each
        if (
            tally.notes >= MIN_PART_NOTES
            and others.notes >= MIN_PART_NOTES
            and tally.errors >= MIN_ERRORS
            and tally.rate >= MIN_RATE
            and tally.rate >= PART_RATIO * others.rate
            and tally.rate - others.rate >= MIN_GAP
        ):
            arguments = {"errors": tally.errors, "notes": tally.notes}
            severity = tally.errors * (tally.rate - others.rate)
            singular, plural = _ONE_PART
            found.append(Suggestion(singular, arguments, severity, staff, plural=plural))
    return found


def _kind_message(kind: str, tally: Tally) -> tuple[tuple[str, str], dict[str, int]] | None:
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
    singular, plural = _BAR if len(group) == 1 else _BARS
    severity = tally.errors * tally.rate * 1.5
    return Suggestion(singular, arguments, severity, staff, group[0], group[-1], plural=plural)
