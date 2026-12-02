r"""A dynamic written inside a markup (``"sempre" \dynamic pp``) is set on the words' line."""

from euterpes.core.lilypond import parse

TEXT = r"""
spp = _\markup {\italic "sempre  " \dynamic pp}
\relative c' { c4\spp d e f }
"""


def test_the_dynamic_and_the_words_stay_together_and_the_note_is_still_soft():
    event = next(e for e in parse(TEXT).score.events() if e.notes)
    assert event.dynamic == "pp"
    (mark,) = event.texts
    assert (mark.text, mark.dynamic, mark.dynamic_first, mark.below) == (
        "sempre",
        "pp",
        False,
        True,
    )
