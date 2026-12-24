"""The names of chords printed in a row over or under a staff: ``C G7 B♭m G7/F``."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence

from euterpes.core.reading import names
from euterpes.core.reading.page import Box, Page, Stroke, Word

_SORT = r"(?:maj|min|m|M|dim|aug|sus|add|[△Δøo°+-]|[♯♭#b]?\d+)*"
_BASS = r"(?:/[A-G][♯♭#b]?)?"
_NAME = re.compile(rf"N\.?C\.?|[A-G][♯♭#b]?{_SORT}{_BASS}")
"""How a chord is named: its root, its sort with its numbers, and its bass; or no chord."""
_PART = re.compile(rf"{_NAME.pattern}|{_SORT}{_BASS}")
_SIGNS = {-1: "♭", 1: "♯"}


def drawn_parts(page: Page, space: float) -> Iterator[Word]:
    """The parts of chords' names that are no letters: a music font's accidentals, a triangle."""
    for glyph in page.glyphs:
        sign = _SIGNS.get(names.accidental(glyph.name) or 0)
        if sign is not None:
            box = glyph.box  # a flat's foot hangs under the line that its name stands on
            yield Word(sign, Box(box.left, box.top, box.right, glyph.y), glyph.size, "")
    for stroke in page.strokes:
        if _is_triangle(stroke, space):
            yield Word("△", stroke.box, 0.0, "")


def _is_triangle(stroke: Stroke, space: float) -> bool:
    small = max(stroke.box.width, stroke.box.height) <= 2 * space
    return small and stroke.shape == "polygon" and not stroke.filled and len(stroke.corners) == 3


def is_part(text: str) -> bool:
    """Whether a word is a chord's name (``Am``, ``G7/F``) or a part of one set apart (``7``)."""
    return _PART.fullmatch(text) is not None


def chord_names(words: Sequence[Word], space: float) -> list[tuple[str, list[Word]]]:
    """The chord names among the words of a system, each with the words it is set in.

    They stand in a row that holds nothing else. The numbers of a name are smaller words, raised
    and close after its letter. A single name is not known from a letter that means another
    thing, such as a rehearsal mark. ``words`` may have :func:`drawn_parts` among them.
    """
    pieces: list[list[Word]] = []
    for word in sorted(words, key=lambda w: w.box.left):
        before = next((each for each in pieces if _goes_on(each, word, space)), None)
        if before is not None:
            before.append(word)
        elif word.font:
            pieces.append([word])
    rows: list[list[list[Word]]] = []
    for piece in pieces:
        line = piece[0].box.bottom
        row = next((r for r in rows if abs(r[0][0].box.bottom - line) <= 0.3 * space), None)
        if row is None:
            rows.append([piece])
        else:
            row.append(piece)
    return [
        ("".join(w.text for w in piece), piece)
        for row in rows
        if len(row) > 1 and all(_NAME.fullmatch("".join(w.text for w in p)) for p in row)
        for piece in row
    ]


def _goes_on(piece: Sequence[Word], word: Word, space: float) -> bool:
    """Whether a word is of the name before it: with no space between, and on its line or raised.

    Between the raised parts of a name, as in ``G7 ♭9``, there is a small one.
    """
    last, first = piece[-1].box, piece[0].box
    raised = (
        last.bottom < first.bottom - 0.5 * space and word.box.bottom < first.bottom - 0.5 * space
    )
    near = -0.2 * space <= word.box.left - last.right <= (0.8 if raised else 0.45) * space
    return near and first.top - space <= word.box.top and word.box.bottom <= first.bottom + 0.5
