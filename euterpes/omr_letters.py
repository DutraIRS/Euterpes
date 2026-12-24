"""Letters printed outside the staves that the finder of words passes by.

It finds lines of text, and takes a letter or two for none: *f*, *pp*, a syllable such as *lu*.
Here what is as large as a letter and stands clear of the staves is found as ink, and letters
side by side are taken together, for the reader of words to say what each is.
"""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Iterable, Sequence
from typing import Any

from euterpes.omr_words import Line, Staff

Box = tuple[int, int, int, int]

# Lengths are in staff spaces: the distance between two lines of a staff.
TALL = 0.7, 3.2
"""How tall a letter is, or the piece that letters make where they touch."""
WIDE = 0.4, 5.0
"""How wide that is."""
INK = 0.25
"""How much ink a letter has at least, in squares of a staff space."""
CLEAR = 0.3
"""How far from a staff's lines the middle of a letter is at least."""
FAR = 9.0
"""How far from a staff what is printed for its notes stands at most."""
BESIDE = 0.45
"""How far apart two letters of one word stand at most."""
OVER = 0.6
"""How far over a letter its dot or its accent stands at most."""
SPECK = 0.1
"""How long the smallest piece of a word is, as a stop, at least."""
LEVEL = 0.4
"""How much of the shorter of two letters stands level with the other at least."""
WHOLE = 0.6, 7.0
"""How wide all the letters of a word are together: what is wider the finder of words finds."""
OVER_MUSIC, UNDER_MUSIC = 2.5, 4.0
"""How far over the first staff of a page and under its last the margins begin."""
NUMBER = 1.0, 2.6
"""How tall the figures of a page number are."""
AT_ITS_PLACE = 2.0
"""How far from an edge of the music, or from the middle, a page number stands at most."""


def letters_clear(
    ink: Any, staves: Sequence[Staff], words: Sequence[Line], space: float
) -> list[Box]:
    """The boxes around what may be a word: letters side by side, near a staff and not on it.

    Args:
        ink: The page's ink, true where there is some.
        staves: Its staves.
        words: The words read on it already: what is a part of them is not looked at again.
        space: The staff space.
    """
    letters: list[Box] = []
    small: list[Box] = []
    for box, area in _pieces(ink, space):
        if _is_near_and_clear(box, staves, space):
            tall, wide = box[3] - box[1], box[2] - box[0]
            is_a_letter = (
                tall >= TALL[0] * space and wide >= WIDE[0] * space and area >= INK * space**2
            )
            (letters if is_a_letter else small).append(box)
    return [
        box
        for box in _with_their_dots(_side_by_side(letters, space), small, space)
        if WHOLE[0] * space <= box[2] - box[0] <= WHOLE[1] * space
        and not any(_is_mostly_in(box, word) for word in words)
    ]


def _pieces(ink: Any, space: float) -> list[tuple[Box, int]]:
    """The pieces of ink no larger than letters that touch, from the left, with how much each is."""
    import cv2  # it comes with homr, which is what reads the pages

    _count, _labels, stats, _centres = cv2.connectedComponentsWithStats(
        ink.astype("uint8"), connectivity=8
    )
    longest, height = stats[:, 2:4].max(axis=1), stats[:, 3]
    fits = (longest >= SPECK * space) & (longest <= WIDE[1] * space) & (height <= TALL[1] * space)
    fits[0] = False  # what is no ink
    return [
        ((left, top, left + wide, top + tall), area)
        for left, top, wide, tall, area in sorted(stats[fits].tolist())
    ]


def number_boxes(
    ink: Any, lines: Sequence[Sequence[Staff]], words: Sequence[Line], space: float
) -> list[Box]:
    """The boxes around what may be a page's number: by itself in a margin, where one stands.

    That is over the music or under it, at an edge of it or in the middle. A page whose lines all
    end early has its right edge as far from the paper's as its left one.

    Args:
        ink: The page's ink, true where there is some.
        lines: Its lines of music, top first, each its staves.
        words: The words read on it already.
        space: The staff space.
    """
    over = min(staff.top for staff in lines[0]) - OVER_MUSIC * space
    under = max(staff.bottom for staff in lines[-1]) + UNDER_MUSIC * space
    left = min(staff.left for line in lines for staff in line)
    right = max(staff.right for line in lines for staff in line)
    wide = ink.shape[1]
    middles = (left + right) / 2, wide / 2
    figures = [
        box
        for box, area in _pieces(ink, space)
        if area >= INK * space**2 and (box[3] <= over or box[1] >= under)
    ]
    return [
        box
        for box in _side_by_side(figures, space)
        if NUMBER[0] * space <= box[3] - box[1] <= NUMBER[1] * space
        and min(
            abs(box[0] - left),
            abs(box[2] - right),
            abs(box[2] - (wide - left)),
            *(abs((box[0] + box[2]) / 2 - middle) for middle in middles),
        )
        <= AT_ITS_PLACE * space
        and not any(_is_mostly_in(box, word) for word in words)
    ]


def _is_near_and_clear(box: Box, staves: Sequence[Staff], space: float) -> bool:
    """Whether a letter stands near a staff and on none."""
    middle = (box[1] + box[3]) / 2
    off = [
        max(staff.top - middle, middle - staff.bottom)
        for staff in staves
        if staff.left - 3 * space < box[2] and box[0] < staff.right + 3 * space
    ]
    return bool(off) and CLEAR * space <= min(off) <= FAR * space


def _side_by_side(letters: Sequence[Box], space: float) -> list[Box]:
    """The letters, from the left, with those that make one word taken together."""
    words: list[Box] = []
    for left, top, right, bottom in letters:
        for at, (a, b, c, d) in enumerate(words):
            level = min(bottom, d) - max(top, b)
            if left - c <= BESIDE * space and level > LEVEL * min(bottom - top, d - b):
                words[at] = (min(a, left), min(b, top), max(c, right), max(d, bottom))
                break
        else:
            words.append((left, top, right, bottom))
    return words


def _with_their_dots(words: Iterable[Box], small: Sequence[Box], space: float) -> list[Box]:
    """The words with what is too small for a letter of its own: a stop, an accent, a thin i.

    What is small is given from the left: that far from a word is not gone through, as a speckled
    page has thousands.
    """
    out = []
    far = (WHOLE[1] + WIDE[1] + 1) * space  # no word reaches so far
    for word in words:
        left, top, right, bottom = word
        near = slice(bisect_left(small, (left - far,)), bisect_left(small, (right + far,)))
        for a, b, c, d in small[near]:
            beside = a - right <= BESIDE * space and left - c <= BESIDE * space
            if beside and top - OVER * space <= d and b < bottom:
                left, top, right, bottom = min(left, a), min(top, b), max(right, c), max(bottom, d)
        out.append((left, top, right, bottom))
    return out


def _is_mostly_in(box: Box, word: Line) -> bool:
    left, top, right, bottom = box
    wide = min(right, word.right) - max(left, word.left)
    tall = min(bottom, word.bottom) - max(top, word.top)
    return wide > 0.5 * (right - left) and tall > 0.5 * (bottom - top)
