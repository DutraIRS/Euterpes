"""The beams of a scanned page that the engraver would not draw by itself."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from euterpes.core.engraving.notation import beam_groups
from euterpes.core.model import BeamMark, Event, Score, Staff


def own_beams(score: Score) -> Score:
    r"""The score with its beams marked only where they are not the metre's own.

    A page reader marks every beam it sees. Most are beamed so anyway, and are written without
    ``[`` and ``]``; those left are the edition's own grouping. A voice whose page shows fewer of
    the metre's beams than it hides is beamed by hand alone, under ``\autoBeamOff``.
    """
    return replace(score, staves=tuple(_staff(staff, score) for staff in score.staves))


def _staff(staff: Staff, score: Score) -> Staff:
    voices = tuple(replace(voice, events=_plain(voice.events, score)) for voice in staff.voices)
    return replace(staff, voices=voices)


def _plain(events: Sequence[Event], score: Score) -> tuple[Event, ...]:
    unmarked = [replace(event, beam=BeamMark.AUTO) for event in events]
    metre = {tuple(event.id for event in group) for group in beam_groups(unmarked, score)}
    if not metre and all(event.beam is BeamMark.AUTO for event in events):
        return tuple(events)
    as_the_metre: set[int] = set()
    shown: set[tuple[int, ...]] = set()
    group: list[int] = []
    for event in events:
        if event.beam is BeamMark.START:
            group = [event.id]
        elif group and not event.grace:
            group.append(event.id)
        if event.beam is BeamMark.END:
            shown.add(tuple(group))
            if tuple(group) in metre:
                as_the_metre.update(group)
            group = []
    if len(metre - shown) > len(metre & shown):
        return tuple(
            replace(event, beam=BeamMark.OFF) if event.beam is BeamMark.AUTO else event
            for event in events
        )
    return tuple(
        replace(event, beam=BeamMark.AUTO) if event.id in as_the_metre else event
        for event in events
    )
