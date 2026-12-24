r"""The signs that open a line of music or a bar: clefs, keys and times, and the room they take.

A page read from print, or a file that sets its own lines, has them where LilyPond has: measured
from its PDF at LilyPond 2.26, in staff spaces, from ink to ink.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import (
    BARLINE_WIDTHS,
    Column,
    begins_again,
    clef_printed,
    key_before,
)
from euterpes.core.engraving.notation import CLEF_GLYPHS, key_glyph, key_positions
from euterpes.core.model import Barline, Clef, Score, Staff, TimeSignature
from euterpes.core.pitch import Key

PREFIX_START = 0.8
"""Where the clef begins, from the left edge of the line."""

LINE_START_PADDING = 0.755
"""The room between the signs that open a line and its first note head, in the engraved
spacing: as LilyPond leaves it (``tools/fidelity/spacing_curve.py``)."""

BAR_AFTER_PADDING = 0.31
"""The room between a bar line and the first note head after it, in the engraved spacing."""

_GAP = 0.8
"""The room after the clef, the key signature and the time signature."""
_KEY_STEP = 1.0
"""The room each accidental of a key signature takes."""
_AFTER_BAR = 0.4
"""The room between a bar line and the signs that a bar begins with."""

ROOM_FROM = 0.77
"""From where a file's own room between the clef and the key counts: where LilyPond's begins."""

_CLEF_EXCESS = 0.15
"""How much further right the ink of a clef reaches than LilyPond's own does."""
_NEAR_NOTE = 5.75
"""Where the first note head of a line begins after its clef, whichever clef it is."""
_CLEF_TO_KEY, _CLEF_TO_TIME, _CLEF_TO_SIGN = 0.83, 1.52, 0.57
_KEY_TO_TIME = 1.15
_BAR_TO_KEY, _BAR_TO_TIME = 1.0, 0.75
_CANCEL_TO_KEY = 0.48
"""Between the naturals that cancel a key and the new one."""
_TO_THE_END = 0.45
"""Between the last sign after a line's last bar line and the end of its staves."""
_KEY_ROOM, _TIME_ROOM = (2.5, 1.5), (2.0, 1.3)
"""After a key and after a time that open a line: the room to the head of the first note, and
the least room to its accidentals, which stand in that room and move the head only for more."""
_TO_GRACE = 1.2
"""The room after any of the signs to a grace note before the first note."""
_CLEF_TO_REPEAT, _KEY_TO_REPEAT, _TIME_TO_REPEAT = 0.7, 1.1, 1.0
"""Between the last of the signs that open a line and the repeat sign that begins it."""
_REPEAT_WIDTH = 1.85
"""How wide LilyPond's repeat sign is, from its thick line to the end of its dots."""
_REPEAT_ROOM, _REPEAT_TO_GRACE = (1.3, 0.6), 0.3
"""After that sign: the room to the first note's head and to its accidentals, or a grace note."""
_CARRIED, _CARRIED_AFTER_CLEF = -0.04, 0.46
"""How far after the signs a slur from the line before begins, and where a clef is alone."""
_WITHIN = 1.0
"""How much more room the head has where the signs open a bar within a line."""
_NEAR_STEPS = {"accidentalSharp": 1.1, "accidentalFlat": 0.92, "accidentalNatural": 0.96}
"""From one accidental of a key signature to the next."""
_NEAR_WIDTHS = {"accidentalSharp": 1.1, "accidentalFlat": 0.91, "accidentalNatural": 0.72}
"""How wide the ink of LilyPond's accidentals is."""
_NEAR_DIGITS = (1.46, 1.28, 1.47, 1.33, 1.6, 1.4, 1.36, 1.44, 1.48, 1.36)
"""How wide the ink is of the numbers 0 to 9 of LilyPond's time signatures."""


@dataclass(frozen=True, slots=True)
class Signs:
    """Where the signs that open a line, or a bar, stand.

    Attributes:
        clef: Where the clefs begin.
        key: Where the key signatures begin.
        time: Where the time signatures begin.
        music: Where the music after them may begin.
        head: Where the head of its first note begins, in LilyPond's manner.
        clear: Where the accidentals of that note may begin, at the least.
        grace: Where a grace note before that note begins.
        repeat: Where the repeat sign begins that a line opens with after them.
        last: Where the last of the signs ends, in LilyPond's manner.
        carried: Where a slur from the line before begins, in the same.
        end: Where the staves end where nothing follows, as at the end of a line.
        near: Whether they stand as LilyPond sets them.
    """

    clef: float = 0.0
    key: float = 0.0
    time: float = 0.0
    music: float = 0.0
    head: float = 0.0
    clear: float = 0.0
    grace: float = 0.0
    repeat: float = 0.0
    last: float = 0.0
    carried: float = 0.0
    end: float = 0.0
    near: bool = False

    def first(self, column: Column, padding: float) -> float:
        """Where the first column of the music has its middle, ``padding`` after them.

        LilyPond gives the head of a note its room, whatever stands before it, as long as its
        accidentals keep clear of the signs; its grace notes take their room besides.
        """
        if not self.head:
            return self.music + padding + column.lead
        if column.graces:
            return max(self.grace + column.graces + column.own, column.lead)
        return max(self.head + column.head, self.clear + column.own, column.lead)


def opening(
    score: Score, position: Fraction, *, with_time: bool, repeat: bool = False, near: bool = False
) -> Signs:
    """Where the signs stand that open a line at a position, from the left end of its staves.

    A ``repeat`` that begins with the line has its sign after them.
    """
    clefs = [CLEF_GLYPHS[staff.clef_at(position)][0] for staff in score.staves]
    keys = _keys_width(score.staves, position, near)
    times = _times_width(score, position, near) if with_time else 0.0
    if near:
        reach = max((metrics.box(glyph).right for glyph in clefs), default=0.0)
        clef = PREFIX_START - _CLEF_EXCESS + reach
        asked = score.key_room
        key = clef + _CLEF_TO_KEY if asked is None else max(clef, ROOM_FROM + asked)
        time = key + keys + _KEY_TO_TIME if keys else clef + _CLEF_TO_TIME
        last, head, clear, sign = clef, _NEAR_NOTE, clef + _CLEF_TO_SIGN, clef + _CLEF_TO_REPEAT
        carried = clef + _CARRIED_AFTER_CLEF
        if keys or times:
            last, room = (time + times, _TIME_ROOM) if times else (key + keys, _KEY_ROOM)
            head, clear = last + room[0], last + room[1]
            sign = last + (_TIME_TO_REPEAT if times else _KEY_TO_REPEAT)
            carried = last + _CARRIED
        grace = last + _TO_GRACE
        if repeat:
            last = sign + _REPEAT_WIDTH
            head, clear = last + _REPEAT_ROOM[0], last + _REPEAT_ROOM[1]
            grace = last + _REPEAT_TO_GRACE
        music = head - LINE_START_PADDING
        return Signs(
            PREFIX_START, key, time, music, head, clear, grace, sign, last, carried, near=True
        )
    key = PREFIX_START + max(map(metrics.advance, clefs), default=0.0) + _GAP
    time = key + (keys + _GAP if keys else 0.0)
    sign = time + (times + _GAP if times else 0.0)
    music = sign + (BARLINE_WIDTHS[Barline.REPEAT_START] if repeat else 0.0)
    return Signs(PREFIX_START, key, time, music, repeat=sign)


def changed(
    score: Score, position: Fraction, *, with_time: bool, ended: bool = False, near: bool = False
) -> Signs:
    """Where the signs stand that a bar opens with, from where the bar line before it ends.

    A clef that changes there stands before the bar line, but where a staff begins again. Where
    the line has ``ended`` with that bar line, the next one's key and time are printed after it.
    """
    clefs = () if ended else (staff for staff in score.staves if begins_again(staff, position))
    clef = max(
        (metrics.advance(glyph) for staff in clefs if (glyph := clef_printed(staff, position))),
        default=0.0,
    )
    keys = _keys_width(score.staves, position, near, changed_only=True)
    times = _times_width(score, position, near) if with_time else 0.0
    if not (clef or keys or times):
        return Signs(near=near)
    after = _AFTER_BAR + clef + _GAP if clef else 0.0
    if near and (keys or times):
        key = after or _BAR_TO_KEY
        time = key + keys + _KEY_TO_TIME if keys else after or _BAR_TO_TIME
        last, room = (time + times, _TIME_ROOM) if times else (key + keys, _KEY_ROOM)
        head, end = last + room[0] + _WITHIN, last + _TO_THE_END
        music, clear = head - BAR_AFTER_PADDING, last + room[1]
        return Signs(
            _AFTER_BAR,
            key,
            time,
            music,
            head,
            clear,
            grace=last + _TO_GRACE,
            last=last,
            end=end,
            near=True,
        )
    key = after or _AFTER_BAR
    time = key + (keys + _GAP if keys else 0.0)
    end = time + (times + _GAP if times else 0.0) - _AFTER_BAR
    return Signs(_AFTER_BAR, key, time, music=end, end=end, near=near)


def key_signs(
    key: Key, clef: Clef, cancel: Key | None = None, *, near: bool = False
) -> tuple[list[tuple[float, int, str]], float]:
    """The signs of a key signature: how far each is from the first, its height and its glyph.

    Naturals cancel the old key before it. After the signs comes how far they reach. Only what
    the new key drops is cancelled, as LilyPond does: from G major to D major the F sharp stays
    and nothing is cancelled; from D major to F major both sharps are.
    """
    dropped = () if cancel is None else _cancelled(cancel, key, clef)
    old = [(position, "accidentalNatural") for position in dropped]
    new = [(position, key_glyph(key)) for position in key_positions(key, clef)]
    signs: list[tuple[float, int, str]] = []
    x = end = 0.0
    for run in (old, new):
        if near and signs and run:
            x = end + _CANCEL_TO_KEY
        for position, glyph in run:
            signs.append((x, position, glyph))
            step = _NEAR_STEPS[glyph] if near else _KEY_STEP
            end = x + (_NEAR_WIDTHS[glyph] if near else step)
            x += step
    return signs, end


def _cancelled(old: Key, new: Key, clef: Clef) -> tuple[int, ...]:
    """The positions of the old key's accidentals that the new key does not keep."""
    positions = key_positions(old, clef)
    if old.fifths * new.fifths > 0:  # the same kind of accidental: the new key keeps the first
        return positions[abs(new.fifths) :]
    return positions


def _keys_width(
    staves: Sequence[Staff], position: Fraction, near: bool, *, changed_only: bool = False
) -> float:
    """The width of the widest key signature at a position, with what it cancels if it changes."""
    widest = 0.0
    for staff in staves:
        key, old = staff.key_at(position), key_before(staff, position) if changed_only else None
        if not staff.rhythm and key != old:
            widest = max(widest, key_signs(key, staff.clef_at(position), old, near=near)[1])
    return widest


def _times_width(score: Score, position: Fraction, near: bool) -> float:
    """The room a time signature takes where staves print it differently: the widest."""
    time = score.time_at(position)
    return max(
        (time_width(time, is_numeric(score, staff), near=near) for staff in score.staves),
        default=time_width(time, score.numeric_time, near=near),
    )


def is_numeric(score: Score, staff: Staff) -> bool:
    """Whether a staff prints 4/4 and 2/2 as numbers, not as C and a cut C."""
    return score.numeric_time if staff.numeric_time is None else staff.numeric_time


def time_sign(time: TimeSignature, numeric: bool) -> str:
    """The glyph a time signature prints as, C or ¢; empty when it prints as numbers."""
    if numeric or not time.sign:
        return ""
    return {"common": "timeSigCommon", "cut": "timeSigCutCommon"}[time.sign]


def time_width(time: TimeSignature, numeric: bool, *, near: bool = False) -> float:
    """The width of a time signature: its sign, or its wider number."""
    if sign := time_sign(time, numeric):
        return metrics.advance(sign)
    return max(digits_width(number, near=near) for number in (time.numerator, time.denominator))


def digits_width(number: int, *, near: bool = False) -> float:
    """The width of a number of a time signature."""
    if near:
        return sum(_NEAR_DIGITS[int(digit)] for digit in str(number))
    return sum(metrics.advance(f"timeSig{digit}") for digit in str(number))
