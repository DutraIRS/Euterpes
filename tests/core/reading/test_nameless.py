"""The glyphs of LilyPond's font in a file that only numbers them."""

import pytest

from euterpes.core.reading.nameless import lacks_names, names_by_shape

HEAD = (0.0, -0.136, 0.326, 0.136, 0.066)
SHARP = (0.0, -0.375, 0.275, 0.375, 0.092)


def test_only_a_font_of_lilypond_whose_glyphs_are_all_numbers_lacks_their_names():
    assert lacks_names("Emmentaler-20", [".notdef", "cid00001", "cid00002"])
    assert not lacks_names("Emmentaler-20", [".notdef", "cid00001", "noteheads.s2"])
    assert not lacks_names("C059-Roman", [".notdef", "cid00001"])


@pytest.mark.parametrize("larger", [0.97, 1.0, 1.05])
def test_a_glyph_is_the_sign_with_its_box_and_its_ink(larger):
    """Those of the smaller sizes of the font are a little heavier."""
    shapes = {
        "cid00001": tuple(larger * value for value in HEAD),
        "cid00002": tuple(larger * value for value in SHARP),
        "cid00003": (*HEAD[:4], 0.04),  # a head as wide, made of two strokes
        "cid00004": (0.0, 0.0, 3.0, 3.0, 9.0),
    }
    assert names_by_shape("Emmentaler-20", shapes) == {
        "cid00001": "noteheads.s2",
        "cid00002": "accidentals.sharp",
        "cid00003": "noteheads.s2cross",
    }


def test_a_seldom_sign_is_told_from_the_usual_one_with_nearly_its_box():
    """A longa's stem goes up or down; a white head of the font's small size is no lozenge."""
    shapes = {
        "cid00001": (-0.05, -0.886, 0.538, 0.18, 0.14),
        "cid00002": (-0.05, -0.18, 0.538, 0.18, 0.1045),
        "cid00003": (0.0, -0.136, 0.361, 0.136, 0.05),
        "cid00004": (0.0, -0.141, 0.347, 0.141, 0.0532),  # of Emmentaler-13
    }
    assert names_by_shape("Emmentaler-20", shapes) == {
        "cid00001": "noteheads.dM2",
        "cid00002": "noteheads.sM1",
        "cid00003": "noteheads.s1diamond",
        "cid00004": "noteheads.s1",
    }


def test_the_font_of_braces_holds_nothing_else():
    assert names_by_shape("Emmentaler-Brace", {"cid00007": SHARP}) == {"cid00007": "brace1"}
