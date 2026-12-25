"""How high and how deep the letters of a text reach."""

import pytest

from euterpes.core.engraving.letters import TAIL, tail_of, width_of


@pytest.mark.parametrize(
    ("words", "hangs"), [("Mutopia", True), ("Edition", False), ("a | b", True), ("\u01c0", True)]
)
def test_a_text_hangs_under_its_line_by_its_deepest_letter(words, hangs):
    assert tail_of(words, 2.0) == (2.0 * TAIL if hangs else 0.0)


@pytest.mark.parametrize(
    ("words", "wide"),
    [  # as Georgia has them, at a size of 2
        ("rit.", 2.63),
        ("legato", 5.33),
        ("mmm", 5.29),
        ("Allegro moderato", 15.40),
        ("MAGGIORE", 11.07),
        ("\u6a02\u8b5c", 4.0),
        ("a\u0332b\u0332", 2.2),
    ],
)
def test_words_are_about_as_wide_as_their_letters(words, wide):
    assert width_of(words, 2.0) == pytest.approx(wide, rel=0.1)
