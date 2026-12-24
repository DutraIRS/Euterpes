"""How high and how deep the letters of a text reach."""

import pytest

from euterpes.core.engraving.letters import TAIL, tail_of


@pytest.mark.parametrize(
    ("words", "hangs"), [("Mutopia", True), ("Edition", False), ("a | b", True), ("\u01c0", True)]
)
def test_a_text_hangs_under_its_line_by_its_deepest_letter(words, hangs):
    assert tail_of(words, 2.0) == (2.0 * TAIL if hangs else 0.0)
