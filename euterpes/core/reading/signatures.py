"""Clefs, key and time signatures, and each note's pitch.

A system opens with clefs, a key signature and a time signature; a clef may change inside a
line, and a key or a time signature at a bar line. Which bar a sign belongs to is told by the
regions between the bar lines.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from itertools import pairwise

from euterpes.core.model import Clef
from euterpes.core.pitch import Key, Pitch
from euterpes.core.reading import names
from euterpes.core.reading.notes import Found, Head
from euterpes.core.reading.page import Box, Glyph, Page
from euterpes.core.reading.staves import Staff, System, nearest

_MIDDLES = {"G": (Clef.TREBLE, 34), "F": (Clef.BASS, 22)}


@dataclass(frozen=True, slots=True)
class ClefSign:
    """A clef on a staff.

    Attributes:
        x: Where it stands.
        staff: Which staff of the system, from 0.
        clef: Which clef it is.
        middle: The note on the staff's middle line under it, as steps from C0: octave times 7
            plus the step (B4 is 34).
    """

    x: float
    staff: int
    clef: Clef
    middle: int


@dataclass(frozen=True, slots=True)
class KeySign:
    """A key signature: where it stands, and its sharps (positive) or flats (negative)."""

    x: float
    fifths: int


@dataclass(frozen=True, slots=True)
class TimeSign:
    """A time signature: where it stands and what it says; ``symbol`` is common, cut or empty."""

    x: float
    numerator: int
    denominator: int
    symbol: str = ""


@dataclass(frozen=True, slots=True)
class Signs:
    """The signatures of one system, each kind from the left."""

    clefs: tuple[ClefSign, ...]
    keys: tuple[KeySign, ...]
    times: tuple[TimeSign, ...]


@dataclass
class Running:
    """What is in force as the page is read: carried from one system to the next.

    Attributes:
        middles: For each staff, the note on its middle line under the clef in force.
        clefs: For each staff, the clef in force.
        fifths: The key signature in force.
        time: The time signature in force, as (numerator, denominator, symbol).
    """

    middles: dict[int, int] = field(default_factory=dict)
    clefs: dict[int, Clef] = field(default_factory=dict)
    fifths: int = 0
    time: tuple[int, int, str] = (4, 4, "")


def regions(system: System, found: Found) -> list[tuple[float, float]]:
    """The stretches of a system that hold music, from the left.

    Each runs from one bar line (or the system's left edge) to the next, and is left out when no
    note or rest stands in it: that is what stands before a repeat sign that opens a line, or a
    warning signature after a line's last bar line.
    """
    edges = [system.left] + [(b.left + b.right) / 2 for b in system.boundaries]
    last = system.boundaries[-1].right if system.boundaries else None
    if last is None or system.right - last > 2 * system.space:
        edges.append(system.right + system.space)
    spans = list(pairwise(edges))
    return [
        (left, right)
        for left, right in spans
        if any(left <= chord.x < right for chord in found.chords)
    ]


def _usual(found: Found) -> float:
    sizes = Counter(round(head.glyph.size, 1) for chord in found.chords for head in chord.heads)
    return sizes.most_common(1)[0][0] if sizes else 20.0


def read_signs(page: Page, systems: Sequence[System], index: int, found: Found) -> Signs:
    """The clefs, key signatures and time signatures of one system."""
    system = systems[index]
    own: dict[int, int] = {}
    for gi, glyph in enumerate(page.glyphs):
        place = nearest(systems, glyph.box.left, glyph.box.middle_y)
        if place is not None and place[0] == index:
            own[gi] = place[1]
    spans = regions(system, found)
    clefs = _clefs(page, system, own)
    keys = _keys(page, system, found, own, spans)
    times = _times(page, system, found, own, spans)
    return Signs(tuple(clefs), tuple(keys), tuple(times))


def _clefs(page: Page, system: System, own: dict[int, int]) -> list[ClefSign]:
    found: list[ClefSign] = []
    for gi, staff_index in own.items():
        glyph = page.glyphs[gi]
        read = names.clef(glyph.name)
        if read is None:
            continue
        staff = system.staves[staff_index]
        made = _clef(read[0], glyph, staff)
        if made is None:
            continue
        clef, middle = made
        clef, middle = _octave(page, system, own, glyph, clef, middle)
        found.append(ClefSign(glyph.box.left, staff_index, clef, middle))
    return sorted(found, key=lambda sign: (sign.staff, sign.x))


def _clef(sign: str, glyph: Glyph, staff: Staff) -> tuple[Clef, int] | None:
    if sign in _MIDDLES:
        return _MIDDLES[sign]
    position = round(staff.position(glyph.y))
    if position == 0:
        return Clef.ALTO, 28
    if position == 2:
        return Clef.TENOR, 26
    return None


def _eights(page: Page, own: dict[int, int], clef_glyph: Glyph) -> list[tuple[float, Box]]:
    """The small 8s that may stand at a clef: a music sign, or italic digits of a text font."""
    small = 0.9 * clef_glyph.size + 0.1
    marks = [
        (page.glyphs[gi].x, page.glyphs[gi].box)
        for gi in own
        if names.digit(page.glyphs[gi].name) == 8 and page.glyphs[gi].size < small
    ]
    marks.extend(
        (word.box.left, word.box)
        for word in page.words
        if word.text == "8" and word.italic and word.size < small
    )
    return marks


def _octave(
    page: Page, system: System, own: dict[int, int], clef_glyph: Glyph, clef: Clef, middle: int
) -> tuple[Clef, int]:
    space = system.space
    box = clef_glyph.box
    for x, mark in _eights(page, own, clef_glyph):
        if not box.left - space <= x <= box.right:
            continue
        if _starts_dashes(page, mark, space):
            continue  # an 8va sign over the first notes, not an 8 on the clef
        if box.bottom - 0.5 * space <= mark.top <= box.bottom + 2 * space:
            return (Clef.TREBLE_8VB if clef is Clef.TREBLE else clef), middle - 7
        if box.top - 3 * space <= mark.bottom <= box.top + 0.5 * space:
            return clef, middle + 7
    return clef, middle


def _starts_dashes(page: Page, mark: Box, space: float) -> bool:
    """Whether a level dashed line begins right after a mark, as an octave sign's does."""
    for stroke in page.strokes:
        if stroke.shape != "line" or not stroke.dashed:
            continue
        (x0, y0), (x1, y1) = stroke.corners[:2]
        if abs(y1 - y0) > 0.05 or abs(x1 - x0) < space:
            continue
        if (
            mark.right - space <= min(x0, x1) <= mark.right + 3 * space
            and mark.top - space <= y0 <= mark.bottom + space
        ):
            return True
    return False


def _edges(
    system: System, spans: list[tuple[float, float]], found: Found
) -> list[tuple[float, float, float]]:
    """Each region with the x of its first chord; the first region reaches left of the staff."""
    out = []
    for number, (left, right) in enumerate(spans):
        first = min(chord.x for chord in found.chords if left <= chord.x < right)
        if number == 0:
            left = system.left - 12 * system.space
        out.append((left, right, first))
    return out


def _keys(
    page: Page,
    system: System,
    found: Found,
    own: dict[int, int],
    spans: list[tuple[float, float]],
) -> list[KeySign]:
    usual = _usual(found)
    top_loose = [
        glyph
        for glyph in found.loose
        # A key signature is set as large as the notes: a small flat is a grace note's own.
        if glyph.size > 0.8 * usual
        and any(page.glyphs[gi] is glyph and staff == 0 for gi, staff in own.items())
    ]
    keys: list[KeySign] = []
    for number, (left, _right, first) in enumerate(_edges(system, spans, found)):
        group = [glyph for glyph in top_loose if left <= glyph.x < first]
        if not group:
            if number == 0:
                keys.append(KeySign(system.left, 0))
            continue
        fifths = sum(1 for g in group if names.accidental(g.name) == 1)
        fifths -= sum(1 for g in group if names.accidental(g.name) == -1)
        keys.append(KeySign(min(g.x for g in group), fifths))
    return keys


def _times(
    page: Page,
    system: System,
    found: Found,
    own: dict[int, int],
    spans: list[tuple[float, float]],
) -> list[TimeSign]:
    staff = system.staves[0]
    usual = _usual(found)
    space = system.space
    top = [page.glyphs[gi] for gi, staff_index in own.items() if staff_index == 0]
    digits = [
        glyph
        for glyph in top
        if names.digit(glyph.name) is not None
        and glyph.size > 0.9 * usual
        and staff.top - 0.2 <= glyph.y <= staff.bottom + 0.2
    ]
    times: list[TimeSign] = []
    for left, _right, first in _edges(system, spans, found):
        stretch = sorted((g for g in digits if left <= g.x < first), key=lambda g: g.x)
        upper = [g for g in stretch if abs(g.y - staff.lines[2]) < 0.3 * space]
        lower = [g for g in stretch if abs(g.y - staff.lines[4]) < 0.3 * space]
        if upper and lower:
            times.append(TimeSign(stretch[0].x, _number(upper), _number(lower), ""))
        for glyph in top:
            symbol = names.time_sign(glyph.name)
            if symbol is not None and left <= glyph.x < first:
                times.append(TimeSign(glyph.x, *symbol))
    return sorted(times, key=lambda sign: sign.x)


def _number(digits: list[Glyph]) -> int:
    return int("".join(str(names.digit(glyph.name)) for glyph in digits))


def pitch_of(head: Head, staff: Staff, middle: int, fifths: int, memory: dict[int, int]) -> Pitch:
    """The pitch of a head, and the bar's memory of accidentals brought up to date."""
    del staff
    number = middle + head.position
    step, octave = number % 7, number // 7
    if head.alter is not None:
        memory[number] = head.alter
    alter = memory[number] if number in memory else Key(fifths).alteration(step)
    return Pitch(step, alter, octave)
