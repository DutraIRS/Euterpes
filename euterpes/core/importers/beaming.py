"""The beams of a page read that the engraver would not draw by itself."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from fractions import Fraction
from itertools import takewhile

from euterpes.core.engraving.notation import beam_groups, beamable
from euterpes.core.model import BeamMark, Event, Score, Staff

_Beam = tuple[int, ...]
"""A beam, by the ids of the notes it joins."""


def own_beams(score: Score, sure: bool = False) -> Score:
    r"""The score with its beams marked only where they are not the metre's own.

    A page reader marks every beam it sees. Most are beamed so anyway, and are written without
    ``[`` and ``]``; those left are the edition's own grouping. A voice whose page shows fewer of
    the metre's beams than it hides is beamed by hand alone, under ``\autoBeamOff``.

    ``sure`` says that the page was read without guessing: a note read with a flag has one, so
    where the metre would beam it, it is written with ``\noBeam``.
    """
    return replace(score, staves=tuple(_staff(staff, score, sure) for staff in score.staves))


def _staff(staff: Staff, score: Score, sure: bool) -> Staff:
    voices = tuple(
        replace(voice, events=_plain(voice.events, score, sure)) for voice in staff.voices
    )
    return replace(staff, voices=voices)


def _plain(events: Sequence[Event], score: Score, sure: bool) -> tuple[Event, ...]:
    across = [event for event in events if event.slur_voice]
    if across:  # beams that join two staves keep their marks: no metre makes them
        rest = iter(_plain([e for e in events if not e.slur_voice], score, sure))
        return tuple(event if event.slur_voice else next(rest) for event in events)
    events = _whole(events, score)
    metre = _made([replace(event, beam=BeamMark.AUTO) for event in events], score)
    if not metre and all(event.beam is BeamMark.AUTO for event in events):
        return tuple(events)
    shown = beams_shown(events)
    if len(metre - shown) > len(metre & shown):
        return tuple(
            replace(event, beam=BeamMark.OFF) if event.beam is BeamMark.AUTO else event
            for event in events
        )
    return _marked(events, shown, score, sure)


def _whole(events: Sequence[Event], score: Score) -> list[Event]:
    """The events, every beam begun in them ended, and none ended that was not begun.

    A note that the reader files in another voice, or loses, takes its end of the beam with it.
    """
    marks: dict[int, BeamMark] = {}
    begun: list[Event] = []
    for event in events:
        if event.grace:
            continue
        if event.beam is BeamMark.START:
            marks |= _ended(begun, score)
            begun = [event]
        elif event.beam is BeamMark.END:
            if not begun:
                marks[event.id] = BeamMark.AUTO
            begun = []
        elif begun:
            begun.append(event)
    marks |= _ended(begun, score)
    return [replace(each, beam=marks[each.id]) if each.id in marks else each for each in events]


def _ended(begun: Sequence[Event], score: Score) -> dict[int, BeamMark]:
    """What ends a beam that no note ends: the last note of its bar that it can join."""
    if not begun:
        return {}
    bar = score.bar_at(begun[0].onset)
    end = bar.end if bar else begun[0].end
    joined = list(takewhile(lambda each: beamable(each) and each.onset < end, begun))
    if len(joined) < 2:
        return {begun[0].id: BeamMark.AUTO}
    return {joined[-1].id: BeamMark.END}


def _made(events: Sequence[Event], score: Score) -> set[_Beam]:
    """The beams the engraver draws."""
    return {tuple(event.id for event in group) for group in beam_groups(events, score)}


def beams_shown(events: Sequence[Event]) -> set[_Beam]:
    """The beams the page shows."""
    shown: set[_Beam] = set()
    group: list[int] = []
    for event in events:
        if event.beam is BeamMark.START:
            group = []
        if beamable(event) and (group or event.beam is BeamMark.START):
            group.append(event.id)
        if event.beam is BeamMark.END:
            shown.add(tuple(group))
            group = []
    return shown


def _is_overlong(position: Fraction, score: Score) -> bool:
    """Whether the bar that holds a position is longer than its time signature says."""
    bar = score.bar_at(position)
    return bar is not None and bar.length > score.time_at(bar.start).bar_length


def _marked(
    events: Sequence[Event], shown: set[_Beam], score: Score, sure: bool
) -> tuple[Event, ...]:
    """The events with the fewest marks that make the engraver draw the beams shown.

    A mark can change how the notes beside it are beamed, so the beams are made again until
    they agree. A bar longer than its metre has no beats to go by: its beams are all marked.
    """
    onsets = {event.id: event.onset for event in events}
    uncounted = [beam for beam in shown if beam and _is_overlong(onsets[beam[0]], score)]
    marks = {beam[0]: BeamMark.START for beam in uncounted}
    marks |= {beam[-1]: BeamMark.END for beam in uncounted}
    joined = {note for beam in shown for note in beam}
    while True:
        marked = tuple(replace(e, beam=marks.get(e.id, BeamMark.AUTO)) for e in events)
        made = _made(marked, score)
        wanted: dict[int, BeamMark] = {}
        for beam in shown - made:
            wanted.update({beam[0]: BeamMark.START, beam[-1]: BeamMark.END} if beam else {})
        if sure:
            wrong = {note for beam in made - shown for note in beam}
            wanted.update(dict.fromkeys(wrong - joined, BeamMark.OFF))
        if wanted.items() <= marks.items():
            return marked
        marks.update(wanted)
