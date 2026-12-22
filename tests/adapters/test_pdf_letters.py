"""The letters of a PDF's text fonts, by the fonts' own names for their glyphs."""

from euterpes.adapters.pdf_letters import Letters, of_names, of_truetype

BOUNDS = {
    "ccedilla": (0.03, -0.22, 0.41, 0.46),
    "Aacute": (0.01, 0.0, 0.70, 0.90),
    "a": (0.03, 0.0, 0.42, 0.46),
    "fi": (0.02, 0.0, 0.55, 0.70),
}


def test_a_letter_whose_glyph_is_not_what_is_drawn_is_the_one_with_its_code():
    """PDFium took code 0xE7 for a Mac's, where it is a capital A with an accent."""
    letters = of_names(BOUNDS, {0xE7: "ccedilla", 0x61: "a"})
    assert letters.drawn("\N{LATIN CAPITAL LETTER A WITH ACUTE}", BOUNDS["ccedilla"]) == "ç"
    assert letters.drawn("a", BOUNDS["a"]) == "a"


def test_a_letter_as_large_as_what_is_drawn_is_believed_whatever_its_code():
    letters = of_names(BOUNDS, {0xE7: "ccedilla"})
    capital = "\N{LATIN CAPITAL LETTER A WITH ACUTE}"
    assert letters.drawn(capital, BOUNDS["Aacute"]) == capital


def test_a_letter_no_glyph_of_its_code_explains_stays_as_it_was_said():
    assert of_names(BOUNDS, {0xE7: "ccedilla"}).drawn("ç", (0.0, 0.0, 1.0, 1.0)) == "ç"
    assert Letters({}, {}).drawn("x", BOUNDS["a"]) == "x"


def test_letters_set_as_one_glyph_are_the_letters():
    letters = of_names(BOUNDS, {0xDE: "fi"})
    assert letters.drawn("\N{LATIN CAPITAL LETTER THORN}", BOUNDS["fi"]) == "fi"


def test_a_font_that_cannot_be_read_tells_no_letters():
    assert of_truetype(b"no font").drawn("x", BOUNDS["a"]) == "x"
