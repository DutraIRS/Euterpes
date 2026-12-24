"""Where the dynamics of a scanned page stand: how high, and how far beside their notes.

Editions set them midway between two staves, all on one line, or aside of what is in their way.
The reader's box around one is loose, so its letters' own ink is measured. It is told as a
MusicXML file has it: :mod:`euterpes.core.importers.mark_places` reads it.
"""

from __future__ import annotations

from typing import Any

from euterpes.core.engraving.dynamic_lines import MIDDLE, half_height
from euterpes.omr_picture import ink_of
from euterpes.omr_words import Line, Staff

LETTER = 0.5
"""How tall a letter's ink is at least, in staff spaces: less is a dot or a stop."""


def dynamic_place(
    page: Any, dynamic: Line, note: float, staff: Staff, space: float
) -> dict[str, str] | None:
    """What a ``<dynamics>`` says of where it stands; None where its letters are not found.

    Args:
        page: The page, in grey.
        dynamic: The dynamic, said as LilyPond names it.
        note: Where the middle of its note is, across.
        staff: The staff of its note.
        space: The staff space.
    """
    box = ink_box(page, dynamic, space)
    if box is None:
        return None
    left, top, right, bottom = box
    over, under = half_height(dynamic.text, False), half_height(dynamic.text, True)
    middle = top + (bottom - top) * over / (over + under)
    return {
        "relative-x": f"{((left + right) / 2 - note) * 10 / space:.1f}",
        "default-y": f"{(staff.top - middle) * 10 / space - 10 * MIDDLE:.1f}",
        "halign": "center",
    }


def ink_box(page: Any, line: Line, space: float) -> tuple[float, float, float, float] | None:
    """The box around the ink of the letters read in a line, their tails and all.

    Ink that goes on past what is looked at, a space around the line, is a stem or a hairpin.
    """
    import cv2

    margin = round(space)
    top, left = max(int(line.top) - margin, 0), max(int(line.left) - margin, 0)
    crop = page[top : int(line.bottom) + margin, left : int(line.right) + margin]
    if min(crop.shape[:2], default=0) < 1:
        return None
    high, across = crop.shape[:2]
    _count, _labels, pieces, middles = cv2.connectedComponentsWithStats(
        ink_of(crop), connectivity=8
    )
    letters = [
        (left + x, top + y, left + x + wide, top + y + tall)
        for (x, y, wide, tall, _area), (at, down) in zip(
            pieces[1:].tolist(), middles[1:].tolist(), strict=True
        )
        if tall >= LETTER * space
        and min(x, y, across - x - wide, high - y - tall) > 0
        and line.left <= left + at <= line.right
        and line.top <= top + down <= line.bottom
    ]
    if not letters:
        return None
    lefts, tops, rights, bottoms = zip(*letters, strict=True)
    return min(lefts), min(tops), max(rights), max(bottoms)
