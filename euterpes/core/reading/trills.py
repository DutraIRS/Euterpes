"""Trill lines: the wavy line that runs on after a ``tr``, up to the note the trill has ended at."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

from euterpes.core.reading import names
from euterpes.core.reading.notes import Chord
from euterpes.core.reading.outlines import Outlines
from euterpes.core.reading.page import Box, Glyph, Page, once_a_page
from euterpes.core.reading.staves import System


@dataclass(frozen=True, slots=True)
class TrillLines:
    """The trill lines of one system.

    Attributes:
        ends: (chord, ``start`` or ``stop``), a chord by its index in ``found.chords``.
        unfinished: The staves on which a line goes on into the next line of music.
    """

    ends: tuple[tuple[int, str], ...] = ()
    unfinished: frozenset[int] = frozenset()


def read_trill_lines(
    page: Page,
    where: tuple[Sequence[System], int, Outlines],
    chords: Sequence[Chord],
    signs: Mapping[Glyph, int],
    coming: Collection[int],
) -> TrillLines:
    """The trill lines of a system, which ``where`` tells with the owners of the page's marks.

    ``signs`` are the ``tr`` signs, each with its chord, and ``coming`` the staves on which a line
    comes from the line of music before. A line ends right before the note after the trill, or
    at the bar line before it.
    """
    systems, index, outlines = where
    space = systems[index].space
    runs = list(_waves(page))
    begun: dict[int, tuple[int, float]] = {}
    for sign, number in signs.items():
        after = [run for run in runs if _follows(run, sign.box, space)]
        if after:
            begun[number] = (chords[number].staff, after[0].right)
            runs.remove(after[0])
    ends = [(number, "start") for number in begun]
    first = min((chord.x for chord in chords), default=0.0)
    lines = list(begun.values())
    for staff in sorted(coming):
        height = systems[index].staves[staff].top if staff < len(systems[index].staves) else 0.0
        rest = [run for run in runs if run.left < first and run.middle_y < height]
        own = [run for run in rest if outlines.owner(run) == index]
        nearest = max(own, key=lambda run: run.middle_y, default=None)
        lines.append((staff, nearest.right if nearest is not None else 0.0))
    unfinished = set()
    for staff, right in lines:
        later = [(c.x, n) for n, c in enumerate(chords) if c.staff == staff and not c.small]
        ended = min((each for each in later if each[0] >= right - space), default=None)
        if ended is None:
            unfinished.add(staff)
        else:
            ends.append((ended[1], "stop"))
    return TrillLines(tuple(sorted(ends, key=lambda end: end[0])), frozenset(unfinished))


def _follows(run: Box, sign: Box, space: float) -> bool:
    beside = -0.5 * space <= run.left - sign.right <= 2 * space
    return beside and sign.top <= run.middle_y <= sign.bottom


@once_a_page
def _waves(page: Page) -> tuple[Box, ...]:
    """The wavy lines of a page: the pieces that each is set of, joined."""
    pieces = sorted(
        (glyph.box for glyph in page.glyphs if names.is_wave(glyph.name)),
        key=lambda box: box.left,
    )
    runs: list[Box] = []
    for piece in pieces:
        for n, run in enumerate(runs):
            touches = piece.left <= run.right + 0.2 * piece.width
            if touches and abs(run.middle_y - piece.middle_y) < 0.3 * piece.height:
                runs[n] = Box(run.left, run.top, max(run.right, piece.right), run.bottom)
                break
        else:
            runs.append(piece)
    return tuple(runs)
