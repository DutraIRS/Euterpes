"""The live engraver: a score laid out as drawable notation, in pure Python.

:func:`layout_score` turns a :class:`~euterpes.core.model.Score` into a :class:`Layout`: lines of
music with every glyph, line, beam and tie to draw, in staff spaces with y downwards, plus the
maps from time to the playback cursor and from the mouse to the notes. A thin painter in the
interface draws it with the Bravura font. LilyPond stays the reference for print.
"""

from euterpes.core.engraving.layout import (
    CursorPlace,
    Hit,
    Layout,
    Place,
    System,
    TimeStop,
    groundwork_kept,
    layout_score,
    pinned_signs,
)
from euterpes.core.engraving.metrics import Box, codepoint
from euterpes.core.engraving.options import LayoutOptions, Spacing
from euterpes.core.engraving.primitives import (
    Anchor,
    Curve,
    Glyph,
    Line,
    Picture,
    Polygon,
    Primitive,
    Text,
    TextStyle,
)

__all__ = [
    "Anchor",
    "Box",
    "CursorPlace",
    "Curve",
    "Glyph",
    "Hit",
    "Layout",
    "LayoutOptions",
    "Line",
    "Picture",
    "Place",
    "Polygon",
    "Primitive",
    "Spacing",
    "System",
    "Text",
    "TextStyle",
    "TimeStop",
    "codepoint",
    "groundwork_kept",
    "layout_score",
    "pinned_signs",
]
