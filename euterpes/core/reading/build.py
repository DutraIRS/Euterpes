"""The score of a page of symbols, written out as MusicXML.

Each system's regions between bar lines become bars; each staff's chords of a bar are sorted into
voices that fill it, given their pitches, and written through the program's own partwise writer.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction

from euterpes.core.importers import partwise
from euterpes.core.model import Clef
from euterpes.core.pitch import Key, Pitch
from euterpes.core.reading import names
from euterpes.core.reading.notes import Chord, Found
from euterpes.core.reading.notes import read_chords as _read_chords
from euterpes.core.reading.page import Page
from euterpes.core.reading.rhythm import short_bar, voices
from euterpes.core.reading.signatures import (
    Running,
    Signs,
    pitch_of,
    read_signs,
    regions,
)
from euterpes.core.reading.staves import Boundary, System, find_systems


@dataclass(frozen=True, slots=True)
class Unsolved:
    """A bar whose notes could not be sorted into voices that fill it.

    Attributes:
        bar: The bar's number in the piece, from 1.
        staff: Which staff, from 0.
        page: Which page, from 0.
    """

    bar: int
    staff: int
    page: int


def holds_music(page: Page) -> bool:
    """Whether a page shows music as signs of a font: it has at least five note heads."""
    return sum(1 for glyph in page.glyphs if names.head(glyph.name) is not None) >= 5


@dataclass
class _State:
    """What is carried from bar to bar and from system to system."""

    running: Running = field(default_factory=Running)
    part: partwise.Part = field(default_factory=lambda: partwise.Part(name="", staves=0))
    unsolved: list[Unsolved] = field(default_factory=list)
    told_key: int | None = None
    told_time: tuple[int, int, str] | None = None
    told_clefs: dict[int, Clef] = field(default_factory=dict)
    repeat_next: bool = False


def read_score(pages: Sequence[Page]) -> tuple[bytes, tuple[Unsolved, ...]]:
    """The music of these pages as MusicXML, and the bars that could not be solved.

    Raises:
        ValueError: If the pages hold no music that can be read: no staves, or systems that do
            not all have the same number of staves.
    """
    state = _State()
    for page in pages:
        systems = find_systems(page)
        for index in range(len(systems)):
            _read_system(state, page, systems, index)
    if not state.part.bars:
        raise ValueError("no music was found on these pages")
    return partwise.to_musicxml([state.part], {}), tuple(state.unsolved)


def _read_system(state: _State, page: Page, systems: list[System], index: int) -> None:
    system = systems[index]
    found = _read_chords(page, systems, index)
    signs = read_signs(page, systems, index, found)
    spans = regions(system, found)
    if not spans:
        return
    if state.part.staves == 0:
        state.part.staves = len(system.staves)
    elif state.part.staves != len(system.staves):
        raise ValueError("the systems of this file do not have the same staves")
    applied = dict.fromkeys(range(len(system.staves)), 0)
    first_bar = True
    for number, (left, right) in enumerate(spans):
        first = min(chord.x for chord in found.chords if left <= chord.x < right)
        if number == 0:
            left = system.left - 12 * system.space
        bar = _read_region(state, page, system, found, signs, applied, (left, right, first))
        if first_bar:
            first_bar = False
            bar.repeat_start = bar.repeat_start or _opens_with_repeat(system, found, first)
        state.part.bars.append(bar)


def _opens_with_repeat(system: System, found: Found, first: float) -> bool:
    for boundary in system.boundaries:
        if boundary.right < first and any(
            0 <= dot.box.middle_x - boundary.right <= 1.5 * system.space
            for dot in found.repeat_dots
        ):
            return True
    return False


def _read_region(
    state: _State,
    page: Page,
    system: System,
    found: Found,
    signs: Signs,
    applied: dict[int, int],
    region: tuple[float, float, float],
) -> partwise.Bar:
    left, right, first = region
    running = state.running
    for key in signs.keys:
        if left <= key.x < first:
            running.fifths = key.fifths
    for sign in signs.times:
        if left <= sign.x < first:
            running.time = (sign.numerator, sign.denominator, sign.symbol)
    bar = partwise.Bar()
    if state.told_key != running.fifths:
        bar.key = Key(running.fifths)
        state.told_key = running.fifths
    if state.told_time != running.time:
        bar.time = running.time
        state.told_time = running.time
    measure = Fraction(running.time[0], running.time[1])
    by_staff: list[list[Chord]] = []
    pitches: dict[int, tuple[Pitch, ...]] = {}
    for staff_index in range(len(system.staves)):
        chords = sorted(
            (c for c in found.chords if c.staff == staff_index and left <= c.x < right),
            key=lambda chord: chord.x,
        )
        _pitch_staff(state, system, signs, applied, staff_index, chords, pitches, bar)
        by_staff.append(chords)
    plain = [[c for c in chords if not c.small] for chords in by_staff]
    short = short_bar(plain, measure)
    length = short if short is not None else measure
    if short is not None and not state.part.bars:
        bar.pickup = True
    for staff_index, chords in enumerate(plain):
        _write_staff(state, page, system, bar, staff_index, chords, pitches, length)
    _bar_line(state, system, found, bar, right)
    return bar


def _pitch_staff(
    state: _State,
    system: System,
    signs: Signs,
    applied: dict[int, int],
    staff_index: int,
    chords: list[Chord],
    pitches: dict[int, tuple[Pitch, ...]],
    bar: partwise.Bar,
) -> None:
    running = state.running
    clefs = [clef for clef in signs.clefs if clef.staff == staff_index]
    memory: dict[int, int] = {}
    staff = system.staves[staff_index]
    for position, chord in enumerate(chords):
        while applied[staff_index] < len(clefs) and clefs[applied[staff_index]].x < chord.x:
            clef = clefs[applied[staff_index]]
            running.middles[staff_index] = clef.middle
            running.clefs[staff_index] = clef.clef
            applied[staff_index] += 1
        if position == 0:
            current = running.clefs.get(staff_index, Clef.TREBLE)
            if state.told_clefs.get(staff_index) != current:
                bar.clefs[staff_index + 1] = current
                state.told_clefs[staff_index] = current
        middle = running.middles.get(staff_index, 34)
        found = [pitch_of(head, staff, middle, running.fifths, memory) for head in chord.heads]
        pitches[id(chord)] = tuple(sorted(found, key=lambda pitch: pitch.midi))


def _write_staff(
    state: _State,
    page: Page,
    system: System,
    bar: partwise.Bar,
    staff_index: int,
    chords: list[Chord],
    pitches: dict[int, tuple[Pitch, ...]],
    length: Fraction,
) -> None:
    middle_y = system.staves[staff_index].lines[2]
    sorted_voices = voices(chords, length, middle_y)
    if sorted_voices is None:
        state.unsolved.append(Unsolved(len(state.part.bars) + 1, staff_index, page.number))
        sorted_voices = [chords]
    for number, group in enumerate(sorted_voices):
        whole = len(group) == 1 and group[0].rest is not None and group[0].value == 0
        bar.voices[str(2 * staff_index + number + 1)] = [
            partwise.Sounding(
                length=length if whole else chord.length,
                pitches=pitches.get(id(chord), ()),
                whole_bar=whole,
                staff=staff_index + 1,
            )
            for chord in group
        ]


def _boundary_at(system: System, edge: float) -> Boundary | None:
    for boundary in system.boundaries:
        if (boundary.left + boundary.right) / 2 == edge:
            return boundary
    return None


def _bar_line(state: _State, system: System, found: Found, bar: partwise.Bar, edge: float) -> None:
    if state.repeat_next:
        bar.repeat_start = True
        state.repeat_next = False
    boundary = _boundary_at(system, edge)
    if boundary is None:
        return
    if boundary.count == 2:
        bar.style = "light-heavy" if boundary.thick else "light-light"
    reach = 1.5 * system.space
    for dot in found.repeat_dots:
        if 0 <= boundary.left - dot.box.middle_x <= reach:
            bar.repeat_end = True
        elif 0 <= dot.box.middle_x - boundary.right <= reach:
            state.repeat_next = True
