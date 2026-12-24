"""The signs of other programs' music fonts, given the names of LilyPond's."""

import pytest

from euterpes.core.engraving import metrics
from euterpes.core.reading.other_fonts import joined_figures, settled, signs_of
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


def test_the_point_after_a_figure_is_no_staccato():
    """The "1." of a first ending may stand over the middle of a note."""
    middle = _box("noteheadBlack", 50, 40).middle_x
    one = Glyph("one", Box(middle - 1.6, 34, middle - 0.5, 36.2), middle, 36.2, 12.0, "Leland")
    point = Glyph("dots.dot", Box(middle - 0.2, 35.8, middle + 0.2, 36.2), middle, 36, 13, "Leland")
    assert _settled(one, point) == ["one", "dots.dot"]
    assert _settled(point) == ["scripts.staccato"]


BOX = Box(50.0, 40.0, 51.0, 41.0)


def _said(code, box=BOX):
    return signs_of(chr(code), "Leland", box, (box.left, box.bottom), SIZE)


@pytest.mark.parametrize(
    ("code", "called"),
    [
        (0xE4F4, ["rests.0"]),  # a whole rest off the staff, with its own line
        (0xE0A9, ["noteheads.s2cross"]),
        (0xE0DD, ["noteheads.s0harmonic"]),
        (0xE157, ["noteheads.s0"]),  # with a name in it: Si, A flat, H sharp or none
        (0xE17F, ["noteheads.s1"]),
        (0xE1AC, ["noteheads.s2"]),
        (0xE1AF, ["noteheads.s2"]),
        (0xE4A8, ["scripts.ustaccatissimo"]),
        (0xE4B0, ["scripts.sforzato", "scripts.staccato"]),
        (0xE4C6, ["scripts.ulongfermata"]),
        (0xEAA4, ["scripts.trill_element"]),
        (0xEAA9, ["scripts.arpeggio"]),
        (0xE564, ["flags.ugrace"]),
        (0xE535, ["fz"]),
        (0xE529, ["pppp"]),
        (0xE057, ["clefs.G", "eight"]),
        (0xE9FF, [""]),  # one that is not known
    ],
)
def test_the_rarer_signs_of_the_standard_have_names(code, called):
    assert [sign.name for sign in _said(code)] == called


def test_a_sign_that_says_a_word_is_one():
    (octave,), (note,) = _said(0xE511), _said(0xECA5)
    assert (octave.text, octave.italic, note.text, note.italic) == ("8va", True, "\u2669", False)


def test_the_strokes_of_a_tremolo_are_drawn_one_over_another():
    tall = Box(50, 40, 50 + 1.2 * SPACE, 40 + 2.25 * SPACE)
    strokes = _said(0xE222, tall)
    assert [stroke.shape for stroke in strokes] == ["polygon"] * 3
    tops = [stroke.box.top for stroke in strokes]
    assert tops == pytest.approx([40, 40 + 0.75 * SPACE, 40 + 1.5 * SPACE])
    for stroke in strokes:
        left, right = stroke.points[0], stroke.points[1]
        assert stroke.filled and left[1] > right[1]  # they rise to the right


def test_the_sign_for_the_bar_before_is_its_stroke_and_two_dots():
    wide = Box(50, 40, 50 + 2.13 * SPACE, 40 + 2.12 * SPACE)
    slant, *dots = _said(0xE500, wide)
    assert slant.box.height == pytest.approx(2 * SPACE)
    assert [dot.name for dot in dots] == ["dots.dot"] * 2
    assert dots[0].box.middle_y < wide.middle_y < dots[1].box.middle_y
    assert dots[0].box.middle_x < wide.middle_x < dots[1].box.middle_x
    assert len(_said(0xE501, wide)) == 4


def test_the_thick_line_of_a_long_rest_is_drawn():
    (bar,) = _said(0xE4EE, Box(50, 40, 60, 43))
    assert bar.filled and bar.box.middle_y == pytest.approx(41.5) and bar.box.width == 10


def test_the_figures_of_one_number_are_one_word():
    def figure(text, left):
        return Word(text, Box(left, 40, left + 1, 42), 8.0, "Leland", italic=True)

    ratio = [figure("1", 50), figure("1", 51.1), figure(":", 52.2), figure("8", 53.3)]
    apart = figure("3", 70)
    assert [word.text for word in joined_figures([apart, *ratio])] == ["11:8", "3"]
    octave = [figure("8va", 50), figure("3", 51.1)]
    assert [word.text for word in joined_figures(octave)] == ["8va", "3"]


def test_a_figure_is_set_from_its_foot():
    """Bravura's stand on the middle of a line, and LilyPond's on their feet."""
    (figure,) = _read("4", "OpusStd", "timeSig4")
    assert figure.y == figure.box.bottom
