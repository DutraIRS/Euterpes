"""The names LilyPond's fonts gave their signs before version 2.4, and those they have today.

Up to 2.3 the pages were set by TeX, which knew each sign of the font Feta by a word of letters
(``quarthead``, ``trebleclef``). A PDF made from such a page keeps those names. The shapes, their
size and where each is set from are the same since. The names are those in the font's own source
(``mf/feta-*.mf`` of LilyPond 1.8 and 2.2).
"""

from __future__ import annotations

from collections.abc import Collection

_VALUES = {"whole": "s0", "half": "s1", "quart": "s2"}
_SHORTER = ("eighth", "sixteenth", "thirtysecond", "sixtyfourth")
_SAME_SCRIPTS = (
    "arpeggio",
    "augmentum",
    "caesura",
    "circulus",
    "coda",
    "daccentus",
    "dfermata",
    "dlongfermata",
    "dmarcato",
    "downbow",
    "dpedalheel",
    "dpedaltoe",
    "dsemicirculus",
    "dshortfermata",
    "dstaccatissimo",
    "dverylongfermata",
    "flageolet",
    "ictus",
    "lcomma",
    "lvarcomma",
    "rcomma",
    "reverseturn",
    "rvarcomma",
    "segno",
    "staccato",
    "tenuto",
    "thumb",
    "trill",
    "turn",
    "uaccentus",
    "ufermata",
    "ulongfermata",
    "umarcato",
    "upbow",
    "upedalheel",
    "upedaltoe",
    "usemicirculus",
    "ushortfermata",
    "ustaccatissimo",
    "uverylongfermata",
    "varcoda",
    # The parts a trill or a mordent was put together from had no group of their own.
    "downmordent",
    "downprall",
    "lineprall",
    "mordent",
    "prall",
    "pralldown",
    "prallmordent",
    "prallprall",
    "prallup",
    "trilelement",
    "upmordent",
    "upprall",
)

_NAMES = {
    **{f"{value}head": f"noteheads.{new}" for value, new in _VALUES.items()},
    "brevishead": "noteheads.sM1",
    **{
        f"{value}{old}head": f"noteheads.{new}{shape}"
        for value, new in _VALUES.items()
        for old, shape in (
            ("crossed", "cross"),
            ("diamond", "diamond"),
            ("slash", "slash"),
            ("triangle", "triangle"),
        )
    },
    # Of these three, the filled head has no value in its name.
    "crossedhead": "noteheads.s2cross",
    "diamondhead": "noteheads.s2diamond",
    "trianglehead": "noteheads.s2triangle",
    "xcircledhead": "noteheads.s2xcircle",
    "wholerest": "rests.0",
    "halfrest": "rests.1",
    "outsidewholerest": "rests.0o",
    "outsidehalfrest": "rests.1o",
    "quartrest": "rests.2",
    "clasquartrest": "rests.2classical",
    "breverest": "rests.M1",
    "longarest": "rests.M2",
    "maximarest": "rests.M3",
    "hundredtwentyeighthrest": "rests.7",
    **{f"{value}rest": f"rests.{number}" for number, value in enumerate(_SHORTER, 3)},
    **{f"{value}flag": f"flags.u{number}" for number, value in enumerate(_SHORTER, 3)},
    **{f"d{value}flag": f"flags.d{number}" for number, value in enumerate(_SHORTER, 3)},
    "gracedash": "flags.ugrace",
    "dgracedash": "flags.dgrace",
    "sharp": "accidentals.sharp",
    "flat": "accidentals.flat",
    "natural": "accidentals.natural",
    "sharpsharp": "accidentals.doublesharp",
    "flatflat": "accidentals.flatflat",
    "semisharp": "accidentals.sharp.slashslash.stem",
    "threequartersharp": "accidentals.sharp.slashslash.stemstemstem",
    "semiflat": "accidentals.mirroredflat",
    "threeqflat": "accidentals.mirroredflat.flat",
    "leftparen": "accidentals.leftparen",
    "rightparen": "accidentals.rightparen",
    "trebleclef": "clefs.G",
    "ctrebleclef": "clefs.G_change",
    "bassclef": "clefs.F",
    "cbassclef": "clefs.F_change",
    "altoclef": "clefs.C",
    "caltoclef": "clefs.C_change",
    "percussionclef": "clefs.percussion",
    "cpercussionclef": "clefs.percussion_change",
    "tabclef": "clefs.tab",
    "ctabclef": "clefs.tab_change",
    "fourfourmeter": "timesig.C44",
    "allabreve": "timesig.C22",
    "dot": "dots.dot",
    "comma": "comma",
    "dash": "hyphen",
    "sforzatoaccent": "scripts.sforzato",
    "ouvert": "scripts.open",
    "plusstop": "scripts.stopped",
    "trillelement": "scripts.trill_element",
    "arpeggioarrowdown": "scripts.arpeggio.arrow.M1",
    "arpeggioarrowup": "scripts.arpeggio.arrow.1",
    **{name: f"scripts.{name}" for name in _SAME_SCRIPTS},
    "pedalasterisk": "pedal.*",
    "pedaldash": "pedal.M",
    "pedaldot": "pedal..",
    "pedalP": "pedal.P",
    "pedald": "pedal.d",
    "pedale": "pedal.e",
    "pedalPed": "pedal.Ped",
    **{f"dyn{letter}": letter for letter in "fmprsz"},
}
_ANY_FONT = frozenset({"space", "period", "plus"})


def todays_names(names: Collection[str]) -> dict[str, str]:
    """For the glyphs of an old font of LilyPond's, each name with today's; empty for any other.

    Every glyph must be one of the old font's: a font of text or of another program may have a
    ``flat`` or a ``turn`` too, but not only such signs.
    """
    known = {name: _NAMES[name] for name in names if name in _NAMES}
    return known if known and set(names) - known.keys() <= _ANY_FONT else {}
