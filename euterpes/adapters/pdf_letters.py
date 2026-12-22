"""Which letter each character of a PDF's text fonts is, by the font's own names for its glyphs.

A PDF need not say which letters its fonts hold. Where it does not, PDFium takes the character
codes for those of a common table, and is wrong for a font with a table of its own: a page set by
Ghostscript shows ``sustentação`` and gives ``sustentaÁ„o``. The font inside the PDF names the
glyph of each code (``ccedilla``, ``atilde``, ``fi``). So a letter is believed when its glyph in
the font is as large as what is drawn, and is otherwise the one whose glyph has its code and is.
"""

from __future__ import annotations

import io
import unicodedata
from typing import Any

from fontTools.agl import toUnicode
from fontTools.ttLib import TTFont

Bounds = tuple[float, float, float, float]
"""Left, bottom, right and top of what a glyph draws, for a font size of 1."""

_TABLES = ("mac_roman", "latin-1", "cp1252")
"""The tables PDFium may have taken a code for one of."""
_ALIKE = 0.012
"""How far apart two edges of a glyph as large as the drawn one are at most, for a size of 1."""


class Letters:
    """The glyphs of one text font: the letter and the size of each, and the code it has."""

    __slots__ = ("_bounds", "_by_code")

    def __init__(self, bounds: dict[str, Bounds], by_code: dict[int, str]) -> None:
        self._bounds = bounds
        self._by_code = by_code

    def drawn(self, letter: str, bounds: Bounds) -> str:
        """The letter that is drawn, given the one PDFium says and the edges of its ink."""
        own = self._bounds.get(letter)
        if own is not None and _alike(own, bounds):
            return letter
        for table in _TABLES:
            try:
                code = letter.encode(table)[0]
            except UnicodeEncodeError:
                continue
            other = self._by_code.get(code)
            if other is not None and _alike(self._bounds[other], bounds):
                return other
        return letter


def _alike(one: Bounds, other: Bounds) -> bool:
    return all(abs(a - b) <= _ALIKE for a, b in zip(one, other, strict=True))


def of_names(bounds: dict[str, Bounds], codes: dict[int, str]) -> Letters:
    """The letters of a font from the bounds of its glyphs and the code of each, both by name."""
    letters = {name: text for name in bounds if (text := _letter_of(name))}
    return Letters(
        {letters[name]: each for name, each in bounds.items() if name in letters},
        {code: letters[name] for code, name in codes.items() if name in letters},
    )


def of_truetype(blob: bytes) -> Letters:
    """The letters of a TrueType font; none where it cannot be read or names no glyphs."""
    try:
        with TTFont(io.BytesIO(blob), lazy=True) as font:
            return of_names(_bounds_of(font), _codes_of(font))
    except Exception:  # fontTools raises all sorts on a broken font; its page is read without it
        return Letters({}, {})


def _bounds_of(font: Any) -> dict[str, Bounds]:
    table, unit = font["glyf"], font["head"].unitsPerEm
    found: dict[str, Bounds] = {}
    for name in font.getGlyphOrder():
        glyph = table[name]
        if glyph.numberOfContours:
            edges = glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax
            left, bottom, right, top = (edge / unit for edge in edges)
            found[name] = (left, bottom, right, top)
    return found


def _codes_of(font: Any) -> dict[int, str]:
    """The glyph of each code of one byte; a font of signs keeps them from 0xF000 up."""
    found: dict[int, str] = {}
    for table in font["cmap"].tables:
        symbols = table.platformID == 3 and table.platEncID == 0
        if symbols or table.platformID == 1:
            for code, name in table.cmap.items():
                if code < 0x100 or 0xF000 <= code < 0xF100:
                    found.setdefault(code & 0xFF, name)
    return found


def _letter_of(name: str) -> str:
    """The letter, or letters set as one, that a glyph's name stands for; empty for none."""
    text = toUnicode(name)
    joined = "\ufb00" <= text <= "\ufb06"  # ff, fi, fl, ffi, ffl, long st and st
    return unicodedata.normalize("NFKC", text) if joined else text
