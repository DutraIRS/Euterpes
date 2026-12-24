"""What a music font's glyph names mean."""

import pytest

from euterpes.core.importers.partwise import MARKS
from euterpes.core.reading import names


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("noteheads.s0", 0),
        ("noteheads.s1", 1),
        ("noteheads.s2", 2),
        ("noteheads.sM1", -1),
        ("noteheads.s2cross", 2),
        ("noteheads.u1triangle", 1),
        ("noteheads.s3", None),
        ("rests.2", None),
        ("", None),
    ],
)
def test_head(name, value):
    assert names.head(name) == value


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("rests.0", 0),
        ("rests.1", 1),
        ("rests.2", 2),
        ("rests.7", 7),
        ("rests.0o", 0),
        ("rests.2classical", 2),
        ("rests.M1", -1),
        ("rests.M3", None),
        ("noteheads.s2", None),
    ],
)
def test_rest(name, value):
    assert names.rest(name) == value


@pytest.mark.parametrize(
    ("sign", "mark"),
    [
        ("snappizzicato", "snappizzicato"),
        ("thumb", "thumb"),
        ("halfopen", "halfopen"),
        ("halfopenvertical", "halfopen"),
        ("uveryshortfermata", "veryshortfermata"),
        ("dhenzelongfermata", "henzelongfermata"),
        ("slashturn", "slashturn"),
        ("haydnturn", "haydnturn"),
        ("lineprall", "lineprall"),
        ("usignumcongruentiae", "signumcongruentiae"),
        ("varcoda", "coda"),
        ("tickmark", "breathe"),
        ("raltcomma", "breathe"),
        ("uaccentus", "accentus"),
        ("circulus", None),
    ],
)
def test_a_rarer_sign_over_a_note_has_its_name(sign, mark):
    assert names.script(f"scripts.{sign}") == mark


def test_every_sign_with_a_name_has_its_place_in_the_file():
    """A mark that MusicXML's writer does not know would be dropped without a word."""
    font = ("scripts." + name for name in (*names._SCRIPTS, *names._FORMS))
    assert {names.script(name) for name in font} <= set(MARKS)


def test_flag():
    assert names.flag("flags.u3") == (3, 1)
    assert names.flag("flags.d3") == (3, -1)
    assert names.flag("flags.u7") == (7, 1)
    assert names.flag("flags.ugrace") is None
    assert names.flag("flags.u2") is None


def test_grace_stroke():
    assert names.grace_stroke("flags.ugrace") and names.grace_stroke("flags.dgrace")
    assert not names.grace_stroke("flags.u3")


def test_accidental():
    assert names.accidental("accidentals.sharp") == 1
    assert names.accidental("accidentals.flat") == -1
    assert names.accidental("accidentals.natural") == 0
    assert names.accidental("accidentals.doublesharp") == 2
    assert names.accidental("accidentals.flatflat") == -2
    assert names.accidental("accidentals.leftparen") is None
    assert names.accidental("accidentals.2") == 1
    assert names.accidental("accidentals.M2") == -1
    assert names.accidental("accidentals.0") == 0
    assert names.accidental("accidentals.sharp.slashslash.stem") is None


def test_clef():
    assert names.clef("clefs.G") == ("G", False)
    assert names.clef("clefs.F_change") == ("F", True)
    assert names.clef("clefs.C") == ("C", False)
    assert names.clef("clefs.percussion") is None


def test_digit():
    assert names.digit("zero") == 0
    assert names.digit("four") == 4
    assert names.digit("nine") == 9
    assert names.digit("f") is None


def test_time_sign():
    assert names.time_sign("timesig.C44") == (4, 4, "common")
    assert names.time_sign("timesig.C22") == (2, 2, "cut")
    assert names.time_sign("four") is None


def test_dynamic_letter():
    assert names.dynamic_letter("f") == "f"
    assert names.dynamic_letter("z") == "z"
    assert names.dynamic_letter("four") is None
    assert names.dynamic_letter("ff") == "ff"  # one sign in some fonts
    assert names.dynamic_letter("fz") is None


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("scripts.staccato", "staccato"),
        ("scripts.sforzato", "accent"),
        ("scripts.ufermata", "fermata"),
        ("scripts.dfermata", "fermata"),
        ("scripts.dmarcato", "marcato"),
        ("scripts.upbow", "upbow"),
        ("scripts.downbow", "downbow"),
        ("scripts.rcomma", "breathe"),
        ("scripts.ustaccatissimo", "staccatissimo"),
        ("scripts.prallmordent", "prallmordent"),
        ("scripts.downprall", "downprall"),
        ("scripts.ulongfermata", "longfermata"),
        ("scripts.dshortfermata", "shortfermata"),
        ("scripts.stopped", "stopped"),
        ("scripts.segno", "segno"),
        ("scripts.espr", "espressivo"),
        ("scripts.trill_element", None),
        ("scripts.arpeggio", None),
        ("staccato", None),
    ],
)
def test_script(name, value):
    assert names.script(name) == value


def test_is_dot():
    assert names.is_dot("dots.dot")
    assert not names.is_dot("scripts.staccato")


def test_pedal():
    assert names.pedal("pedal.Ped") == "start"
    assert names.pedal("pedal.*") == "stop"
    assert names.pedal("pedal..") is None


def test_is_brace():
    assert names.is_brace("brace177")
    assert not names.is_brace("brace")
    assert not names.is_brace("clefs.G")


def test_the_empty_name_is_nothing():
    assert names.head("") is None and names.rest("") is None and names.script("") is None
    assert not names.is_dot("") and not names.is_brace("")


def test_the_alternate_four_of_the_fingering_font_is_a_four():
    assert names.digit("fattened.four.alt") == 4
