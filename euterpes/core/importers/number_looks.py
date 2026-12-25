"""How a page prints its bar numbers, said as the settings of the LilyPond file.

A MusicXML file says so at its first measure (``measure-numbering``): whether the lines begin
with a number, and in what letters, how high and on which side of the staff's end it stands. The
pages of a scan say it each at its own, and one that shows numbers speaks for them all.
"""

from __future__ import annotations

from dataclasses import replace
from xml.etree import ElementTree

from euterpes.core.engraving.drawing import NUMBER_FOOT
from euterpes.core.engraving.manner import WORDS
from euterpes.core.importers.title_looks import POINT_MM, number_in, steps_of
from euterpes.core.model import BarNumberLook, Score

_SIDES = {"left": -1.0, "center": 0.0, "right": 1.0}
_LEVEL = 0.15
"""How near LilyPond's own padding is taken to be it, in staff spaces."""


def with_number_look(score: Score, root: ElementTree.Element, space: float | None) -> Score:
    """The score with its bar numbers as the file has them, or without them if it has none.

    ``space`` is a staff space in millimetres, which the size of the numbers is told by.
    """
    every = [*root.iterfind("part[1]/measure/print/measure-numbering")]
    shown = [each for each in every if (each.text or "").strip() != "none"]
    if not shown:
        return replace(score, bar_numbers=not every)
    numbering = shown[0]
    look = BarNumberLook(
        bold=numbering.get("font-weight") == "bold",
        italic=numbering.get("font-style") == "italic",
        side=_SIDES.get(numbering.get("halign", ""), 1.0),
    )
    size, height = number_in(numbering.get("font-size")), number_in(numbering.get("default-y"))
    if size and size > 0 and space:
        look = replace(look, steps=steps_of(size * POINT_MM / (WORDS * space)))
    if height is not None:
        padding = round(height / 10 - NUMBER_FOOT, 1)
        look = look if abs(padding - look.padding) <= _LEVEL else replace(look, padding=padding)
    return replace(score, bar_number_look=look)
