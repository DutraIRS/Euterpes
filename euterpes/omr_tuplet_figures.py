"""Tuplets written as the page shows them: under the figure printed, or under none.

homr's writer ends a tuplet as soon as its notes add up to a plain value, so six notes under a 6
are two of three to it; and it gives a figure to those that the page leaves to be understood, as
most do after the first few. :mod:`euterpes.omr_tuplets` tells which notes each figure is over.
"""

from __future__ import annotations

import xml.etree.ElementTree as ElementTree
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from euterpes.omr_tremolo import Seen
from euterpes.omr_tuplets import Figured
from euterpes.omr_words import Line, notations_of


@dataclass(slots=True)
class _Run:
    """Notes in a row of one voice in one tuplet: each a chord, the note it is written on first.

    Attributes:
        figure: Which printed figure they are under; None for none.
        chords: The chords.
    """

    figure: int | None
    chords: list[list[ElementTree.Element]] = field(default_factory=list)


def write_tuplets(score: ElementTree.Element, figured: Sequence[Figured], seen: Seen) -> None:
    """Write the notes under each figure as one tuplet of its number, the others with none."""
    of = {place: at for at, group in enumerate(figured) for place in group.places}
    under = {
        id(note): of[place] for note, (x, y) in seen(score) if (place := (round(x), round(y))) in of
    }
    for measure in score.iter("measure"):
        runs = _tuplet_runs(measure, under)
        longest: dict[int, _Run] = {}
        for run in runs:
            if run.figure is not None and _is_of(run, figured[run.figure].number):
                other = longest.setdefault(run.figure, run)
                if len(run.chords) > len(other.chords):
                    longest[run.figure] = run
        for run in runs:
            shown = run.figure is not None and longest.get(run.figure) is run
            _mark(run, figured[run.figure] if shown and run.figure is not None else None)


def without_tuplet_figures(
    digits: Sequence[Line], score: ElementTree.Element, figured: Sequence[Figured], seen: Seen
) -> list[Line]:
    """The digits that are no tuplet's figure: one with its tuplet written under it is no finger's.

    A figure stands by the middle of its notes, and that is as often a gap as a note, or a note of
    another voice, whose own tuplet tells nothing of it.
    """
    numbers = {
        (round(x), round(y)): note.findtext("time-modification/actual-notes")
        for note, (x, y) in seen(score)
    }
    figures = {
        group.at
        for group in figured
        if any(numbers.get(place) == str(group.number) for place in group.places)
    }
    return [
        digit
        for digit in digits
        if ((digit.left + digit.right) / 2, (digit.top + digit.bottom) / 2) not in figures
    ]


def _tuplet_runs(measure: ElementTree.Element, under: Mapping[int, int]) -> list[_Run]:
    """The tuplets of a measure: the notes under each figure, and what homr made of the others."""
    voices: dict[str, list[list[ElementTree.Element]]] = defaultdict(list)
    for note in measure.findall("note"):
        voice = voices[note.findtext("voice") or ""]
        if note.find("chord") is not None and voice:
            voice[-1].append(note)
        elif note.find("grace") is None:
            voice.append([note])
    runs: list[_Run] = []
    for chords in voices.values():
        figures = [next((under[id(n)] for n in chord if id(n) in under), None) for chord in chords]
        run: _Run | None = None
        for at, chord in enumerate(chords):
            if chord[0].find("time-modification") is None:
                run = None
                continue
            figure = figures[at]
            if chord[0].find("rest") is not None and run and figure is None:
                figure = run.figure if run.figure in figures[at:] else None  # a rest seen nowhere
            begins = figure is None and _has(chord, "start")
            if run is None or run.figure != figure or begins:
                run = _Run(figure)
                runs.append(run)
            run.chords.append(chord)
    return runs


def _has(chord: Sequence[ElementTree.Element], kind: str) -> bool:
    return any(
        mark.get("type") == kind for note in chord for mark in note.findall("notations/tuplet")
    )


def _is_of(run: _Run, number: int) -> bool:
    """Whether a run's notes last as long as those of a tuplet of this number may."""
    return len(run.chords) > 1 and all(_time_of(chord[0], number) for chord in run.chords)


def _time_of(note: ElementTree.Element, number: int) -> int:
    """In the time of how many so many notes as long as this one are: 4 for six of a triplet's.

    Nothing for a note whose length no tuplet of the number has, or that says nothing of it.
    """
    actual = note.findtext("time-modification/actual-notes") or ""
    normal = note.findtext("time-modification/normal-notes") or ""
    if not actual.isdigit() or not normal.isdigit() or not int(actual):
        return 0
    time, left = divmod(number * int(normal), int(actual))
    return 0 if left else time


def _placement(group: Figured) -> str:
    """Whether a figure stands above most of its notes or below; of as many, by the nearest."""
    x, y = group.at
    above = sum(1 if y < own else -1 for _at, own in group.places)
    if above == 0:
        _at, own = min(group.places, key=lambda place: (abs(place[0] - x), place))
        above = 1 if y < own else -1
    return "above" if above > 0 else "below"


def _mark(run: _Run, group: Figured | None) -> None:
    """Write one tuplet over a run's notes, with its figure or with nothing to be seen of it."""
    number = None if group is None else group.number
    for note in [note for chord in run.chords for note in chord]:
        for notations in note.findall("notations"):
            for mark in notations.findall("tuplet"):
                notations.remove(mark)
        modification = note.find("time-modification")
        if number is not None and modification is not None:
            told = {"actual-notes": number, "normal-notes": _time_of(note, number)}
            for child in modification:
                child.text = str(told.get(child.tag, child.text))
    begin = ElementTree.SubElement(notations_of(run.chords[0][0]), "tuplet", type="start")
    if group is None:
        begin.set("bracket", "no")
        begin.set("show-number", "none")
    else:
        begin.set("placement", _placement(group))
    ElementTree.SubElement(notations_of(run.chords[-1][0]), "tuplet", type="stop")
