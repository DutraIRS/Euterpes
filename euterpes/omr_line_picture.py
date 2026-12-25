"""The picture of one line of words, without what the music draws into its box.

Into the box the finder of words gives comes what stands close: a bar line through it, the foot
of a natural over it, a letter of the line under it, the line after a syllable that is held. The
reader of words takes each for a letter or a stop: a bar line for an *l*, a natural's foot for a
quotation mark, the line of a held syllable for a full stop. Each goes on beyond the box, as no
letter of the line does. It is taken out of the picture before the line is read. And where the
box's end cuts a letter in two, its piece is read for another letter: the end is moved.
"""

from __future__ import annotations

from typing import Any

import cv2
import numpy

from euterpes.omr_elisions import foot_of
from euterpes.omr_picture import runs_of

AROUND = 0.5
"""How far around the box its picture is looked at, in the box's height."""
STROKE = 0.2
"""How wide a line down the page is at most, the same way."""
CROSSED = 0.15
"""How thick what such a line goes through is at most, the same way, to be a hyphen."""
ON = 0.25
"""How far beyond the box what is no part of the line goes on at least, the same way."""
SHALLOW = 0.35
"""How far into the box that reaches at most, the same way: deeper, a letter may touch it."""
CUT_LETTER = 0.2
"""How tall a letter is at least that the box's end cuts, the same way: no stop, no hyphen."""
HELD = 0.6
"""How long the line of a held syllable is at least, the same way: no letter's foot is as long."""
THIN = 0.1
"""How thick that line is at most, the same way."""
AT_THE_FEET = 0.15
"""How far from the letters' feet it is at most, the same way."""
FREE = 0.2
"""How much of it may have ink over it, of its length: the feet of heavy letters join to a line."""


def of_whole_letters(image: Any, box: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """A line's box with its left and right moved to where no letter is cut.

    Two boxes in one row often part within a letter, and each would have a piece of it. The box
    takes in a letter that stands nearer to the letters in it than to those beyond, and leaves
    out one that stands nearer to those; of one in the middle of a word it goes by where most is.
    """
    left, top, right, bottom = box
    high = bottom - top
    first = max(left - high, 0)
    seen, own = image[top:bottom, first : right + high], image[top:bottom, left:right]
    grey, inside = (each.min(axis=2) if each.ndim == 3 else each for each in (seen, own))
    ink = grey < (int(inside.min()) + int(inside.max())) / 2
    along = ink.any(axis=0)
    begun, ended = left, right
    for x, y, wide, tall, _ink in _pieces(ink):
        within = y > 0 and y + tall < high  # what goes on over or under the box is no letter
        if not (within and CUT_LETTER * high <= tall and wide <= high):
            continue
        start, end = first + x, first + x + wide
        before, after = _white(along[:x][::-1]), _white(along[x + wide :])
        if start < left < end:
            begun = max(start - 1, 0) if _is_of(after, before, end - left, wide) else end + 1
        elif start < right < end:
            ended = end + 1 if _is_of(before, after, right - start, wide) else start - 1
    return (begun, top, ended, bottom) if begun < ended else box


def _white(along: Any) -> int:
    """How far the white goes from where a letter ends to the next ink."""
    inked = numpy.flatnonzero(along)
    return int(inked[0]) if len(inked) else len(along)


def _is_of(within: int, beyond: int, inside: int, wide: int) -> bool:
    """Whether a cut letter is of the line it is cut from, by the white on its two sides.

    ``inside`` is how much of it stands in the line's box, of the ``wide`` it is.
    """
    if 2 * min(within, beyond) < max(within, beyond):
        return within < beyond
    return inside > wide / 2


def _pieces(ink: Any) -> list[list[int]]:
    """Each piece of ink of a picture: its left, its top, its width, its height and its size."""
    stats: list[list[int]] = cv2.connectedComponentsWithStats(ink.astype(numpy.uint8))[2].tolist()
    return stats[1:]


def alone(image: Any, box: tuple[int, int, int, int]) -> tuple[Any, tuple[int, ...]]:
    """The picture of a box without what goes on beyond it, and where held syllables' lines begin.

    Args:
        image: The page, grey or in colour.
        box: The left, the top, the right and the bottom of the line in it.
    """
    left, top, right, bottom = box
    crop = image[top:bottom, left:right]
    high, wide = crop.shape[:2]
    beyond = round(AROUND * high)
    over, before = min(beyond, top), min(beyond, left)
    seen = image[top - over : bottom + beyond, left - before : right + 2 * beyond]
    grey, own = (each.min(axis=2) if each.ndim == 3 else each for each in (seen, crop))
    ink = grey < (int(own.min()) + int(own.max())) / 2
    inside = slice(over, over + high), slice(before, before + wide)
    strangers = strokes_through(ink, high) | _from_beside(ink, over, over + high)
    line = _with_its_rim(_held_line(ink & ~strangers, inside, high))
    if not (strangers | line)[inside].any():
        return crop, ()
    clear = crop.copy()
    clear[(line | strangers | (_with_its_rim(strangers) & ~ink))[inside]] = own.max()
    return clear, tuple(start for start, _end in runs_of(line[inside].any(axis=0)))


def about_its_ink(
    box: tuple[float, float, float, float], ink: Any, margin: float
) -> tuple[float, float, float, float]:
    """A line's box with as much paper over its letters as under them.

    The finder of words leaves more on one side than on the other, which tells nothing of what
    the line stands nearest to. A box without ink stays as it is.
    """
    left, top, right, bottom = box
    first = max(round(top), 0)
    own = ink[first : round(bottom) + 1, max(round(left), 0) : round(right) + 1]
    inked = numpy.flatnonzero(own.any(axis=1))
    if not len(inked):
        return box
    return left, first + int(inked[0]) - margin, right, first + int(inked[-1]) + margin


def _with_its_rim(shape: Any) -> Any:
    """A shape with the grey pixels about it."""
    return cv2.dilate(shape.astype(numpy.uint8), numpy.ones((3, 3), numpy.uint8)) > 0


def strokes_through(ink: Any, high: float) -> Any:
    """The lines down the page: what is inked all the way from over the box to under it.

    A hyphen that one goes through is left whole. ``high`` is how tall the box is.
    """
    leaning = cv2.dilate(ink.astype(numpy.uint8), numpy.ones((1, 3), numpy.uint8))
    through = numpy.zeros_like(ink)
    for first, last in runs_of(leaning.all(axis=0)):
        if last - first + 1 > STROKE * high + 2:
            continue
        beside = ink[:, max(first - 2, 0) : first], ink[:, last + 1 : last + 3]
        aside = beside[0].any(axis=1) | beside[1].any(axis=1)
        crossed = aside if aside.sum() <= CROSSED * high else numpy.zeros_like(aside)
        through[:, first : last + 1] = ink[:, first : last + 1] & ~crossed[:, None]
    return through


def _from_beside(ink: Any, top: int, bottom: int) -> Any:
    """What comes into the box from over or under it, and hardly: a natural's foot, a stem's end."""
    high = bottom - top
    count, labels, stats, _centres = cv2.connectedComponentsWithStats(ink.astype(numpy.uint8))
    first, last = stats[:, 1], stats[:, 1] + stats[:, 3]
    over = (first <= top - ON * high) & (last > top) & (last <= top + SHALLOW * high)
    under = (last >= bottom + ON * high) & (first < bottom) & (first >= bottom - SHALLOW * high)
    beside = over | under
    beside[0] = False
    return beside[labels] if count > 1 else numpy.zeros_like(ink)


def _held_line(ink: Any, inside: tuple[slice, slice], high: int) -> Any:
    """The thin lines along the letters' feet, in the box and right after it."""
    found = numpy.zeros_like(ink)
    rows, columns = inside
    foot = foot_of(ink[inside])
    if foot is None:
        return found
    foot += rows.start
    reach = numpy.ones((1, max(round(HELD * high), 2)), numpy.uint8)
    along = cv2.morphologyEx(ink.astype(numpy.uint8), cv2.MORPH_OPEN, reach)
    along[:, : columns.start] = 0
    _count, labels, stats, _centres = cv2.connectedComponentsWithStats(along)
    for label, (left, top, wide, tall, _ink) in enumerate(stats[1:].tolist(), 1):
        through = left <= columns.start and left + wide >= columns.stop  # a staff's line
        at_the_feet = abs(top + tall / 2 - foot) <= AT_THE_FEET * high
        over = ink[max(top - round(CUT_LETTER * high), 0) : max(top - 1, 0)][:, left : left + wide]
        letters = over.any(axis=0).mean() > FREE
        if at_the_feet and not through and not letters and tall <= max(THIN * high, 2):
            found |= labels == label
    return found
