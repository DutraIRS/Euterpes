"""Which printed note head each note the recogniser read is.

homr says about where on the picture it saw a note: well enough up and down, but along the line up
to a staff space or so off, more and more over a beam and then back, and now and then a single
note several spaces off among others that are right. The notes of a line and the heads printed on
it come in one order, though, so the two are laid side by side as sequences: each column of notes
that begin together takes a column of heads near it, none is taken twice or out of turn, and the
whole of it is as near to where homr saw the notes as can be. Then, where as many notes as heads
are left between two that have found each other, those are each other's however far off. On a
coarse picture homr may be ten spaces off all along a line: there the order and the heights of the
notes tell, if more of them come to a head of their own pitch so. A note with no head left for it,
one whose head was missed, stays where homr saw it.
"""

from __future__ import annotations

import copy
import itertools
import math
import re
from collections.abc import Callable, Sequence
from operator import itemgetter
from typing import Any

from euterpes.omr_beams import Head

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

EXACT = 0.25
"""How far up or down from its note a head as high as its pitch is at most, in staff spaces."""
WRONG = 2.0
"""What it costs a column of notes to have heads of another height, where its order tells."""
ASTRAY = 0.04
"""What a staff space along the line costs there."""
FURTHEST = 12.0
"""How far off along the line homr is there at most, in staff spaces."""
MORE = 2
"""How many more notes come to a head of their own pitch so, at least, where not all have one: a
single one may by chance."""

STEP = 1.6
"""How far along the line, in staff spaces, the heads of two voices a step apart are at most."""

AWAY = 8.0
"""How far along the line, in staff spaces, a head is looked for between those of a voice."""
LEVEL = 0.6
"""How far up or down it may then be from where the note's pitch is written, in staff spaces."""
_LENGTH = re.compile(r"note_(\d+)")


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
    the notes before and after it. A grace note takes none: its own is too small to be among them.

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
            each
            for each in chord
            if each.rhythm.startswith("note") and "G" not in each.rhythm and each.image_coordinates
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
        long = [all(map(is_white, notes)) for notes in own]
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
    columns of the two do not meet. In one voice the order is still right. One of a chord whose
    others found theirs is a half note among quarters, or the other way round: it stands between
    the notes before and after them.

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
        runs: list[dict[int, list[int]]] = []
        for missed, group in itertools.groupby(own, key=lambda at: not any(known[at])):
            if missed:
                runs.append({at: own[at] for at in group})
            else:
                runs += [{at: [place]} for at in group for place in own[at] if not found[at][place]]
        for run in runs:
            before = [_middle(h) for at in own if at < min(run) for h in known[at] if h]
            after = (_middle(h) for at in own if at > max(run) for h in known[at] if h)
            between = max(before[-1:], default=-math.inf), next(after, math.inf)
            notes = [[columns[at][place] for place in run[at]] for at in run]
            for at, heads in zip(run, _left_over(notes, free, between, space), strict=False):
                for place, head in zip(run[at], heads, strict=True):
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
        for column in columns_of(free[is_white(notes[0])], space):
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


def is_white(note: Any) -> bool:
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
    printed = columns_of(heads, space)
    met = _side_by_side(columns, printed, lambda notes, own: _apart(notes, own, space))
    met = [pair for pair in met if not _contested(pair, met, columns, printed, space)]
    met += _between(met, columns, printed, space)
    if _exact(met, columns, printed, space) < len(columns):
        met = _in_order_where_better(met, columns, printed, space)
    found: list[list[Head | None]] = [[None] * len(notes) for notes in columns]
    for row, column in met:
        found[row] = _one_each(columns[row], printed[column], space)
    _with_seconds(found, columns, heads, space)
    return found


def _with_seconds(
    found: list[list[Head | None]],
    columns: Sequence[Sequence[Place]],
    heads: Sequence[Head],
    space: float,
) -> None:
    """Give a note that has the head of the step beside its own, or none, its own.

    Two voices a step apart do not stand over each other, so their heads are in two columns.
    """
    free = {*heads} - {head for own in found for head in own}
    for own, notes in zip(found, columns, strict=True):
        middles = [_middle(head) for head in own if head]
        for at, (_x, y) in enumerate(notes):
            head = own[at]
            if not middles or (head and abs(centre(head)[1] - y) <= EXACT * space):
                continue
            level = [
                (abs(_middle(each) - middles[0]), each)
                for each in free
                if abs(centre(each)[1] - y) <= EXACT * space
                and abs(_middle(each) - middles[0]) <= STEP * space
            ]
            if level:
                own[at] = min(level)[1]
                free.discard(min(level)[1])


def _side_by_side(
    columns: Sequence[Sequence[Place]],
    printed: Sequence[Sequence[Head]],
    apart_of: Callable[[Sequence[Place], Sequence[Head]], float | None],
) -> list[tuple[int, int]]:
    """Which column of notes takes which of heads, all in order, for the least cost in all."""
    rows, across = len(columns), len(printed)
    cost = [[(row + column) * ALONE for column in range(across + 1)] for row in range(rows + 1)]
    taken = [[False] * (across + 1) for _ in range(rows + 1)]
    for row in range(1, rows + 1):
        for column in range(1, across + 1):
            apart = apart_of(columns[row - 1], printed[column - 1])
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
    return met[::-1]


def _in_order_where_better(
    met: Sequence[tuple[int, int]],
    columns: Sequence[Sequence[Place]],
    printed: Sequence[Sequence[Head]],
    space: float,
) -> list[tuple[int, int]]:
    """Who met by where they stand, but by their order and heights where more so come to their own.

    That is told apart for each stretch of the line between two pairs that met either way. Where
    fewer notes find a head by their order, homr has the pitches wrong there and not the places.
    """
    in_order = _side_by_side(columns, printed, lambda notes, own: _out_of_order(notes, own, space))
    enough = 1 if len(in_order) == len(columns) else MORE
    both = sorted({*met} & {*in_order})
    chosen = list(both)
    for (first, _), (last, _) in itertools.pairwise([(-1, -1), *both, (len(columns), -1)]):
        by_place, by_order = ([p for p in each if first < p[0] < last] for each in (met, in_order))
        more = _exact(by_order, columns, printed, space) - _exact(by_place, columns, printed, space)
        chosen += by_order if more >= enough and len(by_order) >= len(by_place) else by_place
    return sorted(chosen)


def _exact(
    met: Sequence[tuple[int, int]],
    columns: Sequence[Sequence[Place]],
    printed: Sequence[Sequence[Head]],
    space: float,
) -> int:
    """How many columns of notes have heads as high as their pitches."""
    return sum(_aside(columns[row], printed[column], space) <= EXACT for row, column in met)


def _out_of_order(notes: Sequence[Place], heads: Sequence[Head], space: float) -> float | None:
    """How ill a column of notes fits one of heads by their heights and order; None: too far."""
    along = _along(notes, heads, space)
    if along > FURTHEST:
        return None
    return ASTRAY * along + WRONG * (_aside(notes, heads, space) > EXACT)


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


def columns_of(heads: Sequence[Head], space: float) -> list[list[Head]]:
    """The heads that stand over each other, from the left.

    Two that touch side by side are of one column too, a second: each has a side of the stem.
    """
    over: list[list[Head]] = []
    for head in sorted(heads, key=_middle):
        if over and _middle(head) - _middle(over[-1][0]) < 0.8 * space:
            over[-1].append(head)
        else:
            over.append([head])
    columns: list[list[Head]] = []
    for own in over:
        if columns and any(_abreast(left, right) for left in columns[-1] for right in own):
            columns[-1] += own
        else:
            columns.append(own)
    return columns


def _abreast(left: Head, right: Head) -> bool:
    """Whether two heads are the two sides of what was as wide as two (see ``each_head``)."""
    return left[2] == right[0] and left[1] < right[3] and right[1] < left[3]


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


def _one_each(notes: Sequence[Place], heads: Sequence[Head], space: float) -> list[Head | None]:
    """The head of each note of a column: one of its own, a higher note's over a lower one's.

    Only notes as high as each other, a unison of two voices, share a head. Of the ways to deal
    the heads out the one is taken that is least off up and down. A note has none where none is
    left within reach of it.
    """
    levels: list[list[int]] = []
    for at in sorted(range(len(notes)), key=lambda at: notes[at][1]):
        if levels and notes[at][1] - notes[levels[-1][0]][1] <= space / 4:
            levels[-1].append(at)
        else:
            levels.append([at])
    none = OFF * space
    down = sorted(heads, key=lambda head: centre(head)[1])
    best: list[tuple[float, tuple[Head | None, ...]]] = [(0.0, ())] * (len(down) + 1)
    for level in levels:  # at each count, the best way that deals out no more than so many heads
        y = notes[level[0]][1]
        now = [(best[0][0] + none, (*best[0][1], None))]
        for count, head in enumerate(down, 1):
            (cost, own), off = best[count - 1], abs(centre(head)[1] - y)
            ways = [now[-1], (best[count][0] + none, (*best[count][1], None))]
            if off <= none:
                ways.append((cost + off, (*own, head)))
            now.append(min(ways, key=itemgetter(0)))
        best = now
    of = {at: head for level, head in zip(levels, best[-1][1], strict=True) for at in level}
    return [of[at] for at in range(len(notes))]


def _nearest(note: Place, heads: Sequence[Head], space: float) -> Head | None:
    head = min(heads, key=lambda each: abs((each[1] + each[3]) / 2 - note[1]))
    return head if abs((head[1] + head[3]) / 2 - note[1]) <= OFF * space else None
