"""How a page prints its lyrics, said as the settings of the LilyPond file.

A MusicXML file gives the letters of the syllables once for the whole score (``lyric-font``)
and each syllable's height from its staff's top line (``default-y``).
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import replace
from itertools import pairwise
from statistics import median
from xml.etree import ElementTree

from euterpes.core.engraving.manner import WORDS
from euterpes.core.importers.title_looks import POINT_MM, number_in, steps_of
from euterpes.core.model import LyricLook, Score

_LEVEL = 0.15
"""How near LilyPond's own distance is taken to be it, in staff spaces."""
_HALF_STAFF = 2.0


def with_lyric_look(score: Score, root: ElementTree.Element, space: float | None) -> Score:
    """The score with its lyrics set as the file has them.

    ``space`` is a staff space in millimetres, which the size of the syllables is told by.
    """
    look, usual = LyricLook(), LyricLook()
    font = root.find("defaults/lyric-font")
    if font is not None:
        look = replace(
            look,
            bold=font.get("font-weight") == "bold",
            italic=font.get("font-style") == "italic",
        )
        size = number_in(font.get("font-size"))
        if size and size > 0 and space:
            look = replace(look, steps=steps_of(size * POINT_MM / (WORDS * space)))
    heights = _heights(root)
    if heights:
        under = round(heights[0] - _HALF_STAFF, 1)
        look = look if abs(under - usual.under) <= _LEVEL else replace(look, under=under)
        apart = [below - above for above, below in pairwise(heights)]
        between = round(median(apart), 1) if apart else usual.apart
        look = look if abs(between - usual.apart) <= _LEVEL else replace(look, apart=between)
    return replace(score, lyric_look=look)


def sung_under(note: ElementTree.Element) -> float | None:
    """How far under the middle of its staff the first verse of a note is, in staff spaces."""
    lyric = next((each for each in note.iterfind("lyric") if each.get("number", "1") == "1"), None)
    height = None if lyric is None else number_in(lyric.get("default-y"))
    if lyric is None or height is None:
        return None
    return -(height + (number_in(lyric.get("relative-y")) or 0.0)) / 10 - _HALF_STAFF


def _heights(root: ElementTree.Element) -> list[float]:
    """How far below its staff's top line each verse stands, in staff spaces: as most of it does.

    Nothing is said by a file that has the first verse over the staff.
    """
    verses: dict[str, Counter[float]] = defaultdict(Counter)
    for lyric in root.iterfind("part/measure/note/lyric"):
        height = number_in(lyric.get("default-y"))
        if height is not None:
            verses[lyric.get("number", "1")][round(-height / 10, 1)] += 1
    found = [heights.most_common(1)[0][0] for _verse, heights in sorted(verses.items())]
    return found if found and found == sorted(found) and found[0] > 2 * _HALF_STAFF else []
