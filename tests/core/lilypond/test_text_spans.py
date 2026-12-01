r"""A line of words, ``poco ritard. - - - -``, runs from ``\startTextSpan`` to ``\stopTextSpan``."""

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Text
from euterpes.core.lilypond import parse

TEXT = r"""
pri = \override TextSpanner.bound-details.left.text = "poco ritard. "
\relative c' { \pri c4\startTextSpan d e f\stopTextSpan | g1 }
"""


def test_the_words_set_before_the_start_belong_to_the_line_that_begins():
    events = [e for e in parse(TEXT).score.events() if e.notes]
    assert events[0].text_span == ("start:poco ritard.",)
    assert events[3].text_span == ("stop",)
    assert events[1].text_span == ()


def test_the_line_is_drawn_with_its_words_and_nothing_is_left_out():
    result = parse(TEXT)
    assert not [d for d in result.diagnostics if "TextSpan" in str(d.arguments)]
    layout = layout_score(result.score, LayoutOptions(width=60))
    words = [i.text for s in layout.systems for i in s.items if isinstance(i, Text)]
    assert "poco ritard." in words
