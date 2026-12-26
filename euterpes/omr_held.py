"""The voices of a scan, called the same from bar to bar where a note is held over the bar line.

Which voice a note is of is read bar by bar: the upper voice of one bar may be called the second
in the next. A tie joins two notes of one voice, and so does a slur, for the most part; written
between two it is not drawn. So where one goes over a bar line, the voice it goes to is called
as the one it comes from, and one that had that name takes the other's.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from xml.etree import ElementTree

Links = Counter[tuple[str, str]]
"""How much holds a voice of a bar and one of the next together, by their names."""

TIE, SLUR = 100, 1
"""How much a tie does, and how much a slur: no number of slurs outdoes a tie."""

Held = dict[str, list[tuple[ElementTree.Element, ElementTree.Element, int]]]
"""On each staff of a bar, the notes held into it: from which, to which, and how much."""


def with_voices_held(score: ElementTree.Element) -> bool:
    """Name the voices of each bar as those of the bar before that are held into them.

    Returns whether any has another name now.
    """
    changed = False
    for part in score.findall("part"):
        measures = part.findall("measure")
        held = _held_over(measures)
        for at, measure in enumerate(measures):
            for staff, pairs in held[at].items():
                links: Links = Counter()
                for first, second, much in pairs:
                    links[_voice(first), _voice(second)] += much
                changed |= _rename(measure, staff, links)
    return changed


def _held_over(measures: list[ElementTree.Element]) -> list[Held]:
    """For each bar, the notes that a tie or a slur goes to from the bar before."""
    held: list[Held] = [defaultdict(list) for _ in measures]
    begun: dict[tuple[str, ...], tuple[int, ElementTree.Element]] = {}
    for at, measure in enumerate(measures):
        for note in measure.findall("note"):
            staff = _staff(note)
            for name, kind, much in sorted(_curves(note), key=lambda each: each[1] != "stop"):
                if kind == "start":
                    begun[name] = at, note
                elif kind == "stop" and name in begun:
                    bar, first = begun.pop(name)
                    if bar == at - 1 and _staff(first) == staff:
                        held[at][staff].append((first, note, much))
    return held


def _curves(note: ElementTree.Element) -> list[tuple[tuple[str, ...], str, int]]:
    """The ties and slurs that begin or end at a note: what tells each, which, and its weight."""
    pitch = note.findtext("pitch/step", ""), note.findtext("pitch/octave", "")
    ties = note.iterfind("notations/tied")
    slurs = note.iterfind("notations/slur")
    return [
        *((("tie", _staff(note), *pitch), tie.get("type", ""), TIE) for tie in ties),
        *((("slur", slur.get("number", "1")), slur.get("type", ""), SLUR) for slur in slurs),
    ]


def _rename(measure: ElementTree.Element, staff: str, links: Links) -> bool:
    """Name the voices a staff has in a bar as those they are held from; whether any changes."""
    notes = measure.findall("note")
    voices = list(dict.fromkeys(_voice(note) for note in notes if _staff(note) == staff))
    elsewhere = {_voice(note) for note in notes if _staff(note) != staff}
    if elsewhere & set(voices):  # a voice that goes from staff to staff
        return False
    names: dict[str, str] = {}
    for (before, own), _much in sorted(links.items(), key=lambda each: (-each[1], each[0])):
        if own not in names and before not in names.values() and before not in elsewhere:
            names[own] = before
    left = [own for own in voices if own not in names]
    for own in sorted(left, key=lambda each: each in names.values()):
        free = [name for name in (own, *voices) if name not in names.values()]
        names[own] = free[0]
    for child in measure:
        said = child.find("voice")
        if said is not None and _staff(child) == staff:
            said.text = names.get(said.text or "", said.text)
    return any(own != name for own, name in names.items())


def _staff(child: ElementTree.Element) -> str:
    return child.findtext("staff", "1")


def _voice(note: ElementTree.Element) -> str:
    return note.findtext("voice", "1")
