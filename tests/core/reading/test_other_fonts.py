"""The signs of other programs' music fonts, given the names of LilyPond's."""

import pytest

from euterpes.core.engraving import metrics
from euterpes.core.reading.other_fonts import settled, signs_of
from euterpes.core.reading.page import Box, Glyph, Word

SPACE = 1.75
SIZE = 4 * SPACE / (25.4 / 72)


def _box(name, x=50.0, y=40.0, scale=1.0):
    """The ink a sign of Bravura has when it is set at a place."""
    box = metrics.box(name)
    unit = SPACE * scale
    return Box(x + box.left * unit, y + box.top * unit, x + box.right * unit, y + box.bottom * unit)


def _read(letter, font, name, **where):
    x, y = where.get("x", 50.0), where.get("y", 40.0)
    return signs_of(letter, font, _box(name, **where), (x, y), SIZE)


def _names(letter, font, name):
    return [glyph.name for glyph in _read(letter, font, name)]


@pytest.mark.parametrize(
    ("sign", "name"),
    [
        ("noteheadBlack", "noteheads.s2"),
        ("restQuarter", "rests.2"),
        ("accidentalSharp", "accidentals.sharp"),
        ("fermataAbove", "scripts.ufermata"),
        ("timeSig4", "four"),
        ("dynamicForte", "f"),
    ],
)
def test_the_standard_code_of_a_sign_names_it_in_any_font(sign, name):
    assert _names(chr(metrics.codepoint(sign)), "Leland", sign) == [name]


@pytest.mark.parametrize("font", ["OpusStd", "Opus", "Petrucci", "Maestro", "HelsinkiStd"])
@pytest.mark.parametrize(
    ("letter", "sign", "name"),
    [
        ("&", "gClef", "clefs.G"),
        ("#", "accidentalSharp", "accidentals.sharp"),
        ("œ", "noteheadBlack", "noteheads.s2"),  # 0xCF on a Mac
        ("\u00cf", "noteheadBlack", "noteheads.s2"),  # the same code as Windows reads it
        ("\uf0cf", "noteheadBlack", "noteheads.s2"),  # and in a font of symbols there
        ("Œ", "restQuarter", "rests.2"),
    ],
)
def test_the_keys_of_sonata_name_the_signs_of_the_fonts_that_took_them_over(
    font, letter, sign, name
):
    assert _names(letter, font, sign) == [name]


def test_a_sign_shaped_like_another_is_given_no_name():
    """Fonts differ in their rarer signs: the key alone does not tell."""
    assert _names("&", "Opus", "noteheadBlack") == [""]
    assert _names("\u00a5", "Opus", "gClef") == [""]


@pytest.mark.parametrize("font", ["Plantin", "OpusChords", "OpusFiguredBass", "C059-Roman"])
def test_a_font_of_words_is_left_to_be_read_as_words(font):
    assert _read("&", font, "gClef") is None


def test_a_dot_is_known_by_its_shape_whatever_its_key():
    dot = Box(50, 40, 50 + 0.35 * SPACE, 40 + 0.35 * SPACE)
    assert [g.name for g in signs_of("k", "OpusStd", dot, (50, 40), SIZE)] == ["dots.dot"]
    long = Box(50, 40, 50 + 0.35 * SPACE, 40 + 0.8 * SPACE)
    assert [g.name for g in signs_of("k", "OpusStd", long, (50, 40), SIZE)] == [""]


def test_the_dots_of_a_repeat_in_one_sign_are_two():
    dots = _read(chr(metrics.codepoint("repeatDots")), "Bravura", "repeatDots")
    assert [dot.name for dot in dots] == ["dots.dot"] * 2
    assert dots[1].box.middle_y - dots[0].box.middle_y == pytest.approx(SPACE, abs=0.1)


def test_a_clef_with_an_eight_under_it_is_a_clef_and_a_small_figure():
    clef, eight = _read(chr(metrics.codepoint("gClef8vb")), "Bravura", "gClef8vb")
    assert (clef.name, eight.name) == ("clefs.G", "eight")
    assert eight.size < clef.size
    assert eight.box.top == clef.box.bottom == pytest.approx(_box("gClef").bottom, abs=0.1)


def test_a_dynamic_in_a_text_of_another_size_is_as_large_as_it_is_drawn():
    """Sibelius sets its dynamics as text: only their height tells how large they are."""
    box = _box("dynamicForte")
    (found,) = signs_of("f", "OpusTextStd", box, (50, 40), 2.4 * SIZE)
    assert found.name == "f"
    assert found.size == pytest.approx(SIZE, rel=0.02)


def test_the_figure_of_a_tuplet_is_a_word_in_italics():
    found = signs_of(chr(0xE883), "Leland", Box(50, 30, 51, 32), (50, 32), SIZE)
    size = 2 / 0.7 / (25.4 / 72)  # that of a text whose figures are 2 mm tall
    assert found == [Word("3", Box(50, 30, 51, 32), size, "Leland", bold=False, italic=True)]


def _glyph(name, sign, x, y, size=SIZE):
    return Glyph(name, _box(sign, x, y, size / SIZE), x, y, size, "Opus")


def _settled(*glyphs):
    """The names of the signs after the heads, as they are settled."""
    heads = [_glyph("noteheads.s2", "noteheadBlack", x, 40) for x in (50, 53.2)]
    return [glyph.name for glyph in settled([*heads, *glyphs])[2:]]


def _dot(x, y):
    half = 0.2 * SPACE
    return Glyph("dots.dot", Box(x - half, y - half, x + half, y + half), x, y, SIZE, "Opus")


def test_a_dot_over_or_under_a_head_makes_it_short():
    middle = _box("noteheadBlack", 50, 40).middle_x
    assert _settled(_dot(middle, 37), _dot(middle, 43)) == ["scripts.staccato"] * 2


def test_a_dot_after_a_head_makes_it_long_though_it_is_under_the_next():
    after = _box("noteheadBlack", 50, 40).right + 0.7
    head = _glyph("noteheads.s2", "noteheadBlack", after - 1.0, 36.5)
    assert _settled(_dot(after, 40), head)[0] == "dots.dot"


def test_the_two_dots_of_a_repeat_are_no_signs_of_a_note_over_them():
    middle = _box("noteheadBlack", 50, 40).middle_x
    assert _settled(_dot(middle, 45), _dot(middle, 45 + SPACE)) == ["dots.dot"] * 2


def test_a_dot_of_another_line_of_music_is_not_a_notes():
    assert _settled(_dot(_box("noteheadBlack", 50, 40).middle_x, 58)) == ["dots.dot"]


def test_a_small_clef_is_one_of_a_change():
    small = _glyph("clefs.G", "gClef", 60, 40, 0.75 * SIZE)
    assert _settled(small, _glyph("clefs.G", "gClef", 20, 40)) == ["clefs.G_change", "clefs.G"]


def test_a_finger_and_the_figure_of_a_tuplet_are_as_large_as_they_are_drawn():
    """In LilyPond's PDFs both are set small, and are told from a metre by it."""
    metre, finger = (
        _read(chr(metrics.codepoint(name)), "Leland", name)[0]
        for name in ("timeSig3", "fingering3")
    )
    assert (metre.name, finger.name) == ("three", "three")
    assert metre.size == SIZE and 0.4 * SIZE < finger.size < 0.7 * SIZE
    (tuplet,) = signs_of(chr(0xE883), "Leland", Box(50.0, 40.0, 52.0, 42.7), (50.0, 42.7), SIZE)
    assert isinstance(tuplet, Word) and 0.4 * SIZE < tuplet.size < 0.6 * SIZE


def test_a_figure_is_set_from_its_foot():
    """Bravura's stand on the middle of a line, and LilyPond's on their feet."""
    (figure,) = _read("4", "OpusStd", "timeSig4")
    assert figure.y == figure.box.bottom
