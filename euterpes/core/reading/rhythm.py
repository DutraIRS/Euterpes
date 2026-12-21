"""Rhythm: a staff's chords of one bar sorted into voices that each fill the bar."""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

from euterpes.core.reading.notes import Chord


def _total(chords: Sequence[Chord]) -> Fraction:
    return sum((chord.length for chord in chords), Fraction(0))


def _height(chord: Chord) -> float:
    if chord.rest is not None:
        return chord.rest.box.middle_y
    return chord.heads[0].glyph.y


def voices(chords: Sequence[Chord], measure: Fraction, middle_y: float) -> list[list[Chord]] | None:
    """A staff's chords of one bar as voices, each in order and each filling the bar.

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
