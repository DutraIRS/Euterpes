"""Where a beam runs and how long a stem is, decided as LilyPond decides them.

A port of LilyPond's rules (``lily/stem.cc``, ``lily/beam.cc`` and ``lily/beam-quanting.cc``,
release 2.26): each beamed stem has an ideal length and a shortest one; a beam is first fitted
through the ideal ends by least squares, its slope damped, then every quantised position near
it is scored (stems stretched or squeezed, the slope lost, a staff line falling in the gap
between two beams) and the cheapest taken. The functions work in staff spaces and in staff
positions (half spaces from the middle line, up positive), knowing nothing of the canvas.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from euterpes.core.engraving.beam_room import BeamRoom

BEAMED_LENGTHS = (3.26, 3.5, 3.6)
"""The ideal length of a beamed stem, by its beam count, head to the outer edge of the beam."""
BEAMED_MINIMUM_FREE_LENGTHS = (1.83, 1.5, 1.25)
BEAMED_EXTREME_MINIMUM_FREE_LENGTHS = (2.0, 1.25)
BEAMED_STEM_SHORTEN = (1.0, 0.5, 0.25)
"""How much shorter the stems of a beam are when they point the way their notes would not."""
LENGTHS = (3.5, 3.5, 3.5, 4.25, 5.0, 6.0, 7.0, 8.0, 9.0)
"""The length of an unbeamed stem by its flag count, from the head nearest its end."""
STEM_SHORTEN = (1.0, 0.5, 0.25)
GRACE_STEM_SIZE = 0.8
STAFF_RADIUS = 2.0

REGION_SIZE = 2
SECONDARY_BEAM_DEMERIT = 10.0
STEM_LENGTH_DEMERIT_FACTOR = 5.0
HORIZONTAL_INTER_QUANT_PENALTY = 500.0
STEM_LENGTH_LIMIT_PENALTY = 5000.0
DAMPING_DIRECTION_PENALTY = 800.0
HINT_DIRECTION_PENALTY = 20.0
MUSICAL_DIRECTION_FACTOR = 400.0
IDEAL_SLOPE_FACTOR = 10.0
ROUND_TO_ZERO_SLOPE = 0.02
BEAM_EPS = 1e-3
DAMPING = 1.0
CONCAVE = 10000.0

_INF = math.inf


@dataclass(frozen=True, slots=True)
class BeamedStem:
    """One stem of a beam, as the quanting sees it."""

    x: float
    """How far right of the beam's left end the stem stands, in staff spaces."""
    heads: tuple[int, int]
    """The lowest and the highest head, in staff positions of the stem's own staff."""
    beams: int
    """How many beams reach this stem."""
    up: bool
    staff_offset: float = 0.0
    """How far above the beam's staff the middle line of this stem's staff lies, in spaces.

    Zero unless the beam crosses to another staff.
    """


def beam_translation(count: int, thickness: float, line: float) -> float:
    """The distance from one beam's centre to the next, for a beam of ``count`` beams.

    Two beams and their gap fill two staff spaces less a beam; four or more are set closer.
    """
    if count < 4:
        return (2.0 + line - thickness) / 2.0
    return (3.0 + line - thickness) / 3.0


def natural_up(heads: tuple[int, int]) -> bool | None:
    """Which way a note's stem would point on its own: down from above the middle line.

    None for a note (or a chord balanced) on the middle line, which has no way of its own.
    """
    low, high = heads
    away = -(low + high)
    return None if away == 0 else away > 0


def unbeamed_stem_end(heads: tuple[int, int], up: bool, flags: int) -> float:
    """Where an unbeamed stem ends, in staff positions.

    Its length comes from its flag count; a stem pointing away from the middle line while
    its note stands on the far side of it is shortened, more the farther the note is; and a
    stem that would not reach the middle line is lengthened to it.
    """
    sign = 1 if up else -1
    head = heads[1] if up else heads[0]
    end = head + sign * _unbeamed_length(head, up, flags)
    return 0.0 if sign * end < 0 else end


def _unbeamed_length(head: int, up: bool, flags: int) -> float:
    """How far an unbeamed stem goes from the head nearest its end, in staff positions."""
    length = 2.0 * _ref(LENGTHS, flags)
    if head >= 0 if up else head <= 0:
        limit = 2.0 * _ref(STEM_SHORTEN, flags)
        step = min(max(0.25, limit / 6.0), 0.5)
        which = min(1.0, 2.0 * LENGTHS[0] - 2.0 * STAFF_RADIUS - 2.0) + abs(head)
        length -= min(max(0.0, step * which), limit)
    return length


def grace_stem_end(heads: tuple[int, int], up: bool, flags: int) -> float:
    """Where the stem of a lone grace note ends, in staff positions.

    Four fifths as far from its head as a full-sized note's, but never lengthened to reach the
    middle line: measured on LilyPond's output for flags of every number and at every height.
    """
    head = heads[1] if up else heads[0]
    return head + (1 if up else -1) * (GRACE_STEM_SIZE * _unbeamed_length(head, up, flags) - 0.08)


def beam_positions(
    stems: Sequence[BeamedStem],
    span: float,
    thickness: float,
    line: float,
    room: BeamRoom | None = None,
    size: float = 1.0,
) -> tuple[float, float]:
    """Where the centre of a beam's outermost beam runs at its left and right ends.

    In staff spaces above the middle line of the staff the beam begins on; ``span`` is the
    beam's width, and the stems stand at their ``x`` from its left end. The stems must all
    point one way: a kneed beam is not placed here. ``room`` tells what stands between the stems,
    which the beam gives way to. ``size`` is that of the stems beside a full-sized note's:
    grace notes have :data:`GRACE_STEM_SIZE`, and need not reach the middle line.
    """
    problem = _Problem(stems, span, thickness, line, size)
    return problem.solve(room if room is not None and room.obstacles else None)


def _ref(values: Sequence[float], index: int) -> float:
    """An element of a LilyPond list, the last standing in for any beyond it."""
    return values[min(index, len(values) - 1)]


def _shrink_extra_weight(x: float, factor: float) -> float:
    """``x`` if positive, else ``|x|`` weighted by ``factor``: squeezing costs more."""
    return abs(x) * (factor if x < 0 else 1.0)


def _sign(x: float) -> int:
    return (x > 0) - (x < 0)


def _least_squares(points: Sequence[tuple[float, float]]) -> tuple[float, float]:
    """The slope and the value at x = 0 of the line nearest the points."""
    count = len(points)
    sx = sum(x for x, _ in points)
    sy = sum(y for _, y in points)
    sxx = sum(x * x for x, _ in points)
    sxy = sum(x * y for x, y in points)
    den = count * sxx - sx * sx
    if not count or not den:
        return 0.0, (sy / count if count else 0.0)
    slope = (count * sxy - sx * sy) / den
    return slope, (sy - slope * sx) / count


def _is_concave(positions: Sequence[int], beam_dir: int) -> bool:
    """Whether the middle notes come nearer the beam than both ends, in LilyPond's sense."""
    cover_low = min(positions[0], positions[-1])
    cover_high = max(positions[0], positions[-1])
    above = any(p > cover_high for p in positions[1:-1])
    below = any(p < cover_low for p in positions[1:-1])
    concave = above and below
    dy = positions[-1] - positions[0]
    closest = max(beam_dir * positions[-1], beam_dir * positions[0])
    i = 2
    while not concave and i + 1 < len(positions):
        inner_dy = positions[i] - positions[i - 1]
        if _sign(inner_dy) != _sign(dy) and (
            beam_dir * positions[i] >= closest or beam_dir * positions[i - 1] >= closest
        ):
            concave = True
        i += 1
    all_closer = all(beam_dir * p > closest for p in positions[1:-1])
    return concave or all_closer


def _concaveness_of(positions: Sequence[int], beam_dir: int) -> float:
    """How far the middle notes bulge towards the beam from the line joining the ends."""
    dy = float(positions[-1] - positions[0])
    slope = dy / (len(positions) - 1)
    bulge = 0.0
    for i in range(1, len(positions) - 1):
        line_y = slope * i + positions[0]
        bulge += max(beam_dir * (positions[i] - line_y), 0.0)
    bulge /= len(positions)
    if dy:
        bulge /= abs(dy)
    return bulge


class _Problem:
    """One beam's placement: LilyPond's ``Beam_scoring_problem`` for stems that point one way."""

    def __init__(
        self,
        stems: Sequence[BeamedStem],
        span: float,
        thickness: float,
        line: float,
        size: float = 1.0,
    ) -> None:
        if not stems:
            raise ValueError("a beam needs stems")
        ups = {stem.up for stem in stems}
        if len(ups) > 1:
            raise ValueError("a kneed beam is not placed by this quanting")
        self.stems = stems
        self.span = span
        self.thickness = thickness
        self.line = line
        self.size = size
        self.up = stems[0].up
        self.dir = 1 if self.up else -1
        self.xstaff = len({stem.staff_offset for stem in stems}) > 1
        self.max_beams = max(stem.beams for stem in stems)
        self.translation = size * beam_translation(self.max_beams, thickness / size, line)
        self.edge_beams = (stems[0].beams, stems[-1].beams)
        shorten = self._shorten()
        self.ideal = [self._stem_info(stem, shorten)[0] + stem.staff_offset for stem in stems]
        self.shortest = [self._stem_info(stem, shorten)[1] + stem.staff_offset for stem in stems]
        self.chord_start = [(stem.heads[1] if self.up else stem.heads[0]) / 2.0 for stem in stems]
        self.unquanted: tuple[float, float] = (0.0, 0.0)
        self._slope_penalty = IDEAL_SLOPE_FACTOR * (10.0 if self.xstaff else 1.0)
        self._gap_cache: dict[tuple[float, int], float] = {}
        self._stem_terms = tuple(
            (stem.x, ideal, shortest)
            for stem, ideal, shortest in zip(stems, self.ideal, self.shortest, strict=True)
        )
        self._stem_count = len(stems)
        self.musical_dy = 0.0
        self._least_squares_positions()
        self._slope_damping()
        self._shift_region_to_valid()

    # The stems ------------------------------------------------------------------------------

    def _shorten(self) -> float:
        """How much shorter every stem's ideal is, for the stems that point the wrong way."""
        forced = 0
        for stem in self.stems:
            natural = natural_up(stem.heads)
            start = (stem.heads[1] if stem.up else stem.heads[0]) / 2.0
            if abs(start) > 0.1 and natural is not None and natural != stem.up:
                forced += 1
        fraction = forced / len(self.stems)
        return self.size * _ref(BEAMED_STEM_SHORTEN, self.max_beams - 1) * fraction

    def _stem_info(self, stem: BeamedStem, shorten: float) -> tuple[float, float]:
        """A stem's ideal end and its shortest allowed, in spaces above its staff's middle."""
        count = self.max_beams  # every stem points one way, so the direction's count is this
        ideal_length = self.size * _ref(BEAMED_LENGTHS, count - 1) - 0.5 * self.thickness
        height_of_beams = self.thickness + (count - 1) * self.translation
        ideal_minimum = (
            self.size * _ref(BEAMED_MINIMUM_FREE_LENGTHS, count - 1)
            + height_of_beams
            - 0.5 * self.thickness
        )
        ideal_length = max(ideal_length, ideal_minimum)
        head = stem.heads[1] if stem.up else stem.heads[0]
        note_start = head * 0.5 * self.dir
        ideal_y = note_start + ideal_length
        if self.size == 1.0:
            ideal_y = max(ideal_y, 0.0)  # the outermost beam never below the middle line
            ideal_y = max(ideal_y, -1.0 - self.thickness + height_of_beams)  # nor the innermost
        ideal_y -= shorten
        minimum_length = (
            self.size * _ref(BEAMED_EXTREME_MINIMUM_FREE_LENGTHS, count - 1)
            + height_of_beams
            - 0.5 * self.thickness
        )
        return ideal_y * self.dir, (note_start + minimum_length) * self.dir

    # The unquantised beam -------------------------------------------------------------------

    def _least_squares_positions(self) -> None:
        ends = (self.ideal[0], self.ideal[-1])
        if ends[0] == ends[1]:
            chord = (self.chord_start[0], self.chord_start[-1])
            if ends[0] == 0.0 and chord[0] != chord[1] and len(self.stems) == 2:
                # Two notes reaching the middle line from either side: a hint of a slope.
                d = _sign(chord[1] - chord[0])
                self.unquanted = (-d * self.thickness / 2.0, d * self.thickness / 2.0)
            else:
                self.unquanted = ends
            self.musical_dy = self.unquanted[1] - self.unquanted[0]
            return
        slope, y = _least_squares(
            [(stem.x, ideal) for stem, ideal in zip(self.stems, self.ideal, strict=True)]
        )
        dy = self._minimum_dy(slope * self.span)
        self.unquanted = (y, y + dy)
        self.musical_dy = dy

    def _minimum_dy(self, dy: float) -> float:
        """A slope, if there is one, of at least the smallest quant: never a hairline."""
        if not dy:
            return dy
        sit = (self.thickness - self.line) / 2.0
        return _sign(dy) * max(abs(dy), min(sit, 0.5, 1.0 - sit))

    def _concaveness(self) -> float:
        if self.xstaff or len(self.stems) <= 2:
            return 0.0
        close = [stem.heads[1] if self.up else stem.heads[0] for stem in self.stems]
        far = [stem.heads[0] if self.up else stem.heads[1] for stem in self.stems]
        if _is_concave(close if self.up else far, self.dir):
            return CONCAVE
        return (_concaveness_of(far, self.dir) + _concaveness_of(close, self.dir)) / 2.0

    def _slope_damping(self) -> None:
        if len(self.stems) <= 1:
            return
        damping = DAMPING
        concaveness = self._concaveness()
        left, right = self.unquanted
        if concaveness >= CONCAVE:
            left = right
            self.musical_dy = 0.0
            damping = 0.0
        if damping and damping + concaveness:
            dy = right - left
            slope = dy / self.span if dy and self.span else 0.0
            slope = 0.6 * math.tanh(slope) / (damping + concaveness)
            damped_dy = self._minimum_dy(slope * self.span)
            left += (dy - damped_dy) / 2.0
            right -= (dy - damped_dy) / 2.0
        self.unquanted = (left, right)

    def _shift_region_to_valid(self) -> None:
        """Move the beam where every stem can be at least its shortest, if it is not."""
        left, right = self.unquanted
        dy = right - left
        slope = dy / self.span if self.span else 0.0
        low, high = -_INF, _INF
        for stem, shortest in zip(self.stems, self.shortest, strict=True):
            left_y = shortest - slope * stem.x
            if stem.up:
                low = max(low, left_y)
            else:
                high = min(high, left_y)
        if low <= high and not low <= left <= high:
            if low == -_INF:
                left = high - 2.0
            elif high == _INF:
                left = low + 2.0
            else:
                left = (low + high) / 2.0
        self.unquanted = (left, left + dy)

    # The quantised beams and their scores ---------------------------------------------------

    def solve(self, room: BeamRoom | None = None) -> tuple[float, float]:
        best: tuple[float, float] | None = None
        best_score = _INF
        step = room.inward(*self.unquanted) if room else 0.0
        if step and self._can_go_inward(step):
            places = self._configurations(tuple(y - self.dir * step for y in self.unquanted))
        else:
            further = max(0, room.reach(*self.unquanted)) if room else 0
            places = self._configurations(self.unquanted, further)
        for config, start in places:
            in_the_way = room.cost(*config) if room else 0.0
            score = self._score_below(config, start + in_the_way, best_score)
            if score < best_score:
                best, best_score = config, score
        return best if best is not None else self.unquanted

    def _can_go_inward(self, step: float) -> bool:
        """Whether the ideal beam may go so far towards the notes: no stem would be too short."""
        left, right = self.unquanted
        slope = (right - left) / self.span if self.span else 0.0
        return all(
            self.dir * (left + slope * stem.x - shortest) >= step
            for stem, shortest in zip(self.stems, self.shortest, strict=True)
        )

    def _score_below(self, config: tuple[float, float], start: float, bound: float) -> float:
        """``start`` plus the score of ``config``, or infinity once it cannot beat ``bound``.

        Every term is a penalty, never negative, so the partial sums only grow: the cheap terms
        are added first and the dearer ones skipped when the candidate has already lost. The
        terms are added in the order the full score would, so a winner's value is unchanged.
        """
        score = self._score_slopes(config)
        if start + score >= bound:
            return _INF
        lengths = self._score_stem_lengths(config)
        if start + (score + lengths) >= bound:
            return _INF
        forbidden = self._score_forbidden_quants(config)
        return start + (
            ((score + forbidden) + lengths) + self._score_horizontal_inter_quants(config)
        )

    def _configurations(
        self, around: tuple[float, ...], further: int = 0
    ) -> list[tuple[tuple[float, float], float]]:
        """The quantised places near one, and ``further`` spaces out from the notes."""
        sit = (self.thickness - self.line) / 2.0
        base = (0.0, sit, 0.5, 1.0 - sit)
        below, above = (0, further) if self.up else (further, 0)
        quants = [i + q for i in range(-REGION_SIZE - below, REGION_SIZE + above) for q in base]
        grid_shift = 0.0
        if self.max_beams > 4:
            grid_shift = (self.max_beams - 4) * (1.0 - self.translation)
        starts = (int(around[0]), int(around[1]))
        ranges = (self._quant_range(0), self._quant_range(-1))
        ends = []
        for d, (lo, hi) in enumerate(ranges):
            valid = []
            for q in quants:
                corr = 0.0
                if grid_shift and (around[d] + q) * self.dir > 2.5:
                    corr = grid_shift * self.dir
                y = starts[d] + q - corr
                if lo <= y <= hi:
                    valid.append((q, y))
            ends.append(valid)
        return [
            ((y0, y1), (abs(q0) + abs(q1)) / 1000.0) for q0, y0 in ends[0] for q1, y1 in ends[1]
        ]

    def _quant_range(self, index: int) -> tuple[float, float]:
        """The side of an edge stem's heads a beam may stand on, leaving them room."""
        stem = self.stems[index]
        widen = 0.5 + (stem.beams - 1) * self.translation + self.thickness * 0.5
        if self.up:
            return (stem.heads[1] / 2.0 + widen + stem.staff_offset, _INF)
        return (-_INF, stem.heads[0] / 2.0 - widen + stem.staff_offset)

    def _score_slopes(self, config: tuple[float, float]) -> float:
        """The cost of the slope: lost against the ideal, turned wrong, steeper than the notes."""
        dy = config[1] - config[0]
        damped_dy = self.unquanted[1] - self.unquanted[0]
        lost = abs(damped_dy) - abs(dy)
        score = abs(lost) * (1.5 if lost < 0 else 1.0) * self._slope_penalty
        if _sign(damped_dy) != _sign(dy):
            score += self._wrong_way(dy, damped_dy)
        return score + MUSICAL_DIRECTION_FACTOR * max(0.0, abs(dy) - abs(self.musical_dy))

    def _wrong_way(self, dy: float, damped_dy: float) -> float:
        if dy == 0.0 and not (self.span and abs(damped_dy / self.span) > ROUND_TO_ZERO_SLOPE):
            return HINT_DIRECTION_PENALTY
        return DAMPING_DIRECTION_PENALTY

    def _score_forbidden_quants(self, config: tuple[float, float]) -> float:
        """Staff lines in the gap below a beam, and inner beams set where lines show through."""
        extra = SECONDARY_BEAM_DEMERIT / max(self.edge_beams)
        demerit = 0.0
        for y, count in zip(config, self.edge_beams, strict=True):
            demerit += self._line_gaps(y, count, extra)
        if max(self.edge_beams) >= 2:
            dy = config[1] - config[0]
            for y, count in zip(config, self.edge_beams, strict=True):
                demerit += self._score_inner_beams(y, count, dy, extra)
        return demerit

    def _line_gaps(self, y: float, count: int, extra: float) -> float:
        """``_score_line_gaps``, remembered: the same few heights recur across candidates."""
        key = (y, count)
        found = self._gap_cache.get(key)
        if found is None:
            found = self._gap_cache[key] = self._score_line_gaps(y, count, extra)
        return found

    def _score_line_gaps(self, y: float, count: int, extra: float) -> float:
        """A staff line in the gap between one beam and the next, at this end of the beam."""
        demerit = 0.0
        edge = self.size * self.line / 2.2  # a little leniency for borderline cases
        for j in range(1, count + 1):
            gap1 = y - self.dir * ((j - 1) * self.translation + self.thickness / 2 - edge)
            gap2 = y - self.dir * (j * self.translation - self.thickness / 2 + edge)
            low, high = min(gap1, gap2), max(gap1, gap2)
            k = -STAFF_RADIUS
            while k <= STAFF_RADIUS + BEAM_EPS:
                if low <= k <= high:
                    dist = min(abs(high - k), abs(low - k))
                    fixed = 0.39
                    demerit += extra * (fixed + (1 - fixed) * (dist / (high - low)) * 2)
                k += 1.0
        return demerit

    def _score_inner_beams(self, y: float, count: int, dy: float, extra: float) -> float:
        """A level outer beam sitting on a line when its inner beams would then hang badly."""
        demerit = 0.0
        sit = (self.thickness - self.line) / 2.0
        frac = y - math.floor(y)
        level = dy <= BEAM_EPS if self.up else dy >= BEAM_EPS
        if count >= 2 and abs(y - self.dir * self.translation) < STAFF_RADIUS + 0.5:
            wrong = sit if self.up else 1.0 - sit
            if level and abs(frac - wrong) < BEAM_EPS:
                demerit += extra
        if (
            count >= 3
            and abs(y - 2 * self.dir * self.translation) < STAFF_RADIUS + 0.5
            and level
            and abs(frac) < BEAM_EPS
        ):
            demerit += extra
        return demerit

    def _score_stem_lengths(self, config: tuple[float, float]) -> float:
        score = 0.0
        left, right = config
        direction = self.dir
        span = self.span
        for x, ideal, shortest in self._stem_terms:
            if span:
                weight = x / span
                beam_y = right * weight + left * (1.0 - weight)
            else:
                beam_y = (left + right) / 2.0
            score += STEM_LENGTH_LIMIT_PENALTY * max(0.0, direction * (shortest - beam_y))
            ideal_diff = direction * (beam_y - ideal)
            score += STEM_LENGTH_DEMERIT_FACTOR * (
                abs(ideal_diff) * (1.5 if ideal_diff < 0 else 1.0)
            )
        return score / self._stem_count

    def _score_horizontal_inter_quants(self, config: tuple[float, float]) -> float:
        """A level beam between two lines inside the staff: the gaps either side too thin."""
        if config[1] - config[0] == 0.0 and abs(config[0]) < STAFF_RADIUS:
            shift = config[0] - 0.5
            if abs(math.floor(shift + 0.5) - shift) < 0.01:
                return HORIZONTAL_INTER_QUANT_PENALTY
        return 0.0
