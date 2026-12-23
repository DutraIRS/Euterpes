"""Triplets the page shows by its beams alone.

Once a passage of triplets is under way, or from its start, many editions leave out the 3. The
recogniser then reads plain notes, and nothing in them is wrong but their length: twelve quavers
in a bar of common time. The beams show it. Under a metre that counts crotchets a beam joins the
notes of whole beats, so three quavers alone under one are a beat: a triplet.

Three quavers under a beam are plain where the metre counts quavers, or where a rest or another
note makes up their beat. So the bar has the last word: it must come out whole.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from euterpes.omr_made_up import (
    AROUND,
    FEWEST,
    Beams,
    Chord,
    bars_of,
    counting_beats,
    length_of,
    of_rhythm,
)

BEAT = Fraction(1, 4)
GROUPS = 3
"""The fewest beams of three that make a bar one of triplets with no other bar to tell."""
ASTRAY = 6
"""One note in this many may seem to be under a beam that runs on into the next three. Of notes
in pairs one in three is, and of notes in fours every one."""


@dataclass(slots=True)
class _Bar:
    """A bar, how long it is, and what its notes in threes would be as triplets."""

    length: Fraction
    triplets: dict[int, Any]
    tripled: Fraction
    """How long it is with them."""
    struck: int
    """How many of them there are, those struck together counted as one."""
    beamed: int
    """How many of those stand under a beam that joins three."""
    doubtful: bool
    """Whether a beam seems to run from one three on into the next."""


def with_triplets_beamed(voice: Sequence[Any], chords: Sequence[Chord], beams: Beams) -> list[Any]:
    """A page's symbols of one part, notes beamed in threes made triplets where that fills the bar.

    Args:
        voice: The symbols, in homr's order.
        chords: The same, those that begin together in one list.
        beams: The place of each note in its beam; a note whose beam is not known is left out.
    """
    bars = [
        _bar(chords_in_it, beams if in_beats else {})
        for chords_in_it, in_beats in zip(bars_of(chords), counting_beats(chords), strict=True)
    ]
    made = {index for index in range(len(bars)) if _plainly_of_triplets(bars, index)}
    asked = [index for index, bar in enumerate(bars) if bar.triplets and index not in made]
    if len(made) < FEWEST:  # one alone is made out by the bars around it, and speaks for no other
        made, asked = {index for index in made if _follows(bars, index, ())}, []
    while following := [index for index in asked if _follows(bars, index, made)]:
        made.update(following)
        asked = [index for index in asked if index not in made]
    new = {key: symbol for index in made for key, symbol in bars[index].triplets.items()}
    return [new.get(id(symbol), symbol) for symbol in voice]


def _bar(chords: Sequence[Chord], beams: Beams) -> _Bar:
    triplets, struck, beamed, doubtful = _in_threes(chords, beams)
    tripled = [[triplets.get(id(note), note) for note in chord] for chord in chords]
    return _Bar(length_of(chords), triplets, length_of(tripled), struck, beamed, doubtful)


def _plainly_of_triplets(bars: Sequence[_Bar], at: int) -> bool:
    """Whether a bar's beams alone say so: nearly all of three, and whole beats only with them."""
    bar = bars[at]
    if (
        bar.doubtful
        or bar.beamed < 3 * GROUPS
        or 4 * bar.beamed < 3 * bar.struck
        or bar.tripled % BEAT
    ):
        return False
    around = bars[max(at - AROUND, 0) : at + AROUND + 1]
    plain = Counter(other.length for other in around if not other.beamed)
    return plain[bar.length] < 2  # bars with no three in them, as long as this one is as it stands


def _follows(bars: Sequence[_Bar], at: int, made: Collection[int]) -> bool:
    """Whether triplets make a bar as long as the bars around it that are settled."""
    around = range(max(at - AROUND, 0), min(at + AROUND + 1, len(bars)))
    lengths = Counter(
        bars[index].tripled if index in made else bars[index].length
        for index in around
        if index in made or not bars[index].beamed
    )
    length, count = lengths.most_common(1)[0] if lengths else (Fraction(0), 0)
    return count >= FEWEST and bars[at].tripled == length != bars[at].length


def _in_threes(bar: Sequence[Chord], beams: Beams) -> tuple[dict[int, Any], int, int, bool]:
    """The notes of a bar that can stand in threes, as triplets, and what the beams say of it.

    That is how many are struck, one by one or together, how many of those are beamed so, and
    whether a beam speaks against it.

    Worn beams come apart and stems are missed, so a three may be seen as two and one. But no
    beam goes from one three on into the next, as that of a pair or of four does: but for one
    that seems to, where a note was taken for the one beside it.
    """
    found: dict[int, Any] = {}
    struck, beamed, doubtful = 0, 0, False
    for run in _runs(bar):
        if len(run) % 3 or not (run[0][0].get_duration().fraction * 3) % BEAT:
            continue
        seen = [[beams[id(note)] for note in chord if id(note) in beams] for chord in run]
        spans = [(index - each[0][0], each[0][1]) for index, each in enumerate(seen) if each]
        across = sum(first % 3 + size > 3 for first, size in spans)
        if across * ASTRAY > len(spans):
            continue
        doubtful |= across > 0
        found.update((id(note), _in_a_triplet(note)) for chord in run for note in chord)
        struck += len(run)
        beamed += sum(size == 3 for _first, size in spans)
    return found, struck, beamed, doubtful


def _runs(bar: Sequence[Chord]) -> list[list[Chord]]:
    """The notes and chords of one plain short value that follow each other on one staff."""
    runs: list[list[Chord]] = []
    going: dict[str, list[Chord]] = {}
    for chord in bar:
        for staff in dict.fromkeys(note.position for note in chord):
            own = [note for note in chord if note.position == staff]
            short = [note for note in own if _is_short(note)]
            values = {note.rhythm for note in short}
            run = going.pop(staff, None)
            if len(values) != 1:
                continue
            if run is None or len(short) < len(own) or run[0][0].rhythm not in values:
                run = []
                runs.append(run)
            run.append(short)
            going[staff] = run
    return runs


def _is_short(note: Any) -> bool:
    return note.rhythm in ("note_8", "note_16", "note_32")


def _in_a_triplet(note: Any) -> Any:
    return of_rhythm(note, f"note_{int(note.rhythm.removeprefix('note_')) * 3 // 2}")
