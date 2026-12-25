"""The voices of a bar that stays as homr read it, each one note after another.

homr writes what sounds together on the two staves of a part as notes of one voice: those of one
staff, a step back, and those of the other. That is right in time, but a voice is read here as
one note after another, so what a voice holds twice at one moment is told apart: the notes
written first go to a voice of their own, where they sound when they did.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from xml.etree import ElementTree


@dataclass(slots=True)
class _Unit:
    """A note with those of its chord, or a rest, and when it sounds in the measure's divisions."""

    start: int
    end: int
    notes: list[ElementTree.Element] = field(default_factory=list)


def voices_apart(measure: ElementTree.Element) -> None:
    """Give a voice of their own to the notes of a measure that sound under later ones of theirs."""
    voices = _by_voice(measure)
    fresh = max((int(voice) for voice in voices if voice.isdigit()), default=0)
    for units in voices.values():
        for lane in _aside(units):
            fresh += 1
            for moved in lane:
                for note in moved.notes:
                    _say_voice(note, str(fresh))


def _by_voice(measure: ElementTree.Element) -> dict[str, list[_Unit]]:
    """What each voice of a measure holds, in the order written; a grace note takes no time."""
    voices: dict[str, list[_Unit]] = {}
    now = 0
    unit: _Unit | None = None
    for child in measure:
        lasts = int(child.findtext("duration") or 0)
        if child.tag == "backup":
            now -= lasts
        elif child.tag == "forward":
            now += lasts
        elif child.tag == "note" and child.find("grace") is None:
            if child.find("chord") is not None and unit is not None:
                unit.notes.append(child)
                continue
            unit = _Unit(now, now + lasts, [child])
            voices.setdefault(child.findtext("voice", "1"), []).append(unit)
            now += lasts
    return voices


def _aside(units: list[_Unit]) -> list[list[_Unit]]:
    """What a voice holds under something written later in it, in as few rows as go in a row."""
    aside: list[list[_Unit]] = []
    kept: list[_Unit] = []
    for unit in units:
        under = [before for before in kept if before.end > unit.start]
        kept = [before for before in kept if before.end <= unit.start] + [unit]
        for before in under:
            lane = next((lane for lane in aside if lane[-1].end <= before.start), None)
            if lane is None:
                lane = []
                aside.append(lane)
            lane.append(before)
    return aside


def _say_voice(note: ElementTree.Element, voice: str) -> None:
    """Write the voice a note is of."""
    said = note.find("voice")
    if said is None:
        said = ElementTree.Element("voice")
        after = [at for at, each in enumerate(note) if each.tag in ("duration", "tie")]
        note.insert(after[-1] + 1 if after else len(note), said)
    said.text = voice
