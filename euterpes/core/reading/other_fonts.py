r"""The signs of other programs' music fonts, by the names LilyPond's fonts give them.

Two layouts cover nearly all printed from a computer. Adobe's Sonata (1986) gave each sign a key
one could remember (``&`` a treble clef, ``#`` a sharp), and the fonts of Finale (Petrucci,
Maestro) and Sibelius (Opus) took its layout over. SMuFL, a standard since 2013, gives each sign a
code point of its own: MuseScore's, Dorico's and Euterpes' own fonts follow it.

The fonts of Sonata's kind differ in their rarer signs, and a PDF may tell a character by its Mac
or by its Windows letter. So a character only proposes a sign: its shape, measured against
Bravura's, has to confirm it. One that does not is a sign without a name, never a letter.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import replace
from functools import cache

from euterpes.core.engraving import metrics
from euterpes.core.reading import names
from euterpes.core.reading.page import Box, Glyph, Word

_MM = 25.4 / 72.0
_DIGITS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
_REPEAT_DOTS, _TREBLE_8 = "repeat dots", "treble 8"
_DYNAMICS = {
    "dynamicForte": "f",
    "dynamicPiano": "p",
    "dynamicMezzo": "m",
    "dynamicSforzando": "s",
    "dynamicZ": "z",
    "dynamicRinforzando": "r",
    "dynamicFF": "ff",
    "dynamicFFF": "fff",
    "dynamicPP": "pp",
    "dynamicPPP": "ppp",
    "dynamicMF": "mf",
    "dynamicMP": "mp",
    "dynamicFortePiano": "fp",
    "dynamicSforzando1": "sf",
    "dynamicSforzato": "sfz",
}
_SHORT = ("8th", "16th", "32nd", "64th", "128th")

_NAMES = {
    "noteheadDoubleWhole": "noteheads.sM1",
    "noteheadWhole": "noteheads.s0",
    "noteheadHalf": "noteheads.s1",
    "noteheadBlack": "noteheads.s2",
    "restDoubleWhole": "rests.M1",
    "restWhole": "rests.0",
    "restHalf": "rests.1",
    "restQuarter": "rests.2",
    **{f"rest{value}": f"rests.{number}" for number, value in enumerate(_SHORT, 3)},
    **{f"flag{value}Up": f"flags.u{number}" for number, value in enumerate(_SHORT, 3)},
    **{f"flag{value}Down": f"flags.d{number}" for number, value in enumerate(_SHORT, 3)},
    "accidentalSharp": "accidentals.sharp",
    "accidentalFlat": "accidentals.flat",
    "accidentalNatural": "accidentals.natural",
    "accidentalDoubleSharp": "accidentals.doublesharp",
    "accidentalDoubleFlat": "accidentals.flatflat",
    "accidentalParensLeft": "accidentals.leftparen",
    "accidentalParensRight": "accidentals.rightparen",
    "gClef": "clefs.G",
    "gClef8vb": _TREBLE_8,
    "fClef": "clefs.F",
    "cClef": "clefs.C",
    "gClefChange": "clefs.G_change",
    "fClefChange": "clefs.F_change",
    "cClefChange": "clefs.C_change",
    "timeSigCommon": "timesig.C44",
    "timeSigCutCommon": "timesig.C22",
    "timeSigPlus": "plus",
    **{f"timeSig{number}": name for number, name in enumerate(_DIGITS)},
    "augmentationDot": "dots.dot",
    "repeatDot": "dots.dot",
    "repeatDots": _REPEAT_DOTS,
    "articStaccatoAbove": "scripts.staccato",
    "articStaccatoBelow": "scripts.staccato",
    "articStaccatissimoAbove": "scripts.ustaccatissimo",
    "articStaccatissimoBelow": "scripts.dstaccatissimo",
    "articAccentAbove": "scripts.sforzato",
    "articAccentBelow": "scripts.sforzato",
    "articTenutoAbove": "scripts.tenuto",
    "articTenutoBelow": "scripts.tenuto",
    "articTenutoStaccatoAbove": "scripts.uportato",
    "articTenutoStaccatoBelow": "scripts.dportato",
    "articMarcatoAbove": "scripts.umarcato",
    "articMarcatoBelow": "scripts.dmarcato",
    "fermataAbove": "scripts.ufermata",
    "fermataBelow": "scripts.dfermata",
    "stringsDownBow": "scripts.downbow",
    "stringsUpBow": "scripts.upbow",
    "stringsHarmonic": "scripts.flageolet",
    "brassMuteClosed": "scripts.stopped",
    "ornamentTrill": "scripts.trill",
    "ornamentTurn": "scripts.turn",
    "ornamentTurnInverted": "scripts.reverseturn",
    "ornamentShortTrill": "scripts.prall",
    "ornamentMordent": "scripts.mordent",
    "ornamentTremblement": "scripts.prallprall",
    "segno": "scripts.segno",
    "coda": "scripts.coda",
    "breathMarkComma": "scripts.rcomma",
    "keyboardPedalPed": "pedal.Ped",
    "keyboardPedalUp": "pedal.*",
    "brace": "brace100",
    **_DYNAMICS,
    **{f"fingering{number}": _DIGITS[number] for number in range(6)},
}
"""What LilyPond's fonts call each sign, by its name in SMuFL."""

_NOT_OURS = {
    "dynamicMezzo": (0xE521, 1.75, 1.10),
    "dynamicRinforzando": (0xE523, 1.05, 1.10),
    "dynamicSforzando": (0xE524, 0.85, 1.10),
    "dynamicZ": (0xE525, 0.95, 1.00),
    "timeSigPlus": (0xE08C, 1.00, 1.00),
}
"""Signs the program's own font leaves out: code point, width and height in staff spaces."""

_SONATA: dict[int, tuple[str, ...]] = {
    ord("#"): ("accidentalSharp",),
    ord("b"): ("accidentalFlat",),
    ord("n"): ("accidentalNatural",),
    0xDC: ("accidentalDoubleSharp",),
    0xBA: ("accidentalDoubleFlat",),
    ord("&"): ("gClef",),
    ord("?"): ("fClef",),
    ord("B"): ("cClef",),
    ord("V"): ("gClef8vb",),
    ord("W"): ("noteheadDoubleWhole",),
    ord("w"): ("noteheadWhole",),
    0xFA: ("noteheadHalf",),
    0xCF: ("noteheadBlack",),
    0xE3: ("restDoubleWhole",),
    0xB7: ("restWhole",),
    0xEE: ("restHalf",),
    0xCE: ("restQuarter",),
    0xE4: ("rest8th",),
    0xC5: ("rest16th",),
    0xA8: ("rest32nd",),
    0xF4: ("rest64th",),
    0xE5: ("rest128th",),
    ord("j"): ("flag8thUp",),
    ord("J"): ("flag8thDown",),
    ord("r"): ("flag16thUp", "dynamicRinforzando"),
    ord("R"): ("flag16thDown",),
    ord("c"): ("timeSigCommon",),
    ord("C"): ("timeSigCutCommon",),
    **{ord(str(number)): (f"timeSig{number}",) for number in range(10)},
    ord("."): ("augmentationDot",),
    ord("{"): ("repeatDots",),
    ord(">"): ("articAccentAbove",),
    ord("-"): ("articTenutoAbove",),
    ord("^"): ("articMarcatoAbove",),
    ord("v"): ("articMarcatoBelow",),
    ord("U"): ("fermataAbove",),
    ord("u"): ("fermataBelow",),
    0xB2: ("stringsUpBow", "stringsDownBow"),
    0xB3: ("stringsDownBow", "stringsUpBow"),
    ord("o"): ("stringsHarmonic",),
    ord("+"): ("brassMuteClosed",),
    0xD9: ("ornamentTrill",),
    ord("T"): ("ornamentTurn",),
    ord("m"): ("dynamicMezzo", "ornamentShortTrill"),
    ord("M"): ("ornamentMordent",),
    ord("%"): ("segno",),
    0xDE: ("coda",),
    ord(","): ("breathMarkComma",),
    0xA1: ("keyboardPedalPed",),
    ord("*"): ("keyboardPedalUp",),
    ord("f"): ("dynamicForte",),
    ord("p"): ("dynamicPiano",),
    ord("s"): ("dynamicSforzando",),
    ord("z"): ("dynamicZ",),
    0xC4: ("dynamicFF",),
    0xEC: ("dynamicFFF",),
    0xB9: ("dynamicPP",),
    0xB8: ("dynamicPPP",),
    ord("F"): ("dynamicMF",),
    ord("P"): ("dynamicMP",),
    ord("S"): ("dynamicSforzando1",),
    0xA7: ("dynamicSforzato",),
}
"""The signs each character of Sonata's layout may be, by its code on a Mac."""

_OF_SONATAS_KIND = re.compile(
    r"(?:Sonata|Petrucci|Maestro|Engraver|Opus|Helsinki|Inkpen2|Reprise|Norfolk)"
    r"(?:Text|Special)?(?:Std)?(?:[-,]?(?:Regular|Medium|Normal))?",
)
"""The names of fonts with Sonata's layout. Those of chords' names, of figures or of percussion
have layouts of their own, and what they spell reads as words."""

_FROM_SYMBOLS = 0xF000
"""Where Windows puts the characters of a font of symbols: each 0xF000 past its code."""
_SMUFL = range(0xE000, 0xF000)
_SAME = 0.35
"""How far a sign's sides may be from Bravura's, as a logarithm: 1.4 times larger or smaller."""
_DOT = (0.25, 0.45)
"""How wide and how tall a dot is, in staff spaces, whatever its character."""
_EIGHT = 0.11
"""How much of the height of a treble clef with an 8 under it is the 8."""
_FIGURE = 0.7
"""How tall a text's figures are, in sizes of its font."""
_AFTER = 0.6
"""How far after its note a dot that lengthens it stands at most, in widths of the note."""
_NEAR = 7
"""How far over or under its note a dot that shortens it stands at most, past stem and beams, in
heights of the note."""
_SMALL = 0.85
"""A clef this much smaller than the notes, or less, is one of a change within a line."""


@cache
def _of_codepoint() -> dict[int, str]:
    """SMuFL's names of the signs known here, by code point."""
    found = {metrics.codepoint(name): name for name in _NAMES if name not in _NOT_OURS}
    found.update({code: name for name, (code, *_) in _NOT_OURS.items()})
    # Changes of clef and figures of tuplets are signs of their own.
    found.update({0xE880 + number: f"tuplet{number}" for number in range(10)})
    return found


@cache
def _sides(name: str) -> tuple[float, float]:
    """How wide and how tall a sign is in Bravura, in staff spaces."""
    if name in _NOT_OURS:
        _code, width, height = _NOT_OURS[name]
        return width, height
    box = metrics.box(name)
    return box.width, box.height


def signs_of(
    letter: str, font: str, box: Box, origin: tuple[float, float], size: float
) -> list[Glyph | Word] | None:
    """What a character of another program's music font shows; None if its font is one of text.

    Args:
        letter: The character, as the PDF's text gives it.
        font: The font's name.
        box: Its ink on the page.
        origin: Where it is set from, in millimetres.
        size: The font's size as set, in points: four staff spaces, in a music font.
    """
    x, y = origin
    if len(letter) == 1 and ord(letter) in _SMUFL:
        name = _of_codepoint().get(ord(letter), "")
    elif _OF_SONATAS_KIND.fullmatch(font):
        name = _confirmed(letter, box, size)
    else:
        return None
    if name.startswith("tuplet"):  # as large as in a text of figures as tall
        size = box.height / _FIGURE / _MM
        return [Word(name[-1], box, size, font, bold=False, italic=True)]
    if not name:
        return [Glyph(_dot(box, size), box, x, y, size, font)]
    called = _NAMES[name]
    if called == _REPEAT_DOTS:
        half = box.width
        upper = Box(box.left, box.top, box.right, box.top + half)
        lower = Box(box.left, box.bottom - half, box.right, box.bottom)
        return [Glyph("dots.dot", each, x, each.middle_y, size, font) for each in (upper, lower)]
    if called == _TREBLE_8:
        foot = box.bottom - _EIGHT * box.height
        low = Box(box.left, foot, box.right, box.bottom)
        eight = Glyph("eight", low, low.left, low.bottom, 0.5 * size, font)
        return [Glyph("clefs.G", replace(box, bottom=foot), x, y, size, font), eight]
    if name in _DYNAMICS:  # a text's own size is no measure of them: their height is
        size = 4 * box.height / _sides(name)[1] / _MM
    elif (digit := names.digit(called)) is not None:  # LilyPond sets a figure from its foot
        y = box.bottom
        if name.startswith("fingering"):  # and a finger's from the font of the metre's
            size = 4 * box.height / _sides(f"timeSig{digit}")[1] / _MM
    return [Glyph(called, box, x, y, size, font)]


def _confirmed(letter: str, box: Box, size: float) -> str:
    """The sign of Sonata's layout that a character may be and is shaped like, or nothing.

    A dynamic comes last: set in a text of any size, it is known by its proportions alone.
    """
    space = size * _MM / 4
    if space <= 0 or box.width <= 0 or box.height <= 0:
        return ""
    maybe = [name for code in _codes(letter) for name in _SONATA.get(code, ())]
    for name in sorted(maybe, key=_DYNAMICS.__contains__):
        width, height = _sides(name)
        wide, tall = math.log(box.width / width), math.log(box.height / height)
        if name in _DYNAMICS:
            wide, tall = wide - tall, 0.0
        else:
            wide, tall = wide - math.log(space), tall - math.log(space)
        if max(abs(wide), abs(tall)) <= _SAME:
            return name
    return ""


def _codes(letter: str) -> list[int]:
    """The codes a character may have had in its font: a symbol's, a Mac's, that of Windows."""
    code = ord(letter)
    if _FROM_SYMBOLS <= code < _FROM_SYMBOLS + 0x100:
        return [code - _FROM_SYMBOLS]
    found = []
    for table in ("mac_roman", "cp1252", "latin-1"):
        try:
            found.append(letter.encode(table)[0])
        except UnicodeEncodeError:
            continue
    return found


def _dot(box: Box, size: float) -> str:
    """The name of a dot, for a sign without a name that is as small and as round as one."""
    space = size * _MM / 4
    least, most = _DOT[0] * space, _DOT[1] * space
    round_one = abs(box.width - box.height) <= 0.2 * max(box.width, box.height)
    small = least <= box.width <= most and least <= box.height <= most
    return "dots.dot" if round_one and small else ""


def settled(glyphs: Iterable[Glyph]) -> list[Glyph]:
    """The signs of a page, those told apart by their place given their names.

    Sonata has one dot: over or under a note it makes it short, after one it makes it long. And a
    clef of a change is the usual one, set smaller.
    """
    found = list(glyphs)
    heads = [glyph for glyph in found if names.head(glyph.name) is not None]
    if not heads:
        return found
    usual = Counter(round(head.size, 1) for head in heads).most_common(1)[0][0]
    dots = [glyph for glyph in found if names.is_dot(glyph.name)]
    lengthened = [*heads, *(glyph for glyph in found if names.rest(glyph.name) is not None)]
    made = []
    for glyph in found:
        name = glyph.name
        lone = names.is_dot(name) and not _is_paired(glyph, dots)
        if lone and _is_over_a_head(glyph, heads, lengthened):
            name = "scripts.staccato"
        elif names.clef(name) == (name[-1:], False) and glyph.size <= _SMALL * usual:
            name += "_change"
        made.append(glyph if name == glyph.name else replace(glyph, name=name))
    return made


def _is_paired(dot: Glyph, dots: Sequence[Glyph]) -> bool:
    """Whether another dot stands right over or under a dot, a space apart, as at a repeat."""
    space = dot.size * _MM / 4
    return any(
        abs(dot.box.middle_x - other.box.middle_x) <= 0.1 * space
        and abs(abs(dot.box.middle_y - other.box.middle_y) - space) <= 0.15 * space
        for other in dots
    )


def _is_over_a_head(dot: Glyph, heads: Sequence[Glyph], lengthened: Sequence[Glyph]) -> bool:
    """Whether a dot stands over or under the middle of a head, and close after no note or rest.

    Among notes set close together the dot over one is level with the note before it.
    """
    middle, level = dot.box.middle_x, dot.box.middle_y
    for sign in lengthened:
        wide = sign.box.width
        after = 0 <= dot.box.left - sign.box.right <= _AFTER * wide
        if after and abs(level - sign.box.middle_y) <= 0.75 * wide:
            return False
    return any(
        abs(middle - head.box.middle_x) <= 0.3 * head.box.width
        and not head.box.top <= level <= head.box.bottom
        and abs(level - head.box.middle_y) <= _NEAR * head.box.height
        for head in heads
    )
