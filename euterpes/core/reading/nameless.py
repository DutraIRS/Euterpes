"""The signs of LilyPond's font in a file that no longer says their names.

A program that prints a PDF anew (LilyPond's own Cairo output does as well) may keep the shapes of
a font and number them, and leave out what each is called. A shape is then told by its size, by
where it stands from the point it is set at, and by how much ink it has: LilyPond's font is the
same in all its versions, and differs little from one size to another.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping

Shape = tuple[float, float, float, float, float]
"""The left, bottom, right and top of a glyph and the area of its ink, for a size of 1."""

_UNNAMED = re.compile(r"(?:cid|glyph|gid|g)\d+")
_AREA = 2.0
"""How much a difference in area counts beside one in place."""
_FAR = 0.16
"""How much a glyph may differ from the sign it is taken for."""

_SHAPES = {
    "noteheads.sM1": (-50, -180, 538, 180, 209),
    "noteheads.s0": (0, -136, 491, 136, 138),
    "noteheads.s1": (0, -136, 344, 136, 87),
    "noteheads.s2": (0, -136, 326, 136, 132),
    "noteheads.s2triangle": (0, -195, 345, 164, 103),
    "noteheads.s0slash": (0, -263, 754, 263, 253),
    "noteheads.s1slash": (0, -263, 586, 263, 206),
    "noteheads.s2slash": (0, -263, 429, 263, 130),
    "noteheads.s2cross": (0, -136, 326, 136, 79),
    "noteheads.s2xcircle": (0, -171, 388, 171, 114),
    "noteheads.s0harmonic": (0, -179, 325, 179, 93),
    "noteheads.s2harmonic": (0, -179, 325, 179, 115),
    "rests.0": (0, -156, 375, 0, 117),
    "rests.1": (0, 0, 375, 156, 117),
    "rests.M3": (0, -250, 450, 250, 300),
    "rests.M2": (0, -250, 150, 250, 150),
    "rests.M1": (0, 0, 150, 250, 75),
    "rests.2": (-23, -320, 243, 396, 137),
    "rests.2z": (-2, -205, 283, 205, 112),
    "rests.3": (-3, -260, 250, 205, 76),
    "rests.4": (-26, -510, 300, 205, 138),
    "rests.5": (-55, -510, 325, 455, 200),
    "rests.6": (-67, -760, 350, 455, 262),
    "rests.7": (-60, -760, 375, 705, 324),
    "rests.8": (-68, -1010, 375, 705, 386),
    "rests.9": (-67, -1010, 375, 955, 449),
    "rests.10": (-59, -1260, 375, 955, 512),
    "dots.dot": (0, -56, 112, 56, 20),
    "flags.u3": (-16, -752, 207, 0, 82),
    "flags.u4": (-16, -877, 207, 0, 126),
    "flags.u5": (-16, -1064, 207, 0, 178),
    "flags.u6": (-16, -1314, 207, 0, 237),
    "flags.u7": (-16, -1564, 207, 0, 297),
    "flags.d3": (-16, 0, 267, 699, 88),
    "flags.d4": (-16, 0, 267, 752, 125),
    "flags.d5": (-16, 0, 267, 939, 184),
    "flags.d6": (-16, 0, 267, 1127, 237),
    "flags.d7": (-16, 0, 267, 1377, 295),
    "flags.ugrace": (-173, -565, 231, -225, 48),
    "flags.dgrace": (-216, 223, 291, 538, 55),
    "accidentals.sharp": (0, -375, 275, 375, 184),
    "accidentals.doublesharp": (-10, -135, 260, 135, 100),
    "accidentals.natural": (-7, -382, 174, 382, 135),
    "accidentals.flat": (-27, -163, 200, 465, 100),
    "accidentals.flatflat": (-27, -163, 362, 465, 190),
    "accidentals.rightparen": (37, -263, 150, 263, 40),
    "accidentals.leftparen": (-150, -263, -37, 263, 40),
    "clefs.C": (0, -500, 680, 500, 720),
    "clefs.C_change": (0, -400, 549, 400, 467),
    "clefs.F": (-13, -513, 659, 263, 293),
    "clefs.F_change": (-13, -413, 528, 213, 215),
    "clefs.G": (2, -635, 645, 1194, 701),
    "clefs.G_change": (2, -512, 518, 987, 501),
    "timesig.C44": (0, -263, 433, 262, 173),
    "timesig.C22": (0, -350, 433, 350, 221),
    "scripts.ufermata": (-332, -19, 332, 363, 158),
    "scripts.dfermata": (-332, -363, 332, 19, 158),
    "scripts.ushortfermata": (-250, 0, 250, 550, 159),
    "scripts.dshortfermata": (-250, -550, 250, 0, 159),
    "scripts.uveryshortfermata": (-313, 0, 313, 605, 256),
    "scripts.dveryshortfermata": (-313, -605, 313, 0, 256),
    "scripts.ulongfermata": (-312, 0, 313, 375, 194),
    "scripts.dlongfermata": (-312, -375, 313, 0, 194),
    "scripts.uverylongfermata": (-375, 0, 375, 400, 348),
    "scripts.dverylongfermata": (-375, -400, 375, 0, 348),
    "scripts.thumb": (-100, -200, 100, 125, 56),
    "scripts.sforzato": (-188, -105, 188, 105, 51),
    "scripts.espr": (-475, -125, 475, 125, 122),
    "scripts.staccato": (-50, -50, 50, 50, 16),
    "scripts.ustaccatissimo": (-51, -13, 51, 250, 34),
    "scripts.dstaccatissimo": (-51, -250, 51, 13, 34),
    "scripts.tenuto": (-150, -20, 150, 20, 23),
    "scripts.uportato": (-150, -18, 150, 205, 31),
    "scripts.dportato": (-150, -205, 150, 18, 31),
    "scripts.umarcato": (-125, 0, 125, 275, 54),
    "scripts.dmarcato": (-125, -275, 125, 0, 54),
    "scripts.open": (-100, -125, 100, 125, 44),
    "scripts.halfopen": (-138, -169, 138, 169, 62),
    "scripts.halfopenvertical": (-100, -201, 100, 201, 61),
    "scripts.stopped": (-138, -138, 138, 138, 48),
    "scripts.dupbow": (-162, -520, 163, 0, 70),
    "scripts.ddownbow": (-188, -333, 188, 0, 124),
    "scripts.turn": (-273, -132, 273, 132, 157),
    "scripts.slashturn": (-273, -176, 273, 176, 170),
    "scripts.haydnturn": (-252, -150, 252, 150, 89),
    "scripts.trill": (-322, -11, 277, 540, 201),
    "scripts.dpedalheel": (-125, 0, 125, 292, 50),
    "scripts.dpedaltoe": (-125, 0, 125, 292, 42),
    "scripts.pedalheelcircle": (-146, 0, 146, 292, 61),
    "scripts.flageolet": (-100, -100, 100, 100, 28),
    "scripts.segno": (-250, -375, 250, 375, 317),
    "scripts.varsegno": (-314, -1003, 314, 1003, 1015),
    "scripts.coda": (-269, -353, 269, 353, 185),
    "scripts.varcoda": (-269, -353, 269, 353, 253),
    "scripts.rcomma": (0, -93, 127, 153, 35),
    "scripts.lcomma": (-127, -153, 0, 93, 35),
    "scripts.rvarcomma": (-77, -165, 101, 187, 39),
    "scripts.lvarcomma": (-101, -187, 77, 165, 39),
    "scripts.raltcomma": (-3, -153, 112, 157, 33),
    "scripts.laltcomma": (-112, -157, 3, 153, 33),
    "scripts.arpeggio": (-1, -56, 201, 306, 59),
    "scripts.prall": (-251, -125, 251, 125, 122),
    "scripts.mordent": (-251, -167, 251, 167, 143),
    "scripts.prallprall": (-356, -125, 356, 125, 179),
    "scripts.prallmordent": (-356, -167, 356, 167, 199),
    "scripts.upprall": (-393, -305, 356, 125, 200),
    "scripts.upmordent": (-393, -305, 356, 167, 220),
    "scripts.prallup": (-356, -125, 393, 305, 200),
    "scripts.downprall": (-436, -125, 356, 232, 207),
    "scripts.downmordent": (-436, -167, 356, 232, 227),
    "scripts.pralldown": (-356, -232, 436, 125, 207),
    "scripts.lineprall": (-379, -125, 356, 351, 213),
    "scripts.bachschleifer": (-194, -125, 476, 321, 126),
    "scripts.caesura.curved": (0, -200, 313, 312, 103),
    "scripts.caesura.straight": (8, -200, 454, 300, 143),
    "scripts.tickmark": (-150, 0, 275, 425, 45),
    "scripts.snappizzicato": (-133, -133, 133, 216, 60),
    "scripts.usignumcongruentiae": (-164, -52, 163, 571, 161),
    "scripts.dsignumcongruentiae": (-163, -571, 164, 52, 161),
    "scripts.upbow": (-162, 0, 163, 520, 70),
    "scripts.downbow": (-188, 0, 188, 333, 124),
    "pedal.*": (0, 0, 389, 389, 148),
    "pedal.M": (0, 155, 210, 239, 20),
    "pedal..": (0, 0, 70, 70, 8),
    "pedal.P": (-1, 0, 418, 500, 126),
    "pedal.d": (-4, 0, 335, 438, 81),
    "pedal.e": (-2, 1, 202, 287, 43),
    "pedal.Ped": (-1, 0, 800, 500, 248),
    "plus": (0, 125, 250, 375, 43),
    "scripts.trill_element": (-56, -1, 306, 201, 59),
}
"""The usual signs of the font of 20 points, in thousandths of its size, the area in 500 of them."""
_SELDOM = {
    "noteheads.uM2": (-50, -180, 538, 886, 280),
    "noteheads.dM2": (-50, -886, 538, 180, 280),
    "noteheads.sM1double": (-112, -180, 595, 180, 251),
    "noteheads.s0diamond": (0, -136, 491, 136, 121),
    "noteheads.s1diamond": (0, -136, 361, 136, 100),
    "noteheads.s2diamond": (0, -136, 365, 136, 116),
    "noteheads.s0triangle": (0, -218, 574, 182, 145),
    "noteheads.s1triangle": (0, -197, 415, 165, 103),
    "noteheads.s0cross": (0, -149, 426, 149, 88),
    "noteheads.s1cross": (0, -142, 376, 143, 83),
    "noteheads.s1do": (0, -112, 326, 112, 67),
    "noteheads.s2do": (0, -112, 326, 112, 83),
    "noteheads.s1re": (0, -112, 326, 112, 91),
    "noteheads.s2re": (0, -112, 326, 112, 125),
    "noteheads.s1mi": (0, -112, 326, 112, 58),
    "noteheads.s2mi": (0, -112, 326, 112, 80),
    "noteheads.u1fa": (0, -112, 326, 113, 63),
    "noteheads.u2fa": (0, -112, 326, 113, 86),
    "noteheads.d1fa": (0, -113, 326, 112, 63),
    "noteheads.d2fa": (0, -113, 326, 112, 86),
    "noteheads.s1la": (0, -113, 326, 112, 97),
    "noteheads.s2la": (0, -113, 326, 112, 146),
    "noteheads.s1ti": (0, -112, 326, 112, 55),
    "noteheads.s2ti": (0, -112, 326, 112, 89),
    "rests.0o": (-156, -156, 531, 25, 166),
    "rests.1o": (-156, -25, 531, 156, 166),
    "rests.M1o": (-125, -25, 275, 275, 138),
    "flags.stackedu3": (-16, -652, 207, 0, 79),
    "flags.stackedu4": (-16, -777, 207, 0, 123),
    "flags.stackedu5": (-16, -964, 207, 0, 178),
    "flags.stackedu6": (-16, -1214, 207, 0, 239),
    "flags.stackedu7": (-16, -1464, 207, 0, 299),
    "flags.stackedd3": (-16, 0, 267, 599, 85),
    "flags.stackedd4": (-16, 0, 267, 652, 122),
    "flags.stackedd5": (-16, 0, 267, 839, 182),
    "flags.stackedd6": (-16, 0, 267, 1027, 235),
    "flags.stackedd7": (-16, 0, 267, 1252, 297),
    "accidentals.sharp.arrowup": (0, -375, 321, 655, 240),
    "accidentals.sharp.arrowdown": (-46, -655, 275, 375, 240),
    "accidentals.natural.arrowup": (-109, -382, 174, 656, 189),
    "accidentals.natural.arrowdown": (22, -656, 305, 382, 188),
    "accidentals.flat.arrowup": (-129, -163, 200, 656, 148),
    "accidentals.flat.arrowdown": (-119, -529, 200, 465, 160),
    "accidentals.sharp.slashslash.stem": (0, -332, 175, 333, 105),
    "accidentals.sharp.figbass": (0, -63, 275, 563, 165),
    "accidentals.natural.figbass": (34, -50, 241, 550, 125),
    "accidentals.flat.figbass": (28, -44, 247, 551, 96),
    "clefs.percussion": (167, -250, 500, 250, 225),
    "clefs.percussion_change": (134, -200, 400, 200, 144),
    "four.alt": (-2, 0, 400, 501, 134),
    "seven.alt": (0, -1, 360, 500, 137),
    "fattened.four.alt": (-3, 0, 403, 501, 155),
    "fattened.seven.alt": (0, -1, 356, 500, 149),
    "scripts.arpeggio.arrow.M1": (-60, -56, 261, 306, 80),
    "scripts.arpeggio.arrow.1": (-61, -56, 260, 306, 80),
    "scripts.ictus": (-19, -44, 19, 44, 6),
    "scripts.uaccentus": (-31, -44, 31, 44, 5),
}
"""Others: heads of other shapes, longs, arrows. Their boxes are often those of the usual ones."""
_BETTER = 0.012
"""By how much one of them has to fit better than one of the usual signs."""


def lacks_names(font: str, names: Iterable[str]) -> bool:
    """Whether a font is LilyPond's, with glyphs that the file only numbers."""
    named = [name for name in names if name != ".notdef"]
    return font.lower().startswith("emmentaler") and all(map(_UNNAMED.fullmatch, named))


def names_by_shape(font: str, shapes: Mapping[str, Shape]) -> dict[str, str]:
    """What the glyphs of LilyPond's font are called, each by what it looks like."""
    if "brace" in font.lower():
        return {name: f"brace{number}" for number, name in enumerate(shapes, 1)}
    found = {
        name: min(
            [
                *((_apart(shape, known), sign) for sign, known in _SHAPES.items()),
                *((_apart(shape, known) + _BETTER, sign) for sign, known in _SELDOM.items()),
            ]
        )
        for name, shape in shapes.items()
    }
    return {name: sign for name, (apart, sign) in found.items() if apart <= _FAR}


def _apart(shape: Shape, known: Shape) -> float:
    *box, area = known
    places = sum(abs(a - b / 1000) for a, b in zip(shape, box, strict=False))
    return places + _AREA * abs(shape[4] - area / 2000)
