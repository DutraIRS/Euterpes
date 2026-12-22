"""The symbols a PDF page holds as its own text and paths: no picture is looked at.

A PDF made by a notation program sets each note head, clef and rest as a character of a music
font. Which sign a character is, the PDF's text does not say; its embedded font does. Each
character's box on the page is compared with the boxes of its font's glyphs, and the glyph that
fits gives its name. Its lines, boxes and curves are paths, read as strokes.
"""

from __future__ import annotations

import ctypes
import hashlib
import io
import math
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import pypdfium2.raw as raw
from fontTools.cffLib import CFFFontSet
from fontTools.pens.boundsPen import BoundsPen

from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word

MM = 25.4 / 72.0
FIT = 0.6
"""The largest error, in points, with which a glyph of the font names a character."""

_MUSIC_PREFIXES = (
    "noteheads.",
    "rests.",
    "clefs.",
    "accidentals.",
    "flags.",
    "scripts.",
    "dots.",
    "timesig.",
    "pedal.",
    "fattened.",
    "brace",
)
_DIGITS_AND_LETTERS = frozenset(
    {
        "zero",
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "f",
        "m",
        "p",
        "r",
        "s",
        "z",
        "plus",
        "hyphen",
        "period",
        "comma",
        "space",
    }
)

_Boxes = dict[str, tuple[float, float, float, float]]


_TEXT_FACES = ("ital", "roma", "bold", "obli")
"""Parts of a text face's name. A text font that holds only digits (a subset of one page's
bar numbers) has the glyph names of LilyPond's font of digits; its name tells them apart."""


def _is_music(names: set[str], font_name: str) -> bool:
    if any(name.startswith(_MUSIC_PREFIXES) for name in names):
        return True
    only_digits = bool(names) and names <= _DIGITS_AND_LETTERS
    return only_digits and not any(part in font_name.lower() for part in _TEXT_FACES)


class FontBoxes:
    """The glyph boxes of the fonts met in one PDF, each font read once."""

    def __init__(self) -> None:
        self._by_data: dict[str, tuple[_Boxes, bool]] = {}
        self._by_handle: dict[int, tuple[_Boxes, bool]] = {}

    def of(self, font: Any, name: str = "") -> tuple[_Boxes, bool]:
        """A font's glyphs, each name with its box for a size of 1, and whether it is music."""
        handle = ctypes.cast(font, ctypes.c_void_p).value or 0
        if handle in self._by_handle:
            return self._by_handle[handle]
        blob = _font_data(font)
        key = hashlib.sha1(blob).hexdigest()
        if key not in self._by_data:
            self._by_data[key] = _read_font(blob, name)
        self._by_handle[handle] = self._by_data[key]
        return self._by_data[key]


def _font_data(font: Any) -> bytes:
    need = ctypes.c_size_t(0)
    raw.FPDFFont_GetFontData(font, None, 0, ctypes.byref(need))
    if need.value == 0:
        return b""
    data = (ctypes.c_uint8 * need.value)()
    raw.FPDFFont_GetFontData(font, data, need.value, ctypes.byref(need))
    return bytes(data)


def _read_font(blob: bytes, font_name: str) -> tuple[_Boxes, bool]:
    if not blob:
        return {}, False
    try:
        cff = CFFFontSet()
        cff.decompile(io.BytesIO(blob), None)
        top = cff[0]
        unit = getattr(top, "FontMatrix", [0.001])[0]
        boxes: _Boxes = {}
        for name in top.charset:
            pen = BoundsPen(None)
            top.CharStrings[name].draw(pen)
            if name != ".notdef" and pen.bounds:
                x0, y0, x1, y1 = (value * unit for value in pen.bounds)
                boxes[name] = (x0, y0, x1, y1)
        names = set(top.charset) - {".notdef"}
    except Exception:
        return {}, False
    return boxes, _is_music(names, font_name)


def read_pages(pdf: Path) -> list[Page]:
    """Every page of a PDF as a page of symbols.

    Raises:
        OSError, RuntimeError, ValueError: If the PDF cannot be read.
    """
    document = pdfium.PdfDocument(str(pdf))
    try:
        fonts = FontBoxes()
        return [read_page(document, number, fonts) for number in range(len(document))]
    finally:
        document.close()


def read_page(document: pdfium.PdfDocument, number: int, fonts: FontBoxes | None = None) -> Page:
    """One page of an open PDF as a page of symbols."""
    fonts = fonts or FontBoxes()
    page = document[number]
    width_pt, height_pt = page.get_size()
    textpage = page.get_textpage()
    glyphs: list[Glyph] = []
    letters: list[_Letter | None] = []
    for index in range(raw.FPDFText_CountChars(textpage.raw)):
        char = _character(textpage, index, height_pt)
        if char is None:
            letters.append(None)
            continue
        boxes, is_music = fonts.of(char.font_handle, char.font)
        if is_music:
            glyph = _glyph(char, boxes)
            if glyph is not None:
                glyphs.append(glyph)
            letters.append(None)
        else:
            letters.append(char if not (char.letter.isspace() or ord(char.letter) < 32) else None)
    pictures = 0
    objects = list(page.get_objects(max_depth=1))
    for item in objects:
        if item.type == raw.FPDF_PAGEOBJ_IMAGE:
            pictures += 1
    strokes = _merged(_strokes(objects, height_pt))
    return Page(
        number,
        width_pt * MM,
        height_pt * MM,
        tuple(glyphs),
        tuple(_words(letters)),
        tuple(strokes),
        pictures,
    )


class _Letter:
    """A character of a page as PDFium gives it, in millimetres from the top-left corner."""

    __slots__ = (
        "box",
        "font",
        "font_handle",
        "letter",
        "origin_x",
        "origin_y",
        "pt_box",
        "pt_origin",
        "size",
    )

    def __init__(self) -> None:
        self.box = Box(0, 0, 0, 0)
        self.font = ""
        self.font_handle: Any = None
        self.letter = ""
        self.origin_x = 0.0
        self.origin_y = 0.0
        self.pt_box = (0.0, 0.0, 0.0, 0.0)
        self.pt_origin = (0.0, 0.0)
        self.size = 0.0


def _character(textpage: Any, index: int, height_pt: float) -> _Letter | None:
    if raw.FPDFText_IsGenerated(textpage.raw, index) == 1:
        return None
    text_object = raw.FPDFText_GetTextObject(textpage.raw, index)
    if not text_object:
        return None
    char = _Letter()
    char.font_handle = raw.FPDFTextObj_GetFont(text_object)
    buffer = ctypes.create_string_buffer(256)
    raw.FPDFFont_GetBaseFontName(char.font_handle, buffer, 256)
    char.font = buffer.value.decode(errors="replace").split("+")[-1]
    left, right, bottom, top = (ctypes.c_double() for _ in range(4))
    raw.FPDFText_GetCharBox(
        textpage.raw,
        index,
        ctypes.byref(left),
        ctypes.byref(right),
        ctypes.byref(bottom),
        ctypes.byref(top),
    )
    origin_x, origin_y = ctypes.c_double(), ctypes.c_double()
    raw.FPDFText_GetCharOrigin(textpage.raw, index, ctypes.byref(origin_x), ctypes.byref(origin_y))
    char.size = raw.FPDFText_GetFontSize(textpage.raw, index)
    try:
        char.letter = chr(raw.FPDFText_GetUnicode(textpage.raw, index))
    except (ValueError, OverflowError):
        char.letter = " "
    char.pt_box = (left.value, right.value, bottom.value, top.value)
    char.pt_origin = (origin_x.value, origin_y.value)
    char.box = Box(
        left.value * MM,
        (height_pt - top.value) * MM,
        right.value * MM,
        (height_pt - bottom.value) * MM,
    )
    char.origin_x = origin_x.value * MM
    char.origin_y = (height_pt - origin_y.value) * MM
    return char


def _clearly_best(errors: list[tuple[float, str]]) -> bool:
    """Whether the best fit, a little over the tolerance, is far better than any other.

    A small size of the font (a grace note's) is a few tenths of a point off its design box, but
    no other glyph of the font comes near.
    """
    best = errors[0][0]
    return best <= 3 * FIT and (len(errors) < 2 or errors[1][0] > 10 * best)


def _glyph(char: _Letter, boxes: _Boxes) -> Glyph | None:
    left, right, bottom, top = char.pt_box
    if right - left < 0.01 and top - bottom < 0.01:
        return None
    origin_x, origin_y = char.pt_origin
    size = char.size
    errors: list[tuple[float, str]] = []
    for name, (x0, y0, x1, y1) in boxes.items():
        error = (
            abs((x1 - x0) * size - (right - left))
            + abs((y1 - y0) * size - (top - bottom))
            + abs(origin_x + x0 * size - left)
            + abs(origin_y + y0 * size - bottom)
        )
        errors.append((error, name))
    errors.sort()
    if not errors or (errors[0][0] > FIT and not _clearly_best(errors)):
        return Glyph("", char.box, char.origin_x, char.origin_y, size, char.font, 0.0)
    best_error, best = errors[0]
    near = any(name != best and error - best_error <= 0.05 for error, name in errors[1:])
    return Glyph(
        best, char.box, char.origin_x, char.origin_y, size, char.font, 0.5 if near else 1.0
    )


def _words(letters: list[_Letter | None]) -> list[Word]:
    words: list[Word] = []
    run: list[_Letter] = []
    for char in letters:
        if char is None:
            _close(run, words)
            run = []
            continue
        if run and not _continues(run[-1], char):
            _close(run, words)
            run = []
        run.append(char)
    _close(run, words)
    return words


def _continues(before: _Letter, char: _Letter) -> bool:
    if before.font != char.font or abs(before.size - char.size) > 0.01:
        return False
    if abs(before.origin_y - char.origin_y) > 0.1:
        return False
    size_mm = char.size * MM
    return -1.0 * size_mm <= char.box.left - before.box.right <= 0.3 * size_mm


def _close(run: list[_Letter], words: list[Word]) -> None:
    if not run:
        return
    font = run[0].font
    lower = font.lower()
    box = Box(
        min(char.box.left for char in run),
        min(char.box.top for char in run),
        max(char.box.right for char in run),
        max(char.box.bottom for char in run),
    )
    words.append(
        Word(
            "".join(char.letter for char in run),
            box,
            run[0].size,
            font,
            "bold" in lower,
            "ital" in lower or "obli" in lower,
        )
    )


_CODES = {
    raw.FPDF_SEGMENT_MOVETO: "M",
    raw.FPDF_SEGMENT_LINETO: "L",
    raw.FPDF_SEGMENT_BEZIERTO: "C",
}


def _strokes(objects: list[Any], height_pt: float) -> list[Stroke]:
    found: list[Stroke] = []
    for item in objects:
        if item.type != raw.FPDF_PAGEOBJ_PATH:
            continue
        stroke = _stroke(item, height_pt)
        if stroke is not None:
            found.append(stroke)
    return found


def _stroke(item: Any, height_pt: float) -> Stroke | None:
    matrix = item.get_matrix()
    a, b, c, d, e, f = matrix.a, matrix.b, matrix.c, matrix.d, matrix.e, matrix.f
    points: list[tuple[float, float]] = []
    codes = ""
    for index in range(raw.FPDFPath_CountSegments(item.raw)):
        segment = raw.FPDFPath_GetPathSegment(item.raw, index)
        x, y = ctypes.c_float(), ctypes.c_float()
        raw.FPDFPathSegment_GetPoint(segment, ctypes.byref(x), ctypes.byref(y))
        kind = _CODES.get(raw.FPDFPathSegment_GetType(segment))
        if kind is None:
            return None
        page_x = a * x.value + c * y.value + e
        page_y = b * x.value + d * y.value + f
        points.append((page_x * MM, (height_pt - page_y) * MM))
        codes += kind
    if not codes or codes[0] != "M":
        return None
    fill_mode, stroked = ctypes.c_int(0), ctypes.c_int(0)
    raw.FPDFPath_GetDrawMode(item.raw, ctypes.byref(fill_mode), ctypes.byref(stroked))
    filled = fill_mode.value != 0
    if not filled and not stroked.value:
        return None
    if _white(item, filled, bool(stroked.value)):
        return None
    first = points[0]
    if all(abs(x - first[0]) <= 0.02 and abs(y - first[1]) <= 0.02 for x, y in points):
        return None
    pen = ctypes.c_float(0)
    raw.FPDFPageObj_GetStrokeWidth(item.raw, ctypes.byref(pen))
    width = pen.value * math.sqrt(abs(a * d - b * c)) * MM if stroked.value else 0.0
    dashed = bool(stroked.value) and raw.FPDFPageObj_GetDashCount(item.raw) > 0
    return Stroke(codes, tuple(points), width, filled, dashed)


def _white(item: Any, filled: bool, stroked: bool) -> bool:
    """Whether the path only paints white: LilyPond blanks what lies under some words so."""
    red, green, blue, alpha = (ctypes.c_uint() for _ in range(4))
    if filled:
        raw.FPDFPageObj_GetFillColor(
            item.raw,
            ctypes.byref(red),
            ctypes.byref(green),
            ctypes.byref(blue),
            ctypes.byref(alpha),
        )
        return min(red.value, green.value, blue.value) >= 250
    if stroked:
        raw.FPDFPageObj_GetStrokeColor(
            item.raw,
            ctypes.byref(red),
            ctypes.byref(green),
            ctypes.byref(blue),
            ctypes.byref(alpha),
        )
        return min(red.value, green.value, blue.value) >= 250
    return False


def _merged(strokes: list[Stroke]) -> list[Stroke]:
    """A stem, beam or slur is drawn twice, outlined and filled: make each one stroke."""
    kept: list[Stroke] = []
    by_place: dict[tuple[int, int], list[int]] = {}
    for stroke in strokes:
        corners = stroke.corners
        first = corners[0]
        cell = (round(first[0] * 10), round(first[1] * 10))
        twin = _twin(stroke, kept, by_place, cell)
        if twin is None:
            by_place.setdefault(cell, []).append(len(kept))
            kept.append(stroke)
            continue
        other = kept[twin]
        base = stroke if stroke.filled and not other.filled else other
        kept[twin] = Stroke(
            base.codes,
            base.points,
            max(stroke.width, other.width),
            stroke.filled or other.filled,
            stroke.dashed or other.dashed,
        )
    return kept


def _twin(
    stroke: Stroke,
    kept: list[Stroke],
    by_place: dict[tuple[int, int], list[int]],
    cell: tuple[int, int],
) -> int | None:
    corners = stroke.corners
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for index in by_place.get((cell[0] + dx, cell[1] + dy), ()):
                other = kept[index]
                theirs = other.corners
                if (
                    len(theirs) != len(corners)
                    or other.codes[: len(theirs)] != stroke.codes[: len(corners)]
                ):
                    continue
                if all(
                    abs(x - u) <= 0.02 and abs(y - v) <= 0.02
                    for (x, y), (u, v) in zip(corners, theirs, strict=True)
                ):
                    return index
    return None


class PdfiumSymbols:
    """The signs of a PDF's pages, read with PDFium."""

    def pages(self, path: Path) -> list[Page]:
        """Every page of a PDF as a page of symbols."""
        return read_pages(path)
