"""The symbols a PDF page holds as its own text and paths: no picture is looked at.

A PDF made by a notation program sets each note head, clef and rest as a character of a music
font. Which sign a character is, the PDF's text does not say; its embedded font does. Each
character's code is looked up in the font's own encoding; a code the encoding does not list is
one of the glyphs it leaves out. The character's box on the page, compared with the boxes of the
candidates, confirms the name and settles the rest. The fonts of other programs are read by
:mod:`euterpes.core.reading.other_fonts`. Lines, boxes and curves are paths, read as
strokes. A page set sideways (/Rotate) is read as it is shown.
"""

from __future__ import annotations

import copy
import ctypes
import hashlib
import io
import math
import re
import statistics
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import replace
from itertools import groupby, pairwise
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import pypdfium2.raw as raw
from fontTools.cffLib import CFFFontSet
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen, ControlBoundsPen

from euterpes.adapters.pdf_letters import Letters, of_names, of_truetype
from euterpes.adapters.pdf_open import each_page
from euterpes.core.reading.dashes import with_dashed_lines
from euterpes.core.reading.level_lines import with_whole_lines
from euterpes.core.reading.nameless import Shape, lacks_names, names_by_shape
from euterpes.core.reading.old_names import todays_names
from euterpes.core.reading.other_fonts import joined_figures, settled, signs_of
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word
from euterpes.core.reading.rounded import with_sharp_corners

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
)
_BRACE = re.compile(r"brace\d")
"""A brace of LilyPond's font of them, by its number: a text font has a ``braceleft``."""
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


_HAIR = 0.1
"""How far a second printing is set from the first at most, in heights of what is printed."""
_TEXT_FACES = ("ital", "roma", "bold", "obli", "bdita")
"""Parts of a text face's name. A text font that holds only digits (a subset of one page's
bar numbers) has the glyph names of LilyPond's font of digits; its name tells them apart."""


def _is_music(names: set[str], font_name: str, boxes: _Boxes) -> bool:
    if any(name.startswith(_MUSIC_PREFIXES) or _BRACE.match(name) for name in names):
        return True
    only_digits = bool(names) and names <= _DIGITS_AND_LETTERS
    if not only_digits or any(part in font_name.lower() for part in _TEXT_FACES):
        return False
    return not 0.6 <= _digits_height(boxes) <= 0.8  # as those of every text face are


def _digits_height(boxes: _Boxes) -> float:
    """How tall the digits of a font are, in its size; 0 for a font without any."""
    return max((boxes[name][3] - boxes[name][1] for name in _DIGITS if name in boxes), default=0.0)


_DIGITS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")


class Encoding:
    """The font program's own encoding: which glyph each character code names.

    A subset font of a notation program lists the glyphs it holds and the code of each. A code
    that the list does not name is drawn with one of the glyphs that no code names: LilyPond 2.10
    leaves its note heads out of the list, so a head is one of the glyphs left over.

    ``ink`` are the boxes of what the glyphs draw. PDFium gives a character the box of its
    outline's control points, which is wider where a curve has no point at its utmost. ``scale``
    is what the font's size is to be taken times: up to version 2.3 the numbers of the time
    signatures were a font of their own, as tall as its size, and not half of it as since.
    """

    __slots__ = ("ink", "left_out", "names", "scale")

    def __init__(
        self, names: dict[int, str], left_out: frozenset[str], ink: _Boxes | None = None
    ) -> None:
        self.names = names
        self.left_out = left_out
        self.ink = ink or {}
        self.scale = 2.0 if _digits_height(self.ink) > 0.9 else 1.0


_Read = tuple[_Boxes, bool, Encoding, Letters]


class FontBoxes:
    """The glyph boxes of the fonts met in one PDF, each font read once."""

    def __init__(self) -> None:
        self._by_data: dict[str, _Read] = {}
        self._by_handle: dict[int, _Read] = {}

    def _read(self, font: Any, name: str) -> _Read:
        handle = ctypes.cast(font, ctypes.c_void_p).value or 0
        if handle in self._by_handle:
            return self._by_handle[handle]
        blob = _font_data(font)
        key = hashlib.sha1(blob).hexdigest()
        if key not in self._by_data:
            self._by_data[key] = _read_font(blob, name)
        self._by_handle[handle] = self._by_data[key]
        return self._by_data[key]

    def of(self, font: Any, name: str = "") -> tuple[_Boxes, bool]:
        """A font's glyphs, each name with its box for a size of 1, and whether it is music."""
        boxes, music, *_ = self._read(font, name)
        return boxes, music

    def encoding(self, font: Any, name: str = "") -> Encoding:
        """The font program's own encoding."""
        return self._read(font, name)[2]

    def letters(self, font: Any, name: str = "") -> Letters:
        """The letters of a text font."""
        return self._read(font, name)[3]


def _font_data(font: Any) -> bytes:
    need = ctypes.c_size_t(0)
    raw.FPDFFont_GetFontData(font, None, 0, ctypes.byref(need))
    if need.value == 0:
        return b""
    data = (ctypes.c_uint8 * need.value)()
    raw.FPDFFont_GetFontData(font, data, need.value, ctypes.byref(need))
    return bytes(data)


def _own_encoding(
    top: Any, names: set[str], old: Mapping[str, str] | None = None, ink: _Boxes | None = None
) -> Encoding:
    """The codes of a font's glyphs; ``old`` gives those with an old name the one of today."""
    old = old or {}
    table = getattr(top, "Encoding", None)
    coded: dict[int, str] = {}
    if isinstance(table, list):
        coded = {code: name for code, name in enumerate(table) if name in names}
    left_out = names - set(coded.values())
    return Encoding(
        {code: old.get(name, name) for code, name in coded.items()},
        frozenset(old.get(name, name) for name in left_out),
        ink,
    )


def _shapes(top: Any, unit: float) -> dict[str, Shape]:
    """Each glyph's box and the area of its ink, for a size of 1."""
    found: dict[str, Shape] = {}
    for name in top.charset:
        bounds, area = BoundsPen(None), AreaPen(None)
        top.CharStrings[name].draw(bounds)
        top.CharStrings[name].draw(area)
        if bounds.bounds:
            left, bottom, right, top_edge = (value * unit for value in bounds.bounds)
            found[name] = (left, bottom, right, top_edge, abs(area.value) * unit * unit)
    return found


def _read_font(blob: bytes, font_name: str) -> _Read:
    none = Encoding({}, frozenset())
    if not blob:
        return {}, False, none, Letters({}, {})
    try:
        cff = CFFFontSet()
        cff.decompile(io.BytesIO(blob), None)
        top = cff[0]
        unit = getattr(top, "FontMatrix", [0.001])[0]
        boxes: _Boxes = {}
        old = todays_names([name for name in top.charset if name != ".notdef"])
        if lacks_names(font_name, top.charset):
            old = names_by_shape(font_name, _shapes(top, unit))
        ink: _Boxes = {}
        for name in top.charset:
            if name == ".notdef":
                continue
            for pen, kept in ((ControlBoundsPen(None), boxes), (BoundsPen(None), ink)):
                top.CharStrings[name].draw(pen)
                if pen.bounds:
                    x0, y0, x1, y1 = (value * unit for value in pen.bounds)
                    kept[old.get(name, name)] = (x0, y0, x1, y1)
        encoding = _own_encoding(top, set(top.charset) - {".notdef"}, old, ink)
        names = {old.get(name, name) for name in top.charset if name != ".notdef"}
    except Exception:
        return {}, False, none, of_truetype(blob)
    if _is_music(names, font_name, boxes):
        return boxes, True, encoding, Letters({}, {})
    return boxes, False, encoding, of_names(boxes, encoding.names)


def read_pages(pdf: Path) -> list[Page]:
    """Every page of a PDF as a page of symbols.

    Raises:
        OSError, RuntimeError, ValueError: If the PDF cannot be read.
    """
    fonts = FontBoxes()
    return list(each_page(pdf, lambda document, number: read_page(document, number, fonts)))


def read_page(document: pdfium.PdfDocument, number: int, fonts: FontBoxes | None = None) -> Page:
    """One page of an open PDF as a page of symbols."""
    fonts = fonts or FontBoxes()
    page = document[number]
    width_pt, height_pt = page.get_size()
    crop, sheet = page.get_cropbox(), page.get_mediabox()
    corner = max(crop[0], sheet[0]), max(crop[1], sheet[1])
    objects = list(page.get_objects())
    frames = {_address(each.raw): _frame(each) for each in objects if each.container}
    rotation = _way_round(page.get_rotation(), objects, frames)
    if (rotation - page.get_rotation()) % 180:
        width_pt, height_pt = height_pt, width_pt
    view = _View(rotation, width_pt, height_pt, corner)
    textpage = page.get_textpage()
    glyphs: list[Glyph] = []
    others: list[Glyph | Word | Stroke] = []  # the signs of other programs' fonts
    letters: list[_Letter | None] = []
    count = raw.FPDFText_CountChars(textpage.raw)
    chars = [_character(textpage, index, view, frames) for index in range(count)]
    chars = _with_dropped(chars, objects, view, frames)
    numbered = _numbered(chars)
    for char in chars:
        if char is None or (numbered and not char.font and char.letter != "\0"):
            letters.append(None)
            continue
        boxes, is_music = fonts.of(char.font_handle, char.font)
        if is_music:
            glyph = _glyph(char, boxes, fonts.encoding(char.font_handle, char.font))
            if glyph is not None:
                glyphs.append(glyph)
            letters.append(None)
        elif (known := _signs_of(char)) is not None:
            others += known
            letters.append(None)
        else:
            if char.letter == "\x02":  # what PDFium calls a hyphen at the end of a line
                char.letter = "-"
            char.letter = _spelled(char, fonts.letters(char.font_handle, char.font))
            blank = char.letter.isspace() or "\0" < char.letter < " "
            letters.append(None if blank else char)
    pictures = sum(1 for each in objects if each.type == raw.FPDF_PAGEOBJ_IMAGE)
    signs = (*glyphs, *settled(sign for sign in others if isinstance(sign, Glyph)))
    figures = joined_figures(sign for sign in others if isinstance(sign, Word))
    strokes = with_whole_lines(_merged(_strokes(objects, view)))
    strokes += [sign for sign in others if isinstance(sign, Stroke)]
    return Page(
        number,
        width_pt * MM,
        height_pt * MM,
        signs,
        (*_words(_seen(letters, [*signs, *strokes])), *figures),
        tuple(with_dashed_lines(strokes, signs)),
        pictures,
    )


def _way_round(
    rotation: int, objects: Sequence[Any], frames: Mapping[int, pdfium.PdfMatrix | None]
) -> int:
    """How far a page has to be turned for its words and signs to stand upright, in degrees.

    That is what /Rotate says, but for a page set across a sheet that is shown as it is: the
    reader is to turn the paper (LilyPond's ``landscape``).
    """
    turns: Counter[int] = Counter()
    for each in objects:
        if each.type == raw.FPDF_PAGEOBJ_TEXT:
            cos, sin, _scale = _turn(each.raw, frames.get(_address(each.raw)))
            turns[round(math.degrees(math.atan2(sin, cos))) % 360] += 1
    way = turns.most_common(1)[0][0] if turns else rotation
    return way if way % 90 == 0 else rotation


class _View:
    """How a page is shown: its points are given on the unrotated sheet, /Rotate turns it.

    ``width`` and ``height`` are the shown sheet's, as PDFium reports them, and ``corner`` is
    where its lower left corner lies on the sheet as drawn: not at 0, 0 when the sheet was
    cropped. A point of the sheet as it was drawn is mapped to the shown sheet, measured in
    points from its top-left corner.
    """

    def __init__(
        self, rotation: int, width: float, height: float, corner: tuple[float, float] = (0.0, 0.0)
    ) -> None:
        self.rotation = rotation % 360
        self.corner = corner
        sideways = self.rotation in (90, 270)
        self.drawn_width = height if sideways else width
        self.drawn_height = width if sideways else height

    def point(self, x: float, y: float) -> tuple[float, float]:
        """The shown position, from the top-left, of a point of the unrotated sheet."""
        x, y = x - self.corner[0], y - self.corner[1]
        if self.rotation == 90:
            return y, x
        if self.rotation == 180:
            return self.drawn_width - x, y
        if self.rotation == 270:
            return self.drawn_height - y, self.drawn_width - x
        return x, self.drawn_height - y


class _Letter:
    """A character of a page as PDFium gives it, in millimetres from the top-left corner."""

    __slots__ = (
        "box",
        "end_x",
        "font",
        "font_handle",
        "letter",
        "origin_x",
        "origin_y",
        "owner",
        "pt_box",
        "pt_origin",
        "size",
        "white",
    )

    def __init__(self) -> None:
        self.box = Box(0, 0, 0, 0)
        self.end_x: float | None = None
        """Where a letter that goes on from it would be set, by its font's own widths."""
        self.font = ""
        self.font_handle: Any = None
        self.letter = ""
        self.origin_x = 0.0
        self.origin_y = 0.0
        self.owner: int | None = None
        """The object that sets it, by its address."""
        self.pt_box = (0.0, 0.0, 0.0, 0.0)
        self.pt_origin = (0.0, 0.0)
        self.size = 0.0
        self.white = False


def _address(item: Any) -> int | None:
    """Where PDFium keeps an object, which tells it from the others of its page."""
    return ctypes.cast(item, ctypes.c_void_p).value


def _frame(item: Any) -> pdfium.PdfMatrix:
    """Where what holds an object places it: a drawing set into a page is a page of its own."""
    found = pdfium.PdfMatrix()
    holder = item.container
    while holder is not None:
        found = found.multiply(holder.get_matrix())
        holder = holder.container
    return found


def _character(
    textpage: Any, index: int, view: _View, frames: Mapping[int | None, pdfium.PdfMatrix]
) -> _Letter | None:
    if raw.FPDFText_IsGenerated(textpage.raw, index) == 1:
        return None
    text_object = raw.FPDFText_GetTextObject(textpage.raw, index)
    if not text_object:
        return None
    char = _Letter()
    char.owner = _address(text_object)
    char.white = _white(text_object, filled=True)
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
    cos, sin, scale = _turn(text_object, frames.get(_address(text_object)))
    char.size = raw.FPDFText_GetFontSize(textpage.raw, index) * scale
    try:
        char.letter = chr(raw.FPDFText_GetUnicode(textpage.raw, index))
    except (ValueError, OverflowError):
        char.letter = " "
    corner_a = view.point(left.value, top.value)
    corner_b = view.point(right.value, bottom.value)
    shown_left, shown_right = sorted((corner_a[0], corner_b[0]))
    shown_top, shown_bottom = sorted((corner_a[1], corner_b[1]))
    shown = view.point(origin_x.value, origin_y.value)
    char.box = Box(shown_left * MM, shown_top * MM, shown_right * MM, shown_bottom * MM)
    char.origin_x = shown[0] * MM
    char.origin_y = shown[1] * MM
    wide = raw.FS_RECTF()
    if raw.FPDFText_GetLooseCharBox(textpage.raw, index, ctypes.byref(wide)):
        ends = (view.point(wide.left, wide.top)[0], view.point(wide.right, wide.bottom)[0])
        char.end_x = max(ends) * MM
    char.pt_origin = (origin_x.value, origin_y.value)
    char.pt_box = _upright(
        (left.value, right.value, bottom.value, top.value),
        char.pt_origin,
        (cos, sin),
    )
    return char


def _with_dropped(
    chars: list[_Letter | None],
    objects: list[Any],
    view: _View,
    frames: Mapping[int | None, pdfium.PdfMatrix],
) -> list[_Letter | None]:
    """The characters of a page, those put back that PDFium takes for a second printing.

    A program that prints bold by setting a text twice, a hair apart, would have it read twice, so
    PDFium leaves out a text set close to the same one among the last five. The heads of a third
    are as close. Such a text's characters are those of the one it repeats, moved.
    """
    held: dict[int | None, list[_Letter]] = {}
    for char in chars:
        if char is not None:
            held.setdefault(char.owner, []).append(char)
    texts = [each for each in objects if each.type == raw.FPDF_PAGEOBJ_TEXT]
    if all(_address(each.raw) in held for each in texts):
        return chars
    first = {owner: owner for owner in held}
    added: dict[int | None, list[_Letter]] = {}
    before: list[tuple[int | None, tuple[float, float, float, float]]] = []
    for each in texts:
        owner = _address(each.raw)
        box = frames.get(owner, pdfium.PdfMatrix()).on_rect(*each.get_bounds())
        if owner not in held and (found := _repeated(box, before)) is not None:
            alike, (right, up) = found
            held[owner] = [_moved(char, right, up, view) for char in held[alike]]
            first[owner] = first[alike]
            if max(abs(right), abs(up)) > _HAIR * (box[3] - box[1]):
                added.setdefault(first[alike], []).extend(held[owner])
        if owner in held:
            before = [*before[-4:], (owner, box)]
    whole: list[_Letter | None] = []
    for owner, run in groupby(chars, lambda char: None if char is None else char.owner):
        whole += [*run, *added.pop(owner, ())]
    return whole


def _repeated(
    box: tuple[float, float, float, float],
    before: list[tuple[int | None, tuple[float, float, float, float]]],
) -> tuple[int | None, tuple[float, float]] | None:
    """The nearest of the texts just set that is as large as one, and how far that one is moved."""
    left, bottom, right, top = box
    alike = [
        (owner, (left - other[0], bottom - other[1]))
        for owner, other in before
        if abs((other[2] - other[0]) - (right - left)) <= 0.05
        and abs((other[3] - other[1]) - (top - bottom)) <= 0.05
    ]
    return min(alike, key=lambda each: math.hypot(*each[1]), default=None)


def _moved(char: _Letter, right: float, up: float, view: _View) -> _Letter:
    """A character set again some points to the right of where it is, and up."""
    made = copy.copy(char)
    x, y = char.pt_origin
    made.pt_origin = (x + right, y + up)
    left, end, bottom, top = char.pt_box
    made.pt_box = (left + right, end + right, bottom + up, top + up)
    (old_x, old_y), (new_x, new_y) = view.point(x, y), view.point(*made.pt_origin)
    across, down = (new_x - old_x) * MM, (new_y - old_y) * MM
    box = char.box
    made.box = Box(box.left + across, box.top + down, box.right + across, box.bottom + down)
    made.origin_x, made.origin_y = char.origin_x + across, char.origin_y + down
    made.end_x = None if char.end_x is None else char.end_x + across
    return made


def _signs_of(char: _Letter) -> list[Glyph | Word | Stroke] | None:
    """What a character of another program's music font shows; None for a letter of a text."""
    return signs_of(char.letter, char.font, char.box, (char.origin_x, char.origin_y), char.size)


def _spelled(char: _Letter, letters: Letters) -> str:
    """The letter a character shows, by the glyph its font draws for it."""
    if char.size <= 0:
        return char.letter
    (left, right, bottom, top), (x, y) = char.pt_box, char.pt_origin
    edges = left - x, bottom - y, right - x, top - y
    a, b, c, d = (edge / char.size for edge in edges)
    return letters.drawn(char.letter, (a, b, c, d))


def _turn(text_object: Any, frame: pdfium.PdfMatrix | None) -> tuple[float, float, float]:
    """The cosine and sine of the angle a text is drawn at on the unrotated sheet, and its scale."""
    own = raw.FS_MATRIX()
    if not raw.FPDFPageObj_GetMatrix(text_object, ctypes.byref(own)):
        return 1.0, 0.0, 1.0
    matrix = pdfium.PdfMatrix.from_raw(own)
    if frame is not None:
        matrix = matrix.multiply(frame)
    along = math.hypot(matrix.a, matrix.b)
    return (matrix.a / along, matrix.b / along, along) if along > 1e-9 else (1.0, 0.0, 1.0)


def _upright(
    box: tuple[float, float, float, float], origin: tuple[float, float], turn: tuple[float, float]
) -> tuple[float, float, float, float]:
    """A character's box (left, right, bottom, top) turned back about its origin to upright.

    A glyph is matched to its font's design box, which stands upright; a PDF that sets its text
    sideways (a page printed across the sheet) gives boxes that are turned.
    """
    cos, sin = turn
    if abs(sin) < 1e-6 and cos > 0:
        return box
    left, right, bottom, top = box
    xs: list[float] = []
    ys: list[float] = []
    for x in (left, right):
        for y in (bottom, top):
            dx, dy = x - origin[0], y - origin[1]
            xs.append(origin[0] + dx * cos + dy * sin)
            ys.append(origin[1] + dy * cos - dx * sin)
    return min(xs), max(xs), min(ys), max(ys)


def _clearly_best(errors: list[tuple[float, str]]) -> bool:
    """Whether the best fit, a little over the tolerance, is far better than any other.

    A small size of the font (a grace note's) is a few tenths of a point off its design box, but
    no other glyph of the font comes near.
    """
    best = errors[0][0]
    return best <= 3 * FIT and (len(errors) < 2 or errors[1][0] > 10 * best)


def _errors(char: _Letter, boxes: _Boxes) -> list[tuple[float, str]]:
    left, right, bottom, top = char.pt_box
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
    return errors


def _by_code(
    char: _Letter, errors: list[tuple[float, str]], encoding: Encoding
) -> list[tuple[float, str]]:
    """The fits among the glyphs the character's code allows, when its box agrees.

    A code the font's encoding names is that glyph. A code it does not name is one of the glyphs
    it leaves out. Either way the box must fit within three times FIT, or the code is not read as
    a code (a character set by a text map has none): the list is then empty.
    """
    code = ord(char.letter) if len(char.letter) == 1 else -1
    name = encoding.names.get(code)
    allowed = {name} if name else set(encoding.left_out)
    fits = [(error, glyph) for error, glyph in errors if glyph in allowed]
    return fits if fits and fits[0][0] <= 3 * FIT else []


def _glyph(char: _Letter, boxes: _Boxes, encoding: Encoding | None = None) -> Glyph | None:
    left, right, bottom, top = char.pt_box
    if right - left < 0.01 and top - bottom < 0.01:
        return None
    errors = _errors(char, boxes)
    coded = _by_code(char, errors, encoding) if encoding is not None else []
    errors = coded or errors
    if not errors or (not coded and errors[0][0] > FIT and not _clearly_best(errors)):
        return Glyph("", char.box, char.origin_x, char.origin_y, char.size, char.font, 0.0)
    best_error, best = errors[0]
    near = any(name != best and error - best_error <= 0.05 for error, name in errors[1:])
    ink = encoding.ink.get(best) if encoding is not None else None
    box = _trimmed(char, boxes[best], ink) if ink else char.box
    size = char.size * (encoding.scale if encoding is not None else 1.0)
    return Glyph(best, box, char.origin_x, char.origin_y, size, char.font, 0.5 if near else 1.0)


def _trimmed(
    char: _Letter,
    outline: tuple[float, float, float, float],
    ink: tuple[float, float, float, float],
) -> Box:
    """The box of what a character draws, from that of its outline's control points."""
    left, right, bottom, top = char.pt_box
    box, size = char.box, char.size * MM
    turned = abs(box.width - (right - left) * MM) + abs(box.height - (top - bottom) * MM) > 0.02
    if turned or max(abs(a - b) for a, b in zip(outline, ink, strict=True)) * size < 0.02:
        return box
    return Box(
        box.left + (ink[0] - outline[0]) * size,
        box.top + (outline[3] - ink[3]) * size,
        box.right - (outline[2] - ink[2]) * size,
        box.bottom - (ink[1] - outline[1]) * size,
    )


_BORROWED = 0.2
"""How far from its neighbour a letter of another font stands in one word at most, in its size."""


def _numbered(chars: list[_Letter | None]) -> bool:
    """Whether a page's font of pictures numbers them in the order they were met.

    Such a font has no name, and its codes begin at nought: they tell no letters. A nought alone
    may be an apostrophe borrowed by a word (see :func:`_named`).
    """
    return any(char and not char.font and "\0" < char.letter < "\x09" for char in chars)


def _seen(
    letters: Sequence[_Letter | None], under: Sequence[Glyph | Stroke]
) -> list[_Letter | None]:
    """The letters without the white ones, which show only over something drawn.

    They are there to take room: the bars that Mutopia sets at the edges of a footer.
    """
    return [
        letter
        if letter is None
        or not letter.white
        or any(each.box.holds(letter.box.middle_x, letter.box.middle_y) for each in under)
        else None
        for letter in letters
    ]


def _words(letters: list[_Letter | None]) -> list[Word]:
    words: list[Word] = []
    run: list[_Letter] = []
    for letter in letters:
        char = letter and _named(letter, run[-1] if run else None)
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


def _named(char: _Letter, before: _Letter | None) -> _Letter | None:
    """A character the file gives no letter for: an apostrophe by its shape, or None.

    It is narrow and stands high over the line. Its font may be one of pictures, with no size:
    it is measured by the letter before it.
    """
    if char.letter != "\0":
        return char
    if before is None:
        return None
    left, right, bottom, top = char.pt_box
    size, over = before.size, bottom - char.pt_origin[1]
    if right - left > 0.2 * size or not over >= 0.35 * size >= top - bottom:
        return None
    char.letter, char.size = "'", size
    return char


def _continues(before: _Letter, char: _Letter) -> bool:
    """Whether a letter goes on with the word of the one before it.

    A letter the word's font lacks (an apostrophe, the tie under two vowels sung as one) is
    borrowed from another font, and stands right at its neighbours. In a font whose letters are
    all as wide the stop after a word stands far from it.
    """
    if abs(before.size - char.size) > 0.01 or abs(before.origin_y - char.origin_y) > 0.1:
        return False
    size_mm = char.size * MM
    apart = char.box.left - before.box.right
    most = 0.3 if before.font == char.font else _BORROWED
    return apart >= -1.0 * size_mm and (apart <= most * size_mm or _touches(before, char))


_BOLD = re.compile(r"bold|[-,](?:bd|black|heavy|demi)|-\d-[6-9]00$")
_SLANTED = re.compile(r"ital|obli|[-,](?:bdita|it$)|-[12]-\d+$")
"""What tells a bold face and a slanted one in a font's name, in small letters: ``C059-BdIta`` and
``Edwin-BdIta`` are both. Qt, which draws the PDFs of several programs, writes the family, 0, 1 or 2
for upright, italic or oblique, and the weight: ``Georgia-1-700``."""


def _face(font: str) -> tuple[bool, bool]:
    """Whether a font is bold, and whether it is slanted, by its name."""
    lower = font.lower()
    return _BOLD.search(lower) is not None, _SLANTED.search(lower) is not None


_TIGHT = 0.12
"""How far apart, in times their size, most letters of a word stand that is not spaced out."""
_PARTED = 0.17
"""How far apart, in times their size, a word and the next stand at the least."""
_BLANK = 0.05
"""How much of it, at the least, is no white that belongs to the letters of the font itself."""


def _parted(run: list[_Letter]) -> list[list[_Letter]]:
    """The words of a run of letters: one, or several set so near that no blank is among them.

    The syllables of a song stand as near as their notes ask. A figure or a stop may stand far
    from the letter before it, a letter may not, unless all of the word is spaced out or the
    font sets its letters as wide apart as this.
    """
    gaps = [(char.box.left - before.box.right) / (char.size * MM) for before, char in pairwise(run)]
    if not gaps or statistics.median_low(gaps) > _TIGHT:
        return [run]
    words = [run[:1]]
    for gap, before, char in zip(gaps, run, run[1:], strict=False):
        if gap > _PARTED and char.letter.isalpha() and not _touches(before, char):
            words.append([])
        words[-1].append(char)
    return words


def _touches(before: _Letter, char: _Letter) -> bool:
    """Whether a letter is set right where the one before it ends, by the widths of the font."""
    return before.end_x is not None and char.origin_x - before.end_x <= _BLANK * char.size * MM


def _close(letters: list[_Letter], words: list[Word]) -> None:
    for run in _parted(letters) if letters else ():
        words.append(_word(run))


def _word(run: list[_Letter]) -> Word:
    font = Counter(char.font for char in run).most_common(1)[0][0]
    box = Box(
        min(char.box.left for char in run),
        min(char.box.top for char in run),
        max(char.box.right for char in run),
        max(char.box.bottom for char in run),
    )
    return Word("".join(char.letter for char in run), box, run[0].size, font, *_face(font))


_CODES = {
    raw.FPDF_SEGMENT_MOVETO: "M",
    raw.FPDF_SEGMENT_LINETO: "L",
    raw.FPDF_SEGMENT_BEZIERTO: "C",
}


def _strokes(objects: list[Any], view: _View) -> list[Stroke]:
    """The paths that are seen: what is painted white on a disc makes a ring of it."""
    found: list[Stroke] = []
    for item in objects:
        if item.type != raw.FPDF_PAGEOBJ_PATH:
            continue
        stroke = _stroke(item, view)
        if stroke is None:
            continue
        if not _white(item.raw, stroke.filled):
            found.append(stroke)
        elif found and _is_a_disc_in(stroke, found[-1]):
            pen = (found[-1].box.width - stroke.box.width) / 2
            found[-1] = replace(found[-1], filled=False, width=pen)
    return found


def _is_a_disc_in(inner: Stroke, outer: Stroke) -> bool:
    """Whether a round patch lies within another, about as large."""
    if not (inner.filled and outer.filled and inner.shape == outer.shape == "curve"):
        return False
    a, b = inner.box, outer.box
    within = b.left < a.left and a.right < b.right and b.top < a.top and a.bottom < b.bottom
    return within and a.width > 0.6 * b.width


def _stroke(item: Any, view: _View) -> Stroke | None:
    matrix = item.get_matrix().multiply(_frame(item))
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
        shown = view.point(page_x, page_y)
        points.append((shown[0] * MM, shown[1] * MM))
        codes += kind
    if not codes or codes[0] != "M":
        return None
    fill_mode, stroked = ctypes.c_int(0), ctypes.c_int(0)
    raw.FPDFPath_GetDrawMode(item.raw, ctypes.byref(fill_mode), ctypes.byref(stroked))
    filled = fill_mode.value != 0
    if not filled and not stroked.value:
        return None
    first = points[0]
    if all(abs(x - first[0]) <= 0.02 and abs(y - first[1]) <= 0.02 for x, y in points):
        return None
    pen = ctypes.c_float(0)
    raw.FPDFPageObj_GetStrokeWidth(item.raw, ctypes.byref(pen))
    width = pen.value * math.sqrt(abs(a * d - b * c)) * MM if stroked.value else 0.0
    dashed = bool(stroked.value) and raw.FPDFPageObj_GetDashCount(item.raw) > 0
    return with_sharp_corners(Stroke(codes, tuple(points), width, filled, dashed))


def _white(item: Any, filled: bool) -> bool:
    """Whether an object only paints white: LilyPond blanks what lies under some words so."""
    red, green, blue, alpha = (ctypes.c_uint() for _ in range(4))
    colour = raw.FPDFPageObj_GetFillColor if filled else raw.FPDFPageObj_GetStrokeColor
    colour(item, *(ctypes.byref(part) for part in (red, green, blue, alpha)))
    return min(red.value, green.value, blue.value) >= 250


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
