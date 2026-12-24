r"""Where a page has the articulations, the ornaments and the fingerings, as its file says it.

LilyPond stacks them over their notes, each as near as it can. An edition may have them between
the staves, level with one another or in line with the hand. MusicXML tells how far beside their
note they are printed (``relative-x``) and how far over the staff's top line (``default-y``), in
tenths of a staff space: once the score is engraved, how far that is from where they fall is
their ``extra-offset``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from xml.etree import ElementTree

from euterpes.core.engraving import Layout, metrics
from euterpes.core.engraving.dynamic_lines import DYNAMIC_LINE, MIDDLE
from euterpes.core.engraving.primitives import Glyph
from euterpes.core.engraving.tweaked import object_of
from euterpes.core.importers.title_looks import number_in
from euterpes.core.model import Event, Score

_AWAY = 0.4
"""How far off its place a mark is at least for the file to say so, in staff spaces."""

type _Key = tuple[int, Fraction, bool, tuple[int, ...], str]
"""What tells a mark of others: the place of its staff, when its note comes and whether that is a
grace note, the pitches there and the LilyPond object it is."""


@dataclass(frozen=True, slots=True)
class PrintedMark:
    """Where a mark of a note is printed.

    Attributes:
        kind: The LilyPond object it is, with its own name: ``Script.accent``.
        right: How far the middle of its ink is right of the middle of the nearest head.
        up: How far it is over the middle of its staff, both in staff spaces.
    """

    kind: str
    right: float
    up: float


def printed_mark(mark: ElementTree.Element, kind: str) -> PrintedMark | None:
    """Where an element says that its mark is printed, if it says both how high and where along."""
    right, up = number_in(mark.get("relative-x")), number_in(mark.get("default-y"))
    if right is None or up is None:
        return None
    return PrintedMark(kind, right / 10, up / 10 + 2.0)


def with_marks_moved(
    score: Score, written: Score, printed: Mapping[int, Sequence[PrintedMark]], layout: Layout
) -> Score:
    """The score with the marks of its notes moved to where they are printed.

    Args:
        score: The score, as read.
        written: The score as its LilyPond file reads back.
        printed: Where the marks of a note are printed, by the event's id.
        layout: The score as written, engraved.
    """
    if not printed:
        return score
    engraved = _engraved(written, layout)

    def moved(at: int, event: Event) -> Event:
        marks = printed.get(event.id, ())
        kinds = [mark.kind for mark in marks]
        offsets = tuple(
            (mark.kind, *move)
            for mark in marks
            if kinds.count(mark.kind) == 1
            and (move := _move(mark, engraved.get(_key(at, event, mark.kind), ()))) != (0.0, 0.0)
        )
        return replace(event, offsets=(*event.offsets, *offsets)) if offsets else event

    return _changed(score, moved)


def with_dynamics_moved(score: Score, written: Score, layout: Layout) -> Score:
    """The score with the dynamics moved up or down to where they are printed.

    The height of their line is said already (:mod:`~euterpes.core.importers.mark_places`), but
    LilyPond has a line past all the ink it would meet, where the page may have a dynamic beside
    a slur or a mark.
    """
    if not any(event.dynamic and event.place(DYNAMIC_LINE) for event in score.events()):
        return score
    engraved = _dynamics(written, layout)

    def moved(at: int, event: Event) -> Event:
        height = event.place(DYNAMIC_LINE)
        ups = engraved.get(_key(at, event, event.dynamic), ())
        if not (event.dynamic and height and ups):
            return event
        down = _told(min((up - height[0] for up in ups), key=abs))
        return replace(event, dynamic_shift=(event.dynamic_shift[0], down)) if down else event

    return _changed(score, moved)


def _changed(score: Score, change: Callable[[int, Event], Event]) -> Score:
    """The score with a change made to each of its events, told the place of its staff."""
    staves = tuple(
        replace(
            staff,
            voices=tuple(
                replace(voice, events=tuple(change(at, event) for event in voice.events))
                for voice in staff.voices
            ),
        )
        for at, staff in enumerate(score.staves)
    )
    return replace(score, staves=staves)


def _key(at: int, event: Event, kind: str) -> _Key:
    pitches = tuple(sorted(note.pitch.midi for note in event.notes))
    return at, event.onset, event.grace, pitches, kind


def _move(mark: PrintedMark, engraved: Iterable[tuple[float, float]]) -> tuple[float, float]:
    """How far right and down a mark is printed of where it is engraved, if that is far enough.

    Where notes alike have one each, it is the nearest.
    """
    moves = [(mark.right - right, up - mark.up) for right, up in engraved]
    right, down = min(moves, key=lambda move: abs(move[0]) + abs(move[1]), default=(0.0, 0.0))
    return _told(right), _told(down)


def _told(by: float) -> float:
    return round(by, 1) if abs(by) >= _AWAY else 0.0


def _engraved(score: Score, layout: Layout) -> dict[_Key, list[tuple[float, float]]]:
    """Where the marks of a score are engraved, as :class:`PrintedMark` has it."""
    owners = {
        event.id: (at, staff.number, event)
        for at, staff in enumerate(score.staves)
        for voice in staff.voices
        for event in voice.events
    }
    found: dict[_Key, list[tuple[float, float]]] = {}
    for system in layout.systems:
        tops = dict(zip(system.staff_numbers, system.staff_tops, strict=True))
        glyphs = [(owners[own], g) for own, g in _of_notes(system.items) if own in owners]
        heads: dict[int, list[float]] = {}
        shared: dict[tuple[int, Fraction], list[float]] = {}  # two voices' head is the one's
        for (at, _number, event), glyph in glyphs:
            if glyph.name.startswith(("notehead", "rest")):
                heads.setdefault(event.id, []).append(_middle(glyph)[0])
                shared.setdefault((at, event.onset), []).append(_middle(glyph)[0])
        for (at, number, event), glyph in glyphs:
            kind = object_of(glyph.name)
            beside = heads.get(event.id) or shared.get((at, event.onset))
            if kind and beside and number in tops:
                x, y = _middle(glyph)
                right = min((x - head for head in beside), key=abs)
                where = right, tops[number] + 2.0 - y
                found.setdefault(_key(at, event, kind), []).append(where)
    return found


def _dynamics(score: Score, layout: Layout) -> dict[_Key, list[float]]:
    """How high over the middle of its staff the line of each dynamic is engraved."""
    owners = {
        event.id: (at, staff.number, event)
        for at, staff in enumerate(score.staves)
        for voice in staff.voices
        for event in voice.events
        if event.dynamic
    }
    found: dict[_Key, dict[int, float]] = {}
    for system in layout.systems:
        tops = dict(zip(system.staff_numbers, system.staff_tops, strict=True))
        for own, glyph in _of_notes(system.items):
            if own in owners and glyph.name.startswith("dynamic"):
                at, number, event = owners[own]
                up = tops[number] + 2.0 - (glyph.y - MIDDLE)
                found.setdefault(_key(at, event, event.dynamic), {})[own] = up
    return {key: list(ups.values()) for key, ups in found.items()}


def _of_notes(items: Iterable[object]) -> Iterator[tuple[int, Glyph]]:
    """The glyphs of a line of music that are of an event, each with that."""
    for item in items:
        if isinstance(item, Glyph) and item.event_id is not None:
            yield item.event_id, item


def _middle(glyph: Glyph) -> tuple[float, float]:
    """Where the middle of a glyph's ink is."""
    box = metrics.box(glyph.name)
    return (
        glyph.x + glyph.scale * (box.left + box.right) / 2,
        glyph.y + glyph.scale * (box.top + box.bottom) / 2,
    )
