"""Bars by the metre: where a time signature puts the bars of a line that prints no bar line.

A score may hide its bar lines (a waltz, a piece in free flow) and print a time signature
only. The bars are still there: a line of notes is a whole number of bars of that metre, and
a line break falls at a bar. So the line's notes are cut into bars of the metre, as the music
sounds, and each bar is read as any other: its accidentals end with it.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from fractions import Fraction

from euterpes.core.reading.figures import Figure
from euterpes.core.reading.grid import CUT_BAR, SHORT_BAR
from euterpes.core.reading.lanes import Lane
from euterpes.core.reading.notes import Chord
from euterpes.core.reading.timing import FLAGGED, Bar, Entries, timed_bar

MOST_BARS = 32
"""The most bars one line is cut into: a line longer than this is not tried."""
_MEASURES = (12, 10, 9, 8, 7, 6, 5, 4, 3)
"""The lengths of a measure, in eighths, that a piece without a time signature may have."""


def _starts(voice: Lane) -> list[tuple[Fraction, Chord]]:
    """Each chord of a voice with the time it begins, counted from the line's start."""
    out: list[tuple[Fraction, Chord]] = []
    time = Fraction(0)
    for (_number, chord), gaps in zip(voice.entries, voice.gaps, strict=False):
        time += sum((gap.length for gap in gaps), Fraction(0))
        out.append((time, chord))
        time += chord.length
    return out


def _cut_at(moment: Fraction, begun: list[tuple[Fraction, Chord]]) -> float | None:
    """Where the bar that begins at ``moment`` stands: the first chord that begins then.

    None if the chords before it and after it do not stand on its two sides, as when a note
    sounds across the bar line: that line is not cut.
    """
    at = [chord.x for time, chord in begun if time == moment]
    if not at:
        return None
    edge = min(at)
    before = all(chord.x < edge for time, chord in begun if time < moment)
    after = all(chord.x >= edge for time, chord in begun if time >= moment)
    return edge if before and after else None


def cuts(
    staves: Sequence[Entries],
    figures: Sequence[Figure],
    sizes: frozenset[int],
    measure: Fraction,
    space: float,
    *,
    partial: bool = False,
) -> list[float]:
    """Where a line with no bar line is cut into bars of the metre ``measure``.

    The line is timed as one bar. It has to be a whole number of bars (or, if ``partial``, may
    end in a part of one, as the last line of a piece may), and a chord has to begin where each
    bar does. The result is the x between each two bars, from the left;
    empty when the line cannot be cut so, and is left as unsolved. Of several numbers of bars,
    that is taken which leaves the least to trust. Under a metre that is printed, a line with no
    bar line may be a cadenza's: it is cut only where its voices go on from end to end.
    """
    whole = sum((chord.length for staff in staves for _, chord in staff), Fraction(0))
    best: tuple[float, list[float]] = (math.inf, [])
    early = CUT_BAR if partial else SHORT_BAR
    for count in range(2, min(MOST_BARS, int(whole / measure) + 1) + 1):
        most = min(best[0], FLAGGED * count)
        length = count * measure
        line = timed_bar(staves, figures, sizes, length, space, early=early, most=most)
        if line is None:
            continue
        if not partial and not _continuous(line):
            continue
        if line.length == length or (partial and line.length > length - measure):
            edges = _edges(line, count, measure)
            if edges:
                best = (line.cost, edges)
    return best[1]


def _continuous(line: Bar) -> bool:
    """Whether every voice of a line goes on from its start to its end, with no hidden rest."""
    return not any(gaps for staff in line.staves for lane in staff for gaps in lane.gaps)


def _edges(line: Bar, count: int, measure: Fraction) -> list[float]:
    """Where each bar but the first begins in a line timed as one; empty when some does not."""
    begun = [each for staff in line.staves for lane in staff for each in _starts(lane)]
    xs = [chord.x for _time, chord in begun]
    edges: list[float] = []
    for number in range(1, count):
        edge = _cut_at(measure * number, begun)
        if edge is None or (edges and edge <= edges[-1]):
            return []
        edges.append((edge + max(x for x in xs if x < edge)) / 2)
    return edges


def common_length(lines: Sequence[Fraction]) -> Fraction | None:
    """The longest measure that the lengths of lines without bar lines are whole numbers of.

    A line of the page ends where a bar does, so lines of six, five and seven bars tell the
    length of one. Nine lines of ten have to agree: one may be read wrongly. None when no
    measure of a usual length does, or the lines are too few.
    """
    if len(lines) < 3:
        return None
    for eighths in _MEASURES:
        measure = Fraction(eighths, 8)
        if sum((length / measure).denominator == 1 for length in lines) >= 0.9 * len(lines):
            return measure
    return None
