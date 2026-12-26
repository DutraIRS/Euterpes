r"""Which notes a page joins when an older LilyPond engraved it.

The true ``.ly`` says nothing of most beams: they are drawn by the metre, and LilyPond changed how
in 2.11.58, 2.11.64, 2.12.2 and 2.14. The published PDFs were made by the version of their day,
which each PDF names as its creator, so the truth has to be beamed by the rules of that version.
Euterpes itself beams as LilyPond 2.14 and later do.

Nothing here looks at what the reader made of the page: the version comes from the PDF, the rules
from LilyPond's documentation and sources, the notes from the true ``.ly``. Where a rule cannot be
told, :func:`printed_beams` says why, and the piece's beams are left out of the count by name.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from fractions import Fraction

from euterpes.core.engraving.metre_beams import place_in_bar
from euterpes.core.engraving.notation import Metre, beamable, score_beams
from euterpes.core.model import BeamMark, Event, Score, TimeSignature

Version = tuple[int, int, int]
Table = dict[tuple[int, int], dict[Fraction | None, frozenset[Fraction]]]
"""For a metre, the places in the bar where a beam ends: by its note's length, or for any (None)."""

MODERN: Version = (2, 14, 0)
"""From here on LilyPond beams as Euterpes does."""

EIGHTH = Fraction(1, 8)


def _table(rows: dict[str, dict[str, str]]) -> Table:
    """A table from its written form: ``{"3/4": {"1/16": "1/4 1/2"}}``, ``any`` for any length."""
    return {
        (int(over), int(under)): {
            None if length == "any" else Fraction(length): frozenset(map(Fraction, places.split()))
            for length, places in by_length.items()
        }
        for metre, by_length in rows.items()
        for over, under in [metre.split("/")]
    }


def _every(step: Fraction, bar: Fraction) -> str:
    """Every place in a bar that is a multiple of a length."""
    return " ".join(str(step * count) for count in range(1, int(bar / step)))


_FOUR_FOUR = {
    "any": "1/2",
    "1/12": "1/4 3/4",
    "1/16": "1/4 3/4",
    "1/32": "1/8 1/4 3/8 5/8 3/4 7/8",
}
_THREE_FOUR = {"any": "3/4", "1/16": "1/4 1/2", "1/32": "1/8 1/4 3/8 1/2 5/8"}
_THREE_EIGHT = {"any": "3/8"}
_FOUR_EIGHT = {"any": "1/4", "1/32": "1/8 3/8"}
_FOUR_SIXTEEN = {"any": "1/8"}

_EARLY = _table(
    {
        "3/2": {
            "any": "1/2 1",
            "1/16": "1/4 1/2 3/4 5/4",
            "1/32": "1/8 1/4 3/8 1/2 5/8 3/4 7/8 9/8 5/4 11/8",
        },
        "3/4": _THREE_FOUR,
        "3/8": _THREE_EIGHT,
        "4/4": _FOUR_FOUR,
        "2/4": {"any": "1/4", "1/32": "1/8 3/8"},
        "4/8": _FOUR_EIGHT,
        "4/16": _FOUR_SIXTEEN,
        "6/8": {"any": "3/8", "1/32": "1/8 1/4 1/2 5/8"},
        "9/8": {"any": "3/8 3/4", "1/32": "1/8 1/4 1/2 5/8 7/8 1 9/8"},
        "12/8": {"any": "3/8 3/4 9/8", "1/32": "1/8"},
    }
)
"""LilyPond 2.6 to 2.11.63."""

_COMPOUND = {f"{count}/8": {"1/32": _every(EIGHTH, Fraction(count, 8))} for count in (6, 9, 12)}

_LATER = {
    **_EARLY,
    **_table(_COMPOUND),
}
"""LilyPond 2.11.64 to 2.12.1: compound metres count their beats, not a list of places."""

_LAST = _table(
    {
        "2/2": {"1/32": "1/4 1/2 3/4"},
        "3/2": {
            "1/16": _every(Fraction(1, 4), Fraction(3, 2)),
            "1/32": _every(EIGHTH, Fraction(3, 2)),
        },
        "2/4": {"1/32": _every(EIGHTH, Fraction(1, 2))},
        "3/4": _THREE_FOUR,
        "3/8": _THREE_EIGHT,
        "4/4": _FOUR_FOUR,
        "4/8": _FOUR_EIGHT,
        "4/16": _FOUR_SIXTEEN,
        **_COMPOUND,
    }
)
"""LilyPond 2.12.2 and 2.12.3."""

_GROUPS = {(5, 8): (3, 2), (8, 8): (3, 3, 2), (6, 8): (3, 3), (9, 8): (3,) * 3, (12, 8): (3,) * 4}
"""The beats of the metres that do not count single notes, from LilyPond 2.11.58 on."""


@dataclass(frozen=True)
class OldRule:
    r"""How a version of LilyPond before 2.14 ends the beams of the metre.

    Attributes:
        table: The places where a beam ends, by metre and by the length of its notes.
        grouped: Whether metres are looked up by their time signature and fall back on their
            groups of beats; before, by the beats of ``beatLength`` in the bar.
        beat: The length ``\set beatLength`` gives, None for the metre's own.
    """

    table: Table
    grouped: bool
    beat: Fraction | None = None

    def ends(self, place: Fraction, length: Fraction, time: TimeSignature) -> bool:
        """Whether a beam with a note of this length must end at a place in the bar."""
        beat = self.beat or Fraction(1, time.denominator)
        metre = (time.numerator, time.denominator)
        if not self.grouped:
            metre = (round(time.bar_length / beat), beat.denominator)
        listed = self.table.get(metre, {})
        places = listed.get(length, frozenset()) | listed.get(None, frozenset())
        if place == 0 or places:
            return place == 0 or place in places
        groups = _GROUPS.get(metre) if self.grouped else None
        if groups and sum(groups) * beat == time.bar_length:
            return place / beat in {sum(groups[:count]) for count in range(1, len(groups) + 1)}
        return place % beat == 0

    def __call__(self, run: Sequence[Event], score: Score) -> list[list[Event]]:
        r"""The beams of notes that follow one another, each shorter than a crotchet.

        A beam ends before a note where its shortest note so far, or the new one, asks for it;
        what is joined stays joined. ``\noBeam`` or a bar line where no beam would end leaves
        the notes before it with their flags.
        """
        groups: list[list[Event]] = []
        beam: list[Event] = []
        shortest = EIGHTH
        for event in run:
            place, time = place_in_bar(event, score), score.time_at(event.onset)
            due = self.ends(place, shortest, time)
            apart = event.beam is BeamMark.OFF or event.onset in score.lines_at
            if beam and (apart or due or self.ends(place, event.length, time)):
                groups.append(beam if due or not apart else [])
                beam, shortest = [], EIGHTH
            if beam and beam[-1].end < event.onset:
                groups.append(beam)
                beam, shortest = [], EIGHTH
            if event.beam is not BeamMark.OFF:
                beam.append(event)
                shortest = min(shortest, event.length)
        return [*groups, beam]


_OVERRIDE = re.compile(
    r"\(override-auto-beam-setting\s+'\(end\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\)\s+(\d+)\s+(\d+)\)"
)
_BEAT = re.compile(r"\\set\s+(?:\w+\.)?beatLength\s*=\s*#\(ly:make-moment\s+(\d+)\s+(\d+)\)")
_SETTINGS = re.compile(
    r"auto-beam-setting|\bbeatLength\b|\bbeatGrouping\b|\bbeatStructure\b|\bbeamExceptions\b"
)


def engraver_of(pdf: bytes, source: str) -> Version | None:
    r"""The LilyPond that made a PDF, None when it names none.

    The PDFs of LilyPond 2.6 name it without a number: the ``\version`` of the source stands in.
    """
    named = re.search(rb"/Creator\s*\(LilyPond(?: (\d+)\.(\d+)\.(\d+))?", pdf)
    if named is None:
        return None
    if named[1] is None:
        written = re.search(r'\\version\s+"(\d+)\.(\d+)\.(\d+)', source)
        named = written
    if named is None:
        return None
    major, minor, patch = (int(number) for number in named.groups())
    return major, minor, patch


def rule_of(version: Version, source: str) -> OldRule | str:
    """The rule a version before 2.14 beams by, or why it cannot be told."""
    name = ".".join(map(str, version))
    if version < (2, 6, 0) or version >= (2, 13, 0):
        return f"engraved by LilyPond {name}, whose beaming is not known here"
    if version < (2, 11, 58):
        rule = OldRule(_EARLY, grouped=False)
    elif version < (2, 11, 64):
        rule = OldRule(_EARLY, grouped=True)
    else:
        rule = OldRule(_LATER if version < (2, 12, 2) else _LAST, grouped=True)
    overrides, beats = _OVERRIDE.findall(source), _BEAT.findall(source)
    told = len(overrides) + len(beats)
    every_metre = any("*" in metre for _over, _under, *metre, _at, _part in overrides)
    if every_metre or told < len(_SETTINGS.findall(source)) or len(set(beats)) > 1:
        return f"engraved by LilyPond {name} with beam settings of its own"
    table = {metre: dict(places) for metre, places in rule.table.items()}
    for over, under, beat_count, beat_value, at, part in overrides:
        metre = (int(beat_count), int(beat_value))
        length = None if over == "*" else Fraction(int(over), int(under))
        listed = table.setdefault(metre, {})
        listed[length] = listed.get(length, frozenset()) | {Fraction(int(at), int(part))}
    beat = Fraction(*map(int, beats[0])) if beats else None
    return replace(rule, table=table, beat=beat)


def printed_beams(score: Score, metre: Metre) -> Score:
    """The score with the beams its page shows written into it, as if by hand."""
    beams = score_beams(score, metre)
    first, last = ({beam[end].id for beam in beams} for end in (0, -1))
    inside = {event.id for beam in beams for event in beam[1:-1]}

    def marked(event: Event) -> Event:
        if not beamable(event) or event.id in inside:
            return replace(event, beam=BeamMark.AUTO) if event.id in inside else event
        mark = BeamMark.START if event.id in first else BeamMark.OFF
        return replace(event, beam=BeamMark.END if event.id in last else mark)

    staves = tuple(
        replace(
            staff,
            voices=tuple(
                replace(voice, events=tuple(map(marked, voice.events))) for voice in staff.voices
            ),
        )
        for staff in score.staves
    )
    printed = replace(score, staves=staves)
    if sorted(map(_named, score_beams(printed))) != sorted(map(_named, beams)):
        raise ValueError("the page's beams cannot be written into the score")
    return printed


def _named(beam: Sequence[Event]) -> tuple[int, ...]:
    return tuple(event.id for event in beam)


def as_engraved(scores: Sequence[Score], pdf: bytes, source: str) -> tuple[tuple[Score, ...], str]:
    """The scores with the beams their page shows, and why they cannot be told, if so."""
    version = engraver_of(pdf, source)
    if version is None or version >= MODERN:
        return tuple(scores), ""
    rule = rule_of(version, source)
    if isinstance(rule, str):
        return tuple(scores), rule
    return tuple(printed_beams(score, rule) for score in scores), ""
