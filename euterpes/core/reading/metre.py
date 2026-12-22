"""Bars by the metre: where a time signature puts the bars of a line that prints no bar line.

A score may hide its bar lines (a waltz, a piece in free flow) and print a time signature
only. The bars are still there: a line of notes is a whole number of bars of that metre, and
a line break falls at a bar. So the line's notes are cut into bars of the metre, as the music
sounds, and each bar is read as any other: its accidentals end with it.
"""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

from euterpes.core.reading.notes import Chord
from euterpes.core.reading.rhythm import dealt, voices

MOST_BARS = 32
"""The most bars one line is cut into: a line longer than this is not tried."""


def _filling(
    chords: Sequence[Chord], whole: Fraction, middle_y: float, space: float
) -> list[list[Chord]] | None:
    """A staff's chords sorted into voices that each fill exactly ``whole``; None if none do."""
    if not chords:
        return []
    found = voices(chords, whole, middle_y)
    if found is not None:
        return found
    gaps: dict[int, list[Fraction]] = {}
    found = dealt(chords, whole, space, gaps)
    return None if gaps else found


def _starts(voice: Sequence[Chord]) -> list[tuple[Fraction, Chord]]:
    """Each chord of a voice with the time it begins, counted from the line's start."""
    out: list[tuple[Fraction, Chord]] = []
    time = Fraction(0)
    for chord in voice:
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
    staves: Sequence[Sequence[Chord]],
    bars: tuple[int, Fraction],
    middles: Sequence[float],
    space: float,
) -> list[float] | None:
    """Where a line of ``bars[0]`` bars of the metre ``bars[1]`` is cut into its bars.

    Each staff's chords must sort into voices that fill the line exactly (a line whose notes
    are not a whole number of bars is not cut, and is left as unsolved), and every voice must
    have a chord begin at each bar's start. The result is the x of the first chord of each bar
    after the first, from the left; None when the line cannot be cut so.
    """
    count, measure = bars
    begun: list[tuple[Fraction, Chord]] = []
    for chords, middle_y in zip(staves, middles, strict=True):
        found = _filling(chords, count * measure, middle_y, space)
        if found is None:
            return None
        for voice in found:
            part = _starts(voice)
            if not _meets(part, count, measure):
                return None
            begun.extend(part)
    edges: list[float] = []
    for number in range(1, count):
        edge = _cut_at(measure * number, begun)
        if edge is None or (edges and edge <= edges[-1]):
            return None
        edges.append(edge)
    return edges


def _meets(part: list[tuple[Fraction, Chord]], count: int, measure: Fraction) -> bool:
    """Whether a voice has a chord begin at the start of every bar of the line."""
    times = {time for time, _ in part}
    return all(measure * number in times for number in range(1, count))
