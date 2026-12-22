"""Which printed note head each note the recogniser read is.

homr says about where on the picture it saw a note: well enough up and down, but along the line up
to a staff space or so off, more and more over a beam and then back, and now and then a single
note several spaces off among others that are right. The notes of a line and the heads printed on
it come in one order, though, so the two are laid side by side as sequences: each column of notes
that begin together takes a column of heads near it, none is taken twice or out of turn, and the
whole of it is as near to where homr saw the notes as can be. Then, where as many notes as heads
are left between two that have found each other, those are each other's however far off. A note
with no head left for it, one whose head was missed, stays where homr saw it.
"""

from __future__ import annotations

import copy
import itertools
import math
import re
from collections.abc import Mapping, Sequence
from typing import Any

from euterpes.omr_beams import Head
from euterpes.omr_words import Staff

Place = tuple[float, float]

ALONE = 1.5
"""What it costs to leave a column of notes or of heads without the other."""
ALONG = 0.6
"""What a staff space along the line costs."""
UPRIGHT = 2.0
"""What a staff space up or down costs: more, for a note is as high as its pitch is written."""
FAR = 3.5
"""How far off along the line a note is looked for, in staff spaces, before the gaps are filled."""
SURE = 2.2
"""How far off a note may be, in staff spaces, and take a head that a note beside it may be too."""
OFF = 1.6
"""How far up or down a note's head may be from where homr saw it, in staff spaces."""

AWAY = 8.0
"""How far along the line, in staff spaces, a head is looked for between those of a voice."""
LEVEL = 0.6
"""How far up or down it may then be from where the note's pitch is written, in staff spaces."""
ASTRAY = 2.5
"""How far up or down from where its pitch puts it homr may have seen a note, in staff spaces."""
_STEPS = "CDEFGAB"
_LENGTH = re.compile(r"note_(\d+)")
_CLEF = re.compile(r"clef_([GFC])([1-5])")
_CLEF_NOTE = {"G": 7 * 4 + 4, "F": 7 * 3 + 3, "C": 7 * 4}
"""The note each clef names, on its own line, in steps of the scale from the lowest C."""


def as_high_as_written(voice: Sequence[Any], staves: Sequence[Staff], space: float) -> list[Any]:
    """The symbols homr read of a part, each note as high on the page as its pitch is on its staff.

    homr is surer of what a note is than of where it saw it, above all where the heads of a chord
    touch: it may see one two spaces off, nearer to the other hand's notes. The clef and the
    pitch say on which line or space the note stands, and where homr saw it, on which staff.

    Args:
        voice: The symbols, in homr's order.
        staves: The page's staves, in the same pixels.
        space: The staff space.
    """
    clefs: dict[str, int] = {}
    out: list[Any] = []
    unsure: dict[str, list[tuple[int, int]]] = {}  # each with how far its step is from mid staff
    last: dict[str, Staff] = {}
    for symbol in voice:
        hand, clef = symbol.position.rstrip("0123456789"), _CLEF.match(symbol.rhythm)
        if clef:
            clefs[hand] = _CLEF_NOTE[clef[1]] - 2 * (int(clef[2]) - 1)
        elif symbol.rhythm == "newline":
            _on_the_staff_of(last, unsure, out, space)
            last.clear()
        step = _step(symbol.pitch)
        if symbol.image_coordinates and step is not None and hand in clefs:
            down = 4 - step + clefs[hand]
            x, y = symbol.image_coordinates
            heights = [
                (_height(staff, down, space), at)
                for at, staff in enumerate(staves)
                if staff.left <= x <= staff.right
            ]
            height, on = min(heights, key=lambda each: abs(each[0] - y), default=(math.inf, 0))
            if abs(height - y) <= ASTRAY * space:
                symbol = _seen_at(symbol, height)
                last[hand] = staves[on]
                _on_the_staff_of({hand: staves[on]}, unsure, out, space)
            else:
                unsure.setdefault(hand, []).append((len(out), down))
        out.append(symbol)
    _on_the_staff_of(last, unsure, out, space)
    return out


def _on_the_staff_of(
    hands: Mapping[str, Staff],
    unsure: dict[str, list[tuple[int, int]]],
    voice: list[Any],
    space: float,
) -> None:
    """Put the notes homr saw far from any place of their pitch on the staff of those beside."""
    for hand, staff in hands.items():
        for at, down in unsure.pop(hand, ()):
            voice[at] = _seen_at(voice[at], _height(staff, down, space))


def _height(staff: Staff, down: int, space: float) -> float:
    """Where the page has a note so many steps under the middle of a staff."""
    return (staff.top + staff.bottom) / 2 + down * min(space, staff.height / 4) / 2


def _seen_at(symbol: Any, height: float) -> Any:
    symbol = copy.copy(symbol)
    symbol.image_coordinates = (symbol.image_coordinates[0], height)
    return symbol


def _step(pitch: str) -> int | None:
    """A pitch as homr writes it, such as C4, in steps of the scale; None for a rest's."""
    if len(pitch) != 2 or pitch[0] not in _STEPS or not pitch[1].isdigit():
        return None
    return 7 * int(pitch[1]) + _STEPS.index(pitch[0])


def at_their_heads(
    voice: Sequence[Any],
    chords: Sequence[Sequence[Any]],
    lines: Sequence[tuple[float, float]],
    heads: Sequence[Head],
    space: float,
    white: Sequence[Head] = (),
) -> list[Any]:
    """The symbols homr read of a part, each note that has a printed head seen at that head.

    Half and whole notes take white heads, once the others have theirs, each between those of
    the notes before and after it.

    Args:
        voice: The symbols, in homr's order.
        chords: The same, those that begin together in one sequence.
        lines: The top and bottom of each of the page's lines of music.
        heads: The filled heads of the page.
        space: The staff space.
        white: What may be the white heads of the page.
    """
    columns: list[list[list[Any]]] = [[] for _ in lines]
    for chord in chords:
        notes = [
            each for each in chord if each.rhythm.startswith("note") and each.image_coordinates
        ]
        if notes:
            columns[line_of(notes[0].image_coordinates[1], lines)].append(notes)
    moved: dict[int, Any] = {}
    for own in columns:
        places = [[each.image_coordinates for each in notes] for notes in own]
        heights = [y for column in places for _x, y in column]
        if not heights:
            continue
        low, high = min(heights) - OFF * space, max(heights) + OFF * space  # not another staff's
        near, near_white = (
            [head for head in each if low <= centre(head)[1] <= high] for each in (heads, white)
        )
        long = [all(map(_is_white, notes)) for notes in own]
        black = [at for at, is_long in enumerate(long) if not is_long]
        found: dict[int, list[Head | None]] = dict(
            zip(black, heads_of([places[at] for at in black], near, space), strict=True)
        )
        for is_long, group in itertools.groupby(range(len(own)), key=long.__getitem__):
            run = list(group)
            if is_long:
                beside = found.get(run[0] - 1), found.get(run[-1] + 1)
                between = _between_columns([places[at] for at in run], beside, near_white, space)
                found.update(zip(run, between, strict=True))
        _in_their_voices(own, found, (near, near_white), space)
        for at, notes in enumerate(own):
            for note, head in zip(notes, found[at], strict=True):
                if head is not None:
                    moved[id(note)] = copy.copy(note)
                    moved[id(note)].image_coordinates = centre(head)
    return [moved.get(id(symbol), symbol) for symbol in voice]


def _in_their_voices(
    columns: Sequence[Sequence[Any]],
    found: dict[int, list[Head | None]],
    printed: tuple[Sequence[Head], Sequence[Head]],
    space: float,
) -> None:
    """Give the notes that found no head those left over between their own voice's others.

    Where homr has the wrong notes begin together, as it does about a tuplet it misread, the
    columns of the two do not meet. In one voice the order is still right.

    Args:
        columns: The notes of a line of music, those that begin together in one sequence.
        found: The head of each note so far, by the place of its column; added to.
        printed: The filled heads and the white ones.
        space: The staff space.
    """
    taken = {head for heads in found.values() for head in heads if head}
    free = [[head for head in each if head not in taken] for each in printed]
    voices: dict[str, dict[int, list[int]]] = {}
    for at, notes in enumerate(columns):
        for place, note in enumerate(notes):
            voices.setdefault(note.position, {}).setdefault(at, []).append(place)
    for own in voices.values():
        known = {at: [found[at][place] for place in places] for at, places in own.items()}
        edge = -math.inf
        for missed, group in itertools.groupby(own, key=lambda at: not any(known[at])):
            run = list(group)
            if not missed:
                edge = max(_middle(head) for head in known[run[-1]] if head)
                continue
            after = (_middle(h) for at in own if at > run[-1] for h in known[at] if h)
            notes = [[columns[at][place] for place in own[at]] for at in run]
            for at, heads in zip(
                run, _left_over(notes, free, (edge, next(after, math.inf)), space), strict=False
            ):
                for place, head in zip(own[at], heads, strict=True):
                    found[at][place] = head
                free = [[head for head in each if head not in heads] for each in free]


def _left_over(
    columns: Sequence[Sequence[Any]],
    free: Sequence[Sequence[Head]],
    between: tuple[float, float],
    space: float,
) -> list[list[Head]]:
    """The heads of a voice's columns in a row, each as high as its notes and further along.

    All of them or none: where one is not to be found, the others may be another voice's.
    """
    ways: list[tuple[float, float, list[list[Head]]]] = [(0.0, between[0], [])]
    for notes in columns:
        x = sum(note.image_coordinates[0] for note in notes) / len(notes)
        chosen = []
        for column in _columns(free[_is_white(notes[0])], space):
            along = _middle(column[0])
            heads = [_level(note, column, space) for note in notes]
            if along >= between[1] or abs(along - x) > AWAY * space or None in heads:
                continue
            before = min((way for way in ways if way[1] < along), default=None, key=_first)
            if before is not None:
                every = [*before[2], [head for head in heads if head]]
                chosen.append((before[0] + abs(along - x), along, every))
        ways = chosen
    return min(ways, key=_first)[2] if ways else []


def _first(way: tuple[float, float, list[list[Head]]]) -> float:
    return way[0]


def _level(note: Any, column: Sequence[Head], space: float) -> Head | None:
    """The head of a column that stands where a note's pitch is written, if any."""
    y = note.image_coordinates[1]
    head = min(column, key=lambda each: abs(centre(each)[1] - y))
    return head if abs(centre(head)[1] - y) <= LEVEL * space else None


def _is_white(note: Any) -> bool:
    """Whether a note's head is white: a half note's, or a longer one's."""
    length = _LENGTH.match(note.rhythm)
    return length is not None and int(length[1]) <= 2


def _between_columns(
    columns: Sequence[Sequence[Place]],
    beside: tuple[Sequence[Head | None] | None, Sequence[Head | None] | None],
    heads: Sequence[Head],
    space: float,
) -> list[list[Head | None]]:
    """The white heads of long notes in a row, which stand between those of the notes beside."""
    before, after = ([head for head in each or () if head] for each in beside)
    known = [[centre(head) for head in each] for each in (before, after)]
    met = heads_of(
        [*filter(None, known[:1]), *columns, *filter(None, known[1:])],
        [*before, *heads, *after],
        space,
    )
    return met[bool(before) : bool(before) + len(columns)]


def line_of(y: float, lines: Sequence[tuple[float, float]]) -> int:
    """Which of a page's lines of music, each its top and bottom, a height is in or nearest to."""
    return min(range(len(lines)), key=lambda at: max(lines[at][0] - y, y - lines[at][1]))


def centre(head: Head) -> Place:
    """The middle of a head: where a note put at it is seen."""
    return (head[0] + head[2]) / 2, (head[1] + head[3]) / 2


def heads_of(
    columns: Sequence[Sequence[Place]], heads: Sequence[Head], space: float
) -> list[list[Head | None]]:
    """The head of each note of a line of music, None where none is its.

    Args:
        columns: The notes that begin together, column after column, each where homr saw it.
        heads: The filled heads printed on the line, in any order.
        space: The staff space.
    """
    printed = _columns(heads, space)
    rows, across = len(columns), len(printed)
    cost = [[(row + column) * ALONE for column in range(across + 1)] for row in range(rows + 1)]
    taken = [[False] * (across + 1) for _ in range(rows + 1)]
    for row in range(1, rows + 1):
        for column in range(1, across + 1):
            apart = _apart(columns[row - 1], printed[column - 1], space)
            alone = min(cost[row - 1][column], cost[row][column - 1]) + ALONE
            both = cost[row - 1][column - 1] + apart if apart is not None else alone
            taken[row][column] = apart is not None and both <= alone
            cost[row][column] = min(both, alone)
    met: list[tuple[int, int]] = []
    row, column = rows, across
    while row and column:
        if taken[row][column]:
            row, column = row - 1, column - 1
            met.append((row, column))
        elif cost[row - 1][column] <= cost[row][column - 1]:
            row -= 1
        else:
            column -= 1
    met.reverse()
    met = [pair for pair in met if not _contested(pair, met, columns, printed, space)]
    found: list[list[Head | None]] = [[None] * len(notes) for notes in columns]
    for row, column in [*met, *_between(met, columns, printed, space)]:
        found[row] = [_nearest(note, printed[column], space) for note in columns[row]]
    return found


def _contested(
    pair: tuple[int, int],
    met: Sequence[tuple[int, int]],
    columns: Sequence[Sequence[Place]],
    printed: Sequence[Sequence[Head]],
    space: float,
) -> bool:
    """Whether a head far from its note may as well be a note's beside it that found none."""
    row, column = pair
    head = printed[column]
    if _along(columns[row], head, space) <= SURE:
        return False
    placed = {each for each, _at in met}
    return any(
        0 <= beside < len(columns)
        and beside not in placed
        and _apart(columns[beside], head, space) is not None
        and _aside(columns[beside], head, space) <= _aside(columns[row], head, space)
        for beside in (row - 1, row + 1)
    )


def _between(
    met: Sequence[tuple[int, int]],
    columns: Sequence[Sequence[Place]],
    printed: Sequence[Sequence[Head]],
    space: float,
) -> list[tuple[int, int]]:
    """The notes and heads left between two pairs that met, where they are as many and as high."""
    filled = []
    for (row, column), (next_row, next_column) in itertools.pairwise(met):
        left = list(zip(range(row + 1, next_row), range(column + 1, next_column), strict=False))
        if next_row - row == next_column - column and all(
            _nearest(note, printed[at], space) for each, at in left for note in columns[each]
        ):
            filled += left
    return filled


def _columns(heads: Sequence[Head], space: float) -> list[list[Head]]:
    """The heads that stand over each other, from the left."""
    columns: list[list[Head]] = []
    for head in sorted(heads, key=_middle):
        if columns and _middle(head) - _middle(columns[-1][0]) < 0.8 * space:
            columns[-1].append(head)
        else:
            columns.append([head])
    return columns


def _middle(head: Head) -> float:
    return (head[0] + head[2]) / 2


def _apart(notes: Sequence[Place], heads: Sequence[Head], space: float) -> float | None:
    """How ill a column of notes fits one of heads; None where it cannot be it."""
    along = _along(notes, heads, space)
    if along > FAR or all(_nearest(note, heads, space) is None for note in notes):
        return None
    return ALONG * along + UPRIGHT * _aside(notes, heads, space)


def _along(notes: Sequence[Place], heads: Sequence[Head], space: float) -> float:
    """How far a column of notes is along the line from one of heads, in staff spaces."""
    return abs(sum(x for x, _y in notes) / len(notes) - _middle(heads[0])) / space


def _aside(notes: Sequence[Place], heads: Sequence[Head], space: float) -> float:
    """How far up or down the notes of a column are from the heads of one, in staff spaces."""
    off = [min(abs((head[1] + head[3]) / 2 - y) for head in heads) / space for _x, y in notes]
    return sum(min(each, OFF) for each in off) / len(off)


def _nearest(note: Place, heads: Sequence[Head], space: float) -> Head | None:
    head = min(heads, key=lambda each: abs((each[1] + each[3]) / 2 - note[1]))
    return head if abs((head[1] + head[3]) / 2 - note[1]) <= OFF * space else None
