"""The small ties under the words of a scanned page, that set two of them on one note.

As in *la‿è*: a short bow under the line the letters stand on, from the last letter of a word to
the first of the next. It fills the room between them, so that the two read as one word or as
two far apart, and it hides a comma. Here it is told by its form alone, and taken out of the
picture of the line.

This module is given the picture of one line of words.
"""

from __future__ import annotations

from statistics import median_low
from typing import Any

import cv2
import numpy

LETTER = 0.3
"""How tall what stands on the line is at least, in the height of the line's box."""
WIDE = (0.45, 1.0)
"""How wide a small tie is, the same way: the foot of a *g* is narrower."""
THICK = 0.12
"""How much ink a tie has at most over one place of the line, the same way: a foot has more."""
BOWED = 0.06
"""How far its middle hangs under its ends at least, the same way: the line of a held word is
straight."""
END = 0.3
"""How far from its middle the end of a tie begins, in its width."""
DEEPER = 1.5
"""How deep the ink at its left end is at least where a comma's tail stands on it, in the tie's
thickness."""
UNDER = 0.1
"""How far under the letters it begins at most, the same way."""


def without_small_ties(line: Any) -> tuple[Any, tuple[float, ...]]:
    """A picture of a line without the small ties under it, and where the middle of each is.

    Only what is lower than the letters' feet is looked at: a tie may touch the letters over it.
    """
    grey = line.min(axis=2) if line.ndim == 3 else line
    ink = grey < (int(grey.min()) + int(grey.max())) / 2
    height = ink.shape[0]
    foot = foot_of(ink)
    if foot is None:
        return line, ()
    under = ink[foot:].astype(numpy.uint8)
    count, labels, stats, _centres = cv2.connectedComponentsWithStats(under)
    ties = numpy.zeros_like(under)
    found = []
    for label in range(1, count):
        left, top, wide, tall = (int(number) for number in stats[label][:4])
        if not WIDE[0] * height <= wide <= WIDE[1] * height or top > UNDER * height:
            continue
        own = labels[top : top + tall, left : left + wide] == label
        if own.sum(axis=0).max() <= THICK * height and _hangs(own) >= BOWED * height:
            found.append(left + wide / 2)
            under_a_letter = under[: top + tall, left : left + wide].cumprod(axis=0)[top:] > 0
            ties[top : top + tall, left : left + wide][_bow_alone(own, under_a_letter)] = 1
    if not found:
        return line, ()
    clear = line.copy()
    rim = cv2.dilate(ties, numpy.ones((3, 3), numpy.uint8)) > under
    clear[foot:][rim | (ties > 0)] = line.max()
    return clear, tuple(sorted(found))


def foot_of(ink: Any) -> int | None:
    """The first row of a line's ink under the feet of its letters; None where it has none.

    Of two, the higher: what is lower has a tie or a tail at its foot.
    """
    stats = cv2.connectedComponentsWithStats(ink.astype(numpy.uint8))[2][1:]
    feet = [int(top + tall) for _x, top, _wide, tall, _ink in stats if tall >= LETTER * len(ink)]
    foot = median_low(feet) if feet else len(ink)
    return foot if foot < len(ink) else None


def _bow_alone(own: Any, under_a_letter: Any) -> Any:
    """A tie without the tail of a comma that it touches at an end.

    It goes up as far to the left of its lowest place as to the right: what goes on is none of it.
    Nor is what comes down to its left end from the letters, where that is deeper than the tie
    alone: a comma without its tail is a full stop.
    """
    wide = own.shape[1]
    lowest = numpy.nonzero(own[-max(len(own) // 4, 1) :].any(axis=0))[0].mean()
    along = numpy.arange(wide)
    aside = abs(along - lowest)
    thick = numpy.median(own.sum(axis=0)[-max(wide // 6, 1) :])
    tail = under_a_letter & (along < lowest - END * wide)
    tail &= tail.sum(axis=0) > DEEPER * thick
    return own & (aside <= min(aside[0], aside[-1])) & ~tail


def _hangs(bow: Any) -> float:
    """How far the middle of a piece of ink is under its two ends."""
    rows = numpy.arange(bow.shape[0])[:, None]
    middles = (bow * rows).sum(axis=0) / bow.sum(axis=0)
    end = max(bow.shape[1] // 6, 1)
    inner = middles[2 * end : -2 * end]
    return float(inner.mean() - (middles[:end].mean() + middles[-end:].mean()) / 2)
