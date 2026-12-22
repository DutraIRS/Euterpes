"""Marks: articulations, dynamics, hairpins, fingerings, pedal signs and octave signs.

Each is found from the signs and strokes of one system and given to the chord it stands at.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from euterpes.core.importers.partwise import MARKS
from euterpes.core.reading import names
from euterpes.core.reading.notes import Chord, Found
from euterpes.core.reading.page import Box, Page, Stroke, Word
from euterpes.core.reading.staves import System, nearest

DYNAMICS = frozenset(
    {
        "pppp",
        "ppp",
        "pp",
        "p",
        "mp",
        "mf",
        "f",
        "ff",
        "fff",
        "ffff",
        "fp",
        "sf",
        "sfz",
        "sfp",
        "fz",
        "rf",
        "rfz",
        "sffz",
    }
)
"""The dynamics read: a group of letters that spells none of these is dropped."""

_OCTAVE_WORDS = {
    "8": 1,
    "8va": 1,
    "8vb": 1,
    "8ba": 1,
    "15": 2,
    "15ma": 2,
    "15mb": 2,
}


@dataclass(frozen=True, slots=True)
class OctaveSign:
    """An octave sign over or under a stretch of a staff.

    Attributes:
        staff: Which staff of the system, from 0.
        left: Where the stretch begins.
        right: Where it ends.
        octaves: How many octaves the notes sound above where they are drawn (negative: below);
            0 for a sign that goes on from the line before.
        open: Whether it runs on into the next line.
    """

    staff: int
    left: float
    right: float
    octaves: int
    open: bool = False


@dataclass(frozen=True, slots=True)
class Marks:
    """The marks of one system. A chord is named by its index in ``found.chords``.

    Attributes:
        scripts: (chord, a name of ``partwise.MARKS``).
        dynamics: (chord, the dynamic).
        hairpins: (chord, ``crescendo``, ``diminuendo`` or ``stop``); ``crescendo text`` and
            ``diminuendo text`` for one set as words and dashes.
        fingers: (chord, index of the head in the chord, the finger, whether it is set below).
        pedals: (chord, ``start``, ``stop`` or ``change``).
        octaves: The octave signs.
        taken: The words of the page that are octave signs or hairpins, and so no words.
    """

    scripts: tuple[tuple[int, str], ...]
    dynamics: tuple[tuple[int, str], ...]
    hairpins: tuple[tuple[int, str], ...]
    fingers: tuple[tuple[int, int, int, bool], ...]
    pedals: tuple[tuple[int, str], ...]
    octaves: tuple[OctaveSign, ...]
    taken: tuple[Word, ...] = ()


def _middle(chord: Chord) -> float:
    glyph = chord.rest if chord.rest is not None else chord.heads[0].glyph
    return chord.x + glyph.box.width / 2


def _span(chord: Chord) -> tuple[float, float]:
    """A chord's top and its bottom: the smallest and the largest height of its heads."""
    if chord.rest is not None:
        return chord.rest.box.top, chord.rest.box.bottom
    ys = [head.glyph.y for head in chord.heads]
    return min(ys), max(ys)


def _gap(chord: Chord, y: float) -> float:
    top, bottom = _span(chord)
    return min(abs(y - top), abs(y - bottom))


def _staff_above(system: System, y: float) -> int:
    """The last staff whose bottom line is above ``y``; the first when none is."""
    found = 0
    for number, staff in enumerate(system.staves):
        if staff.bottom < y:
            found = number
    return found


def _chord_at(found: Found, staff: int, x: float, reach: float) -> int | None:
    best: tuple[float, int] | None = None
    for number, chord in enumerate(found.chords):
        if chord.staff != staff or chord.small:
            continue
        distance = abs(_middle(chord) - x)
        if distance <= reach and (best is None or distance < best[0]):
            best = (distance, number)
    return None if best is None else best[1]


def read_marks(page: Page, systems: Sequence[System], index: int, found: Found) -> Marks:
    """The marks of one system."""
    system = systems[index]
    mine = _Mine(page, systems, index, found)
    worded, hairpin_words = _text_hairpins(mine)
    hairpins = dict(_hairpins(mine))
    for chord, kind in worded:
        if kind != "stop" or chord not in hairpins:
            hairpins[chord] = kind
    return Marks(
        tuple(_scripts(mine)),
        tuple(_dynamics(mine)),
        tuple(sorted(hairpins.items())),
        tuple(_fingers(mine)),
        tuple(_pedals(mine)),
        tuple(_octaves(mine, system)),
        (*_octave_sources(mine), *hairpin_words),
    )


@dataclass(frozen=True, slots=True)
class _Mine:
    """What the rules share while one system's marks are read."""

    page: Page
    systems: Sequence[System]
    index: int
    found: Found

    @property
    def system(self) -> System:
        return self.systems[self.index]

    @property
    def space(self) -> float:
        return self.system.space

    def place(self, x: float, y: float) -> int | None:
        """The staff of this system a point belongs to; None when it is another system's."""
        found = nearest(self.systems, x, y)
        if found is None or found[0] != self.index:
            return None
        return found[1]


def _scripts(mine: _Mine) -> list[tuple[int, str]]:
    found: set[tuple[int, str]] = set()
    chords = mine.found.chords
    for glyph in mine.page.glyphs:
        name = names.script(glyph.name)
        if name is None or name not in MARKS:
            continue
        staff = mine.place(glyph.box.middle_x, glyph.box.middle_y)
        if staff is None:
            continue
        on_staff = [(n, c) for n, c in enumerate(chords) if c.staff == staff]
        if name == "breathe":
            before = [n for n, c in on_staff if c.x < glyph.box.left]
            if before:
                found.add((before[-1], name))
            continue
        # A head shoved aside by a second or an accidental stands off the sign's middle.
        for reach in (1.2, 1.6):
            near = [
                (_gap(c, glyph.box.middle_y), n)
                for n, c in on_staff
                if abs(_middle(c) - glyph.box.middle_x) <= reach * mine.space
            ]
            if near:
                found.add((min(near)[1], name))
                break
    found.update((chord, "arpeggio") for chord in _arpeggios(mine))
    return sorted(found)


def _arpeggios(mine: _Mine) -> set[int]:
    """The chords an arpeggio's wavy line stands before.

    The line is a stack of one sign above another, with an arrow at one end; a stack is one
    arpeggio, and it belongs to the chord just right of it whose heads it runs along.
    """
    space = mine.space
    pieces = sorted(
        (
            g.box
            for g in mine.page.glyphs
            if g.name == "scripts.arpeggio" or g.name.startswith("scripts.arpeggio.arrow")
        ),
        key=lambda b: (round(b.middle_x), b.top),
    )
    stacks: list[list[Box]] = []
    for box in pieces:
        for stack in stacks:
            last = stack[-1]
            beside = abs(box.middle_x - last.middle_x) <= 0.5 * space
            if beside and box.top <= last.bottom + 0.5 * space:
                stack.append(box)
                break
        else:
            stacks.append([box])
    found: set[int] = set()
    for stack in stacks:
        top, bottom = min(b.top for b in stack), max(b.bottom for b in stack)
        right = max(b.right for b in stack)
        if mine.place(stack[0].middle_x, (top + bottom) / 2) is None:
            continue
        near = [
            (chord.x - right, n)
            for n, chord in enumerate(mine.found.chords)
            if chord.rest is None
            and not chord.small
            and -0.5 * space <= chord.x - right <= 4 * space
            and any(top - space <= head.glyph.y <= bottom + space for head in chord.heads)
        ]
        if near:
            found.add(min(near)[1])
    return found


def _dynamic_groups(mine: _Mine) -> list[tuple[float, float, float, str]]:
    """The dynamics' letters grouped: (left, middle, height, text) of each that spells one."""
    letters = sorted(
        (
            g
            for g in mine.page.glyphs
            if names.dynamic_letter(g.name) is not None
            and g.size > 0.7 * mine.found.usual
            and mine.place(g.box.middle_x, g.box.middle_y) is not None
        ),
        key=lambda g: g.box.left,
    )
    space = mine.space
    groups: list[list[int]] = []
    for number, glyph in enumerate(letters):
        # Letters of staves one above the other interleave by their left edges: look back.
        for group in reversed(groups):
            before = letters[group[-1]]
            spelled = "".join(letters[n].name for n in group) + glyph.name
            if (
                abs(glyph.y - before.y) <= 0.3 * space
                and glyph.box.left - before.box.right <= 0.5 * space
                and any(word.startswith(spelled) for word in DYNAMICS)
            ):
                group.append(number)
                break
        else:
            groups.append([number])
    found: list[tuple[float, float, float, str]] = []
    for group in groups:
        members = [letters[n] for n in group]
        text = "".join(g.name for g in members)
        if text in DYNAMICS:
            left = min(g.box.left for g in members)
            right = max(g.box.right for g in members)
            found.append((left, (left + right) / 2, members[0].y, text))
    return found


def _dynamic_chord(mine: _Mine, middle: float, y: float) -> int | None:
    chord = _chord_at(mine.found, _staff_above(mine.system, y), middle, 3 * mine.space)
    return chord if chord is not None else _any_chord_at(mine.found, middle, 3 * mine.space)


def _dynamics(mine: _Mine) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    for _left, middle, y, text in _dynamic_groups(mine):
        chord = _dynamic_chord(mine, middle, y)
        if chord is not None:
            found.append((chord, text))
    return sorted(found)


def _any_chord_at(found: Found, x: float, reach: float) -> int | None:
    best: tuple[float, int] | None = None
    for number, chord in enumerate(found.chords):
        if chord.small:
            continue
        distance = abs(_middle(chord) - x)
        if distance <= reach and (best is None or distance < best[0]):
            best = (distance, number)
    return None if best is None else best[1]


def _ends(stroke: Stroke) -> tuple[tuple[float, float], tuple[float, float]]:
    first, second = stroke.corners[:2]
    return first, second


def _slanted(mine: _Mine) -> list[Stroke]:
    space = mine.space
    found: list[Stroke] = []
    for stroke in mine.page.strokes:
        if stroke.shape != "line" or stroke.dashed or stroke.width >= 0.3 * space:
            continue
        (x0, y0), (x1, y1) = _ends(stroke)
        if abs(y1 - y0) <= 0.02 or abs(x1 - x0) <= 2 * space:
            continue
        if mine.place((x0 + x1) / 2, (y0 + y1) / 2) is not None:
            found.append(stroke)
    return found


def _joint(
    first: Stroke, second: Stroke
) -> tuple[tuple[float, float], tuple[float, float], tuple[float, float]] | None:
    """Where two lines meet and where each ends otherwise, when they are a hairpin's two sides."""
    for a in _ends(first):
        for b in _ends(second):
            if abs(a[0] - b[0]) > 0.05 or abs(a[1] - b[1]) > 0.05:
                continue
            other_a = next(p for p in _ends(first) if p is not a)
            other_b = next(p for p in _ends(second) if p is not b)
            return a, other_a, other_b
    return None


def _hairpins(mine: _Mine) -> list[tuple[int, str]]:
    space = mine.space
    candidates = _slanted(mine)
    used: set[int] = set()
    found: dict[int, str] = {}
    for i, first in enumerate(candidates):
        for j in range(i + 1, len(candidates)):
            if i in used or j in used:
                continue
            joint = _joint(first, candidates[j])
            if joint is None:
                continue
            point, end_a, end_b = joint
            if abs(end_a[0] - end_b[0]) > 0.1:
                continue
            if not 0.4 * space <= abs(end_a[1] - end_b[1]) <= 3 * space:
                continue
            used.update((i, j))
            _add_hairpin(mine, found, point, end_a)
    return sorted(found.items())


_TEXT_HAIRPINS = {
    "cresc": "crescendo text",
    "crescendo": "crescendo text",
    "dim": "diminuendo text",
    "dimin": "diminuendo text",
    "diminuendo": "diminuendo text",
    "decresc": "diminuendo text",
    "decrescendo": "diminuendo text",
}
"""The words that open a crescendo or decrescendo set as words and a dashed line."""


def _text_hairpins(mine: _Mine) -> tuple[list[tuple[int, str]], list[Word]]:
    """The hairpins set as ``cresc.`` or ``dim.`` with dashes after it, and those words.

    The dashes tell it from the same word standing alone, which is a remark and no hairpin; the
    dashes end over the note where the hairpin stops.
    """
    lines = _dashed_levels(mine)
    space = mine.space
    chords = mine.found.chords
    found: list[tuple[int, str]] = []
    words: list[Word] = []
    for word in mine.page.words:
        kind = _TEXT_HAIRPINS.get(word.text.lower().rstrip("."))
        staff = mine.place(word.box.middle_x, word.box.middle_y) if kind else None
        if kind is None or staff is None:
            continue
        box = word.box
        line = next(
            (
                end
                for left, end, y in lines
                if box.right - 0.5 * space <= left <= box.right + 3 * space
                and abs(y - box.middle_y) <= space
            ),
            None,
        )
        start = _chord_at(mine.found, staff, box.left, 4 * space)
        if line is None or start is None:
            continue
        found.append((start, kind))
        words.append(word)
        stop = next(
            (
                n
                for n, chord in enumerate(chords)
                if chord.staff == staff and not chord.small and _middle(chord) >= line - 0.5 * space
            ),
            None,
        )
        if stop is not None and stop != start:
            found.append((stop, "stop"))
    return found, words


def _add_hairpin(
    mine: _Mine,
    found: dict[int, str],
    point: tuple[float, float],
    end: tuple[float, float],
) -> None:
    space = mine.space
    opening = point[0] < end[0]
    kind = "crescendo" if opening else "diminuendo"
    staff = _staff_above(mine.system, point[1])
    left, right = (point[0], end[0]) if opening else (end[0], point[0])
    start = _chord_at(mine.found, staff, left, 4 * space)
    if start is None:
        return
    stop = _dynamic_after(mine, right, point[1])
    if stop is None:
        stop = _chord_at(mine.found, staff, right, 4 * space)
    if stop is None or stop == start:
        later = [
            n
            for n, c in enumerate(mine.found.chords)
            if c.staff == staff and not c.small and c.x > mine.found.chords[start].x
        ]
        stop = later[0] if later else None
    found[start] = kind
    if stop is not None and stop not in found:
        found[stop] = "stop"


def _dynamic_after(mine: _Mine, x: float, y: float) -> int | None:
    """The chord of a dynamic that stands just after a hairpin's end: the hairpin leads to it."""
    space = mine.space
    for left, middle, level, _text in _dynamic_groups(mine):
        if -0.5 * space <= left - x <= 1.2 * space and abs(level - y) <= 2 * space:
            return _dynamic_chord(mine, middle, level)
    return None


def _fingers(mine: _Mine) -> list[tuple[int, int, int, bool]]:
    usual = mine.found.usual
    by_chord: dict[int, list[tuple[float, int]]] = {}
    for glyph in mine.page.glyphs:
        digit = names.digit(glyph.name)
        if digit is None or digit > 5 or glyph.size > 0.7 * usual:
            continue
        staff = mine.place(glyph.box.middle_x, glyph.box.middle_y)
        if staff is None:
            continue
        near = [
            (_gap(c, glyph.box.middle_y), n)
            for n, c in enumerate(mine.found.chords)
            if c.staff == staff
            and not c.small
            and abs(_middle(c) - glyph.box.middle_x) <= 1.5 * mine.space
        ]
        if near:
            by_chord.setdefault(min(near)[1], []).append((glyph.box.middle_y, digit))
    found: list[tuple[int, int, int, bool]] = []
    for number, digits in by_chord.items():
        found.extend(_give_fingers(mine.found.chords[number], number, digits))
    return sorted(found)


def _give_fingers(
    chord: Chord, number: int, digits: list[tuple[float, int]]
) -> list[tuple[int, int, int, bool]]:
    if chord.rest is not None:
        return []
    top, bottom = _span(chord)
    above = sorted((d for d in digits if d[0] < top), key=lambda d: d[0])
    below = sorted((d for d in digits if d[0] > bottom), key=lambda d: -d[0])
    beside = [d for d in digits if top <= d[0] <= bottom]
    heads = len(chord.heads)
    taken: dict[int, tuple[int, bool]] = {}
    for place, (_, digit) in enumerate(above[:heads]):
        taken[heads - 1 - place] = (digit, False)
    for place, (_, digit) in enumerate(below[:heads]):
        taken.setdefault(place, (digit, True))
    for y, digit in beside:
        free = [h for h in range(heads) if h not in taken]
        if free:
            head = min(free, key=lambda h: abs(chord.heads[h].glyph.y - y))
            taken[head] = (digit, False)
    return [(number, head, digit, below_) for head, (digit, below_) in taken.items()]


def _pedals(mine: _Mine) -> list[tuple[int, str]]:
    found: dict[int, set[str]] = {}
    last = len(mine.system.staves) - 1
    for glyph in mine.page.glyphs:
        kind = names.pedal(glyph.name)
        if kind is None or mine.place(glyph.box.middle_x, glyph.box.middle_y) is None:
            continue
        chord = None
        for staff in range(last, -1, -1):
            chord = _chord_at(mine.found, staff, glyph.box.left, 3 * mine.space)
            if chord is not None:
                break
        if chord is not None:
            found.setdefault(chord, set()).add(kind)
    return sorted(
        (n, "change" if len(kinds) == 2 else next(iter(kinds))) for n, kinds in found.items()
    )


def _octave_sources(mine: _Mine) -> tuple[Word, ...]:
    """The page words an octave sign is written with: their text and a dashed line after them."""
    lines = _dashed_levels(mine)
    space = mine.space
    found = []
    for word in mine.page.words:
        if (
            word.text.lower() not in _OCTAVE_WORDS
            or mine.place(word.box.middle_x, word.box.middle_y) is None
        ):
            continue
        box = word.box
        if any(
            box.right - space <= left <= box.right + 3 * space
            and box.top - space <= y <= box.bottom + space
            for left, _right, y in lines
        ):
            found.append(word)
    return tuple(found)


@dataclass(frozen=True, slots=True)
class _Word:
    text: str
    box: Box


def _octave_words(mine: _Mine) -> list[_Word]:
    words = [
        _Word(w.text.lower(), w.box)
        for w in mine.page.words
        if w.text.lower() in _OCTAVE_WORDS
        and mine.place(w.box.middle_x, w.box.middle_y) is not None
    ]
    glyphs = sorted(
        (g for g in mine.page.glyphs if names.digit(g.name) in (1, 5, 8)),
        key=lambda g: g.box.left,
    )
    for number, glyph in enumerate(glyphs):
        if mine.place(glyph.box.middle_x, glyph.box.middle_y) is None:
            continue
        digit = names.digit(glyph.name)
        if digit == 8:
            words.append(_Word("8", glyph.box))
        elif digit == 1 and number + 1 < len(glyphs):
            after = glyphs[number + 1]
            if (
                names.digit(after.name) == 5
                and 0 <= after.box.left - glyph.box.right <= 0.5 * mine.space
            ):
                words.append(
                    _Word(
                        "15",
                        Box(
                            glyph.box.left,
                            min(glyph.box.top, after.box.top),
                            after.box.right,
                            max(glyph.box.bottom, after.box.bottom),
                        ),
                    )
                )
    return words


def _dashed_levels(mine: _Mine) -> list[tuple[float, float, float]]:
    """The dashed level lines of the system: (left end, right end, height)."""
    found: list[tuple[float, float, float]] = []
    for stroke in mine.page.strokes:
        if stroke.shape != "line" or not stroke.dashed:
            continue
        (x0, y0), (x1, y1) = _ends(stroke)
        if abs(y1 - y0) > 0.05 or abs(x1 - x0) < mine.space:
            continue
        if mine.place((x0 + x1) / 2, y0) is not None:
            found.append((min(x0, x1), max(x0, x1), y0))
    return found


def _uprights(mine: _Mine) -> list[tuple[float, float, float]]:
    found: list[tuple[float, float, float]] = []
    for stroke in mine.page.strokes:
        if stroke.shape != "line":
            continue
        (x0, y0), (x1, y1) = _ends(stroke)
        if abs(x1 - x0) <= 0.05 and abs(y1 - y0) < 3 * mine.space:
            found.append((x0, y0, y1))
    return found


def _octaves(mine: _Mine, system: System) -> list[OctaveSign]:
    space = mine.space
    lines = _dashed_levels(mine)
    uprights = _uprights(mine)
    claimed: set[int] = set()
    signs: list[OctaveSign] = []
    for word in _octave_words(mine):
        box = word.box
        match = next(
            (
                n
                for n, (left, _right, y) in enumerate(lines)
                if n not in claimed
                and box.right - space <= left <= box.right + 3 * space
                and box.top - space <= y <= box.bottom + space
            ),
            None,
        )
        if match is None:
            continue
        claimed.add(match)
        staff = mine.place(box.middle_x, box.middle_y)
        if staff is None:
            continue
        above = box.middle_y < system.staves[staff].top
        octaves = _OCTAVE_WORDS[word.text] * (1 if above else -1)
        _, right, y = lines[match]
        hooked = any(
            abs(x - right) <= 0.2 and min(a, b) - 0.2 <= y <= max(a, b) + 0.2
            for x, a, b in uprights
        )
        reaches = right >= system.right - 2 * space
        signs.append(
            OctaveSign(
                staff, box.left - 0.5 * space, right + 0.5 * space, octaves, reaches and not hooked
            )
        )
    signs.extend(_continuations(mine, system, lines, claimed))
    return sorted(signs, key=lambda s: (s.staff, s.left))


def _continuations(
    mine: _Mine,
    system: System,
    lines: list[tuple[float, float, float]],
    claimed: set[int],
) -> list[OctaveSign]:
    space = mine.space
    chords = mine.found.chords
    if not chords:
        return []
    first_x = min(chord.x for chord in chords)
    uprights = _uprights(mine)
    found: list[OctaveSign] = []
    for number, (left, right, y) in enumerate(lines):
        if number in claimed or left > first_x + space:
            continue
        crowded = any(
            0 <= left - word.box.right <= 3 * space and abs(word.box.middle_y - y) <= 2 * space
            for word in mine.page.words
        )
        if crowded:
            continue
        staff = mine.place((left + right) / 2, y)
        if staff is None:
            continue
        hooked = any(
            abs(x - right) <= 0.2 and min(a, b) - 0.2 <= y <= max(a, b) + 0.2
            for x, a, b in uprights
        )
        reaches = right >= system.right - 2 * space
        found.append(OctaveSign(staff, system.left, right + 0.5 * space, 0, reaches and not hooked))
    return found
