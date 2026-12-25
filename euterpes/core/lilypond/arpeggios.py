r"""What a file says of its arpeggios: their sign, and whether those of a brace are one line.

``\arpeggioArrowUp`` and its like change the sign of the arpeggios after them in their voice;
``\set PianoStaff.connectArpeggios = ##t`` joins those of one moment on all the brace's staves.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterator, Sequence
from dataclasses import replace
from fractions import Fraction

from euterpes.core.model import Event, GroupKind, Score, Staff, StaffGroup

SHAPES = {
    "arpeggioNormal": "",
    "arpeggioArrowUp": "up",
    "arpeggioArrowDown": "down",
    "arpeggioBracket": "bracket",
    "arpeggioParenthesis": "parenthesis",
    "arpeggioParenthesisDashed": "parenthesis",
}
"""The commands that change the sign, with the shape each asks for: see
:attr:`~euterpes.core.model.Event.arpeggio_shape`."""

JOINING = re.compile(r"(?:\w+\.)?connectArpeggios=")
r"""What sets it on or off, its tokens joined."""

type Joining = tuple[Collection[int], Fraction, bool]
"""Of which staves, by number, from which moment, and whether they are joined from there."""


def joins(words: str) -> bool:
    r"""Whether a ``\with`` or a ``\layout``, its tokens joined, asks for one line."""
    return "connectArpeggios=##t" in words.replace(" ", "")


def with_joined(staves: Sequence[Staff], asked: Sequence[Joining]) -> list[Staff]:
    """The staves with each arpeggio told whether it is one line with those beside it."""
    if not asked:
        return list(staves)

    def told(staff: int, event: Event) -> Event:
        if "arpeggio" not in event.articulations:
            return event
        said = [(at, on) for numbers, at, on in asked if staff in numbers and at <= event.onset]
        on = max(said, key=lambda each: each[0])[1] if said else False
        return replace(event, arpeggio_joined=on) if on else event

    return [
        replace(
            staff,
            voices=tuple(
                replace(voice, events=tuple(told(staff.number, event) for event in voice.events))
                for voice in staff.voices
            ),
        )
        for staff in staves
    ]


_COMMANDS = {shape: f"\\{name}" for name, shape in reversed(SHAPES.items())}


def settings(score: Score) -> dict[int, str]:
    r"""What to write before a chord whose arpeggio is not as those before it, by its event's id.

    LilyPond joins the arpeggios of a brace, or not, from where it is told, and so with the sign
    of those of a voice.
    """
    found: dict[int, str] = {}
    for staff in score.staves:
        for voice in staff.voices:
            shape = ""
            for event in _rolled(voice.events):
                if event.arpeggio_shape != shape:
                    shape = event.arpeggio_shape
                    found[event.id] = _COMMANDS[shape]
    for group in score.groups:
        if group.kind is GroupKind.BRACE:
            for event, joined in _switched(score, group):
                switch = f"\\set PianoStaff.connectArpeggios = ##{'t' if joined else 'f'}"
                found[event.id] = " ".join((switch, *filter(None, [found.get(event.id)])))
    return found


def _rolled(events: Sequence[Event]) -> list[Event]:
    return [event for event in events if "arpeggio" in event.articulations]


def _switched(score: Score, group: StaffGroup) -> Iterator[tuple[Event, bool]]:
    """The arpeggios from which those of a brace are joined, or no more, on two staves at once."""
    moments: dict[Fraction, list[tuple[int, Event]]] = {}
    for staff in score.staves:
        if staff.number in group.staves:
            for event in (each for voice in staff.voices for each in _rolled(voice.events)):
                moments.setdefault(event.onset, []).append((staff.number, event))
    joined = False
    for _onset, there in sorted(moments.items()):
        wanted = any(event.arpeggio_joined for _staff, event in there)
        if len({staff for staff, _event in there}) > 1 and wanted != joined:
            joined = wanted
            yield there[0][1], joined
