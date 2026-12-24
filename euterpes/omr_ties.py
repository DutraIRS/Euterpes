"""The ties of a scanned page, found on the page itself.

homr reads a tie as it reads a slur, a curve that begins at one note and ends at another. Of a
chord whose notes are all tied it has one tie, and one under a longer slur it takes for the end of
that slur. A tie is the easier curve to find, though: it is a flat arch from right beside one head
to right beside the next of the same height, bent away from the middle of the chord. Between two
notes that all but touch it is no wider than a dot or two, and any scrap of ink would do for such
an arch: there a curve is to be a piece of ink of its own.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from heapq import heappop, heappush
from itertools import count, pairwise
from typing import Any
from xml.etree import ElementTree

from euterpes.core.pitch import Key
from euterpes.omr_fingers import Polyline, along_line
from euterpes.omr_picture import ink_of, opened
from euterpes.omr_words import notations_of, onsets

Place = tuple[float, float]

Time = tuple[int, int]
"""A moment of a part, as its bar and how far into it, in divisions."""

# Lengths are in staff spaces: the distance between two lines of a staff.
ENDS = (0.0, 2.0)
"""How far from the middle of its note's head an end of a tie is, along the line."""
OVER = (0.0, 1.25)
"""How far over or under the middle of the heads its ends are: level with it inside a chord."""
AWAY = 1.5
"""How far over or under a note a curve is no likelier to be its tie than another note's."""
BEND = (0.15, 1.3)
"""How far its middle is bent away from its ends."""
BLOB = 0.6
"""How thick ink is that is a head or a beam, whose edges are no curve."""
MIDWAY = (0.25, 0.75)
"""In which part of the arch the place midway between the two notes is."""
SHORTEST = 0.8
"""How wide a tie is at least."""
THIN = 0.4
"""How thick its line is at most."""
SEEN = 0.88
"""How much of the arch is found in ink, where a staff line does not cover it."""
FREE = 0.5
"""How much of an arch's ink no other note's tie has at least."""
PAST = 0.8
"""How far past the middle of its note's head a curve goes at most that ends there."""
SAMPLES = 32
"""At how many places along it an arch is looked at."""
CLEAR = 1 / 3
"""How much of the arch is clear of the staff lines at least."""
OFF = 0.3
"""How far a staff line is at most from where homr traced it."""
STRAY = 0.12
"""How far a staff line is from its course at most, or it is something else."""
AROUND = 5.0
"""How far to either side its course is taken from."""
MOST = 90
"""Over how many in a hundred of its columns a staff line is no thicker than a line is."""
BEYOND = (0.4, 5.0)
"""How far over the top notes of two chords, or under the lowest, a slur over both is."""
UNBROKEN = 0.9
"""Over how much of the way it is seen."""
ASTRAY = 0.3
"""How far over or under an arch its ink is looked for to see whether that is bent as well."""
STRAIGHT = 0.03
"""How far most of it is off a straight line at most, for a line that is not bent."""
LEVEL, LEVEL_FOR = 0.04, 0.87
"""How far off one height it is at most, and over how much of it, for a level line."""
FLAT = 0.35
"""How much higher one of two heads of one pitch may be printed than the other."""
SMALL = 2.5
"""How wide a small curve is at most."""
SHALLOW = 0.06
"""How far its middle is bent away from each of its ends at least."""
ASIDE = 0.8
"""How far its middle is from midway between its two notes at most, for a stem or a flag may be in
its way."""
BY_ITS_STAFF = 7.0
"""How far from a note the end of its staff is looked for."""
BEFORE = (1.5, 2.5, 4.0)
"""How far before the first note of a line the tie to it may begin."""
FARTHEST = 45.0
"""How far apart two tied notes are at most: a bar may be half a line long, of two notes."""


@dataclass(frozen=True)
class Pair:
    """Two notes of one pitch, one after the other: where they are, and their chords."""

    left: Place
    right: Place
    top: float
    """How high the topmost note of their two chords is."""
    bottom: float
    """How high the lowest is."""

    @property
    def is_over_a_line(self) -> bool:
        """Whether the second begins another line of music."""
        return self.right[0] <= self.left[0]


@dataclass(frozen=True)
class Tie:
    """A tie seen between two notes."""

    alone: bool
    """Whether no other curve goes from the one to the other, on the other side of the chords."""
    below: bool = False
    """Whether it is bent down, under its notes."""


def tied(
    grey: Any, pairs: Sequence[Pair], traced: Sequence[Polyline], space: float
) -> list[Tie | None]:
    """The tie printed between each two notes, or None where there is none.

    Args:
        grey: The page's picture, in grey.
        pairs: The notes that may be tied, in the same pixels.
        traced: The staff lines as homr traced them.
        space: The staff space.
    """
    curves = _Curves(grey, traced, space)
    halves = [_halves(pair, traced, space) for pair in pairs]
    held = _each_its_own(halves, curves)
    for at, parts in enumerate(halves):
        for half, places in enumerate(parts):
            if (at, half) not in held:
                _hand_over((at, half), places, held, curves, space)
    ties = {
        which: Tie(not _crossed(pair, -arch.way, curves.thin, space), arch.way > 0)
        for which, (pair, arch) in held.items()
    }
    return [
        ties[at, 0] if parts and all((at, half) in ties for half in range(len(parts))) else None
        for at, parts in enumerate(halves)
    ]


def _each_its_own(halves: Sequence[Sequence[Sequence[Pair]]], curves: _Curves) -> _Held:
    """The curves between the pairs of notes, each given to the two it is the likeliest for."""
    held: _Held = {}
    order = count()
    queue: list[tuple[float, int, tuple[int, int], Pair, _Arch]] = []

    def look(which: tuple[int, int]) -> None:
        for pair in halves[which[0]][which[1]]:
            for arch in curves.between(pair):
                heappush(queue, (-arch.likely, next(order), which, pair, arch))

    for at, parts in enumerate(halves):
        for half in range(len(parts)):
            look((at, half))
    # One curve is one tie: of the note it is the likeliest for. The others look at what is left.
    while queue:
        _likely, _order, which, pair, arch = heappop(queue)
        if which in held:
            continue
        if not curves.has(arch):
            look(which)
        elif curves.may_be_tie(pair, arch):
            curves.take(arch)
            held[which] = pair, arch
    return held


class _Curves:
    """The ink of a page that may be a curve's, less what a tie was found to have."""

    def __init__(self, grey: Any, traced: Sequence[Polyline], space: float):
        self.ink, self.thin, self._lines, alone = _curves(grey, traced, space)
        self._small = _small_curves(alone, self._lines, space)
        self._left = self.ink.copy(), self.thin.copy()
        self._space = space

    def between(self, pair: Pair) -> list[_Arch]:
        """The arches there are between two notes in what is left."""
        own = filter(self.has, _of(pair, self._small, self._space))
        return [*_arches(pair, *self._left, self._lines, self._space), *own]

    def has(self, arch: _Arch) -> bool:
        """Whether an arch's ink is no other's yet."""
        there = arch.ys, arch.xs
        return bool(self._left[1][there].sum() >= FREE * self.thin[there].sum())

    def take(self, arch: _Arch) -> None:
        """Take an arch's ink away."""
        for each in self._left:
            _take(arch, each, round(THIN * self._space / 2))

    def leave(self, taken: Iterable[_Arch]) -> None:
        """Put all the ink back but that of the arches ``taken``."""
        self._left = self.ink.copy(), self.thin.copy()
        for arch in taken:
            self.take(arch)

    def may_be_tie(self, pair: Pair, arch: _Arch) -> bool:
        """Whether an arch between two notes is a curve, and one that ends at them."""
        return not (
            _is_straight(arch, self.ink, self._space) or _goes_on(pair, arch, self.ink, self._space)
        )

    def ties(self, pair: Pair) -> list[_Arch]:
        """The arches between two notes in what is left that may be their tie."""
        return [arch for arch in self.between(pair) if self.may_be_tie(pair, arch)]


def _hand_over(
    which: tuple[int, int], pairs: Sequence[Pair], held: _Held, curves: _Curves, space: float
) -> None:
    """Give two notes left without a tie the curve that others of their chords can do without.

    The ties of two chords lie one over the other, each about as near to the next note as to its
    own: a note may have been given its neighbour's, and its own is left over.
    """
    for other, (its, _arch) in held.items():
        rest = [arch for at, (_pair, arch) in held.items() if at != other]
        for pair in pairs:
            if (its.top, its.bottom) != (pair.top, pair.bottom):
                continue
            if abs(its.left[0] - pair.left[0]) > ENDS[1] * space:
                continue
            curves.leave(rest)
            for mine in curves.ties(pair):
                curves.leave([*rest, mine])
                left = curves.ties(its)
                if left:
                    held[which] = pair, mine
                    held[other] = its, max(left, key=lambda each: each.likely)
                    return


def _halves(pair: Pair, traced: Sequence[Polyline], space: float) -> list[list[Pair]]:
    """Between which places a tie is looked for, for each piece of it that is printed.

    One over the end of a line is printed twice: from its first note to where the staff ends, and
    up to its second from a little before, how far is not known. A slur that begins at a line's
    last note goes on over the next line's first ones.
    """
    if not pair.is_over_a_line:
        return [[pair]]
    y0, (x1, y1) = pair.left[1], pair.right
    ends = [
        max(x for x, _y in line)
        for line in traced
        if len(line) and abs(line[-1][1] - y0) <= BY_ITS_STAFF * space
    ]
    if not ends:
        return []
    above, below = pair.top - y0, pair.bottom - y0
    return [
        [Pair(pair.left, (max(ends), y0), y0 + above, y0 + below)],
        [Pair((x1 - far * space, y1), pair.right, y1 + above, y1 + below) for far in BEFORE],
    ]


@dataclass(frozen=True)
class _Arch:
    """An arch that has a curve's ink: which way it is bent, how likely it is a tie, and where."""

    way: int
    likely: float
    xs: Any
    ys: Any


_Held = dict[tuple[int, int], tuple[Pair, _Arch]]
"""The curve each two notes have, by which two they are and which piece of their tie it is."""


def _goes_on(pair: Pair, arch: _Arch, ink: Any, space: float) -> bool:
    """Whether the curve that has an arch goes on past one of the two notes.

    The middle of a long slur, or one line of a hairpin, is as flat under two notes as a tie is,
    but does not end at them.
    """
    places = list(zip(arch.xs.tolist(), arch.ys.tolist(), strict=True))
    for step, far, inwards in (
        (-1, pair.left[0] - PAST * space, places),
        (1, pair.right[0] + PAST * space, places[::-1]),
    ):
        # From where the arch's own end has ink, for an arch is not the curve to the last dot.
        begun = ((x, row) for x, y in inwards if (row := _next_to(ink, x, y)) is not None)
        x, row = next(begun, (0, None))
        while row is not None and (far - x) * step > 0:
            x += step
            row = _next_to(ink, x, row)
        if row is not None:
            return True
    return False


def _is_straight(arch: _Arch, ink: Any, space: float) -> bool:
    """Whether the ink an arch was found in is a level line's: a short arch fits in a thick one.

    It may be a ledger line through two heads, with bits of their stems beside it.
    """
    import numpy

    near = round(ASTRAY * space)
    xs = numpy.arange(arch.xs[0], arch.xs[-1] + 1)
    middles = []
    for x, y in zip(xs, numpy.rint(numpy.interp(xs, arch.xs, arch.ys)).astype(int), strict=True):
        rows = numpy.flatnonzero(ink[max(y - near, 0) : y + near + 1, x])
        if len(rows):
            middles.append((x, max(y - near, 0) + rows.mean()))
    if len(middles) < 3:
        return False
    across, down = numpy.array(middles, float).T
    if (abs(down - numpy.median(down)) <= LEVEL * space).mean() >= LEVEL_FOR:
        return True
    off = abs(down - numpy.polyval(numpy.polyfit(across, down, 1), across))
    return bool(numpy.percentile(off, 90) < STRAIGHT * space)


def _next_to(ink: Any, x: int, y: int) -> int | None:
    """The row of a line's ink in a column, where it was at a row in the one before."""
    if not 0 <= x < ink.shape[1]:
        return None
    rows = [row for row in (y, y - 1, y + 1, y - 2, y + 2) if 0 <= row < len(ink) and ink[row, x]]
    return rows[0] if rows else None


def _take(arch: _Arch, ink: Any, near: int) -> None:
    """Take an arch's own out of the ink."""
    for (x, y), (x1, y1) in pairwise(zip(arch.xs.tolist(), arch.ys.tolist(), strict=True)):
        top, bottom = min(y, y1), max(y, y1)
        ink[max(top - near, 0) : bottom + near + 1, x : x1 + 1] = False


def _crossed(pair: Pair, way: int, thin: Any, space: float) -> bool:
    """Whether a curve goes over two chords, or under them."""
    near, far = (round(way * each * space) for each in BEYOND)
    left, right = round(pair.left[0] + space / 2), round(pair.right[0] - space / 2)
    if right <= left:
        return False
    y = round(pair.bottom if way > 0 else pair.top)
    top, bottom = sorted((max(y + near, 0), max(y + far, 0)))
    return bool(thin[top:bottom, left:right].any(0).mean() >= UNBROKEN)


def _curves(grey: Any, traced: Sequence[Polyline], space: float) -> tuple[Any, Any, Any, Any]:
    """Where the page has ink no thicker than a curve's line, and where a staff line or a head.

    The ink comes twice: as it is, and a little thicker for the arches to be looked for in. Last
    comes all the page's ink but its staff lines, however thick.
    """
    import cv2
    import numpy

    ink = ink_of(grey)
    level = _staff_lines(ink, traced, space)
    near = numpy.ones((3, 1), "uint8")
    tall = numpy.ones((max(3, round(THIN * space)), 1), "uint8")
    thick = opened(ink, tall)
    thin = (ink > 0) & (thick == 0) & (level == 0)
    round_ = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (round(BLOB * space),) * 2)
    blobs = cv2.dilate(opened(ink, round_), numpy.ones((7, 7), "uint8"))
    return (
        thin,
        cv2.dilate(thin.astype("uint8"), near) > 0,
        (cv2.dilate(level, near) > 0) | (blobs > 0),
        cv2.bitwise_and(ink, cv2.bitwise_not(level)),
    )


def _staff_lines(ink: Any, traced: Sequence[Polyline], space: float) -> Any:
    """Where the staff lines are, also where a head, a stem or a curve is over one."""
    import numpy

    lines = numpy.zeros_like(ink)
    for line in traced:
        x, above, below = along_line(ink, line, round(OFF * space), space)
        high = below - above + 1
        thin = high <= THIN * space
        if not thin.any():
            continue
        alone = high <= numpy.percentile(high[thin], MOST) + 1
        alone[alone] = abs(above - _course(x, above, alone, space))[alone] <= STRAY * space
        first, last = (numpy.interp(x, x[alone], ends[alone]) for ends in (above, below))
        top, bottom = max(int(first.min()) - 1, 0), int(last.max()) + 2
        rows = numpy.arange(top, min(bottom, len(ink)))[:, None]
        lines[top:bottom, x] |= ((rows >= first - 1) & (rows <= last + 1)).astype("uint8") * 255
    return lines


def _course(x: Any, rows: Any, alone: Any, space: float) -> Any:
    """Where a staff line runs in each column, whatever homr took for it on the way.

    Its tracing goes over to a curve that comes near the line, and back again after it: the line
    is where most of it is seen, some way to either side.
    """
    import numpy

    step = max(round(space / 4), 1)
    seen, places = rows[alone][::step], x[alone][::step]
    half = round(AROUND * space / step)
    around = numpy.lib.stride_tricks.sliding_window_view(
        numpy.pad(seen, half, mode="edge"), 2 * half + 1
    )
    return numpy.interp(x, places, numpy.median(around, axis=1))


def _arches(pair: Pair, ink: Any, thin: Any, lines: Any, space: float) -> list[_Arch]:
    """The arch from one note to the other that has the most of its ink, bent down and bent up."""
    import numpy

    (x0, y0), (x1, y1) = pair.left, pair.right
    if not _may_have(pair, thin, space):
        return []
    ends = numpy.arange(ENDS[0], ENDS[1] + 0.01, 0.2) * space
    left, right = (each.ravel()[:, None] for each in numpy.meshgrid(x0 + ends, x1 - ends))
    width = right - left
    kept = width[:, 0] >= SHORTEST * space
    midway = ((x0 + x1) / 2 - left[:, 0]) / numpy.maximum(width[:, 0], 1)
    kept &= (midway >= MIDWAY[0]) & (midway <= MIDWAY[1])
    if not kept.any():
        return []
    left, width = left[kept], width[kept]
    over, bend = (
        each.ravel()[:, None]
        for each in numpy.meshgrid(
            numpy.arange(OVER[0], OVER[1] + 0.01, 0.125),
            numpy.arange(BEND[0], BEND[1] + 0.01, 0.125),
        )
    )

    # One row for each two ends; in it, one for each shape, and its places from end to end.
    along = numpy.linspace(0, 1, SAMPLES)
    xs = left + along * width
    base = y0 + (y1 - y0) * (xs - x0) / (x1 - x0)
    columns = numpy.rint(xs).astype(int).clip(0, thin.shape[1] - 1)[:, None]
    found = []
    for way in (1, -1):
        away = way * space * (over + bend * (1 - (2 * along - 1) ** 2))
        rows = numpy.rint(base[:, None] + away).astype(int).clip(0, thin.shape[0] - 1)
        hit, line = thin[rows, columns], lines[rows, columns]
        clear = ~line
        share = (hit & clear).sum(2) / numpy.maximum(clear.sum(2), 1)
        good = (share >= SEEN) & (clear.mean(2) >= CLEAR)
        if not good.any():
            continue
        fit = (ink[rows, columns] & clear).sum(2) / numpy.maximum(clear.sum(2), 1)
        # A short arch fits in the middle of any curve, and one far away may be another note's.
        likely = fit * width / space * (1 - over[:, 0] / AWAY)
        a, s = max(zip(*good.nonzero(), strict=True), key=lambda at: likely[at])
        found.append(_Arch(way, float(likely[a, s]), columns[a, 0], rows[a, s]))
    return found


def _small_curves(alone: Any, lines: Any, space: float) -> list[_Arch]:
    """The pieces of ink that are small curves: thin, and bent evenly to one side."""
    import cv2
    import numpy

    count, labels, stats, _centres = cv2.connectedComponentsWithStats(alone)
    found = []
    for number in range(1, count):
        x, y, width, height = (int(value) for value in stats[number][:4])
        if width > SMALL * space:
            continue
        shape = labels[y : y + height, x : x + width] == number
        thick = shape.sum(0)
        rows = (shape * numpy.arange(height)[:, None]).sum(0) / thick
        middle = rows[(width - 1) // 2 : width // 2 + 1].mean()
        bent = middle - rows[: width // 6 + 1].mean(), middle - rows[-(width // 6) - 1 :].mean()
        if thick.max() > THIN * space or min(abs(each) for each in bent) < SHALLOW * space:
            continue
        xs, ys = numpy.arange(x, x + width), y + numpy.rint(rows).astype(int)
        if bent[0] * bent[1] > 0 and not lines[ys[[0, -1]], xs[[0, -1]]].any():
            found.append(_Arch(1 if bent[0] > 0 else -1, width / space, xs, ys))
    return found


def _of(pair: Pair, small: Sequence[_Arch], space: float) -> list[_Arch]:
    """The small curves that may be the tie of two notes, each as likely as an arch there is."""
    (x0, y0), (x1, y1) = pair.left, pair.right
    found = []
    for curve in small:
        first, last = curve.xs[0], curve.xs[-1]
        over = ((curve.ys[0] + curve.ys[-1]) - (y0 + y1)) / 2 * curve.way / space
        aside = abs(first + last - x0 - x1) / 2 / space
        if aside <= ASIDE and OVER[0] <= over <= OVER[1]:
            found.append(replace(curve, likely=curve.likely * (1 - over / AWAY)))
    return found


def _may_have(pair: Pair, thin: Any, space: float) -> bool:
    """Whether there is as much ink as a curve's between two notes, before any arch is tried."""
    (x0, y0), (x1, y1) = pair.left, pair.right
    far = (OVER[1] + BEND[1]) * space
    top, bottom = max(round(min(y0, y1) - far), 0), max(round(max(y0, y1) + far), 0)
    seen = thin[top:bottom, max(round(x0), 0) : max(round(x1), 0)].any(0).sum()
    shortest = max(x1 - x0 - 2 * ENDS[1] * space, SHORTEST * space)
    return bool(seen >= CLEAR * SEEN * shortest)


def pairs_among(
    seen: Sequence[tuple[ElementTree.Element, Place]], score: ElementTree.Element, space: float
) -> list[tuple[ElementTree.Element, ElementTree.Element, Pair]]:
    """The notes of a score that a tie may join: each and the next of its pitch in its voice.

    Then those of two voices of a staff of which one begins as the other ends: which of its voices
    a note is in is read bar by bar.
    """
    where = {note: place for note, place in seen}
    bars = _bars(score)
    voices = _voices(score)
    next_to = [(voice[a], voice[b]) for voice in voices.values() for a, b in _neighbours(voice)]
    found = []
    for earlier, chord in [*next_to, *_across(voices, times_of(score))]:
        for first in earlier:
            for second in chord:
                pair = _pair(first, second, earlier, chord, where, space)
                if pair and _may_be_one(first, second, bars):
                    found.append((first, second, pair))
    return found


def times_of(score: ElementTree.Element) -> dict[ElementTree.Element, tuple[Time, Time]]:
    """When each note and rest of a score begins and when it ends, but for the small ones.

    One after which nothing more begins on its staff in its bar ends as the next bar begins,
    however long the bar was read.
    """
    times = {}
    for part in score.iter("part"):
        for bar, measure in enumerate(part.iter("measure")):
            begun = [(note, at, note.findtext("staff", "1")) for note, at in onsets(measure)]
            last = {staff: at for _note, at, staff in sorted(begun, key=lambda each: each[1])}
            for note, at, staff in begun:
                end = at + int(note.findtext("duration") or 0)
                if end > at:
                    times[note] = (bar, at), ((bar, end) if end <= last[staff] else (bar + 1, 0))
    return times


_Chord = list[ElementTree.Element]
_Voice = list[_Chord]


def _across(
    voices: dict[tuple[int, str, str], _Voice],
    times: dict[ElementTree.Element, tuple[Time, Time]],
) -> list[tuple[_Chord, _Chord]]:
    """The chords of a staff of which one begins as the other ends, each in a voice of its own."""
    begun: dict[tuple[int, str, Time], list[tuple[str, _Chord]]] = {}
    chords = [(key, chord) for key, voice in voices.items() for chord in voice if chord[0] in times]
    for (part, staff, voice), chord in chords:
        begun.setdefault((part, staff, times[chord[0]][0]), []).append((voice, chord))
    return [
        (chord, other)
        for (part, staff, voice), chord in chords
        for its, other in begun.get((part, staff, times[chord[0]][1]), ())
        if its != voice
    ]


def _voices(score: ElementTree.Element) -> dict[tuple[int, str, str], _Voice]:
    """The chords of each voice of each staff, over the whole score, small notes among them."""
    voices: dict[tuple[int, str, str], _Voice] = {}
    for number, part in enumerate(score.iter("part")):
        chord: list[ElementTree.Element] = []
        for note in part.iter("note"):
            if note.find("chord") is not None and chord:
                chord.append(note)
                continue
            chord = [note]
            key = (number, note.findtext("staff", "1"), note.findtext("voice", "1"))
            voices.setdefault(key, []).append(chord)
    return voices


def _neighbours(voice: Sequence[Sequence[ElementTree.Element]]) -> Iterable[tuple[int, int]]:
    """Which chords of a voice follow one another, no matter what small notes stand between."""
    return pairwise(at for at, chord in enumerate(voice) if chord[0].find("grace") is None)


def _pair(
    first: ElementTree.Element,
    second: ElementTree.Element,
    earlier: Sequence[ElementTree.Element],
    chord: Sequence[ElementTree.Element],
    where: dict[ElementTree.Element, Place],
    space: float,
) -> Pair | None:
    if first not in where or second not in where or pitch_of(first) is None:
        return None
    if pitch_of(first) != pitch_of(second):
        return None
    left, right = where[first], where[second]
    if right[1] - left[1] > BY_ITS_STAFF * space and right[0] < left[0]:
        heights = [where[note][1] for note in earlier if note in where]
        return Pair(left, right, min(heights), max(heights))
    if not SHORTEST * space < right[0] - left[0] <= FARTHEST * space:
        return None
    if abs(right[1] - left[1]) > FLAT * space:
        return None
    heights = [where[note][1] for note in (*earlier, *chord) if note in where]
    return Pair(left, right, min(heights), max(heights))


def _bars(score: ElementTree.Element) -> dict[ElementTree.Element, tuple[int, Key]]:
    """The bar each note of a score is in, counted from the first, and the key there."""
    bars = {}
    for part in score.iter("part"):
        key = Key(0)
        for number, measure in enumerate(part.findall("measure")):
            for child in measure:
                if child.tag == "note":
                    bars[child] = number, key
                elif fifths := child.findtext("key/fifths"):
                    key = Key(int(fifths))
    return bars


def _may_be_one(
    first: ElementTree.Element,
    second: ElementTree.Element,
    bars: dict[ElementTree.Element, tuple[int, Key]],
) -> bool:
    """Whether two notes on one line or space may be one note held, going by their accidentals.

    One held over a bar line keeps its sharp or flat, but it is not printed again: homr reads the
    note there as the key has it. A note with a sign of its own that is not the first's is another.
    """
    alters = first.findtext("pitch/alter"), second.findtext("pitch/alter")
    if int(alters[0] or 0) == int(alters[1] or 0):
        return True
    (before, _key), (after, key) = bars[first], bars[second]
    in_key = key.alteration("CDEFGAB".index(second.findtext("pitch/step", "C")))
    natural = alters[1] == "0"  # printed: homr has no alteration at all for a note without a sign
    return before != after and not natural and int(alters[1] or 0) == in_key


def pitch_of(note: ElementTree.Element) -> tuple[str | None, str | None] | None:
    """The step and the octave of a note, or None for one of no pitch."""
    pitch = note.find("pitch")
    return (pitch.findtext("step"), pitch.findtext("octave")) if pitch is not None else None


def write_ties(
    score: ElementTree.Element,
    pairs: Sequence[tuple[ElementTree.Element, ElementTree.Element, Pair]],
    found: Sequence[Tie | None],
) -> list[tuple[ElementTree.Element, ElementTree.Element]]:
    """Write the ties found into a score, and take out the slur homr read in the place of one.

    Returns the notes homr has tied, two and two, where none was found on the page.

    Two notes that each have a dot are both struck, so they are not tied: what homr has for a tie
    there is the slur of a note repeated in one bow. Of a tie, the second alone may have one.
    """
    arcs = {(first, second): tie for (first, second, _pair), tie in zip(pairs, found, strict=True)}
    unseen = []
    voices = _voices(score)
    for voice in voices.values():
        for a, b in _neighbours(voice):
            earlier, chord = voice[a], voice[b]
            struck = _is_struck(earlier) and _is_struck(chord)
            both = [
                (first, second)
                for first in earlier
                for second in chord
                if pitch_of(first) is not None and pitch_of(first) == pitch_of(second)
            ]
            homrs = [two for two in both if is_tied(two[0], "start") and is_tied(two[1], "stop")]
            if struck:
                for first, second in homrs:
                    _slur_for_tie(first, "start")
                    _slur_for_tie(second, "stop")
                continue
            unseen += [two for two in homrs if not arcs.get(two)]
            new = [two for two in both if arcs.get(two) and two not in homrs]
            if not new:
                continue
            curves = _its_slurs(voice, a, b)
            if len(curves) == 2 and len(both) < min(len(earlier), len(chord)):
                if all(tie.alone for two in new if (tie := arcs[two])):
                    continue  # the one curve is a slur from chord to chord, of which a note stays
                curves = []  # a slur over the chords, and a tie under them
            for first, second in new:
                _write_tie(first, "start")
                _write_tie(second, "stop")
                _alter_as(first, second)
            for notations, slur in () if homrs else curves:
                notations.remove(slur)
    _write_across([two for two, tie in arcs.items() if tie], _across(voices, times_of(score)))
    _say_sides(arcs)
    return unseen


def _say_sides(
    ties: Mapping[tuple[ElementTree.Element, ElementTree.Element], Tie | None],
) -> None:
    """Say of the ties found on the page which side of their notes each is on."""
    for (first, _second), tie in ties.items():
        if tie:
            _say_side(first, tie.below)


def _say_side(note: ElementTree.Element, below: bool) -> None:
    """Say of the tie that begins at a note, if one does, which side of it it is on."""
    for tie in note.findall("notations/tied[@type='start']"):
        tie.set("placement", "below" if below else "above")


def _write_across(
    tied_: Collection[tuple[ElementTree.Element, ElementTree.Element]],
    neighbours: Iterable[tuple[_Chord, _Chord]],
) -> None:
    """Write the ties found between two voices, but at a note that is tied already."""
    for earlier, chord in neighbours:
        if _is_struck(earlier) and _is_struck(chord):
            continue
        for two in ((first, second) for first in earlier for second in chord):
            if two in tied_ and not (is_tied(two[0], "start") or is_tied(two[1], "stop")):
                tie_together(*two)


def _is_struck(chord: Sequence[ElementTree.Element]) -> bool:
    """Whether a chord has a dot."""
    return any(note.find("notations/articulations/staccato") is not None for note in chord)


def tie_together(
    first: ElementTree.Element | None,
    second: ElementTree.Element | None,
    below: bool | None = None,
) -> None:
    """Write a tie from a note to another where there is none; None is a note on another page.

    ``below`` says which side of them it is on, where that is seen.
    """
    for note, kind in ((first, "start"), (second, "stop")):
        if note is not None and not is_tied(note, kind):
            _write_tie(note, kind)
    if first is not None and below is not None:
        _say_side(first, below)
    if first is not None and second is not None:
        _alter_as(first, second)


def untie(first: ElementTree.Element | None, second: ElementTree.Element | None) -> None:
    """Take out the tie from a note to another; None is a note on another page."""
    for note, kind in ((first, "start"), (second, "stop")):
        if note is not None:
            _take_out(note, kind)


def _take_out(note: ElementTree.Element, kind: str) -> None:
    for holder, tag in ((note, "tie"), (notations_of(note), "tied")):
        for each in holder.findall(f"{tag}[@type='{kind}']"):
            holder.remove(each)


def is_tied(note: ElementTree.Element, kind: str) -> bool:
    """Whether a tie begins at a note ("start"), or ends there ("stop")."""
    return note.find(f"tie[@type='{kind}']") is not None


def _write_tie(note: ElementTree.Element, kind: str) -> None:
    before = [i for i, child in enumerate(note) if child.tag in ("pitch", "duration", "tie")]
    note.insert(before[-1] + 1, ElementTree.Element("tie", type=kind))
    notations_of(note).insert(0, ElementTree.Element("tied", type=kind))


def _alter_as(first: ElementTree.Element, second: ElementTree.Element) -> None:
    """Give the second of two tied notes the sharp or flat of the first."""
    pitch = second.find("pitch")
    assert pitch is not None
    for own in pitch.findall("alter"):
        pitch.remove(own)
    alter = first.findtext("pitch/alter")
    if alter is not None:
        ElementTree.SubElement(pitch, "alter").text = alter
        pitch[:] = sorted(pitch, key=lambda part: ("step", "alter", "octave").index(part.tag))


def _slur_for_tie(note: ElementTree.Element, kind: str) -> None:
    _take_out(note, kind)
    number = note.findtext("staff", "1")  # as homr numbers them
    ElementTree.SubElement(notations_of(note), "slur", type=kind, number=number)


def _its_slurs(
    voice: Sequence[Sequence[ElementTree.Element]], a: int, b: int
) -> list[tuple[ElementTree.Element, ElementTree.Element]]:
    """What homr read of a curve from one chord of a voice to the next: its two ends, or one.

    An end that a slur over more notes wants is not of it: one begun before, or one that ends
    after.
    """
    begins, ends = _slurs(voice[a], "start"), _slurs(voice[b], "stop")
    open_ = not _slurs(voice[a], "stop") and _nearest(reversed(voice[:a])) == "start"
    later = not _slurs(voice[b], "start") and _nearest(voice[b + 1 :], "stop") == "stop"
    own = []
    if begins and (open_ or not later):
        own.append(begins[-1])
    if ends and (later or not open_):
        own.append(ends[0])
    return own


def _slurs(
    chord: Sequence[ElementTree.Element], kind: str
) -> list[tuple[ElementTree.Element, ElementTree.Element]]:
    """The slurs that begin or end at a chord, each after the element that holds it."""
    return [
        (notations, slur)
        for note in chord
        for notations in note.findall("notations")
        for slur in notations.findall(f"slur[@type='{kind}']")
    ]


def _nearest(chords: Iterable[Sequence[ElementTree.Element]], first: str = "start") -> str | None:
    """Whether a slur begins or ends at the nearest of these chords that has either.

    Args:
        chords: The chords, the nearest first.
        first: Which of the two is nearer where a chord has both.
    """
    for chord in chords:
        for kind in (first, "stop" if first == "start" else "start"):
            if _slurs(chord, kind):
                return kind
    return None
