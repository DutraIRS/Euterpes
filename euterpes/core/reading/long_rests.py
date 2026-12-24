"""Rests of several bars drawn as one: a thick bar along the staff, or the old rests of a few bars.

A part whose player waits prints the bars it waits as one, with their number over it. The sign is
a thick line on the middle line of the staff, or up to about ten bars the rests of one, two, four
and eight bars side by side, which add up to the number.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise

from euterpes.core.reading import names
from euterpes.core.reading.notes import Chord
from euterpes.core.reading.page import Box, Glyph, Page
from euterpes.core.reading.staves import Staff, System

_OLD_RESTS = {"rests.0": 1, "rests.M1": 2, "rests.M2": 4, "rests.M3": 8}
"""The rests that stand side by side for a few bars, each with how many it stands for."""
_LONGEST = 999
"""More bars than this no player is asked to count: the figure is something else."""


def bars_rested(
    page: Page, staff: Staff, span: tuple[float, float], chords: Sequence[Chord]
) -> int:
    """How many bars of rest the sign between two bar lines stands for; 1 where there is none.

    Args:
        page: The page.
        staff: The top staff of the line of music.
        span: From one bar line to the next.
        chords: The notes and rests between them, on all staves.
    """
    if any(chord.rest is None or chord.value > 0 for chord in chords):
        return 1
    thick = _thick_bar(page, staff, span)
    if thick is not None:
        return _number_over(page, staff, thick) or 1
    count, box = _old_signs(page, staff, span)
    return count if box is not None and _number_over(page, staff, box) == count else 1


def _old_signs(page: Page, staff: Staff, span: tuple[float, float]) -> tuple[int, Box | None]:
    """The rests of several bars side by side between two bar lines, and the bars they add to."""
    rests = [
        glyph
        for glyph in page.glyphs
        if glyph.name in _OLD_RESTS
        and span[0] <= glyph.box.left < span[1]
        and staff.top - staff.space <= glyph.box.middle_y <= staff.bottom
    ]
    count = sum(_OLD_RESTS[glyph.name] for glyph in rests)
    if count < 2:
        return 1, None
    return count, Box(
        min(glyph.box.left for glyph in rests),
        min(glyph.box.top for glyph in rests),
        max(glyph.box.right for glyph in rests),
        max(glyph.box.bottom for glyph in rests),
    )


def rests_kept(page: Page, system: System, chords: Sequence[Chord]) -> list[Chord]:
    """The whole rests that keep the places of rests of several bars, with what is said there."""
    ends = [(line.left + line.right) / 2 for line in system.boundaries]
    made: list[Chord] = []
    for span in pairwise([system.left, *ends]):
        if any(span[0] <= chord.x < span[1] for chord in chords):
            continue
        if bars_rested(page, system.staves[0], span, ()) < 2:
            continue
        for number, staff in enumerate(system.staves):
            box = _thick_bar(page, staff, span) or _old_signs(page, staff, span)[1]
            if box is not None:
                sign = Glyph("rests.0", box, box.left, staff.lines[2], 0.0, "")
                made.append(Chord(box.left, number, (), sign, 0, 0, 0))
    return made


def has_thick_bar(page: Page, staff: Staff, span: tuple[float, float]) -> bool:
    """Whether the rest between two bar lines is a thick bar, not the old signs of a few bars."""
    return _thick_bar(page, staff, span) is not None


def _thick_bar(page: Page, staff: Staff, span: tuple[float, float]) -> Box | None:
    """The thick line along the middle of a staff between two bar lines, if there is one."""
    space, middle = staff.space, (staff.top + staff.bottom) / 2
    return next(
        (
            stroke.box
            for stroke in page.strokes
            if (stroke.filled or stroke.shape == "line")
            and span[0] <= stroke.box.left
            and stroke.box.right <= span[1]
            and stroke.box.width >= 2 * space
            and 0.3 * space <= stroke.box.height <= 1.3 * space
            and abs(stroke.box.middle_y - middle) <= 0.2 * space
        ),
        None,
    )


def _number_over(page: Page, staff: Staff, sign: Box) -> int:
    """The number over the middle of a sign, close over its staff; 0 for none."""
    space = staff.space

    def is_over(box: Box) -> bool:
        gap = min(staff.top, sign.top) - box.bottom
        return -0.2 * space <= gap <= 4 * space

    digits = [
        (glyph.box, str(names.digit(glyph.name)))
        for glyph in page.glyphs
        if names.digit(glyph.name) is not None and is_over(glyph.box)
    ]
    digits += [(word.box, word.text) for word in page.words if word.text.isdigit()]
    row: list[tuple[Box, str]] = []
    for box, text in sorted(digits, key=lambda digit: digit[0].left):
        if not is_over(box):
            continue
        if row and box.left - row[-1][0].right > 0.8 * space:
            if _is_centred(row, sign, space):
                break
            row = []
        row.append((box, text))
    text = "".join(each for _, each in row) if _is_centred(row, sign, space) else ""
    return int(text) if text and int(text) <= _LONGEST else 0


def _is_centred(row: Sequence[tuple[Box, str]], sign: Box, space: float) -> bool:
    """Whether the figures of a number stand over the middle of a sign."""
    if not row:
        return False
    return abs((row[0][0].left + row[-1][0].right) / 2 - sign.middle_x) <= 1.5 * space
