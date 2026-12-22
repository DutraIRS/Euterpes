"""Rhythm: a staff's chords of one bar sorted into voices that each fill the bar."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import replace
from fractions import Fraction
from itertools import groupby, pairwise

from euterpes.core.importers.partwise import Unprinted
from euterpes.core.reading.notes import Chord
from euterpes.core.reading.page import Word

RATIOS = {
    2: (2, 3),
    3: (3, 2),
    4: (4, 3),
    5: (5, 4),
    6: (6, 4),
    7: (7, 4),
    9: (9, 8),
    10: (10, 8),
    11: (11, 8),
    12: (12, 8),
    13: (13, 8),
}
"""A tuplet's number and what it means: so many notes in the time of so many."""


def _total(chords: Sequence[Chord]) -> Fraction:
    return sum((chord.length for chord in chords), Fraction(0))


def _height(chord: Chord) -> float:
    if chord.rest is not None:
        return chord.rest.box.middle_y
    return chord.heads[0].glyph.y


def voice_stems(ordered: Sequence[Chord]) -> list[int]:
    """The way each chord's stem goes, one way for all the notes of a beam.

    A beam's notes are one voice's, though a beam between high and low notes has stems both
    ways. That voice is on the side its notes' neighbours leave: against the stem of a chord
    that stands in the same place as one of them. With no such chord, most of its stems tell.
    """
    beams: dict[int, list[int]] = {}
    for k, chord in enumerate(ordered):
        if chord.group >= 0 and chord.heads:
            beams.setdefault(chord.group, []).append(k)
    sides = [chord.stem for chord in ordered]
    for group, members in beams.items():
        if len({sides[k] for k in members}) < 2:
            continue
        places = {round(ordered[k].x, 1) for k in members}
        beside = sum(
            chord.stem for chord in ordered if chord.group != group and round(chord.x, 1) in places
        )
        way = -beside or sum(sides[k] for k in members) or sides[members[0]]
        for k in members:
            sides[k] = 1 if way > 0 else -1
    return sides


def voices(
    chords: Sequence[Chord],
    measure: Fraction,
    middle_y: float,
    loose: bool = False,
    space: float = 0.0,
) -> list[list[Chord]] | None:
    """A staff's chords of one bar as voices, each in order and each filling the bar.

    With ``loose``, a voice may stop short of the bar, as one does when its rests are not
    printed, if another voice fills the bar, or if together they do (see ``timeline``, which
    needs the staff space).

    None when no way of sorting them fills the bar: the caller writes them as one voice in the
    order they stand, and records the bar as unsolved.
    """
    if not chords:
        return []
    ordered = sorted(chords, key=lambda chord: chord.x)
    if _total(ordered) == measure and not _stems_both_ways(ordered, space):
        return [ordered]
    if len(ordered) == 1 and ordered[0].rest is not None and ordered[0].value == 0:
        return [ordered]
    sides = voice_stems(ordered)
    one = [chord for chord, side in zip(ordered, sides, strict=True) if side == 1]
    two = [chord for chord, side in zip(ordered, sides, strict=True) if side == -1]
    for chord in ordered:
        if chord.stem != 0:
            continue
        has_room = _total(one) + chord.length <= measure
        upper = _height(chord) < middle_y
        if has_room and (not two or _total(two) >= measure or upper):
            one.append(chord)
        else:
            two.append(chord)
    one.sort(key=lambda chord: chord.x)
    two.sort(key=lambda chord: chord.x)
    found = [group for group in (one, two) if group]
    if found and all(_total(group) == measure for group in found):
        return found
    sums = [_total(group) for group in found]
    together = space > 0 and len(found) == 2 and timeline(found, space, measure)
    if loose and all(total <= measure for total in sums) and (measure in sums or together):
        return found
    return None


def _stems_both_ways(line: Sequence[Chord], space: float) -> bool:
    """Whether two notes stand in one place with a stem each, one up and one down."""
    notes = sorted((chord.x, chord.stem) for chord in line if chord.heads and chord.stem)
    return any(
        x - before <= max(0.5 * space, 0.1) and way * side < 0
        for (before, side), (x, way) in pairwise(notes)
    )


def by_stems(line: Sequence[Chord], space: float) -> list[list[Chord]] | None:
    """The voices of a bar that does not add up, told by the stems alone, from the top.

    Two notes in one place with a stem each are two voices' notes. A rest goes to the voice
    that has had less until there. Two voices with stems one way are told apart by their beams
    (see ``interlocked``). None when no two notes stand in one place.
    """
    if not _stems_both_ways(line, space):
        return None
    sides = voice_stems(line)
    upper: list[Chord] = []
    lower: list[Chord] = []
    for chord, side in zip(line, sides, strict=True):
        above = side > 0 or (side == 0 and _total(upper) <= _total(lower))
        (upper if above else lower).append(chord)
    return [voice for part in (upper, lower) for voice in interlocked(part) or [part]]


def interlocked(line: Sequence[Chord]) -> list[list[Chord]] | None:
    """The two voices of a line of chords where a note stands inside a beam that passes it by.

    One voice cannot play a note between two notes of a beam and leave it out of the beam: the
    note is another voice's, though the two take turns and together sound like one line. The
    voices are listed from the top; None when no beam has such a note inside it.
    """
    spans: dict[int, tuple[float, float]] = {}
    for chord in line:
        if chord.group >= 0:
            left, right = spans.get(chord.group, (chord.x, chord.x))
            spans[chord.group] = (min(left, chord.x), max(right, chord.x))
    apart: set[int] = set()
    beams: set[int] = set()
    for group, (left, right) in spans.items():
        if group in beams:
            continue
        for k, chord in enumerate(line):
            if chord.heads and chord.group != group and left < chord.x < right:
                apart.add(k)
                beams |= {chord.group} - {-1}
    apart |= {k for k, chord in enumerate(line) if chord.group in beams}
    if not apart:
        return None
    inner = [chord for k, chord in enumerate(line) if k in apart]
    outer = [chord for k, chord in enumerate(line) if k not in apart]
    return [inner, outer] if sum(chord.stem for chord in inner) > 0 else [outer, inner]


def timeline(
    found: Sequence[Sequence[Chord]], space: float, measure: Fraction
) -> list[Chord] | None:
    """The chords of voices that each stop short, as one line that fills the bar.

    Chords of different voices that share a column are one moment of that line (the longer one
    stands for it). None when the line does not fill the bar: some time is then sounded by no
    voice at all.
    """
    line: list[Chord] = []
    for chord in sorted((c for group in found for c in group), key=lambda each: each.x):
        if line and abs(chord.x - line[-1].x) <= 0.5 * space:
            if chord.length > line[-1].length:
                line[-1] = chord
        else:
            line.append(chord)
    return line if _total(line) == measure else None


def _lengths(chords: Sequence[Chord], space: float) -> set[Fraction]:
    """How long a bar these chords may fill: all in one voice, or dealt into two to four."""
    total = _total(chords)
    found = {total}
    if space > 0:
        ordered = sorted(chords, key=lambda chord: chord.x)
        columns = _columns(ordered, space)
        if len(set(columns)) < len(columns):
            found = set()  # two chords at one moment cannot be in one voice
        for count in range(2, _MOST_VOICES + 1):
            if _fits(ordered, total / count, columns, count, False):
                found.add(total / count)
    return found


def short_bar(
    by_staff: Sequence[Sequence[Chord]], measure: Fraction, space: float = 0.0
) -> Fraction | None:
    """The length of a bar shorter than its measure, when every staff holding notes agrees.

    A pickup, or the bar a repeat cuts. A staff's notes may be several voices: it agrees to
    the length each voice has (see ``dealt``), given the staff ``space``. None when the bar is
    not such a bar.
    """
    options = [_lengths(chords, space) for chords in by_staff if chords]
    if not options:
        return None
    common = set.intersection(*options)
    short = [length for length in common if length < measure]
    return max(short) if short else None


def _middle(chord: Chord) -> float:
    glyph = chord.rest if chord.rest is not None else chord.heads[0].glyph
    return chord.x + glyph.box.width / 2


def _right(chord: Chord) -> float:
    glyph = chord.rest if chord.rest is not None else chord.heads[0].glyph
    return chord.x + glyph.box.width


def _is_power_of_two(value: Fraction) -> bool:
    return any(value == Fraction(1, 2**k) for k in range(7))


def _best_run(
    line: list[int],
    chords: Sequence[Chord],
    anchor: int,
    number: int,
    at: float,
    space: float,
    several: bool,
) -> tuple[int, int] | None:
    best: tuple[int, int, float, int, int, int] | None = None
    place = line.index(anchor)
    for i in range(place + 1):
        for j in range(place + 1, len(line) + 1):
            run = [chords[k] for k in line[i:j]]
            if any(chord.ratio is not None for chord in run):
                continue
            total = sum((chord.written for chord in run), Fraction(0))
            if not _is_power_of_two(total / number):
                continue
            middle = (run[0].x + _right(run[-1])) / 2
            gap = abs(middle - at)
            if gap > 2 * space:
                continue
            lone = int(several and j - i < 2)  # a lone note is hardly a tuplet
            key = (int(several and gap / space), lone, gap, j - i, i, j)
            if best is None or key < best:
                best = key
    return None if best is None else (best[4], best[5])


def _give(
    chords: list[Chord], members: Sequence[int], ratio: tuple[int, int], printed: bool = True
) -> None:
    """Make the members one tuplet; with ``printed`` False the page shows no figure for it."""
    last = len(members) - 1
    shown = ratio if printed else Unprinted(ratio)
    for place, k in enumerate(members):
        chords[k] = replace(chords[k], ratio=shown, opens=place == 0, closes=place == last)


def numbered(
    chords: Sequence[Chord], numbers: Sequence[Word], space: float, several: bool = False
) -> list[Chord]:
    """A staff's chords of one bar, those under a tuplet's number given its ratio.

    With ``several``, a run of two or more chords is preferred to a lone note near the number.
    """
    made = list(chords)
    for word in numbers:
        if not made:
            break
        number = int(word.text)
        ratio = RATIOS[number]
        at = word.box.middle_x
        anchor = min(range(len(made)), key=lambda k: abs(_middle(made[k]) - at))
        stem = made[anchor].stem
        line = [k for k, chord in enumerate(made) if chord.stem in (stem, 0)]
        line.sort(key=lambda k: made[k].x)
        found = _best_run(line, made, anchor, number, at, space, several)
        if found is not None:
            _give(made, line[found[0] : found[1]], ratio)
        else:
            made[anchor] = replace(made[anchor], figure=number)
    return made


def borrowed(chords: Sequence[Chord], numbers: Sequence[Word]) -> list[Chord]:
    """The chords, beamed groups under another staff's tuplet number read as that tuplet.

    A figure that runs through several staves is numbered once, on one of them (cross-staff
    beams, a bass that doubles a hand's triplets). A beamed group of as many equal notes as the
    number says, whose beam reaches under the number, takes the ratio of the number.
    """
    made = list(chords)
    groups = _grouped(chords)
    for word in numbers:
        at = word.box.middle_x
        for members in groups.values():
            left = min(chords[k].x for k in members)
            right = max(_right(chords[k]) for k in members)
            if len(members) == int(word.text) and left <= at <= right:
                _give(made, members, RATIOS[len(members)])
    return made


def _grouped(chords: Sequence[Chord]) -> dict[int, list[int]]:
    groups: dict[int, list[int]] = {}
    for k, chord in enumerate(chords):
        if chord.group >= 0 and chord.ratio is None and chord.dots == 0:
            groups.setdefault(chord.group, []).append(k)
    return {
        group: members
        for group, members in groups.items()
        if len(members) in (3, 5, 6, 7) and len({chords[k].value for k in members}) == 1
    }


def _with_rests(chords: Sequence[Chord]) -> dict[int, list[int]]:
    """The beamed pairs, each with the rest of its value that stands by it.

    A triplet may open or close with a rest, which no beam joins to the notes: a rest, then two
    beamed notes of the same value, is a triplet. The rest before the pair is taken, else the
    one after it. (A rest by four beamed notes is no quintuplet: a number would say so.)
    """
    groups: dict[int, list[int]] = {}
    for k, chord in enumerate(chords):
        if chord.group >= 0 and chord.ratio is None and chord.dots == 0:
            groups.setdefault(chord.group, []).append(k)
    found: dict[int, list[int]] = {}
    for group, members in groups.items():
        first = chords[members[0]]
        if len(members) != 2 or len({chords[k].value for k in members}) != 1:
            continue
        line = sorted(
            (k for k, chord in enumerate(chords) if chord.stem in (first.stem, 0)),
            key=lambda k: chords[k].x,
        )
        near = sorted(members, key=lambda k: chords[k].x)
        before, after = line.index(near[0]) - 1, line.index(near[-1]) + 1
        if before >= 0 and _is_rest_like(chords[line[before]], first):
            found[group] = [line[before], *members]
        elif after < len(line) and _is_rest_like(chords[line[after]], first):
            found[group] = [*members, line[after]]
    return found


def _is_rest_like(chord: Chord, note: Chord) -> bool:
    """Whether the chord is an undotted rest of the note's value, in no tuplet yet."""
    return (
        chord.rest is not None
        and chord.value == note.value
        and chord.dots == 0
        and chord.ratio is None
    )


UNNUMBERED = frozenset({3, 6})
"""The tuplets that go without a number: triplets and sextuplets of a repeated figure. Others
(five, seven) are read so only when the piece numbers one of that size somewhere."""


def _runs(chords: Sequence[Chord]) -> list[list[int]]:
    """The runs of equal beamed notes that may be a tuplet, as indices into ``chords``.

    A beam's notes of one value, side by side, with no dot and no tuplet yet, make a run: the
    three sixteenths that open a beam which closes on an eighth are one, as are the six of a
    beam of sixteenths. A run of three, five, six or seven is one candidate; a longer run of
    threes is cut into groups of three (nine eighths under one beam are three triplets).
    """
    beams: dict[int, list[int]] = {}
    for k, chord in enumerate(chords):
        if chord.group >= 0:
            beams.setdefault(chord.group, []).append(k)

    def key(k: int) -> int | None:
        chord = chords[k]
        plain = chord.ratio is None and chord.dots == 0 and chord.rest is None
        return chord.value if plain else None

    found: list[list[int]] = []
    for members in beams.values():
        for value, run in groupby(members, key):
            together = list(run)
            if value is None:
                continue
            if len(together) in (3, 5, 6, 7):
                found.append(together)
            elif len(together) % 3 == 0:
                found += [together[i : i + 3] for i in range(0, len(together), 3)]
    return found


def unnumbered(
    chords: Sequence[Chord],
    measure: Fraction,
    middle_y: float,
    sizes: frozenset[int] = frozenset({3, 5, 6, 7}),
    space: float = 0.0,
) -> list[Chord] | None:
    """The chords, runs of three, five, six or seven beamed notes read as tuplets.

    A bar adds up: when the notes as written overfill it and, with some runs of equal beamed
    notes (see ``_runs``) taken as tuplets, they fill it exactly, those runs are tuplets whose
    figure the page does not print (a figure over the first group only, or over another
    staff's). Only when that, and nothing less, makes the bar fill; None when no such reading
    does. Only runs of the given ``sizes`` count. A pair of beamed notes with a rest beside it
    counts as a triplet. With the staff ``space``, a bar of several voices on the staff may
    be the one that fills (see ``dealt``).
    """

    def fills(trial: list[Chord]) -> bool:
        if voices(trial, measure, middle_y) is not None:
            return True
        return space > 0 and dealt(trial, measure, space, {}) is not None

    figures = Counter(chord.figure for chord in chords if chord.figure)
    runs = [run for run in _runs(chords) if len(run) in sizes]
    options = [_whole_bar(chords, measure, sizes), (runs, 0)]
    options += [
        ([run for run in runs if len(run) == size], 0) for size in (3, 6, 5, 7) if size in sizes
    ]
    for chosen, number in options:
        trial = list(chords)
        _give_all(trial, chosen, figures, number)
        if chosen and fills(trial):
            return trial
    padded = _with_rests(chords)
    if padded:
        trial = list(chords)
        _give_all(trial, [*runs, *padded.values()], figures)
        if fills(trial):
            return trial
    return None


def _give_all(
    chords: list[Chord], groups: Sequence[Sequence[int]], figures: Counter[int], number: int = 0
) -> None:
    """Make each group a tuplet (of ``number`` notes, else as many as it has).

    The first of each size in the bar shows a figure that stands printed in it.
    """
    left = Counter(figures)
    for members in sorted(groups, key=lambda each: each[0]):
        size = number or len(members)
        shown = left[size] > 0
        left[size] -= shown
        _give(chords, members, RATIOS[size], printed=shown)


def _whole_bar(
    chords: Sequence[Chord], measure: Fraction, sizes: frozenset[int]
) -> tuple[list[list[int]], int]:
    """Notes all of one value that overfill the bar by a tuplet's ratio: all of them are in it.

    Equal notes stand at equal distances: ten eighths in a bar of 4/4 are ten notes of a tenth
    of the bar, all five-in-the-time-of-four, however the beams group them.
    Only notes under beams: quarters and rests that
    are no figure of the beams stand for are no evidence of a tuplet.
    """
    first = chords[0] if chords else None
    if first is None or any(
        chord.value != first.value
        or chord.dots
        or chord.ratio
        or chord.rest is not None
        or chord.group < 0
        for chord in chords
    ):
        return [], 0
    ratio = measure / _written(chords)
    size = next((n for n in sorted(sizes) if n in RATIOS and Fraction(RATIOS[n][1], n) == ratio), 0)
    if size == 0 or len(chords) % size:
        return [], 0
    beams: dict[int, list[int]] = {}
    for k, chord in enumerate(chords):
        beams.setdefault(chord.group if chord.group >= 0 else -1 - k, []).append(k)
    return list(beams.values()), size


def _written(chords: Sequence[Chord]) -> Fraction:
    return sum((chord.written for chord in chords), Fraction(0))


def repeated(
    chords: Sequence[Chord], measure: Fraction, middle_y: float, space: float
) -> list[Chord]:
    """The chords, a beamed group as long as a numbered tuplet of the bar read as one too.

    A figure repeated in a bar is numbered once. Only when that makes the bar fill (through
    unprinted rests if need be); otherwise the chords as they were.
    """
    sizes = {chord.ratio[0] for chord in chords if chord.ratio is not None}
    trial = list(chords)
    for members in _grouped(chords).values():
        if len(members) in sizes:
            _give(trial, members, RATIOS[len(members)])
    if trial != list(chords) and voices(trial, measure, middle_y, True, space) is not None:
        return trial
    return list(chords)


_MOST_VOICES = 4
_MOST_SOLUTIONS = 300


def _columns(ordered: Sequence[Chord], space: float) -> list[int]:
    """Which column each chord stands in: chords within 3/4 of a space are one moment."""
    found: list[int] = []
    for k, chord in enumerate(ordered):
        if k and chord.x - ordered[k - 1].x <= 0.75 * space:
            found.append(found[-1])
        else:
            found.append(found[-1] + 1 if found else 0)
    return found


class _Dealing:
    """A search for the ways to deal a bar's chords out to voices (see ``_fits``)."""

    def __init__(
        self,
        ordered: Sequence[Chord],
        measure: Fraction,
        columns: list[int],
        count: int,
        short: bool,
    ) -> None:
        self.ordered = ordered
        self.measure = measure
        self.columns = columns
        self.short = short
        self.now = [Fraction(0)] * count
        self.chosen: list[int] = []
        self.when: dict[int, Fraction] = {}
        self.beamed: dict[int, int] = {}
        """The voice each beam met so far has been dealt to."""
        self.found: list[list[int]] = []

    def _may_take(self, k: int, voice: int) -> bool:
        """Whether the voice can take chord ``k`` at the time its column begins."""
        column = self.columns[k]
        begin = self.now[voice]
        if begin + self.ordered[k].length > self.measure:
            return False
        if self.beamed.get(self.ordered[k].group, voice) != voice:
            return False  # a beam joins the notes of one voice
        if column in self.when:
            if begin != self.when[column]:
                return False
        elif self.when and begin <= max(self.when.values()):
            return False
        return not any(self.columns[j] == column and self.chosen[j] == voice for j in range(k))

    def _done(self) -> bool:
        return all(time == self.measure or (self.short and time > 0) for time in self.now)

    def step(self, k: int) -> None:
        """Deal chord ``k`` and the ones after it to every voice that can take them."""
        if len(self.found) >= _MOST_SOLUTIONS:
            return
        if k == len(self.ordered):
            if self._done():
                self.found.append(list(self.chosen))
            return
        column = self.columns[k]
        for voice in range(len(self.now)):
            if not self._may_take(k, voice):
                continue
            first = column not in self.when
            if first:
                self.when[column] = self.now[voice]
            group = self.ordered[k].group
            opens = group >= 0 and group not in self.beamed
            if opens:
                self.beamed[group] = voice
            self.now[voice] += self.ordered[k].length
            self.chosen.append(voice)
            self.step(k + 1)
            self.chosen.pop()
            self.now[voice] -= self.ordered[k].length
            if first:
                del self.when[column]
            if opens:
                del self.beamed[group]


def _fits(
    ordered: Sequence[Chord], measure: Fraction, columns: list[int], count: int, short: bool
) -> list[list[int]]:
    """Every way to deal the chords out to ``count`` voices that each fill the bar exactly.

    With ``short``, a voice may stop before the bar's end (its last rests unprinted), so long as
    it has a chord.

    Chords in one column begin together, and a later column begins later: the times the voices
    reach must agree with the page, which is what tells the voices apart.
    """
    dealing = _Dealing(ordered, measure, columns, count, short)
    dealing.step(0)
    return dealing.found


def _disagreement(ordered: Sequence[Chord], dealt: list[int], count: int) -> tuple[int, int]:
    """How badly a way of dealing the voices fits the stems: wrong ways, then mixed voices."""
    heights = [
        [_height(chord) for k, chord in enumerate(ordered) if dealt[k] == v] for v in range(count)
    ]
    order = sorted(range(count), key=lambda v: sum(heights[v]) / max(len(heights[v]), 1))
    wrong = mixed = 0
    for rank, voice in enumerate(order):
        stems = {ordered[k].stem for k in range(len(ordered)) if dealt[k] == voice} - {0}
        mixed += len(stems) > 1
        top, bottom = rank == 0, rank == count - 1
        wrong += sum(
            1
            for k in range(len(ordered))
            if dealt[k] == voice
            and ((ordered[k].stem == -1 and top) or (ordered[k].stem == 1 and bottom))
        )
    return wrong, mixed


def _first_ways(
    ordered: Sequence[Chord], sizes: tuple[Fraction, Fraction], columns: list[int]
) -> tuple[list[list[int]], int] | None:
    """The ways to deal the chords into the fewest voices that fit, and that many voices.

    First voices that each fill the bar exactly, then, if none fit, voices that may stop short.
    """
    total, measure = sizes
    fewest = max(2, -(-total // measure))
    for short in (False, True):
        for count in range(fewest, _MOST_VOICES + 1):
            if not short and total != count * measure:
                continue
            ways = _fits(ordered, measure, columns, count, short)
            if ways:
                return ways, count
    return None


def dealt(
    chords: Sequence[Chord], measure: Fraction, space: float, gaps: dict[int, list[Fraction]]
) -> list[list[Chord]] | None:
    """The chords of a bar dealt into two to four voices that each fill it, as the page aligns.

    Each voice's chords begin when the chords above and below them in the same column begin.
    Of the ways that do, the one that fits the stems best is taken, voices listed from the top.
    If none does, the fewest voices that do when each may stop short (the unprinted rests that
    end such a voice are put in ``gaps``, by voice, as ``_gaps`` of the builder does). None when
    no way fills the bar. For bars of three or more voices on one staff, which ``voices``
    cannot sort by stems alone.
    """
    ordered = sorted(chords, key=lambda chord: chord.x)
    total = sum((chord.length for chord in ordered), Fraction(0))
    if not ordered:
        return None
    columns = _columns(ordered, space)
    found = _first_ways(ordered, (total, measure), columns)
    if found is None:
        return None
    ways, count = found
    best = min(ways, key=lambda way: _disagreement(ordered, way, count))
    groups = [[chord for k, chord in enumerate(ordered) if best[k] == v] for v in range(count)]
    groups.sort(key=lambda group: sum(_height(c) for c in group) / len(group))
    for place, group in enumerate(groups):
        end = sum((chord.length for chord in group), Fraction(0))
        if end < measure:
            gaps[place] = [Fraction(0)] * len(group) + [measure - end]
    return groups
