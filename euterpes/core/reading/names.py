"""What the names of a music font's glyphs mean: which is a note head, a rest, a flag, a clef.

These are the names LilyPond's fonts give their glyphs. A reader of a page asks here and never
reads a name itself.
"""

from __future__ import annotations

import re

_HEAD = re.compile(r"noteheads\.[sud](M?\d)[A-Za-z]*")
_REST = re.compile(r"rests\.(M?\d)[a-z]*")
_FLAG = re.compile(r"flags\.([ud])([3-7])")
_CLEF = re.compile(r"clefs\.([GFC])(_change)?")
_OLD_CLEF = re.compile(r"clefs\.(?:mensural|neomensural|petrucci|vaticana|medicaea|hufnagel)\..*")
_BRACE = re.compile(r"brace\d+")

_ACCIDENTALS = {
    "accidentals.sharp": 1,
    "accidentals.flat": -1,
    "accidentals.natural": 0,
    "accidentals.doublesharp": 2,
    "accidentals.flatflat": -2,
    # LilyPond 2.8 to 2.10 named them by number: natural, sharp, flat (seen in the corpus).
    "accidentals.0": 0,
    "accidentals.2": 1,
    "accidentals.M2": -1,
    "accidentals.4": 2,
    "accidentals.M4": -2,
}
_DIGITS = {
    name: number
    for number, name in enumerate(
        ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
    )
}
_TIME_SIGNS = {"timesig.C44": (4, 4, "common"), "timesig.C22": (2, 2, "cut")}
_DYNAMIC_LETTERS = frozenset("fmprsz")
_WHOLE_DYNAMICS = frozenset({"ff", "fff", "pp", "ppp", "mf", "mp", "fp", "sf", "sfz"})
"""Dynamics that some fonts have as one sign."""
_FORMS = {
    "caesura.straight": "caesura",
    "caesura.curved": "caesura",
    "halfopenvertical": "halfopen",
    "varsegno": "segno",
    "varcoda": "coda",
    **{name: "rcomma" for name in ("lcomma", "rvarcomma", "lvarcomma", "raltcomma", "laltcomma")},
    "tickmark": "rcomma",
}
"""The signs that come in several forms, by the name of each."""
_SCRIPTS = {
    "caesura": "caesura",
    "staccato": "staccato",
    "staccatissimo": "staccatissimo",
    "sforzato": "accent",
    "tenuto": "tenuto",
    "marcato": "marcato",
    "portato": "portato",
    "rcomma": "breathe",
    "trill": "trill",
    "mordent": "mordent",
    "prall": "prall",
    "turn": "turn",
    "reverseturn": "reverseturn",
    "upbow": "upbow",
    "downbow": "downbow",
    "flageolet": "flageolet",
    "open": "open",
    "fermata": "fermata",
    "shortfermata": "shortfermata",
    "longfermata": "longfermata",
    "verylongfermata": "verylongfermata",
    "veryshortfermata": "veryshortfermata",
    "henzeshortfermata": "henzeshortfermata",
    "henzelongfermata": "henzelongfermata",
    "stopped": "stopped",
    "halfopen": "halfopen",
    "thumb": "thumb",
    "snappizzicato": "snappizzicato",
    "segno": "segno",
    "coda": "coda",
    "espr": "espressivo",
    # An organist's feet: the left's signs are set under the staff, the right's over it.
    "upedalheel": "lheel",
    "dpedalheel": "rheel",
    "upedaltoe": "ltoe",
    "dpedaltoe": "rtoe",
    **{
        name: name
        for name in (
            "prallprall",
            "prallmordent",
            "upprall",
            "downprall",
            "upmordent",
            "downmordent",
            "pralldown",
            "prallup",
            "lineprall",
            "slashturn",
            "haydnturn",
            "signumcongruentiae",
            "accentus",
            "ictus",
        )
    },
}


def head(name: str) -> int | None:
    """The note value a head shows by its shape: 0 whole, 1 half, 2 quarter or shorter.

    -1 is a double whole note, and -2 the longa of twice that, whose stem is part of the sign.
    """
    found = _HEAD.fullmatch(name)
    if found is None:
        return None
    return {"0": 0, "1": 1, "2": 2, "M1": -1, "M2": -2}.get(found.group(1))


def is_harmonic(name: str) -> bool:
    """Whether a head is the open diamond of a harmonic, the same whatever its note value."""
    return head(name) == 0 and name.endswith("harmonic")


def rest(name: str) -> int | None:
    """The value of a rest: 0 whole, 1 half, 2 quarter and so on to 7; -1 a double whole rest."""
    found = _REST.fullmatch(name)
    if found is None:
        return None
    group = found.group(1)
    if group == "M1":
        return -1
    return int(group) if group.isdigit() and int(group) <= 7 else None


def flag(name: str) -> tuple[int, int] | None:
    """A flag's note value (3 an eighth, 4 a sixteenth, ...) and its stem: 1 up, -1 down."""
    found = _FLAG.fullmatch(name)
    if found is None:
        return None
    return int(found.group(2)), 1 if found.group(1) == "u" else -1


def grace_stroke(name: str) -> bool:
    """Whether the glyph is the stroke through a grace note's flag."""
    return name in ("flags.ugrace", "flags.dgrace")


def accidental(name: str) -> int | None:
    """How many half steps an accidental moves its note: 1 a sharp, -1 a flat, 0 a natural, ±2."""
    return _ACCIDENTALS.get(name)


def clef(name: str) -> tuple[str, bool] | None:
    """A clef's sign (G, F or C) and whether it is the small clef of a change within a line."""
    found = _CLEF.fullmatch(name)
    if found is None:
        return None
    return found.group(1), found.group(2) is not None


def is_old_clef(name: str) -> bool:
    """Whether the glyph is a clef of mensural or chant notation, as an old source has it."""
    return _OLD_CLEF.fullmatch(name) is not None


def digit(name: str) -> int | None:
    """The digit a glyph shows; None when it is no digit."""
    return _DIGITS.get(name.removeprefix("fattened.").removesuffix(".alt"))


def time_sign(name: str) -> tuple[int, int, str] | None:
    """The meter a single time sign stands for: common time or cut time."""
    return _TIME_SIGNS.get(name)


def dynamic_letter(name: str) -> str | None:
    """What a glyph shows of a dynamic mark: a letter (f, m, p, r, s or z), or the whole of it."""
    return name if name in _DYNAMIC_LETTERS or name in _WHOLE_DYNAMICS else None


def script(name: str) -> str | None:
    """The articulation or ornament a glyph shows, by the name the program gives it."""
    if not name.startswith("scripts."):
        return None
    tail = name[len("scripts.") :]
    tail = _FORMS.get(tail, tail)
    if tail in _SCRIPTS:
        return _SCRIPTS[tail]
    if tail[:1] in ("u", "d") and tail[1:] in _SCRIPTS:
        return _SCRIPTS[tail[1:]]
    return None


def ornament(name: str) -> bool:
    """Whether a sign is a trill, a turn or a mordent, which may have an accidental of its own."""
    return any(word in (script(name) or "") for word in ("trill", "turn", "mordent", "prall"))


def is_wave(name: str) -> bool:
    """Whether the glyph is a piece of the wavy line after a trill."""
    return name == "scripts.trill_element"


def is_plus(name: str) -> bool:
    """Whether the glyph is the sign between the parts of a metre, as in 3+2 over 8."""
    return name == "plus"


def is_dot(name: str) -> bool:
    """Whether the glyph is a dot: an augmentation dot or a repeat sign's dot."""
    return name == "dots.dot"


def is_parenthesis(name: str) -> bool:
    """Whether the glyph is one of the two that stand about an accidental given as a reminder."""
    return name in ("accidentals.leftparen", "accidentals.rightparen")


def pedal(name: str) -> str | None:
    """What a pedal sign asks: ``start`` for "Ped.", ``stop`` for the star."""
    return {"pedal.Ped": "start", "pedal.*": "stop"}.get(name)


def is_brace(name: str) -> bool:
    """Whether the glyph is a brace joining the staves of a system."""
    return _BRACE.fullmatch(name) is not None
