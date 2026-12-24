"""Voices whose beams join notes of two staves, gathered on one staff to be written."""

from __future__ import annotations

from dataclasses import replace

from euterpes.core.model import Event, Score, Staff, Voice


def gathered(score: Score) -> tuple[Score, dict[int, int]]:
    r"""The score with each such voice whole on its own staff, and where its other notes stand.

    An importer holds the notes of a beam that joins two staves in a voice of each, marked as one
    by ``slur_voice``. LilyPond wants one voice, which ``\change Staff`` moves. The voice's own
    staff is the one where it has more to play besides those beams, or else where they begin. The
    staff of each note that is moved there is given by the note's id.
    """
    guests: dict[int, int] = {}
    moved: dict[tuple[int, int], list[Event]] = {}
    for parts in _parts(score).values():
        home = max(parts, key=lambda place: (parts[place][0], -parts[place][1]))
        for place, (_others, _first, notes) in parts.items():
            if place != home:
                guests.update({event.id: place[0] for event in notes})
                moved.setdefault(home, []).extend(notes)
    if not guests:
        return score, {}
    staves = tuple(_with(staff, moved, guests) for staff in score.staves)
    return replace(score, staves=staves), guests


_Part = tuple[int, float, list[Event]]
"""A voice's part on one staff: how many other notes it has, where it begins, its beams' notes."""


def _parts(score: Score) -> dict[int, dict[tuple[int, int], _Part]]:
    """For each voice on two staves, by staff and voice: its part there."""
    parts: dict[int, dict[tuple[int, int], _Part]] = {}
    for staff in score.staves:
        for index, voice in enumerate(staff.voices):
            own = sum(1 for event in voice.events if event.notes and not event.slur_voice)
            for event in voice.events:
                if event.slur_voice:
                    places = parts.setdefault(event.slur_voice, {})
                    part: _Part = (own, float(event.onset), [])
                    places.setdefault((staff.number, index), part)[2].append(event)
    return {
        voice: places for voice, places in parts.items() if len({staff for staff, _ in places}) > 1
    }


def _with(staff: Staff, moved: dict[tuple[int, int], list[Event]], guests: dict[int, int]) -> Staff:
    """A staff with the notes its voices take from other staves, and without those they lose."""
    voices = []
    for index, voice in enumerate(staff.voices):
        kept = [event for event in voice.events if event.id not in guests]
        kept += moved.get((staff.number, index), [])
        voices.append(Voice(voice.number, tuple(sorted(kept, key=_place))))
    left = [voice for voice in voices if voice.events]
    if len(left) < sum(1 for voice in staff.voices if voice.events):
        # A visitor that is gone is none of the staff's voices, and gives none of them its number.
        left = [
            replace(voice, number=place if len(left) > 1 else 0)
            for place, voice in enumerate(left, 1)
        ]
    return replace(staff, voices=tuple(left))


def _place(event: Event) -> tuple[object, ...]:
    return event.onset, not event.grace, event.id
