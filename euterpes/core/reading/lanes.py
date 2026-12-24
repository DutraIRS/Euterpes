"""The chords of a staff, each with its time, dealt into voices and written with their gaps.

A voice that is silent for a while with no rest printed, or that goes on on another staff, is
written with unprinted rests where it is away.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import pairwise

from euterpes.core.importers.partwise import Unprinted
from euterpes.core.reading.figures import Group
from euterpes.core.reading.notes import Chord, written_length


@dataclass(frozen=True, slots=True)
class Gap:
    """A stretch of a voice with nothing printed: a rest that is not shown.

    Attributes:
        length: How long it lasts.
        ratio: The tuplet it falls in; None when in none.
        opens: Whether the tuplet begins with it.
        closes: Whether the tuplet ends with it.
    """

    length: Fraction
    ratio: tuple[int, int] | None = None
    opens: bool = False
    closes: bool = False


@dataclass(slots=True)
class Lane:
    """One voice of a staff in a bar: its chords by number, and the gaps before each and after.

    One that is ``whole`` holds only a rest that stands for the bar, however long that is.
    """

    entries: list[tuple[int, Chord]] = field(default_factory=list)
    gaps: list[list[Gap]] = field(default_factory=list)
    whole: bool = False


@dataclass(frozen=True, slots=True)
class Placed:
    """A chord with its number in the system, the time it begins and the tuplet it is in.

    ``around`` is the tuplet that its tuplet is a part of. Both are -1 where there is none.
    """

    number: int
    chord: Chord
    onset: Fraction
    group: int = -1
    around: int = -1

    @property
    def end(self) -> Fraction:
        """When the chord ends in its bar."""
        return self.onset + self.chord.length

    def within(self, group: int) -> bool:
        """Whether it is in a tuplet, or in one that is a part of it."""
        return group in (self.group, self.around)


@dataclass(frozen=True, slots=True)
class _Stretch:
    """A tuplet's figure and the time from its first note to the end of its last."""

    group: Group
    start: Fraction
    end: Fraction


def pieces(length: Fraction) -> list[Fraction]:
    """A length as the fewest plain or dotted note lengths that add up to it."""
    found: list[Fraction] = []
    options = sorted({written_length(k, d) for k in range(8) for d in range(3)}, reverse=True)
    while length > 0:
        fit = next((option for option in options if option <= length), None)
        if fit is None:
            found.append(length)
            break
        found.append(fit)
        length -= fit
    return found


def _height(chord: Chord) -> float:
    if chord.rest is not None:
        return chord.rest.box.middle_y
    return sum(head.glyph.y for head in chord.heads) / len(chord.heads)


def deal(placed: Sequence[Placed]) -> list[list[Placed]]:
    """A staff's timed chords as voices, in none of which two chords overlap.

    The notes of one beam, and of one tuplet, stay in one voice, and a note that a beam passes by
    is another voice's. Where the staff has several voices, those with their stems up are kept
    apart from those with them down.
    """
    chunks = sorted(_chunks(placed), key=lambda c: (c[0].onset, _height(c[0].chord)))
    several = any(_clash(a, b) for i, a in enumerate(chunks) for b in chunks[:i])
    found: list[list[Placed]] = []
    for chunk in chunks:
        best: tuple[float, int] | None = None
        for v, voice in enumerate(found):
            if _clash(voice, chunk):
                continue
            merit = _merit(voice, chunk, several)
            if best is None or merit > best[0]:
                best = (merit, v)
        new = (-0.5 if len(found) < 2 else -2.5) if several else -9.0
        if best is None or best[0] < new:
            found.append(list(chunk))
        else:
            found[best[1]].extend(chunk)
            found[best[1]].sort(key=lambda p: p.onset)
    found.sort(key=lambda voice: sum(_height(p.chord) for p in voice) / len(voice))
    found.sort(key=lambda voice: -_stem(voice))
    return found


def _stem(voice: Sequence[Placed]) -> int:
    ways = sum(p.chord.stem for p in voice)
    return (ways > 0) - (ways < 0)


def _merit(voice: Sequence[Placed], chunk: Sequence[Placed], several: bool) -> float:
    """How well a chunk goes on in a voice: the same stems, no gap, the same height."""
    before = [p for p in voice if p.end <= chunk[0].onset]
    near = before[-1] if before else voice[0]
    merit = 1.0 if before and before[-1].end == chunk[0].onset else 0.0
    if several:
        merit += 2.0 * _stem(voice) * _stem(chunk)
    return merit - min(1.0, abs(_height(near.chord) - _height(chunk[0].chord)) / 40)


def _clash(voice: Sequence[Placed], chunk: Sequence[Placed]) -> bool:
    """Whether two sets of chords cannot be one voice's: they overlap, or a beam skips a note."""
    if any(a.onset < b.end and b.onset < a.end for a in voice for b in chunk):
        return True
    return _passed_by(voice, chunk) or _passed_by(chunk, voice)


def _passed_by(some: Sequence[Placed], others: Sequence[Placed]) -> bool:
    """Whether a note of ``others`` sounds between the notes of a beam of ``some`` it is not in."""
    beams: dict[int, list[Fraction]] = {}
    for each in some:
        if each.chord.group >= 0:
            beams.setdefault(each.chord.group, []).append(each.onset)
    return any(
        min(onsets) < other.onset < max(onsets) and other.chord.group != group
        for group, onsets in beams.items()
        for other in others
        if other.chord.heads
    )


def _chunks(placed: Sequence[Placed]) -> list[list[Placed]]:
    """The chords joined by beams and tuplets, each set in the order it sounds."""
    owner: dict[tuple[str, int], int] = {}
    parent = list(range(len(placed)))

    def root(k: int) -> int:
        while parent[k] != k:
            k = parent[k]
        return k

    for k, each in enumerate(placed):
        for key in (
            ("beam", each.chord.group),
            ("tuplet", each.group),
            ("tuplet", each.around),
        ):
            if key[1] < 0:
                continue
            if key in owner:
                parent[root(k)] = root(owner[key])
            owner[key] = k
    found: dict[int, list[Placed]] = {}
    for k, each in enumerate(placed):
        found.setdefault(root(k), []).append(each)
    out: list[list[Placed]] = []
    for chunk in found.values():
        chunk.sort(key=lambda p: (p.onset, p.chord.x))
        if any(a.end > b.onset for a, b in pairwise(chunk)):
            out.extend(_untangled(chunk))
        else:
            out.append(chunk)
    return out


def _untangled(chunk: Sequence[Placed]) -> list[list[Placed]]:
    """A set whose notes overlap (two voices under one beam) as sets whose notes do not."""
    lines: list[list[Placed]] = []
    for each in chunk:
        free = next((line for line in lines if line[-1].end <= each.onset), None)
        if free is None:
            lines.append([each])
        else:
            free.append(each)
    return lines


def in_tuplets(
    groups: Sequence[Group], chords: Sequence[Chord], onsets: Sequence[Fraction]
) -> list[Group]:
    """The groups, each stretch of many tuplets cut into the shortest that hold whole notes."""
    found: list[Group] = []
    for group in groups:
        if not group.many:
            found.append(group)
            continue
        spans = [(onsets[k], onsets[k] + chords[k].length, k) for k in group.members]
        start, end = min(spans)[0], max(span[1] for span in spans)
        for step in range(5, -1, -1):
            unit = Fraction(1, 2**step)
            parts = _cut_by(spans, start, unit, group.ratio)
            if parts is not None or unit >= end - start:
                break
        for part in parts if parts is not None else [group.members]:
            found.append(replace(group, members=tuple(part), many=False))
    return found


def _cut_by(
    spans: Sequence[tuple[Fraction, Fraction, int]],
    start: Fraction,
    unit: Fraction,
    ratio: tuple[int, int],
) -> list[list[int]] | None:
    """The notes by which ``unit`` of time they are in; None when one is not in one of them."""
    parts: dict[int, list[int]] = {}
    for begin, end, k in spans:
        place = (begin - start) // unit
        offset = (begin - start - place * unit) * ratio[0] / ratio[1]
        whole = offset.denominator & (offset.denominator - 1) == 0
        if not whole or end > start + (place + 1) * unit:
            return None
        parts.setdefault(place, []).append(k)
    return [parts[place] for place in sorted(parts)]


def written(
    staves: Sequence[list[list[Placed]]], groups: Sequence[Group], bar: Fraction
) -> list[list[Lane]]:
    """The voices of each staff of a bar, with their gaps, each tuplet's figure shown once."""
    stretches: dict[int, _Stretch] = {}
    for number, group in enumerate(groups):
        mine = [p for staff in staves for voice in staff for p in voice if p.within(number)]
        if mine:
            stretches[number] = _Stretch(
                group, min(p.onset for p in mine), max(p.end for p in mine)
            )
    first = {
        number: min(
            (p for staff in staves for voice in staff for p in voice if p.within(number)),
            key=lambda p: p.onset,
        ).number
        for number in stretches
    }
    return [[_lane(voice, stretches, first, bar) for voice in staff] for staff in staves]


def _lane(
    voice: Sequence[Placed],
    stretches: dict[int, _Stretch],
    first: dict[int, int],
    bar: Fraction,
) -> Lane:
    lane = Lane()
    now = Fraction(0)
    waiting: list[Gap] = []  # the gaps since the last chord, before the next
    for k, each in enumerate(voice):
        inside = stretches.get(each.group)
        if inside is None:
            lane.entries.append((each.number, each.chord))
            lane.gaps.append([*waiting, *_plain(each.onset - now)])
            now, waiting = each.end, []
            continue
        opens = k == 0 or not voice[k - 1].within(each.group)
        closes = k + 1 == len(voice) or not voice[k + 1].within(each.group)
        ratio = _shown(inside.group, first[each.group] in {p.number for p in voice})
        if opens and inside.start > now:
            waiting += _plain(inside.start - now)
            now = inside.start
        wait = _within(each.onset - now, ratio)
        if opens and wait:
            wait[0] = replace(wait[0], opens=True)
        now = each.end
        later = voice[k + 1].onset if k + 1 < len(voice) else bar
        rest = _within(min(inside.end, later) - now, ratio) if closes else []
        if rest:
            rest[-1] = replace(rest[-1], closes=True)
            now = min(inside.end, later)
        chord = replace(
            each.chord, ratio=ratio, opens=opens and not wait, closes=closes and not rest
        )
        if each.around >= 0:
            outer = stretches[each.around].group
            chord = replace(
                chord,
                around=_shown(outer, first[each.around] in {p.number for p in voice}),
                opens_around=k == 0 or not voice[k - 1].within(each.around),
                closes_around=k + 1 == len(voice) or not voice[k + 1].within(each.around),
            )
        lane.entries.append((each.number, chord))
        lane.gaps.append([*waiting, *wait])
        waiting = rest
    lane.gaps.append([*waiting, *_plain(bar - now)])
    return lane


def _shown(group: Group, here: bool) -> tuple[int, int]:
    return group.ratio if group.printed and here else Unprinted(group.ratio)


def _plain(length: Fraction) -> list[Gap]:
    return [Gap(piece) for piece in pieces(length)] if length > 0 else []


def _within(length: Fraction, ratio: tuple[int, int]) -> list[Gap]:
    """The pieces of a gap inside a tuplet, each a note value shortened by its ratio."""
    if length <= 0:
        return []
    part = Fraction(ratio[1], ratio[0])
    return [Gap(piece * part, ratio) for piece in pieces(length / part)]
