"""Which line of music a mark printed between two of them belongs to.

A mark is printed close against the notes of its own line, and lines of music are kept apart:
so the blank paper between a mark and the first ink over it, and under it, tells its line, where
its distance to the staves does not. Low notes push a word under them nearer to the next line's
staff than to their own.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from euterpes.omr_words import Box, Staff

PLAINLY = 0.5
"""How much less blank paper, in staff spaces, there is on a mark's own side at least."""
CLOSE = 0.9
"""How much there is at most, where a mark stands against its own notes."""
STICKS_OUT = 0.6
"""How far the ink of a mark with a close box sticks out of it at most: more is what touches it."""


def on_its_own_line(
    box: Box, systems: Sequence[list[Staff]], ink: Any, space: float, close: bool = False
) -> list[list[Staff]]:
    """The page's lines of music, those left empty that a mark between two is not of.

    All are as they were for a mark beside a staff of a line, over the first, under the last, as
    near one line's ink as the other's, or against neither: over the bar where a line begins, or
    in the blank between two, how far it is from the staves tells more.

    Args:
        box: Around the mark.
        systems: The page's staves, line by line, top to bottom.
        ink: The page's ink, true where there is some.
        space: The staff space.
        close: Whether the box is close around the mark, as a hairpin's is and a word's is not:
            a note may touch it then, where a word's own letters stick out of the box.
    """
    lines = [list(line) for line in systems]
    middle = (box[1] + box[3]) / 2
    over = [k for k, line in enumerate(lines) if line and max(s.bottom for s in line) < middle]
    under = [k for k, line in enumerate(lines) if line and min(s.top for s in line) > middle]
    if not over or not under or under[0] != over[-1] + 1:
        return lines
    left, top, right, bottom = map(round, box)
    rows = ink[:, max(left, 0) : right + 1].any(axis=1)
    most = STICKS_OUT * space if close else len(rows)
    above, below = _blank(rows[: max(top, 0)][::-1], most), _blank(rows[bottom + 1 :], most)
    if abs(above - below) < PLAINLY * space or min(above, below) > CLOSE * space:
        return lines
    own = over[-1] if above < below else under[0]
    return [line if k == own else [] for k, line in enumerate(lines)]


def _blank(rows: Any, most: float) -> int:
    """How many rows are blank before the first with ink, past what sticks out of the mark.

    None are where more than ``most`` sticks out: that is not the mark's own.
    """
    inked = rows.tolist()
    past = next((at for at, each in enumerate(inked) if not each), len(inked))
    if past > most:
        return 0
    return next((at - past for at in range(past, len(inked)) if inked[at]), len(inked) - past)
