r"""Where a page has the words at its notes, and how large they are, as its file says it.

LilyPond sets words as near their staff as it can, from the left of their note. An edition has them
where there was room. MusicXML tells how far beside their note words are moved (``relative-x``) and
how far over the staff's top line they stand (``default-y``), in tenths of a staff space: once the
score is engraved, how far that is from where the words fall is their ``extra-offset``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, fields, replace
from fractions import Fraction
from xml.etree import ElementTree

from euterpes.core.engraving import Layout
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.primitives import Text
from euterpes.core.importers.title_looks import number_in, steps_of
from euterpes.core.model import Event, Score, TextMark
from euterpes.core.page_scale import POINT_MM

_AWAY = 0.5
"""How far off their place words are at least for the file to say so, in staff spaces."""

type _Key = tuple[int, Fraction, str]
"""What tells words of others: the place of their staff, when they come and what they say."""


@dataclass(frozen=True, slots=True)
class PrintedWords(TextMark):
    """Words at a note as a file has them printed, until they are placed so.

    Attributes:
        beside: How far right of the left of their note they begin, in staff spaces.
        height: How far over the middle of the staff the line they stand on is.
        points: The size of their font.
    """

    beside: float = 0.0
    height: float | None = None
    points: float | None = None


def read_words(words: ElementTree.Element, below: bool, enclosure: str = "none") -> TextMark:
    """Words of a direction as words at a note, in italics, bold or a frame as they are set."""
    frame = words.get("enclosure", enclosure)
    height = number_in(words.get("default-y"))
    if height is not None:
        height = (height + (number_in(words.get("relative-y")) or 0.0)) / 10 + 2.0
    return PrintedWords(
        (words.text or "").strip(),
        below=below,
        italic=words.get("font-style") == "italic",
        bold=words.get("font-weight") == "bold",
        boxed=frame in ("square", "rectangle"),
        circled=frame in ("circle", "oval"),
        beside=(number_in(words.get("relative-x")) or 0.0) / 10,
        height=height,
        points=number_in(words.get("font-size")),
    )


def with_words_sized(score: Score, space: float) -> Score:
    """The score with the words at its notes as large as printed, beside staves so spaced (mm)."""

    def sized(_key: _Key, mark: PrintedWords) -> TextMark:
        if not mark.points or mark.points <= 0:
            return mark
        return replace(mark, size=steps_of(mark.points * POINT_MM / (WORDS * space)))

    return _with_words(score, sized)


def with_words_moved(score: Score, written: Score, layout: Layout) -> Score:
    """The score with the words at its notes moved to where they are printed.

    Args:
        score: The score, as read.
        written: The score as its LilyPond file reads back.
        layout: That, engraved: its notes stand where they are printed.
    """
    heights = _heights(written, layout)

    def moved(key: _Key, mark: PrintedWords) -> TextMark:
        own = heights.get(key, [])
        down = own[0] - mark.height if mark.height is not None and len(own) == 1 else 0.0
        return replace(mark, shift=(_told(mark.beside), _told(down)))

    return _with_words(score, moved)


def _told(by: float) -> float:
    return round(by, 1) if abs(by) >= _AWAY else 0.0


def with_plain_words(score: Score) -> Score:
    """The score once its words are placed: they are words at a note like any others."""
    names = [field.name for field in fields(TextMark)]
    return _with_words(score, lambda _key, mark: TextMark(*(getattr(mark, n) for n in names)))


def _with_words(score: Score, change: Callable[[_Key, PrintedWords], TextMark]) -> Score:
    """The score with a change made to each of the words at its notes that a file has printed."""

    def changed(staff: int, event: Event) -> Event:
        if not any(isinstance(mark, PrintedWords) for mark in event.texts):
            return event
        texts = tuple(
            change((staff, event.onset, mark.text), mark)
            if isinstance(mark, PrintedWords)
            else mark
            for mark in event.texts
        )
        return replace(event, texts=texts)

    staves = tuple(
        replace(
            staff,
            voices=tuple(
                replace(voice, events=tuple(changed(at, event) for event in voice.events))
                for voice in staff.voices
            ),
        )
        for at, staff in enumerate(score.staves)
    )
    return replace(score, staves=staves)


def _heights(score: Score, layout: Layout) -> dict[_Key, list[float]]:
    """How far over the middle of their staff the words at the notes of a score are engraved."""
    keys: dict[tuple[int | None, str], tuple[int, int, Fraction]] = {
        (event.id, mark.text): (at, staff.number, event.onset)
        for at, staff in enumerate(score.staves)
        for voice in staff.voices
        for event in voice.events
        for mark in event.texts
        if mark.over_bar is None
    }
    found: dict[_Key, list[float]] = {}
    for number, middle, text in _words_drawn(layout):
        at, own, onset = keys.get((text.event_id, text.text), (-1, -1, Fraction(0)))
        if number == own:
            found.setdefault((at, onset, text.text), []).append(middle - text.y)
    return found


def _words_drawn(layout: Layout) -> Iterator[tuple[int, float, Text]]:
    """The words of a layout with each staff of their line: its number and where its middle is."""
    for system in layout.systems:
        staves = list(zip(system.staff_numbers, system.staff_tops, strict=True))
        for item in system.items:
            if isinstance(item, Text) and item.event_id is not None:
                yield from ((number, top + 2.0, item) for number, top in staves)
