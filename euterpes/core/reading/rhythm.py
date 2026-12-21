"""Rhythm: a staff's chords of one bar sorted into voices that each fill the bar."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from fractions import Fraction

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


def voices(
    chords: Sequence[Chord], measure: Fraction, middle_y: float, loose: bool = False
) -> list[list[Chord]] | None:
    """A staff's chords of one bar as voices, each in order and each filling the bar.

    With ``loose``, a voice may stop short of the bar, as one does when its rests are not
    printed, if another voice fills the bar.

    None when no way of sorting them fills the bar: the caller writes them as one voice in the
    order they stand, and records the bar as unsolved.
    """
    if not chords:
        return []
    ordered = sorted(chords, key=lambda chord: chord.x)
    if _total(ordered) == measure:
        return [ordered]
    if len(ordered) == 1 and ordered[0].rest is not None and ordered[0].value == 0:
        return [ordered]
    one = [chord for chord in ordered if chord.stem == 1]
    two = [chord for chord in ordered if chord.stem == -1]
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
    if loose and measure in sums and all(total <= measure for total in sums):
        return found
    return None


def short_bar(by_staff: Sequence[Sequence[Chord]], measure: Fraction) -> Fraction | None:
    """The length of a bar shorter than its measure, when every staff holding notes agrees.

    A pickup, or the bar a repeat cuts. None when the bar is not such a bar.
    """
    sums = {_total(chords) for chords in by_staff if chords}
    if len(sums) == 1:
        (only,) = sums
        if only < measure:
            return only
    return None


def _middle(chord: Chord) -> float:
    glyph = chord.rest if chord.rest is not None else chord.heads[0].glyph
    return chord.x + glyph.box.width / 2


def _right(chord: Chord) -> float:
    glyph = chord.rest if chord.rest is not None else chord.heads[0].glyph
    return chord.x + glyph.box.width


def _is_power_of_two(value: Fraction) -> bool:
    return any(value == Fraction(1, 2**k) for k in range(7))


def _best_run(
    line: list[int], chords: Sequence[Chord], anchor: int, number: int, at: float, space: float
) -> tuple[int, int] | None:
    best: tuple[float, int, int, int] | None = None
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
            key = (gap, j - i, i, j)
            if best is None or key < best:
                best = key
    return None if best is None else (best[2], best[3])


def _give(chords: list[Chord], members: Sequence[int], ratio: tuple[int, int]) -> None:
    last = len(members) - 1
    for place, k in enumerate(members):
        chords[k] = replace(chords[k], ratio=ratio, opens=place == 0, closes=place == last)


def numbered(chords: Sequence[Chord], numbers: Sequence[Word], space: float) -> list[Chord]:
    """A staff's chords of one bar, those under a tuplet's number given its ratio."""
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
        found = _best_run(line, made, anchor, number, at, space)
        if found is not None:
            _give(made, line[found[0] : found[1]], ratio)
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


def unnumbered(chords: Sequence[Chord], measure: Fraction, middle_y: float) -> list[Chord] | None:
    """The chords, beamed groups of three, five, six or seven read as tuplets.

    Only when that, and nothing less, makes the bar fill; None when no such reading does.
    """
    groups = _grouped(chords)
    tries = [None, 3, 6, 5, 7]
    for only in tries:
        trial = list(chords)
        changed = False
        for members in groups.values():
            if only is not None and len(members) != only:
                continue
            _give(trial, members, RATIOS[len(members)])
            changed = True
        if changed and voices(trial, measure, middle_y) is not None:
            return trial
    return None
