r"""The dashed line after ``cresc.`` or ``dim.``: how far a change of loudness is meant to run.

The recogniser reads the word and passes the dashes by. Where the page draws them, the word and
its line are written in MusicXML as a dashed wedge, which Euterpes writes as ``\cresc``. The
recogniser reads each dash of the line as a tenuto mark of the note by it: those go.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ElementTree
from typing import Any

from euterpes.omr_ottava import DASHES, dashed_reach
from euterpes.omr_words import Line, Staff

_CHANGE = re.compile(r"^(cresc|dim|decresc)\.?$", re.IGNORECASE)
NEAR = 8.0
"""How far the note a word was written by may stand from the word, in staff spaces."""
TO_THE_END = 4.0
"""How near its staff's end a line that goes on to the next line of music stops, in staff
spaces."""


def find_extenders(grey: Any, words: list[Line], space: float) -> list[tuple[Line, float]]:
    """Each ``cresc.`` or ``dim.`` with a dashed line after it, and where the line ends.

    Args:
        grey: The page's picture, grey.
        words: The words read on it, in the picture's pixels.
        space: A staff space, in the same pixels.
    """
    found = []
    for word in words:
        if _CHANGE.match(word.text.strip()):
            right, dashes = dashed_reach(grey, word, space)
            if dashes >= DASHES:
                found.append((word, right))
    return found


def write_extenders(
    musicxml: ElementTree.Element,
    extenders: list[tuple[Line, float]],
    staves: list[Staff],
    seen: list[tuple[ElementTree.Element, tuple[float, float]]],
) -> None:
    """Turn the words of each dashed line into a dashed wedge that stops where the line does.

    The wedge stops on the first note past the line, on the same line of music and staff, or on
    the last one under it. A line that runs off the end of its staff goes on: the next dynamic
    ends it, where the score has one. The tenuto marks read from the line's dashes are taken
    away: those of the notes along the line, near it.

    Args:
        musicxml: The score the recogniser wrote for the page, its words written.
        extenders: The words with their lines, from :func:`find_extenders`.
        staves: The page's staves, in the same pixels.
        seen: The score's notes and rests, each with where on the picture it was seen.
    """
    places = {id(note): at for note, at in seen}
    for word, right in extenders:
        if not staves:
            return
        staff = min(staves, key=lambda staff: _away(staff, word))
        space = staff.height / 4
        written = _direction_of(musicxml, word, places, NEAR * space)
        if written is None:
            continue
        direction, words, number = written
        kind = direction.find("direction-type")
        if kind is None:
            continue
        kind.remove(words)
        _without_dashes(seen, word, right, space)
        wedge = "crescendo" if word.text.strip().lower().startswith("cresc") else "diminuendo"
        ElementTree.SubElement(kind, "wedge", type=wedge, attrib={"line-type": "dashed"})
        along = sorted(
            (
                (x, note)
                for note, (x, y) in seen
                if x >= word.left
                and staff.top - staff.height <= y <= staff.bottom + staff.height
                and (note.findtext("staff") or "1") == number
                and note.find("chord") is None
                and note.find("grace") is None
            ),
            key=lambda pair: pair[0],
        )
        runs_on = right >= staff.right - TO_THE_END * space and _dynamic_after(musicxml, direction)
        if along and not runs_on:
            last = next((note for x, note in along if x > right - space / 2), along[-1][1])
            _stop_before(musicxml, last, number)


def _without_dashes(
    seen: list[tuple[ElementTree.Element, tuple[float, float]]],
    word: Line,
    right: float,
    space: float,
) -> None:
    """Take the tenuto marks of the notes along a dashed line, which are its dashes read."""
    middle = (word.top + word.bottom) / 2
    for note, (x, y) in seen:
        if word.right - space <= x <= right + space and abs(y - middle) <= NEAR * space:
            for articulations in note.findall("notations/articulations"):
                for tenuto in articulations.findall("tenuto"):
                    articulations.remove(tenuto)


def _away(staff: Staff, word: Line) -> float:
    """How far a word stands above or below a staff."""
    middle = (word.top + word.bottom) / 2
    return max(staff.top - middle, middle - staff.bottom, 0.0)


def _direction_of(
    musicxml: ElementTree.Element,
    word: Line,
    places: dict[int, tuple[float, float]],
    near: float,
) -> tuple[ElementTree.Element, ElementTree.Element, str] | None:
    """The direction that says a word of the page, its ``<words>`` and its staff's number."""
    text = word.text.strip().rstrip(".").lower()
    best = None
    for measure in musicxml.iter("measure"):
        waiting: list[tuple[ElementTree.Element, ElementTree.Element]] = []
        for child in measure:
            if child.tag == "direction":
                waiting += [
                    (child, words)
                    for words in child.findall("direction-type/words")
                    if (words.text or "").strip().rstrip(".").lower() == text
                ]
            elif child.tag == "note" and waiting:
                at = places.get(id(child))
                if at is not None:
                    away = abs(at[0] - word.left) + abs(at[1] - word.top)
                    for direction, words in waiting:
                        if away <= near and (best is None or away < best[0]):
                            number = child.findtext("staff") or "1"
                            best = (away, direction, words, number)
                waiting = []
    return None if best is None else best[1:]


def _dynamic_after(musicxml: ElementTree.Element, direction: ElementTree.Element) -> bool:
    """Whether the score writes a dynamic after a direction."""
    passed = False
    for element in musicxml.iter("direction"):
        if passed and element.find("direction-type/dynamics") is not None:
            return True
        passed = passed or element is direction
    return False


def _stop_before(musicxml: ElementTree.Element, note: ElementTree.Element, number: str) -> None:
    """Write the end of a wedge before a note."""
    for measure in musicxml.iter("measure"):
        for index, child in enumerate(measure):
            if child is note:
                stop = ElementTree.Element("direction")
                ElementTree.SubElement(
                    ElementTree.SubElement(stop, "direction-type"), "wedge", type="stop"
                )
                ElementTree.SubElement(stop, "staff").text = number
                measure.insert(index, stop)
                return
