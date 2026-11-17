"""Extracting one staff of a score as a score of its own, for printing or playing a part."""

from __future__ import annotations

from dataclasses import replace

from euterpes.core.model import Score


def extract_part(score: Score, staff_number: int) -> Score:
    """One staff of ``score``, as a complete score of its own, renumbered to staff 0.

    Everything about the piece as a whole (its time signatures, tempo marks, bars and play
    order) is kept; the other staves and any group bracing them are dropped.

    Raises:
        ValueError: If no staff of this number is in the score.
    """
    staves = (candidate for candidate in score.staves if candidate.number == staff_number)
    staff = next(staves, None)
    if staff is None:
        raise ValueError(f"no staff numbered {staff_number}")
    return replace(score, staves=(replace(staff, number=0),), groups=())
