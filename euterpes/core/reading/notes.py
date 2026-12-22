"""Notes and rests: the signs of a system joined into chords.

A chord is the note heads on one stem (or a lone head, or a rest) with its written value, its
dots and each head's accidental. Pitch and time come later: here a head only knows its staff
and its height on it.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from itertools import pairwise

from euterpes.core.reading import names
from euterpes.core.reading.page import Box, Glyph, Page
from euterpes.core.reading.staves import (
    Boundary,
    Staff,
    System,
    Upright,
    nearest,
    thin_uprights,
)


@dataclass(frozen=True, slots=True)
class Head:
    """One note head of a chord.

    Attributes:
        glyph: The head's sign on the page.
        position: Its height on its staff: 0 on the middle line, 1 for each half space upward.
        alter: What an accidental before it asks (1 a sharp, -1 a flat, 0 a natural, 2, -2);
            None when it has none.
    """

    glyph: Glyph
    position: int
    alter: int | None = None


@dataclass(frozen=True, slots=True)
class Chord:
    """The heads on one stem, or a lone head, or a rest, with its written value.

    Attributes:
        x: Where it stands: the left edge of its leftmost head, or of the rest.
        staff: Which staff of its system it is on, from 0.
        heads: Its heads, the lowest first; none for a rest.
        rest: The rest's sign; None for notes.
        value: Its note value: 0 a whole note, 1 a half, 2 a quarter, 3 an eighth, and so on;
            -1 a double whole note.
        dots: How many dots lengthen it.
        stem: 1 when its stem goes up, -1 down, 0 when it has none.
        small: Whether it is set small: a grace note or a cue.
        group: Which beamed group it is in: chords joined by a beam share a number; -1 without.
        slashed: Whether a stroke crosses its flag: an acciaccatura.
        ratio: The tuplet it sits in, as (notes, in the time of); None when it is in none.
        opens: Whether it is the first of its tuplet.
        closes: Whether it is the last of its tuplet.
        strokes: How many strokes slant across its stem: a note trembled on its own; for the
            notes of a two-note tremolo, how many beams join them.
        pair: 1 for the first and 2 for the second of two notes joined by tremolo beams, which
            sound for half of what each shows; 0 for neither.
        figure: A tuplet's figure printed beside it that no group of that size has taken yet:
            the first group of that size in its bar shows it.
    """

    x: float
    staff: int
    heads: tuple[Head, ...]
    rest: Glyph | None
    value: int
    dots: int
    stem: int
    small: bool = False
    group: int = -1
    slashed: bool = False
    ratio: tuple[int, int] | None = None
    opens: bool = False
    closes: bool = False
    strokes: int = 0
    pair: int = 0
    figure: int = 0

    @property
    def written(self) -> Fraction:
        """How long it lasts as written, a whole note being 1: its value with its dots."""
        base = Fraction(1, 2**self.value) if self.value >= 0 else Fraction(2)
        return base * (2 - Fraction(1, 2**self.dots))

    @property
    def length(self) -> Fraction:
        """How long it lasts: as written, halved in a two-note tremolo, shortened by its tuplet."""
        found = self.written / 2 if self.pair else self.written
        if self.ratio is None:
            return found
        return found * Fraction(self.ratio[1], self.ratio[0])


@dataclass(frozen=True, slots=True)
class Found:
    """What a system's signs make.

    Attributes:
        chords: The chords and rests, from the left.
        loose: The accidentals no note takes: key signatures.
        repeat_dots: The dots that belong to repeat signs.
        usual: The size of the note heads most often seen, in points.
    """

    chords: tuple[Chord, ...]
    loose: tuple[Glyph, ...]
    repeat_dots: tuple[Glyph, ...]
    usual: float = 20.0


@dataclass
class _Beam:
    left: float
    right: float
    left_y: float
    right_y: float


@dataclass
class _Work:
    """What the rules share while one system is read."""

    page: Page
    system: System
    space: float
    staff_of: dict[int, int]  # a glyph's index on the page -> its staff, for this system's glyphs
    usual: float

    def staff(self, glyph_index: int) -> Staff:
        return self.system.staves[self.staff_of[glyph_index]]

    def glyph(self, glyph_index: int) -> Glyph:
        return self.page.glyphs[glyph_index]

    def small(self, glyph_index: int) -> bool:
        return self.glyph(glyph_index).size <= 0.8 * self.usual


def _on_the_staff(page: Page, staff: Staff, glyph: Glyph) -> bool:
    """Whether a head can be a note: far from the staff it needs a ledger line.

    A head with none, such as the note of a metronome mark, is not a note.
    """
    position = staff.position(glyph.y)
    if abs(position) < 5.5:
        return True
    space = staff.space
    first = staff.lines[0] - space if position > 0 else staff.lines[4] + space
    for stroke in page.strokes:
        box = stroke.box
        if (
            box.height < 0.5 * space
            and 1.2 * space <= box.width <= 3.2 * space
            and abs(box.middle_y - first) <= 0.35 * space
            and box.left <= glyph.x <= box.right
        ):
            return True
    return False


def read_chords(page: Page, systems: Sequence[System], index: int) -> Found:
    """The chords of one system of a page."""
    system = systems[index]
    staff_of = _own_glyphs(page, systems, index)
    heads = [
        gi
        for gi in staff_of
        if names.head(page.glyphs[gi].name) is not None
        and _on_the_staff(page, systems[index].staves[staff_of[gi]], page.glyphs[gi])
    ]
    sizes = Counter(round(page.glyphs[gi].size, 1) for gi in heads)
    usual = sizes.most_common(1)[0][0] if sizes else 20.0
    work = _Work(page, system, system.space, staff_of, usual)
    chords: list[_Draft] = []
    taken: set[int] = set()
    stemmed = _stemmed(work, heads, taken)
    groups = _groups(stemmed)
    _pairs(stemmed, groups)
    chords.extend(stemmed)
    chords.extend(_stemless(work, [gi for gi in heads if gi not in taken]))
    chords.extend(_rests(work))
    repeat = _dots(work, chords)
    loose = _accidentals(work, chords, heads)
    made = [_chord(work, draft, groups.get(id(draft), -1)) for draft in chords]
    made.sort(key=lambda chord: (chord.x, chord.staff))
    return Found(
        tuple(made),
        tuple(sorted(loose, key=lambda glyph: glyph.box.left)),
        tuple(sorted(repeat, key=lambda glyph: glyph.box.left)),
        usual,
    )


@dataclass
class _Draft:
    heads: list[int]
    rest: int | None
    value: int
    stem: int
    dots: dict[int, int]
    alter: dict[int, int]
    beams: set[int] = field(default_factory=set)
    slashed: bool = False
    left: float = 0.0
    strokes: int = 0
    levels: int = 0
    """How many beams stand on its stem, where a beam crosses it."""
    pair: int = 0
    upright: Upright | None = None
    """The stem it stands on."""


def _x(draft: _Draft) -> float:
    return draft.upright.x if draft.upright else 0.0


def _neighbours(work: _Work, drafts: list[_Draft], beam: _Beam) -> tuple[_Draft, _Draft] | None:
    """The two notes a beam that touches no stem lies between, when it spans most of the way."""
    middle = (beam.left_y + beam.right_y) / 2
    reach = 0.3 * work.space
    around = [
        draft
        for draft in drafts
        if draft.upright is not None
        and draft.value < 3
        and draft.upright.top - reach <= middle <= draft.upright.bottom + reach
    ]
    before = [draft for draft in around if _x(draft) < beam.left - 0.1]
    after = [draft for draft in around if _x(draft) > beam.right + 0.1]
    if not before or not after:
        return None
    left, right = max(before, key=_x), min(after, key=_x)
    spans = beam.right - beam.left >= 0.6 * (_x(right) - _x(left))
    return (left, right) if spans else None


def _twin_beams(work: _Work, drafts: list[_Draft], beams: list[_Beam], touching: set[int]) -> None:
    """Mark two notes with beams between them that touch neither stem as a tremolo of two.

    A beam that reaches no stem, between the stems of two neighbouring notes (halfway up
    them, for quarter notes), is the tremolo of those two. Its beams are the strokes.
    """
    between: dict[tuple[int, int], tuple[tuple[_Draft, _Draft], list[float]]] = {}
    for number, beam in enumerate(beams):
        found = None if number in touching else _neighbours(work, drafts, beam)
        if found is not None:
            key = (id(found[0]), id(found[1]))
            between.setdefault(key, (found, []))[1].append((beam.left_y + beam.right_y) / 2)
    for pair, heights in between.values():
        if any(draft.pair for draft in pair):
            continue
        heights.sort()
        gaps = sum(1 for low, high in pairwise(heights) if high - low > 0.45 * work.space)
        for place, draft in enumerate(pair, start=1):
            draft.pair = place
            draft.strokes = 1 + gaps


def _pairs(drafts: list[_Draft], groups: dict[int, int]) -> None:
    """Mark two hollow notes that a beam joins as the two notes of a tremolo.

    Half and whole notes are never beamed; a beam between two of them is the tremolo of two
    notes, each of which sounds for half of what it shows. Its beams are the strokes.
    """
    members: dict[int, list[_Draft]] = {}
    for draft in drafts:
        if id(draft) in groups and draft.value < 2:
            members.setdefault(groups[id(draft)], []).append(draft)
    for found in members.values():
        beamed = sum(1 for draft in drafts if groups.get(id(draft)) == groups[id(found[0])])
        if len(found) != 2 or beamed != 2:
            continue
        for place, draft in enumerate(sorted(found, key=lambda each: each.left), start=1):
            draft.pair = place
            draft.strokes = draft.levels


def _own_glyphs(page: Page, systems: Sequence[System], index: int) -> dict[int, int]:
    """The glyphs of this system, by their index on the page, each with its staff."""
    found: dict[int, int] = {}
    for gi, glyph in enumerate(page.glyphs):
        y = glyph.y if names.head(glyph.name) is not None else glyph.box.middle_y
        place = nearest(systems, glyph.box.left, y)
        if place is not None and place[0] == index:
            found[gi] = place[1]
    return found


def _stems(work: _Work) -> list[Upright]:
    candidates = [
        stem
        for stem in thin_uprights(work.page, work.space)
        if stem.width < 0.3 * work.space and stem.bottom - stem.top > 1.2 * work.space
    ]
    return sorted(candidates, key=lambda stem: (stem.x, stem.top))


def _beams(work: _Work) -> list[_Beam]:
    found: list[_Beam] = []
    for stroke in work.page.strokes:
        corners = stroke.corners
        if stroke.shape != "polygon" or not stroke.filled or len(corners) != 4:
            continue
        xs = [point[0] for point in corners]
        if max(xs) - min(xs) <= 0.5 * work.space:
            continue
        upright = sum(1 for n in range(4) if abs(corners[n][0] - corners[(n + 1) % 4][0]) <= 0.02)
        if upright < 2:
            continue
        left, right = min(xs), max(xs)
        left_ys = [y for x, y in corners if x - left <= 0.05]
        right_ys = [y for x, y in corners if right - x <= 0.05]
        if max(left_ys) - min(left_ys) < 0.3 * work.space:
            continue  # as thin as a ledger line, which some engravers draw as a filled shape
        found.append(_Beam(left, right, sum(left_ys) / len(left_ys), sum(right_ys) / len(right_ys)))
    return found


def _stemmed(work: _Work, heads: list[int], taken: set[int]) -> list[_Draft]:
    beams = _beams(work)
    drafts: list[_Draft] = []
    stems = _stems(work)
    crossings = [_crossing(work, stem, beams) for stem in stems]
    shared = Counter(number for found in crossings for number in found)
    owners: dict[int, Upright] = {}
    for stem, crossing in zip(stems, crossings, strict=True):
        mine = _one_size(
            work,
            stem,
            _one_of_each_place(
                work, [gi for gi in heads if gi not in taken and _on_stem(work, gi, stem)]
            ),
        )
        if mine:
            owners.update({gi: stem for gi in mine})
        else:
            mine = _shared_heads(work, heads, stem, owners)
            for gi in mine:
                del owners[gi]  # a head is shared by two stems at most
        if not mine:
            continue
        taken.update(mine)
        mean_y = sum(work.glyph(gi).y for gi in mine) / len(mine)
        direction = 1 if (stem.top + stem.bottom) / 2 < mean_y else -1
        value = max(names.head(work.glyph(gi).name) or 0 for gi in mine)
        trembled = {
            number
            for number in crossing
            if shared[number] == 1 and _centred(work, stem, beams[number])
        }
        crossing = crossing - trembled
        if value == 2:
            value = 2 + _beam_count(work, stem, _levels(work, stem, beams, crossing))
        small = work.small(mine[0])
        drafts.append(
            _Draft(
                mine,
                None,
                value,
                direction,
                {},
                {},
                crossing,
                small and _slashed(work, stem),
                min(work.glyph(gi).box.left for gi in mine),
                _levels(work, stem, beams, trembled),
                _levels(work, stem, beams, crossing),
                upright=stem,
            )
        )
    _twin_beams(work, drafts, beams, {number for found in crossings for number in found})
    return drafts


def _one_size(work: _Work, stem: Upright, heads: list[int]) -> list[int]:
    """The heads, those of the size that stands closest to the stem when sizes are mixed.

    A grace note's stem stands beside the head of the note it leads to: the small heads are its
    own, the large head beside them belongs to the stem on its other side.
    """
    sizes = {round(work.glyph(gi).size) for gi in heads}
    if len(sizes) < 2 or max(sizes) < 1.15 * min(sizes):
        return heads

    def edge(gi: int) -> float:
        box = work.glyph(gi).box
        return min(abs(stem.x - box.left), abs(stem.x - box.right))

    near = min(heads, key=edge)
    size = round(work.glyph(near).size)
    return [gi for gi in heads if round(work.glyph(gi).size) == size]


def _one_of_each_place(work: _Work, heads: list[int]) -> list[int]:
    """The heads, each place once.

    An engraver draws a unison of two voices as two heads on one spot; each voice's stem takes
    one of them.
    """
    seen: set[tuple[int, int]] = set()
    found = []
    for gi in heads:
        glyph = work.glyph(gi)
        place = (round(glyph.box.left * 10), round(glyph.y * 10))
        if place not in seen:
            seen.add(place)
            found.append(gi)
    return found


def _shared_heads(
    work: _Work, heads: list[int], stem: Upright, owners: dict[int, Upright]
) -> list[int]:
    """The heads of another voice's stem that this stem, on the other side of them, also bears.

    Two voices on a unison share one head: the stem going up stands at its right edge, the stem
    going down at its left.
    """
    found = []
    for gi in heads:
        owner = owners.get(gi)
        if owner is None or not _on_stem(work, gi, stem):
            continue
        y = work.glyph(gi).y
        up_here = (stem.top + stem.bottom) / 2 < y
        up_there = (owner.top + owner.bottom) / 2 < y
        box = work.glyph(gi).box
        side = 0.25 * work.space
        right_here = abs(stem.x - box.right) < side
        right_there = abs(owner.x - box.right) < side
        if right_here != up_here or right_there != up_there:
            continue  # an up stem stands at a head's right edge, a down stem at its left
        reach = 0.6 * work.space
        ends_here = abs((stem.bottom if up_here else stem.top) - y) <= reach
        ends_there = abs((owner.bottom if up_there else owner.top) - y) <= reach
        if (
            up_here != up_there
            and ends_here
            and ends_there
            and abs(owner.x - stem.x) > 0.3 * work.space
        ):
            found.append(gi)
    return found


def _groups(drafts: list[_Draft]) -> dict[int, int]:
    """Number the beamed groups from the left: chords whose stems share a beam are one group."""
    parents = list(range(len(drafts)))

    def root(index: int) -> int:
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    owner: dict[int, int] = {}
    for index, draft in enumerate(drafts):
        for beam in draft.beams:
            if beam in owner:
                parents[root(index)] = root(owner[beam])
            else:
                owner[beam] = index
    members: dict[int, list[int]] = {}
    for index, draft in enumerate(drafts):
        if draft.beams:
            members.setdefault(root(index), []).append(index)
    leftmost = sorted(members.values(), key=lambda found: min(drafts[i].left for i in found))
    return {id(drafts[i]): number for number, found in enumerate(leftmost) for i in found}


def _on_stem(work: _Work, gi: int, stem: Upright) -> bool:
    box = work.glyph(gi).box
    across = min(abs(stem.x - box.left), abs(stem.x - box.right)) < 0.25 * work.space
    y = work.glyph(gi).y
    down = stem.top - 0.7 * work.space <= y <= stem.bottom + 0.7 * work.space
    return across and down


def _crossing(work: _Work, stem: Upright, beams: list[_Beam]) -> set[int]:
    """Which beams cross a stem, by their number in the list."""
    found: set[int] = set()
    for number, beam in enumerate(beams):
        if not beam.left - 0.15 <= stem.x <= beam.right + 0.15:
            continue
        t = min(1.0, max(0.0, (stem.x - beam.left) / (beam.right - beam.left)))
        middle = beam.left_y * (1 - t) + beam.right_y * t
        if stem.top - 0.3 * work.space <= middle <= stem.bottom + 0.3 * work.space:
            found.add(number)
    return found


def _centred(work: _Work, stem: Upright, beam: _Beam) -> bool:
    """Whether a shape reaches out on both sides of a stem, as a stroke of a tremolo does."""
    return beam.left < stem.x - 0.3 * work.space and beam.right > stem.x + 0.3 * work.space


def _levels(work: _Work, stem: Upright, beams: list[_Beam], crossing: set[int]) -> int:
    """How many beams stand one above another on a stem.

    An engraver may draw one beam as several shapes, one for each stretch between two stems,
    so shapes that cross the stem at the same height count once.
    """
    heights = []
    for number in crossing:
        beam = beams[number]
        t = min(1.0, max(0.0, (stem.x - beam.left) / (beam.right - beam.left)))
        heights.append(beam.left_y * (1 - t) + beam.right_y * t)
    heights.sort()
    levels = 0
    last: float | None = None
    for height in heights:
        if last is None or height - last > 0.45 * work.space:
            levels += 1
        last = height
    return levels


def _on_the_stem(work: _Work, glyph: Glyph, stem: Upright) -> bool:
    return (
        abs(glyph.x - stem.x) < 0.4 * work.space
        and stem.top - work.space <= glyph.y <= stem.bottom + work.space
    )


def _beam_count(work: _Work, stem: Upright, beamed: int) -> int:
    """How many beams or flags a stem carries: the larger of the two counts."""
    count = beamed
    for glyph in work.page.glyphs:
        flag = names.flag(glyph.name)
        if flag is not None and _on_the_stem(work, glyph, stem):
            count = max(count, flag[0] - 2)
    return count


def _slashed(work: _Work, stem: Upright) -> bool:
    """Whether a stroke crosses this stem's flag: an acciaccatura."""
    return any(
        names.grace_stroke(glyph.name) and _on_the_stem(work, glyph, stem)
        for glyph in work.page.glyphs
    )


def _stemless(work: _Work, heads: list[int]) -> list[_Draft]:
    drafts: list[_Draft] = []
    last_x = 0.0
    last_staff = -1
    for gi in sorted(heads, key=lambda each: (work.staff_of[each], work.glyph(each).box.left)):
        glyph = work.glyph(gi)
        near = (
            drafts
            and work.staff_of[gi] == last_staff
            and abs(glyph.box.left - last_x) < 1.3 * glyph.box.width
        )
        if near:
            drafts[-1].heads.append(gi)
            continue
        drafts.append(_Draft([gi], None, names.head(glyph.name) or 0, 0, {}, {}))
        last_x = glyph.box.left
        last_staff = work.staff_of[gi]
    return drafts


def _rests(work: _Work) -> list[_Draft]:
    found: list[_Draft] = []
    for gi in work.staff_of:
        value = names.rest(work.glyph(gi).name)
        if value is not None:
            found.append(_Draft([], gi, value, 0, {}, {}))
    return found


def _dots(work: _Work, drafts: list[_Draft]) -> list[Glyph]:
    """Give each dot to the head or rest it follows; the dots of repeat signs are returned."""
    repeat: list[Glyph] = []
    thick = [boundary for boundary in work.system.boundaries if boundary.thick]
    targets = [(gi, draft) for draft in drafts for gi in (draft.heads or [draft.rest or 0])]
    claimed: set[tuple[int, int]] = set()
    dots = [gi for gi in work.staff_of if names.is_dot(work.glyph(gi).name)]
    for gi in sorted(dots, key=lambda each: _constraint(work, each, targets)):
        dot = work.glyph(gi)
        if _is_repeat_dot(work, gi, thick):
            repeat.append(dot)
            continue
        column = round(dot.box.left / (0.5 * work.space))
        best: tuple[tuple[bool, int, float], int, _Draft] | None = None
        for target, draft in targets:
            gap = _dot_gap(work, dot, work.glyph(target), draft.rest == target)
            if gap is None or _blocked(work, dot, target, draft, targets):
                continue
            if (target, column) in claimed:
                continue
            fit = round(
                abs(dot.box.middle_y - work.glyph(target).box.middle_y) / (0.3 * work.space)
            )
            rank = ((target, column) in claimed, fit, gap)
            if best is None or rank < best[0]:
                best = (rank, target, draft)
        if best is not None:
            claimed.add((best[1], column))
            best[2].dots[best[1]] = best[2].dots.get(best[1], 0) + 1
    _share_unison_dots(work, targets)
    return repeat


def _touching(one: Box, other: Box, reach: float) -> bool:
    """Whether two boxes stand side by side with no more than ``reach`` between them."""
    return max(other.left - one.right, one.left - other.right) <= reach


def _share_unison_dots(work: _Work, targets: list[tuple[int, _Draft]]) -> None:
    """Give a head the dots of the head beside it on the same line, when both are beamed alike.

    Two voices in step under beams, sounding one pitch at one value, are drawn as two heads side
    by side on one line; their dots coincide, so one dot is printed for the two heads. (Heads of
    unbeamed voices may be a half note and a dotted one, and a dot belongs to one of them.)
    """
    for target, draft in targets:
        if draft.rest is not None or draft.dots.get(target, 0):
            continue
        head = work.glyph(target)
        for other, owner in targets:
            beside = work.glyph(other)
            if (
                owner is not draft
                and owner.dots.get(other, 0)
                and owner.value == draft.value
                and owner.beams
                and draft.beams
                and abs(beside.box.middle_y - head.box.middle_y) < 0.2 * work.space
                and _touching(head.box, beside.box, 0.3 * work.space)
            ):
                draft.dots[target] = owner.dots[other]
                break


def _blocked(
    work: _Work, dot: Glyph, target: int, draft: _Draft, targets: list[tuple[int, _Draft]]
) -> bool:
    """Whether a head of another chord stands between the head and the dot, level with the dot.

    A dot is engraved right after its head, so a head in the way owns it instead. The heads of
    one chord are not in the way: its dots share a column after the chord. Nor is a head that
    has a dot of its own in the dot's column: two voices set their dots in one column.
    """
    head = work.glyph(target)
    mates = [
        work.glyph(gi)
        for gi in work.staff_of
        if names.is_dot(work.glyph(gi).name)
        and abs(work.glyph(gi).box.left - dot.box.left) < 0.3 * work.space
        and work.glyph(gi) is not dot
    ]
    return any(
        other_draft is not draft
        and head.box.left < work.glyph(other).box.left
        and work.glyph(other).box.right <= dot.box.left + 0.1
        and abs(dot.box.middle_y - work.glyph(other).box.middle_y) <= 0.6 * work.space
        and not any(
            abs(mate.box.middle_y - work.glyph(other).box.middle_y) <= 0.6 * work.space
            for mate in mates
        )
        for other, other_draft in targets
    )


def _constraint(work: _Work, gi: int, targets: list[tuple[int, _Draft]]) -> tuple[int, float]:
    """How few heads a dot may follow, then how far it is from the best: tightest fits first."""
    dot = work.glyph(gi)
    drops = [
        abs(dot.box.middle_y - work.glyph(target).box.middle_y)
        for target, draft in targets
        if _dot_gap(work, dot, work.glyph(target), draft.rest == target) is not None
        and not _blocked(work, dot, target, draft, targets)
    ]
    return len(drops), min(drops, default=0.0)


def _is_repeat_dot(work: _Work, gi: int, thick: list[Boundary]) -> bool:
    dot = work.glyph(gi)
    near = any(
        boundary.left - 1.5 * work.space <= dot.box.middle_x <= boundary.right + 1.5 * work.space
        for boundary in thick
    )
    return near and round(work.staff(gi).position(dot.box.middle_y)) in (1, -1)


def _dot_gap(work: _Work, dot: Glyph, target: Glyph, is_rest: bool) -> float | None:
    gap = dot.box.left - target.box.right
    if not -0.1 <= gap <= 2.4 * work.space:
        return None
    if is_rest:
        low, high = target.box.top - 0.5 * work.space, target.box.bottom + 0.5 * work.space
        return gap if low <= dot.box.middle_y <= high else None
    if abs(dot.box.middle_y - target.box.middle_y) <= 0.6 * work.space:
        return gap
    return None


def _accidentals(work: _Work, drafts: list[_Draft], heads: list[int]) -> list[Glyph]:
    """Give each accidental to the head it stands before; those no head takes are loose."""
    loose: list[Glyph] = []
    taken: list[tuple[Glyph, _Draft, int]] = []
    chord_of = {gi: draft for draft in drafts for gi in draft.heads}
    given: dict[int, list[Glyph]] = {}
    own = sorted(
        (gi for gi in work.staff_of if names.accidental(work.glyph(gi).name) is not None),
        key=lambda each: work.glyph(each).box.left,
        reverse=True,
    )
    for gi in own:
        glyph = work.glyph(gi)
        candidates = [
            head
            for head in heads
            if work.staff_of[head] == work.staff_of[gi]
            and abs(work.glyph(head).y - glyph.y) <= 0.3 * work.space
            and -0.3 * work.space <= work.glyph(head).box.left - glyph.box.right <= 6 * work.space
        ]
        if not candidates:
            loose.append(glyph)
            continue
        head = min(candidates, key=lambda each: work.glyph(each).box.left)
        draft = chord_of[head]
        chord_x = min(work.glyph(each).box.left for each in draft.heads)
        used = sum(
            other.box.width
            for other in given.get(id(draft), [])
            if other.box.left >= glyph.box.right - 0.1
        )
        free = chord_x - glyph.box.right - used
        value = names.accidental(glyph.name)
        if free <= 1.3 * work.space and head not in draft.alter and value is not None:
            draft.alter[head] = value
            given.setdefault(id(draft), []).append(glyph)
            taken.append((glyph, draft, head))
        else:
            loose.append(glyph)
    return loose + _key_ends(work, taken, loose)


def _key_ends(
    work: _Work,
    taken: list[tuple[Glyph, _Draft, int]],
    loose: list[Glyph],
) -> list[Glyph]:
    """Free the last accidental of a key signature that a note on its line had taken.

    A key signature is a row of accidentals set side by side, touching. When three or more
    loose ones of one kind touch each other and the accidental after them, it ends that
    row: it is the key's, not the note's, even when the note after it stands on its line.
    """
    freed: list[Glyph] = []
    for glyph, draft, head in taken:
        if _row_length(work, glyph, loose) >= _KEY_ROW:
            del draft.alter[head]
            freed.append(glyph)
    return freed


_KEY_ROW = 3


def _row_length(work: _Work, glyph: Glyph, loose: list[Glyph]) -> int:
    """How many loose accidentals of `glyph`'s kind touch one another in a row ending at it."""
    reach = 0.35 * work.space
    length = 0
    end = glyph
    while True:
        before = [
            other
            for other in loose
            if other.name == glyph.name
            and -reach <= end.box.left - other.box.right <= reach
            and abs(other.y - end.y) <= 3 * work.space
        ]
        if not before:
            return length
        end = max(before, key=lambda each: each.box.right)
        length += 1
        loose = [other for other in loose if other is not end]


def _chord(work: _Work, draft: _Draft, group: int = -1) -> Chord:
    if draft.rest is not None:
        glyph = work.glyph(draft.rest)
        return Chord(
            glyph.box.left,
            work.staff_of[draft.rest],
            (),
            glyph,
            draft.value,
            draft.dots.get(draft.rest, 0),
            0,
            work.small(draft.rest),
        )
    staff = work.staff(draft.heads[0])
    heads = sorted(
        (
            Head(
                work.glyph(gi),
                round(staff.position(work.glyph(gi).y)),
                draft.alter.get(gi),
            )
            for gi in draft.heads
        ),
        key=lambda head: head.position,
    )
    dots = max((draft.dots.get(gi, 0) for gi in draft.heads), default=0)
    return Chord(
        min(work.glyph(gi).box.left for gi in draft.heads),
        work.staff_of[draft.heads[0]],
        tuple(heads),
        None,
        draft.value,
        dots,
        draft.stem,
        work.small(draft.heads[0]),
        group,
        draft.slashed,
        strokes=draft.strokes,
        pair=draft.pair,
    )
