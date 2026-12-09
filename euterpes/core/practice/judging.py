"""Judgements of played notes, and the figures of a practice run."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import Enum


class Verdict(Enum):
    """How a note was played."""

    CORRECT = "correct"
    """The right pitch, on time."""
    EARLY = "early"
    """The right pitch, too early."""
    LATE = "late"
    """The right pitch, too late."""
    WRONG = "wrong"
    """A pitch that was not expected there."""
    MISSED = "missed"
    """An expected note that was not played in time."""
    SHORT = "short"
    """A note let go well before its end."""
    LONG = "long"
    """A note held well past its end, into the next note or a rest."""


LENGTHS = frozenset({Verdict.SHORT, Verdict.LONG})
"""The verdicts on how long a note was held: a second verdict on a note already found."""

_WEIGHT = {
    Verdict.CORRECT: 0,
    Verdict.SHORT: 1,
    Verdict.LONG: 1,
    Verdict.EARLY: 1,
    Verdict.LATE: 1,
    Verdict.MISSED: 2,
    Verdict.WRONG: 3,
}


def worse(first: Verdict, second: Verdict) -> Verdict:
    """The worse of two verdicts: wrong is worst, then missed, then early or late."""
    return second if _WEIGHT[second] > _WEIGHT[first] else first


@dataclass(frozen=True, slots=True)
class Attempt:
    """A note the player played.

    Attributes:
        pitch: Its MIDI number.
        position: When it was played, in performance seconds at the written tempo, with the
            delay of the input already taken off.
    """

    pitch: int
    position: float


@dataclass(frozen=True, slots=True)
class Judgement:
    """What a follower made of a played note, or of an expected note that was not played.

    Attributes:
        verdict: How it went.
        pitch: The MIDI number played, or the one expected for a missed note.
        position: Where it was played, or where it was due for a missed note.
        event_id: The written event it concerns, or None for a wrong note far from any.
        offset: For a matched note, how many seconds of real time it came after its due time;
            negative when early.
    """

    verdict: Verdict
    pitch: int
    position: float
    event_id: int | None = None
    offset: float = 0.0


@dataclass(frozen=True, slots=True)
class Summary:
    """How a practice run went.

    Attributes:
        correct: Expected notes played on time.
        early: Expected notes played early.
        late: Expected notes played late.
        wrong: Played notes that matched nothing expected.
        missed: Expected notes that were not played.
        expected: How many notes the part has in all.
        short: Notes found that were let go too soon; counted among the found as well.
        long: Notes found that were held too long; counted among the found as well.
        stood_in: Wrong notes played in place of an expected note that never came: counted
            among the wrong, and not as missed, so one mistake counts once.
    """

    correct: int = 0
    early: int = 0
    late: int = 0
    wrong: int = 0
    missed: int = 0
    expected: int = 0
    short: int = 0
    long: int = 0
    stood_in: int = 0

    @property
    def found(self) -> int:
        """Expected notes that were played, on time or not."""
        return self.correct + self.early + self.late

    @property
    def accuracy(self) -> float:
        """The share of right notes, with wrong notes counting against: from 0 to 1.

        A note found but held too short or too long counts half. A wrong note in place of an
        expected one counts once, as that note not found.
        """
        attempts = self.expected + self.wrong - self.stood_in
        right = self.found - (self.short + self.long) / 2
        return right / attempts if attempts else 0.0

    @property
    def on_time(self) -> float:
        """The share of the notes found that came on time: from 0 to 1."""
        return self.correct / self.found if self.found else 0.0

    @property
    def perfect(self) -> bool:
        """Whether every note was right, in time and held its length, with nothing wrong."""
        return (
            self.expected > 0
            and self.correct == self.expected
            and not (self.wrong or self.short or self.long)
        )


def summarise(judgements: Iterable[Judgement], expected: int, stood_in: int = 0) -> Summary:
    """Count the verdicts of a run in which ``expected`` notes were due."""
    return counted(Counter(judgement.verdict for judgement in judgements), expected, stood_in)


def counted(counts: Mapping[Verdict, int], expected: int, stood_in: int = 0) -> Summary:
    """The figures of a run from how many times each verdict was given.

    ``stood_in`` is how many of the wrong notes were played in place of a note never found
    (:attr:`Summary.stood_in`).
    """
    return Summary(
        stood_in=stood_in,
        correct=counts.get(Verdict.CORRECT, 0),
        early=counts.get(Verdict.EARLY, 0),
        late=counts.get(Verdict.LATE, 0),
        wrong=counts.get(Verdict.WRONG, 0),
        missed=counts.get(Verdict.MISSED, 0),
        expected=expected,
        short=counts.get(Verdict.SHORT, 0),
        long=counts.get(Verdict.LONG, 0),
    )


def marks(judgements: Iterable[Judgement]) -> dict[int, Verdict]:
    """The worst verdict of each written event, for colouring the score."""
    found: dict[int, Verdict] = {}
    for judgement in judgements:
        if judgement.event_id is not None:
            before = found.get(judgement.event_id)
            found[judgement.event_id] = (
                judgement.verdict if before is None else worse(before, judgement.verdict)
            )
    return found
