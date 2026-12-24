"""Clefs, key and time signatures, and each note's pitch.

A system opens with clefs, a key signature and a time signature; a clef may change inside a
line, and a key or a time signature at a bar line. Which bar a sign belongs to is told by the
regions between the bar lines.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from itertools import pairwise

from euterpes.core.model import Clef
from euterpes.core.pitch import Key, Pitch
from euterpes.core.reading import names
from euterpes.core.reading.notes import Found, Head
from euterpes.core.reading.page import Box, Glyph, Page, Word
from euterpes.core.reading.phrases import POINT_MM
from euterpes.core.reading.staves import Staff, System, nearest

_MIDDLES = {"G": (Clef.TREBLE, 34), "F": (Clef.BASS, 22)}
_OTHER_LINES = {
    ("G", -4): (Clef.TREBLE, 36),  # the old French violin clef
    ("F", 0): (Clef.BARITONE, 24),
    ("F", 4): (Clef.BASS, 20),  # the subbass
}
"""The G and F clefs on another line than the usual, each with its middle line's note and the clef
of today to write: the notes are read by where the sign stands. The F clef on the middle line is
the baritone's, which the C clef on the top line is too."""
_C_CLEFS = {
    -4: Clef.SOPRANO,
    -2: Clef.MEZZOSOPRANO,
    0: Clef.ALTO,
    2: Clef.TENOR,
    4: Clef.BARITONE,
}
"""The C clef on each line of the staff, by the line's height: the line it stands on is C4."""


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
    """A key signature: where it stands, and its sharps (positive) or flats (negative).

    ``staff`` is the staff of the system that prints it, from 0. ``left`` is where its ink begins:
    in some music fonts that is not where its first sign is set.
    """

    x: float
    fifths: int
    staff: int = 0
    left: float = field(default=0.0, compare=False)


@dataclass(frozen=True, slots=True)
class TimeSign:
    """A time signature: where it stands and what it says; ``symbol`` is common, cut or empty."""

    x: float
    numerator: int
    denominator: int
    symbol: str = ""


@dataclass(frozen=True, slots=True)
class Signs:
    """The signatures of one system, each kind from the left.

    ``keys`` are the top staff's; ``staff_keys`` are the signatures another staff prints that
    say something other than the top staff's at that place (a part in another key).
    """

    clefs: tuple[ClefSign, ...]
    keys: tuple[KeySign, ...]
    times: tuple[TimeSign, ...]
    staff_keys: tuple[KeySign, ...] = ()
    eights: tuple[Word, ...] = ()
    """The words of the page that are the 8 of a clef, and so no words."""


@dataclass
class Running:
    """What is in force as the page is read: carried from one system to the next.

    Attributes:
        middles: For each staff, the note on its middle line under the clef in force.
        clefs: For each staff, the clef in force.
        fifths: For each staff, the key signature in force (a staff has its own key).
        time: The time signature in force, as (numerator, denominator, symbol).
    """

    middles: dict[int, int] = field(default_factory=dict)
    clefs: dict[int, Clef] = field(default_factory=dict)
    fifths: dict[int, int] = field(default_factory=dict)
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


def _usual(found: Found, system: System) -> float:
    sizes = Counter(
        round(system.full_size(head.glyph.size, chord.staff), 1)
        for chord in found.chords
        for head in chord.heads
    )
    if not sizes:  # a music font is as tall as its staff
        return 4 * system.space / POINT_MM
    return sizes.most_common(1)[0][0]


def read_signs(page: Page, systems: Sequence[System], index: int, found: Found) -> Signs:
    """The clefs, key signatures and time signatures of one system."""
    system = systems[index]
    own: dict[int, int] = {}
    for gi, glyph in enumerate(page.glyphs):
        place = nearest(systems, glyph.box.left, glyph.box.middle_y)
        if place is not None and place[0] == index:
            own[gi] = place[1]
    spans = regions(system, found)
    if not spans and system.boundaries:  # a line with no music has its signatures all the same
        spans = [(system.left, system.boundaries[0].left)]
    clefs, eights = _clefs(page, system, own)
    groups = _groups(page, system, found, own, (spans, clefs))
    keys = _keys(groups[0], system) if groups else []
    times = _times(page, system, found, own, spans)
    return Signs(tuple(clefs), tuple(keys), tuple(times), tuple(_staff_keys(groups)), tuple(eights))


def _clefs(page: Page, system: System, own: dict[int, int]) -> tuple[list[ClefSign], list[Word]]:
    """The clefs of a system, and the words that are their 8s."""
    found: list[ClefSign] = []
    eights: list[Word] = []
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
        octaves, box = _octave(page, system, own, glyph)
        eights += [word for word in page.words if word.box is box]
        if octaves < 0 and clef is Clef.TREBLE:
            clef = Clef.TREBLE_8VB
        found.append(ClefSign(glyph.box.left, staff_index, clef, middle + 7 * octaves))
    return sorted(found, key=lambda sign: (sign.staff, sign.x)), eights


def _clef(sign: str, glyph: Glyph, staff: Staff) -> tuple[Clef, int] | None:
    position = round(staff.position(glyph.y))
    if sign in _MIDDLES:
        return _OTHER_LINES.get((sign, position), _MIDDLES[sign])
    clef = _C_CLEFS.get(position)
    return None if clef is None else (clef, 28 - position)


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
    page: Page, system: System, own: dict[int, int], clef_glyph: Glyph
) -> tuple[int, Box | None]:
    """The octave an 8 at a clef moves it, 1 up or -1 down, and where the 8 is; 0 without one."""
    space = system.space
    box = clef_glyph.box
    for x, mark in _eights(page, own, clef_glyph):
        if not box.left - space <= x <= box.right:
            continue
        if _starts_dashes(page, mark, space):
            continue  # an 8va sign over the first notes, not an 8 on the clef
        if box.bottom - 0.5 * space <= mark.top <= box.bottom + 2 * space:
            return -1, mark
        if mark.left <= system.left + space:
            continue  # the number of the system's first bar, set where the staff begins
        over = box.top - 3 * space <= mark.bottom <= box.top + 0.5 * space
        if over and not _under_a_clef(page, own, mark, space):
            return 1, mark
    return 0, None


def _under_a_clef(page: Page, own: dict[int, int], mark: Box, space: float) -> bool:
    """Whether an 8 hangs from a clef: the clef of the staff over the one it stands above."""
    clefs = [page.glyphs[gi].box for gi in own if names.clef(page.glyphs[gi].name) is not None]
    return any(
        box.left - space <= mark.middle_x <= box.right
        and box.bottom - 0.5 * space <= mark.top <= box.bottom + 2 * space
        for box in clefs
    )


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
    system: System, spans: list[tuple[float, float]], found: Found, staff: int | None = None
) -> list[tuple[float, float, float]]:
    """Each region with the x of its first chord; the first region reaches left of the staff.

    Grace notes on other staves than ``staff`` do not count, if it is told: LilyPond sets the
    signatures after those on a staff that has no grace notes there.
    """
    chords = [c for c in found.chords if staff is None or not c.small or c.staff == staff]
    out = []
    for number, (left, right) in enumerate(spans):
        first = min((c.x for c in chords if left <= c.x < right), default=right)
        if number == 0:
            left = system.left - 12 * system.space
        out.append((left, right, first))
    return out


def _groups(
    page: Page,
    system: System,
    found: Found,
    own: dict[int, int],
    where: tuple[list[tuple[float, float]], list[ClefSign]],
) -> list[list[KeySign | None]]:
    """For each staff of a system and each of its regions, the key signature that staff prints.

    A key signature belongs to its staff: a part that transposes, or one in another key, prints
    its own. It has no ledger lines: an accidental over the staff is an editor's, or a trill's.
    ``None`` is a region where the staff prints no accidentals before its first note. One that
    stands after another staff's grace notes is told as if it stood at the first of them.
    """
    spans, clefs = where
    usual = _usual(found, system)
    loose = [
        (glyph, staff)
        for gi, staff in own.items()
        for glyph in found.loose
        # A key signature is set as large as the notes: a small flat is a grace note's own.
        if system.full_size(glyph.size, staff) > 0.8 * usual and page.glyphs[gi] is glyph
    ]
    out: list[list[KeySign | None]] = []
    for staff in range(len(system.staves)):
        lines = system.staves[staff]
        mine = [g for g, where in loose if where == staff and abs(lines.position(g.y)) < 5.5]
        row: list[KeySign | None] = []
        edges = zip(_edges(system, spans, found), _edges(system, spans, found, staff), strict=True)
        for (left, _, start), (_, _, first) in edges:
            begin = max(left, lines.left)  # before it: "Clarinet in B♭"
            group = [glyph for glyph in mine if begin <= glyph.x < first]
            group += _between(page, found, own, (staff, left), group)
            group = _row(group, lines, (clefs, staff), system.space)
            fifths = sum(1 for g in group if names.accidental(g.name) == 1)
            fifths -= sum(1 for g in group if names.accidental(g.name) == -1)
            place = min((start - 0.1, *(glyph.x for glyph in group)))
            ink = min((glyph.box.left for glyph in group), default=0.0)
            row.append(KeySign(place, fifths, staff, ink) if group else None)
        out.append(row)
    return out


_FLATS = (6, 2, 5, 1, 4, 0, 3)
_SHARPS = (3, 0, 4, 1, 5, 2, 6)


def _row(
    group: list[Glyph], staff: Staff, whose: tuple[list[ClefSign], int], space: float
) -> list[Glyph]:
    """The key signature among the accidentals left of a staff's first note.

    It is the row of sharps (or of flats) that stands from the clef rightward, each close to
    the one before and each on the note its place in the order of sharps (F C G D A E B) or
    flats (B E A D G C F) gives it. An accidental set apart from the row, or of the other kind,
    is the first note's own; so is any that breaks the order. Naturals that cancel an old key
    come first and are kept with the row.
    """
    ordered = sorted(group, key=lambda glyph: glyph.x)
    row: list[Glyph] = []
    for glyph in ordered:
        kinds = {names.accidental(g.name) for g in [*row, glyph]} - {0}
        gap = glyph.x - row[-1].box.right if row else 0.0
        if len(kinds) > 1 or gap > 1.8 * space or not _steps_on(row, glyph, space):
            break
        row.append(glyph)
    clefs, number = whose
    while row and not _in_order(row, staff, clefs, number):
        row.pop()
    return row


def _steps_on(row: list[Glyph], glyph: Glyph, space: float) -> bool:
    """Whether ``glyph`` stands one step further along a row at the row's own step.

    A key signature is set at one step from each accidental to the next; an accidental that
    breaks the step (a note's, stacked beside its head) is not part of it.
    """
    if len(row) < 2 or len({g.name for g in (*row[-2:], glyph)}) != 1:
        return True
    return abs((glyph.x - row[-1].x) - (row[-1].x - row[-2].x)) <= 0.4 * space


def _in_order(row: list[Glyph], staff: Staff, clefs: list[ClefSign], number: int) -> bool:
    """Whether the accidentals of a row stand on the first notes of their order, under the clef."""
    mine = [clef for clef in clefs if clef.staff == number and clef.x <= row[0].x]
    marks = [g for g in row if names.accidental(g.name) != 0]
    if not mine or not marks:
        return True  # without its clef the notes cannot be told; naturals alone are unjudged
    order = _SHARPS if names.accidental(marks[0].name) == 1 else _FLATS
    steps = sorted((mine[-1].middle + round(staff.position(g.y))) % 7 for g in marks)
    return steps == sorted(order[: len(marks)])


def _between(
    page: Page, found: Found, own: dict[int, int], staff_from: tuple[int, float], group: list[Glyph]
) -> list[Glyph]:
    """The accidentals a note took that stand left of a key signature's other accidentals.

    The accidental of a note is the one nearest its head, with none between them. A flat that
    a note on its line took, with another accidental of the staff set to its right before the
    first note, is a step of the key signature; but no two steps of one stand one over the other.
    """
    if not group:
        return []
    staff, left = staff_from
    ends = max(glyph.x for glyph in group)
    loose = {id(glyph) for glyph in found.loose}
    return [
        glyph
        for gi, where in own.items()
        for glyph in [page.glyphs[gi]]
        if where == staff
        and names.accidental(glyph.name) in (1, -1)
        and id(glyph) not in loose
        and left <= glyph.x < ends
        and all(abs(glyph.x - other.x) > 0.5 * glyph.box.width for other in group)
    ]


def _keys(groups: list[KeySign | None], system: System) -> list[KeySign]:
    """The top staff's key signatures; a system opens with one, C major if none is printed."""
    keys = [sign for sign in groups if sign is not None]
    if groups and groups[0] is None:
        keys.insert(0, KeySign(system.left, 0))
    return keys


def _staff_keys(groups: list[list[KeySign | None]]) -> list[KeySign]:
    """The signatures a staff prints that differ from the top staff's in the same region.

    A staff that prints none follows the top staff, as does one that prints the same. Where a
    system opens every staff prints its key: one with none there, as timpani have, is in C.
    """
    top = groups[0] if groups else []
    out: list[KeySign] = []
    for staff, row in enumerate(groups[1:], 1):
        if row and row[0] is None and top[0] is not None and top[0].fifths != 0:
            out.append(KeySign(top[0].x, 0, staff))
        for number, sign in enumerate(row):
            if sign is None:
                continue
            above = top[number]
            if above is None and (number > 0 or sign.fifths == 0):
                continue  # a key changes on every staff at once: a lone row is a note's
            if above is None or above.fifths != sign.fifths:
                out.append(sign)
    return out


_ONE_NUMBER = {2: (2, 2), 3: (3, 4)}
"""The metres that older music prints as one number in the middle of the staff."""


def _times(
    page: Page,
    system: System,
    found: Found,
    own: dict[int, int],
    spans: list[tuple[float, float]],
) -> list[TimeSign]:
    staff = system.staves[0]
    usual = _usual(found, system)
    space = staff.space
    signs = (page.glyphs[gi] for gi, staff_index in own.items() if staff_index == 0)
    # A staff set twice over, once for each voice, has its metre printed twice in one place.
    top = list({(sign.name, round(sign.x, 1), round(sign.y, 1)): sign for sign in signs}.values())
    digits = [
        glyph
        for glyph in top
        if (names.digit(glyph.name) is not None or names.is_plus(glyph.name))
        and system.full_size(glyph.size, 0) > 0.9 * usual
        and staff.top - 0.2 <= glyph.y <= staff.bottom + 0.2
    ]
    symbols = [glyph for glyph in top if names.time_sign(glyph.name) is not None]
    times: list[TimeSign] = []
    edges = zip(_edges(system, spans, found), _edges(system, spans, found, 0), strict=True)
    for (left, _, first), (_, _, after_graces) in edges:
        start = first
        if not any(left <= glyph.x < first for glyph in (*digits, *symbols)):
            first = after_graces
        stretch = sorted((g for g in digits if left <= g.x < first), key=lambda g: g.x)
        middle_line, near = staff.lines[2], 0.3 * space  # the two numbers meet at it
        upper = [g for g in stretch if abs(g.y - middle_line) < near]
        lower = [
            g
            for g in stretch
            if abs(g.y - staff.lines[4]) < near or abs(g.box.top - middle_line) < near
        ]
        if _numbers(upper) and _numbers(lower):
            added = any(names.is_plus(glyph.name) for glyph in stretch)
            place = min(stretch[0].x, start - 0.1)
            times.append(TimeSign(place, *_metre(upper, lower, added), ""))
        middle = [g for g in stretch if abs(g.y - staff.lines[3]) < 0.3 * space]
        if middle == stretch and len(middle) == 1 and _number(middle) in _ONE_NUMBER:
            times.append(TimeSign(middle[0].x, *_ONE_NUMBER[_number(middle)]))
        for glyph in symbols:
            symbol = names.time_sign(glyph.name)
            if symbol is not None and left <= glyph.x < first:
                times.append(TimeSign(min(glyph.x, start - 0.1), *symbol))
    return sorted(times, key=lambda sign: sign.x)


def _numbers(signs: list[Glyph]) -> list[tuple[int, float]]:
    """The numbers in a row of digits, each with its middle: a gap or a plus sign parts two."""
    found: list[list[Glyph]] = [[]]
    for sign in signs:
        if names.is_plus(sign.name):
            found.append([])
            continue
        if found[-1] and sign.x - found[-1][-1].x > 1.7 * sign.box.width:
            found.append([])
        found[-1].append(sign)
    return [
        (_number(digits), (digits[0].box.left + digits[-1].box.right) / 2)
        for digits in found
        if digits
    ]


def _metre(upper: list[Glyph], lower: list[Glyph], added: bool) -> tuple[int, int]:
    """The metre that rows of numbers show.

    One of several parts, joined by plus signs (3+2 over 8, or 3/8 + 2/4), is as long as all of
    them. Of two metres side by side, which take turns, it is the first.
    """
    under = _numbers(lower)
    parts = [
        Fraction(number, min(under, key=lambda each: abs(each[1] - middle))[0] or 1)
        for number, middle in _numbers(upper)
    ]
    whole = math.lcm(*(number for number, _ in under)) if added else under[0][0]
    length = sum(parts, Fraction(0)) if added else parts[0]
    return int(length * whole), whole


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
    if head.over is not None:
        alter = head.over
    return Pitch(step, alter, octave)
