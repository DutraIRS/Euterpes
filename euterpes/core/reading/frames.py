"""The frames over a song that show how a guitar's chords are held."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from itertools import pairwise

from euterpes.core.reading.page import Box, Page

_THIN = 0.35
"""How thick, in millimetres, the lines of a frame are at most."""
_LEAST = 3.0
"""How long they are at least, in millimetres."""
_WIDEST = 25.0
"""How wide a frame is at most, in millimetres: a staff is longer."""


def without_frames(page: Page) -> Page:
    """The page without the frames of its chords: their dots, letters and fingers are no music's.

    A frame is some strings, each as high as the others and as far from the next, on some frets
    from the first string to the last. What is written on it stands close over it (a string that
    is open or not played), close under it (the fingers), or beside it (which fret is the first).
    The name of the chord, over it all, comes down to the staff: it is read as those without.
    """
    frames = _frames(page)
    if not frames:
        return page

    def outside(box: Box) -> bool:
        return not any(_is_on(box, *frame) for frame in frames)

    def down(box: Box) -> float:
        return next((_height(*frame) for frame in frames if _is_name(box, *frame)), 0.0)

    glyphs = [glyph for glyph in page.glyphs if outside(glyph.box)]
    words = [word for word in page.words if outside(word.box)]
    return replace(
        page,
        glyphs=tuple(
            replace(glyph, box=_lower(glyph.box, by), y=glyph.y + by)
            for glyph in glyphs
            for by in (down(glyph.box),)
        ),
        words=tuple(replace(word, box=_lower(word.box, down(word.box))) for word in words),
        strokes=tuple(stroke for stroke in page.strokes if outside(stroke.box)),
    )


def _is_on(box: Box, frame: Box, apart: float) -> bool:
    """Whether something is part of a frame, whose strings are so far apart."""
    x, y = box.middle_x, box.middle_y
    if frame.top <= y <= frame.bottom and frame.left <= x <= frame.right + 4 * apart:
        return True
    across = frame.left - apart <= x <= frame.right + apart
    return across and frame.top - 1.3 * apart <= y <= frame.bottom + 1.5 * apart


def _is_name(box: Box, frame: Box, apart: float) -> bool:
    """Whether something is in the name of a chord, over the frame and what is close over it."""
    across = frame.left - 2 * apart <= box.middle_x <= frame.right + 4 * apart
    return across and 1.3 * apart < frame.top - box.middle_y <= 5 * apart


def _height(frame: Box, apart: float) -> float:
    """How high a frame is with what is written over it and under it."""
    return frame.bottom - frame.top + 2.8 * apart


def _lower(box: Box, by: float) -> Box:
    return replace(box, top=box.top + by, bottom=box.bottom + by)


def _frames(page: Page) -> list[tuple[Box, float]]:
    """The bounds of each frame, and how far apart its strings are."""
    boxes = [stroke.box for stroke in page.strokes if stroke.shape in ("line", "polygon")]
    strings = [box for box in boxes if box.width <= _THIN and box.height >= _LEAST]
    frets = [box for box in boxes if box.height <= _THIN and _LEAST <= box.width <= _WIDEST]
    if len(strings) < 4 or len(frets) < 4:
        return []
    found = []
    for run in _evenly_apart(strings):
        frame = Box(run[0].middle_x, run[0].top, run[-1].middle_x, run[0].bottom)
        if sum(_is_across(frame, box) for box in frets) >= 4:
            found.append((frame, (frame.right - frame.left) / (len(run) - 1)))
    return found


def _is_across(frame: Box, fret: Box) -> bool:
    """Whether a level line goes from the first string of a frame to its last."""
    close = 0.1 * (frame.right - frame.left)
    ends = abs(fret.left - frame.left) < close and abs(fret.right - frame.right) < close
    return ends and frame.top - close < fret.middle_y < frame.bottom + close


def _evenly_apart(strings: Iterable[Box]) -> list[list[Box]]:
    """The runs of four strings and more, all of one height, each as far from the next."""
    groups: dict[tuple[float, float], list[Box]] = {}
    for box in strings:
        groups.setdefault((round(box.top, 1), round(box.bottom, 1)), []).append(box)
    found: list[list[Box]] = []
    for group in groups.values():
        run: list[Box] = []
        for box in sorted(group, key=lambda each: each.left):
            gaps = [after.left - before.left for before, after in pairwise([*run[-2:], box])]
            if len(gaps) > 1 and abs(gaps[1] - gaps[0]) > 0.1 * gaps[0]:
                found.append(run)
                run = run[-1:]
            run.append(box)
        found.append(run)
    return [run for run in found if len(run) >= 4]
