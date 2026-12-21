r"""The sheet and staff size a file asks for: ``\paper`` sizes and ``set-global-staff-size``.

LilyPond prints on A4 at a 20-point staff unless told otherwise; a file written to match an
old edition names its own sheet (``paper-width = 258\mm``, ``#(set-paper-size "a5")``) and
staff (``#(set-global-staff-size 18)``), and its pages fall as the edition's only on that sheet.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

_UNIT_MM = {"mm": 1.0, "cm": 10.0, "in": 25.4, "pt": 25.4 / 72.27}
"""Millimetres in each unit LilyPond measures paper in (its point is a printer's point)."""

_NUMBER = r"(\d+(?:\.\d+)?)"
_SIGNED = r"(-?\d+(?:\.\d+)?)"
_LENGTH = rf"(?:#?\(\*\s*{_SIGNED}\s*(mm|cm|in|pt)\s*\)|{_SIGNED}\s*\\(mm|cm|in|pt))"
r"""A length as written: ``258\mm`` or ``#(* 258 mm)``; an indent may be negative."""

_SIDE = re.compile(rf"paper-(width|height)\s*=\s*{_LENGTH}")
_NAMED = re.compile(r"set-(?:default-)?paper-size\s+\"([\w.]+)\"(\s+'landscape)?")
_GIVEN = re.compile(rf"set-(?:default-)?paper-size\s+'?\(cons\s+{_LENGTH}\s+{_LENGTH}\s*\)")
_STAFF = re.compile(rf"(?:set-global-staff-size|layout-set-staff-size)\s+{_NUMBER}")

PAPER_SIZES_MM = {
    "a3": (297.0, 420.0),
    "a4": (210.0, 297.0),
    "a5": (148.0, 210.0),
    "a6": (105.0, 148.0),
    "b4": (250.0, 353.0),
    "b5": (176.0, 250.0),
    "letter": (215.9, 279.4),
    "legal": (215.9, 355.6),
    "11x17": (279.4, 431.8),
    "tabloid": (279.4, 431.8),
}
"""The sheets of LilyPond's ``set-paper-size`` by name, in millimetres, portrait."""


_LENGTH_OR_NONE = rf"(?:{_LENGTH}|0(?![\d.]|\\(?:mm|cm|in|pt)))"
"""A length, or a bare ``0``, which needs no unit: ``indent = 0``."""


def _mm(groups: tuple[str | None, ...]) -> float:
    """A length in millimetres from the four groups of :data:`_LENGTH`; 0 for a bare ``0``."""
    number, unit = (groups[0], groups[1]) if groups[0] is not None else (groups[2], groups[3])
    if number is None or unit is None:
        return 0.0
    return float(number) * _UNIT_MM[unit]


def paper_size(text: str) -> tuple[float, float] | None:
    r"""The sheet ``text`` (a ``\paper`` block) asks for, width and height in mm, or None."""
    size: tuple[float, float] | None = None
    for match in _NAMED.finditer(text):
        name = match[1].lower()
        landscape = name.endswith("landscape") or match[2] is not None
        found = PAPER_SIZES_MM.get(name.removesuffix("landscape"))
        if found is not None:
            size = (found[1], found[0]) if landscape else found
    for match in _GIVEN.finditer(text):
        size = (_mm(match.groups()[:4]), _mm(match.groups()[4:]))
    sides = {match[1]: _mm(match.groups()[1:]) for match in _SIDE.finditer(text)}
    if sides:
        width, height = size or PAPER_SIZES_MM["a4"]
        size = (sides.get("width", width), sides.get("height", height))
    return size


_FIRST_NUMBER = re.compile(r"(?<!-)first-page-number\s*=\s*#?(-?\d+)")
_NUMBERS_FIRST = re.compile(r"print-first-page-number\s*=\s*##([tf])")
_NUMBERS_PAGES = re.compile(r"(?<!-)print-page-number\s*=\s*##([tf])")


def first_page_number(text: str) -> int | None:
    r"""The number ``text`` (a ``\paper`` block) gives the first page, or None."""
    found = _FIRST_NUMBER.findall(text)
    return int(found[-1]) if found else None


def numbers_first_page(text: str) -> bool | None:
    r"""Whether ``text`` (a ``\paper`` block) has the first page numbered, or None if silent."""
    found = _NUMBERS_FIRST.findall(text)
    return found[-1] == "t" if found else None


def numbers_pages(text: str) -> bool | None:
    r"""Whether ``text`` (a ``\paper`` block) has pages numbered at all, or None if silent."""
    found = _NUMBERS_PAGES.findall(text)
    return found[-1] == "t" if found else None


_MARGIN = re.compile(
    rf"(?<!-)(top-margin|bottom-margin|left-margin|right-margin|inner-margin|outer-margin"
    rf"|binding-offset)\s*=\s*#?{_LENGTH_OR_NONE}"
)
_TWO_SIDED = re.compile(r"(?<!-)two-sided\s*=\s*##([tf])")
LILYPOND_MARGINS_MM = {
    "top-margin": 10.0,
    "bottom-margin": 10.0,
    "left-margin": 15.0,
    "right-margin": 15.0,
    "inner-margin": 15.0,
    "outer-margin": 15.0,
    "binding-offset": 5.0,
}
"""LilyPond 2.26's margins on A4, unless a file sets them, in mm; see :func:`margin_scale`."""


def margin_scale(text: str) -> tuple[float, float] | None:
    r"""How many times wider and taller than LilyPond's usual margins ``text`` makes them.

    ``set-paper-size`` and ``set-default-paper-size`` scale them with the sheet, which
    ``paper-width`` and ``paper-height`` do not; None if ``text`` calls neither. A sheet turned
    by the ``'landscape`` argument is measured against A4 turned too, as LilyPond does; one by
    a name ending in ``landscape`` against A4 upright.
    """
    scale = None
    for match in _NAMED.finditer(text):
        name = match[1].lower()
        found = PAPER_SIZES_MM.get(name.removesuffix("landscape"))
        if found is None:
            continue
        turned = name.endswith("landscape") or match[2] is not None
        width, height = (found[1], found[0]) if turned else found
        usual = PAPER_SIZES_MM["a4"]
        usual_width, usual_height = (usual[1], usual[0]) if match[2] is not None else usual
        scale = (width / usual_width, height / usual_height)
    for match in _GIVEN.finditer(text):
        width, height = _mm(match.groups()[:4]), _mm(match.groups()[4:])
        scale = (width / PAPER_SIZES_MM["a4"][0], height / PAPER_SIZES_MM["a4"][1])
    return scale


def margin_settings(text: str) -> dict[str, float]:
    r"""The margins ``text`` (a ``\paper`` block) sets, by name, in mm; and ``two-sided``."""
    found = {match[1]: _mm(match.groups()[1:]) for match in _MARGIN.finditer(text)}
    sided = _TWO_SIDED.findall(text)
    if sided:
        found["two-sided"] = float(sided[-1] == "t")
    return found


def margins(
    settings: Mapping[str, float],
    scale: tuple[float, float] | None = None,
    line_width_mm: float | None = None,
    paper_width_mm: float = PAPER_SIZES_MM["a4"][0],
) -> tuple[float, float, float, float, bool] | None:
    r"""The margins of a file that sets ``settings``, in mm, or None if it sets none.

    Top, bottom, left and right, and whether the sheets are two-sided: then the third and
    fourth are the inner and outer margins, the inner one, with the binding offset, on the left
    of a right-hand (odd) page. Margins not set are LilyPond's, ``scale`` times as wide and
    tall, to whole millimetres. A ``line_width_mm`` the file sets leaves the sheet's right
    margin whatever is left of ``paper_width_mm`` after the left margin and the line.
    """
    two_sided = bool(settings.get("two-sided"))
    if (
        not two_sided
        and line_width_mm is None
        and not any(name.endswith("-margin") for name in settings)
    ):
        return None
    wide, tall = scale or (1.0, 1.0)
    usual = {
        name: float(round(value * (tall if name in ("top-margin", "bottom-margin") else wide)))
        for name, value in LILYPOND_MARGINS_MM.items()
    }
    given = {**usual, **settings}
    if two_sided:
        left, right = given["inner-margin"] + given["binding-offset"], given["outer-margin"]
    else:
        left, right = given["left-margin"], given["right-margin"]
    if line_width_mm is not None:
        right = paper_width_mm - left - line_width_mm
    # A margin below zero (Wohlfahrt sets a bottom one of -2 mm) lets the music run off the sheet
    # in LilyPond; here the sheet's edge is as far as it goes.
    top, bottom = max(0.0, given["top-margin"]), max(0.0, given["bottom-margin"])
    return top, bottom, max(0.0, left), max(0.0, right), two_sided


_INDENT = re.compile(rf"(?<!-)(short-indent|indent)\s*=\s*#?{_LENGTH_OR_NONE}")


def indents(text: str) -> tuple[float | None, float | None]:
    r"""The ``indent`` and ``short-indent`` ``text`` (a ``\paper`` block) sets, in mm.

    The first line of music starts ``indent`` in from the left margin, the others
    ``short-indent``; None for one the file does not set.
    """
    found = {match[1]: _mm(match.groups()[1:]) for match in _INDENT.finditer(text)}
    return found.get("indent"), found.get("short-indent")


_LINE_WIDTH = re.compile(rf"(?<!-)line-width\s*=\s*#?{_LENGTH}")


def line_width(text: str) -> float | None:
    r"""The ``line-width`` ``text`` (a ``\paper`` or ``\layout`` block) sets, in mm, or None."""
    found = [_mm(match.groups()) for match in _LINE_WIDTH.finditer(text)]
    return found[-1] if found and found[-1] > 0 else None


SYSTEM_DISTANCE = 12.0
"""LilyPond's ``system-system-spacing.basic-distance`` unless a file sets it, staff spaces."""
SYSTEM_PADDING = 1.0
"""LilyPond's ``system-system-spacing.padding`` unless a file sets it, in staff spaces."""

SPACING_KEYS = ("basic-distance", "minimum-distance", "padding", "stretchability")


def spacing(text: str, name: str) -> dict[str, float]:
    r"""The parts of a spacing setting ``text`` gives, by key: ``basic-distance`` and others.

    Written one part at a time (``system-system-spacing.padding = #1``) or as an alist
    (``system-system-spacing = #'((basic-distance . 12) (padding . 1))``); only numbers are
    read, so a part worked out in Scheme is left to the program's own spacing.
    """
    found: dict[str, float] = {}
    for match in re.finditer(rf"(?<!-){re.escape(name)}\s*=\s*#'\((.*?\))\s*\)", text):
        for key, value in re.findall(rf"\(\s*([\w-]+)\s*\.\s*(-?{_NUMBER[1:-1]})\s*\)", match[1]):
            if key in SPACING_KEYS:
                found[key] = float(value)
    for key in SPACING_KEYS:
        parts = re.findall(rf"(?<!-){re.escape(name)}\.{key}\s*=\s*#?(-?{_NUMBER[1:-1]})", text)
        if parts:
            found[key] = float(parts[-1])
    return found


_Y_OFFSET = re.compile(rf"\(\s*Y-offset\s*\.\s*(-?{_NUMBER[1:-1]})\s*\)")
_ALIGNMENT = re.compile(r"\(\s*alignment-distances\s*\.\s*\(([-\d.\s]*)\)\s*\)")


def system_details(text: str) -> tuple[float | None, tuple[float, ...]] | None:
    r"""The Y-offset and alignment distances a ``line-break-system-details`` alist gives.

    ``#'((Y-offset . 40) (alignment-distances . (12)))`` gives ``(40.0, (12.0,))``; None
    when it gives neither.
    """
    offset = _Y_OFFSET.search(text)
    aligned = _ALIGNMENT.search(text)
    try:
        distances = tuple(float(part) for part in aligned[1].split()) if aligned else ()
    except ValueError:
        distances = ()
    if offset is None and not distances:
        return None
    return (float(offset[1]) if offset else None), distances


def staff_size(text: str) -> float | None:
    """The staff height in points ``text`` sets (``set-global-staff-size 18``), or None."""
    found = [float(match[1]) for match in _STAFF.finditer(text)]
    return found[-1] if found and 4.0 <= found[-1] <= 100.0 else None
